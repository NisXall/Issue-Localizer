"""
eval/run_eval.py

Run one config on one split and save a results file.

    python -m eval.run_eval --config A_dense --split dev
    python -m eval.run_eval --config A_dense --split dev --limit 5      # smoke test
    python -m eval.run_eval --config A_dense --split test --final       # ONCE, at the end

Protocol guards: the test split needs --final and refuses to run a config a
second time (unless --force). Issues that failed git verification are skipped
and counted.
"""

import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import yaml

from eval.metrics import aggregate, bootstrap_ci, chance_metrics, per_issue_metrics
from localizer.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
DATA = ROOT / "datasets"
RESULTS = ROOT / "results"
CONFIGS = ROOT / "configs"


def load_config(name):
    path = Path(name) if name.endswith(".yaml") else CONFIGS / f"{name}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_records(split):
    verification = {}
    vpath = DATA / "verification.json"
    if vpath.exists():
        verification = json.loads(vpath.read_text(encoding="utf-8"))
    kept, skipped = [], []
    for line in (DATA / f"issues_{split}.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        key = f"{r['repo']}#{r['issue_number']}"
        if verification and not verification.get(key, {}).get("ok", False):
            skipped.append(key)
        else:
            kept.append(r)
    return kept, skipped


def git_info():
    def run(*a):
        return subprocess.run(["git", "-C", str(PROJECT), *a], capture_output=True, text=True).stdout.strip()
    return {"commit": run("rev-parse", "HEAD"), "dirty": bool(run("status", "--porcelain"))}


def versions():
    v = {"python": platform.python_version(), "numpy": np.__version__}
    for mod in ("torch", "sentence_transformers"):
        try:
            v[mod] = __import__(mod).__version__
        except Exception:
            pass
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--final", action="store_true", help="required to run on the test split")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=None, help="only the first N issues (smoke test)")
    args = ap.parse_args()

    cfg = load_config(args.config)
    cfg_name = cfg.get("name", args.config)

    if args.split == "test":
        if not args.final:
            sys.exit("The test split is for the final run only. Add --final if you are sure.")
        if list(RESULTS.glob(f"{cfg_name}__test__*.json")) and not args.force:
            sys.exit(f"{cfg_name} was already run on test. Running it again defeats the protocol.")

    records, skipped = load_records(args.split)
    if args.limit:
        records = records[:args.limit]
    print(f"config={cfg_name} split={args.split} issues={len(records)} skipped(unverified)={len(skipped)}")

    pipe = Pipeline(cfg, PROJECT / "repos_cache", index_root=str(PROJECT / "indexes"))
    per_issue, rows, latencies, chance_rows = [], [], [], []
    for i, r in enumerate(records, 1):
        out = pipe.run(r)
        ranked_files = [f for f, _ in out["ranked"]]
        m = per_issue_metrics(ranked_files, r["gold_files"])
        per_issue.append(m)
        chance_rows.append(chance_metrics(out["n_files"], len(r["gold_files"])))
        latencies.append(out["timings"]["query_total"] * 1000)
        rows.append({
            "key": f"{r['repo']}#{r['issue_number']}",
            "gold": r["gold_files"],
            "top20": ranked_files[:20],
            "n_ranked": len(ranked_files),
            "n_files_in_index": out["n_files"],
            "metrics": m,
            "timings_ms": {k: round(v * 1000, 2) for k, v in out["timings"].items()},
        })
        if i % 10 == 0 or i == len(records):
            print(f"  {i}/{len(records)} done")

    agg = aggregate(per_issue)
    ci = {k: bootstrap_ci([p[k] for p in per_issue]) for k in ("hit@1", "hit@10", "mrr")}
    chance = {k: float(np.mean([c[k] for c in chance_rows])) for k in chance_rows[0]}
    lat = {"median_ms": float(np.median(latencies)), "p95_ms": float(np.percentile(latencies, 95))}

    def fmt(k):
        return f"{agg[k]:.3f} [{ci[k][1]:.3f}, {ci[k][2]:.3f}]"

    print(f"\n{cfg_name} on {args.split} (n={agg['n']}), 95% bootstrap CIs in brackets")
    print(f"  Hit@1 {fmt('hit@1')}   Hit@5 {agg['hit@5']:.3f}   Hit@10 {fmt('hit@10')}")
    print(f"  MRR {fmt('mrr')}   Recall@10 {agg['recall@10']:.3f}   nDCG@10 {agg['ndcg@10']:.3f}")
    print(f"  chance level (random ranking): Hit@1 {chance['hit@1']:.3f}   Hit@5 {chance['hit@5']:.3f}   "
          f"Hit@10 {chance['hit@10']:.3f}   MRR {chance['mrr']:.3f}")
    print(f"  query latency: median {lat['median_ms']:.1f} ms, p95 {lat['p95_ms']:.1f} ms "
          f"(excludes corpus indexing)")

    RESULTS.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = RESULTS / f"{cfg_name}__{args.split}__{stamp}.json"
    path.write_text(json.dumps({
        "config": cfg, "split": args.split, "git": git_info(), "versions": versions(),
        "n_issues": agg["n"], "n_skipped_unverified": len(skipped), "skipped": skipped,
        "metrics": agg, "ci95": ci, "chance": chance, "latency": lat, "issues": rows,
    }, indent=2), encoding="utf-8")
    print(f"  saved -> {path}")


if __name__ == "__main__":
    main()