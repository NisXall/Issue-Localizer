"""
eval/run_eval.py

Run one config on one split and save a results file.

    python -m eval.run_eval --config A_dense --split dev
    python -m eval.run_eval --config A_dense --split dev --limit 5      # smoke test
    python -m eval.run_eval --config A_dense --split test --final       # ONCE, at the end

Subset flags (the rule must be fixed BEFORE looking at results):
    --include-keys-file F   only the issues listed in F ("owner/repo#number", one per line)
    --exclude-keys-file F   everything except those issues (e.g. the agent tuning issues)
    --every-nth N           after the above, sort by key and keep every Nth issue
    --original-only         ignore the _ext split files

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

from eval.datasets_io import read_split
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


def issue_key(r):
    return f"{r['repo']}#{r['issue_number']}"


def read_keys(path):
    return {l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")}


def load_records(split, include_ext=True):
    verification = {}
    vpath = DATA / "verification.json"
    if vpath.exists():
        verification = json.loads(vpath.read_text(encoding="utf-8"))
    kept, skipped = [], []
    for r in read_split(split, include_ext):
        if verification and not verification.get(issue_key(r), {}).get("ok", False):
            skipped.append(issue_key(r))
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


def agent_summary(rows):
    a = [r["agent"] for r in rows if "agent" in r]
    if not a:
        return None
    n = len(a)
    calls = sum(x["llm_calls"] for x in a)
    return {
        "issues": n,
        "avg_steps": sum(x["steps"] for x in a) / n,
        "avg_tool_calls": sum(x["tool_calls"] for x in a) / n,
        "input_tokens_total": sum(x["input_tokens"] for x in a),
        "output_tokens_total": sum(x["output_tokens"] for x in a),
        "input_tokens_per_issue": sum(x["input_tokens"] for x in a) / n,
        "output_tokens_per_issue": sum(x["output_tokens"] for x in a) / n,
        "fallback_rate": sum(1 for x in a if x["fallback"]) / n,
        "llm_calls": calls,
        "cached_calls": sum(x["cached_calls"] for x in a),
        "median_issue_seconds": float(np.median([x["seconds"] for x in a])),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--final", action="store_true", help="required to run on the test split")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--original-only", action="store_true",
                    help="ignore the _ext files (reproduces the first 52-issue dev numbers)")
    ap.add_argument("--include-keys-file")
    ap.add_argument("--exclude-keys-file")
    ap.add_argument("--every-nth", type=int, default=1)
    ap.add_argument("--limit", type=int, default=None, help="only the first N issues (smoke test)")
    args = ap.parse_args()

    cfg = load_config(args.config)
    cfg_name = cfg.get("name", args.config)

    if args.split == "test":
        if not args.final:
            sys.exit("The test split is for the final run only. Add --final if you are sure.")
        if list(RESULTS.glob(f"{cfg_name}__test__*.json")) and not args.force:
            sys.exit(f"{cfg_name} was already run on test. Running it again defeats the protocol.")

    records, skipped = load_records(args.split, include_ext=not args.original_only)
    if args.include_keys_file:
        keep = read_keys(args.include_keys_file)
        records = [r for r in records if issue_key(r) in keep]
    if args.exclude_keys_file:
        drop = read_keys(args.exclude_keys_file)
        records = [r for r in records if issue_key(r) not in drop]
    if args.every_nth > 1:
        records = sorted(records, key=issue_key)[::args.every_nth]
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
        row = {
            "key": issue_key(r),
            "gold": r["gold_files"],
            "top20": ranked_files[:20],
            "n_ranked": len(ranked_files),
            "n_files_in_index": out["n_files"],
            "metrics": m,
            "timings_ms": {k: round(v * 1000, 2) for k, v in out["timings"].items()},
        }
        if "agent" in out:
            row["agent"] = out["agent"]
        rows.append(row)
        if i % 10 == 0 or i == len(records) or "agent" in out:
            print(f"  {i}/{len(records)} done")

    agg = aggregate(per_issue)
    ci = {k: bootstrap_ci([p[k] for p in per_issue]) for k in ("hit@1", "hit@10", "mrr")}
    chance = {k: float(np.mean([c[k] for c in chance_rows])) for k in chance_rows[0]}
    lat = {"median_ms": float(np.median(latencies)), "p95_ms": float(np.percentile(latencies, 95))}
    ag = agent_summary(rows)

    def fmt(k):
        return f"{agg[k]:.3f} [{ci[k][1]:.3f}, {ci[k][2]:.3f}]"

    print(f"\n{cfg_name} on {args.split} (n={agg['n']}), 95% bootstrap CIs in brackets")
    print(f"  Hit@1 {fmt('hit@1')}   Hit@5 {agg['hit@5']:.3f}   Hit@10 {fmt('hit@10')}")
    print(f"  MRR {fmt('mrr')}   Recall@10 {agg['recall@10']:.3f}   nDCG@10 {agg['ndcg@10']:.3f}")
    print(f"  chance level (random ranking): Hit@1 {chance['hit@1']:.3f}   Hit@5 {chance['hit@5']:.3f}   "
          f"Hit@10 {chance['hit@10']:.3f}   MRR {chance['mrr']:.3f}")
    print(f"  query latency: median {lat['median_ms']:.1f} ms, p95 {lat['p95_ms']:.1f} ms "
          f"(excludes corpus indexing)")
    if ag:
        print(f"  agent: avg steps {ag['avg_steps']:.1f}, tool calls {ag['avg_tool_calls']:.1f}, "
              f"tokens/issue in {ag['input_tokens_per_issue']:.0f} out {ag['output_tokens_per_issue']:.0f}, "
              f"fallback rate {ag['fallback_rate']:.0%}, LLM calls {ag['llm_calls']} "
              f"({ag['cached_calls']} from cache)")

    RESULTS.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = RESULTS / f"{cfg_name}__{args.split}__{stamp}.json"
    path.write_text(json.dumps({
        "config": cfg, "split": args.split, "git": git_info(), "versions": versions(),
        "n_issues": agg["n"], "n_skipped_unverified": len(skipped), "skipped": skipped,
        "subset": {"include_keys_file": args.include_keys_file, "exclude_keys_file": args.exclude_keys_file,
                   "every_nth": args.every_nth, "original_only": args.original_only},
        "metrics": agg, "ci95": ci, "chance": chance, "latency": lat, "agent_summary": ag, "issues": rows,
    }, indent=2), encoding="utf-8")
    print(f"  saved -> {path}")


if __name__ == "__main__":
    main()
