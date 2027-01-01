"""
eval/compare.py

Compare configs on the SAME issues: a results table with 95% bootstrap CIs, plus
paired bootstrap differences (does config B beat config A beyond noise?).

    python -m eval.compare --split dev A_dense B_bm25 C_hybrid C_hybrid_sum
    python -m eval.compare --split dev A_dense B_bm25 C_hybrid --ref A_dense
    python -m eval.compare --split dev A_dense B_bm25 C_hybrid --pairs B_bm25:C_hybrid

Uses the most recent results file of each config for that split. Writes the
markdown to eval/analysis/compare_<split>.md. A paired CI that excludes 0 means
the difference is unlikely to be luck on these issues; it says nothing about
other issues or repositories.
"""

import argparse
import json
import sys
from pathlib import Path

from eval.metrics import bootstrap_ci, paired_bootstrap

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
OUT = ROOT / "analysis"

PAIR_METRICS = ("mrr", "hit@1")


def latest(name, split):
    files = sorted(RESULTS.glob(f"{name}__{split}__*.json"))
    if not files:
        sys.exit(f"No results for {name} on {split}. Run eval.run_eval first.")
    return json.loads(files[-1].read_text(encoding="utf-8"))


def build_report(runs, pairs, split, seed=0):
    """runs: {config name: results dict}. pairs: [(ref, other)]. Returns markdown."""
    names = list(runs)
    per = {n: {r["key"]: r["metrics"] for r in run["issues"]} for n, run in runs.items()}
    keys = sorted(set.intersection(*[set(p) for p in per.values()]))
    dropped = max(len(p) for p in per.values()) - len(keys)

    def vals(name, metric):
        return [per[name][k][metric] for k in keys]

    def with_ci(name, metric):
        mean, lo, hi = bootstrap_ci(vals(name, metric), seed=seed)
        return f"{mean:.3f} [{lo:.3f}, {hi:.3f}]"

    lines = [f"## Results on the {split} split (n = {len(keys)} issues)", ""]
    if dropped:
        lines += [f"_Note: {dropped} issue(s) were not scored by every config and are excluded._", ""]
    lines += ["| Config | Hit@1 [95% CI] | Hit@5 | Hit@10 [95% CI] | MRR [95% CI] | nDCG@10 |",
              "|---|---|---|---|---|---|"]
    first = runs[names[0]]
    if "chance" in first:
        ch = first["chance"]
        lines.append(f"| _chance (random ranking)_ | {ch['hit@1']:.3f} | {ch['hit@5']:.3f} | "
                     f"{ch['hit@10']:.3f} | {ch['mrr']:.3f} | - |")
    for n in names:
        mean = lambda m: sum(vals(n, m)) / len(keys)
        lines.append(f"| {n} | {with_ci(n, 'hit@1')} | {mean('hit@5'):.3f} | {with_ci(n, 'hit@10')} | "
                     f"{with_ci(n, 'mrr')} | {mean('ndcg@10'):.3f} |")

    lines += ["", "## Paired differences (other minus reference, same issues)", "",
              "| Reference | Other | Metric | Difference [95% CI] | Beyond noise? |",
              "|---|---|---|---|---|"]
    for ref, other in pairs:
        for m in PAIR_METRICS:
            d, lo, hi = paired_bootstrap(vals(ref, m), vals(other, m), seed=seed)
            beyond = "yes" if (lo > 0 or hi < 0) else "no"
            lines.append(f"| {ref} | {other} | {m} | {d:+.3f} [{lo:+.3f}, {hi:+.3f}] | {beyond} |")
    lines += ["", "_Beyond noise = the 95% interval of the per-issue difference excludes 0._"]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--ref", help="reference config (default: the first one listed)")
    ap.add_argument("--pairs", nargs="*", help="explicit pairs as ref:other")
    args = ap.parse_args()

    runs = {n: latest(n, args.split) for n in args.configs}
    if args.pairs:
        pairs = [tuple(p.split(":")) for p in args.pairs]
    else:
        ref = args.ref or args.configs[0]
        pairs = [(ref, n) for n in args.configs if n != ref]

    report = build_report(runs, pairs, args.split)
    print(report)
    OUT.mkdir(exist_ok=True)
    path = OUT / f"compare_{args.split}.md"
    path.write_text(report + "\n", encoding="utf-8")
    print(f"\nsaved -> {path}")


if __name__ == "__main__":
    main()
