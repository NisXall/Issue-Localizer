"""
eval/extend_split.py

Adds MORE issues without touching the frozen split. Rule (fixed in advance):
for each repo, cutoff = creation date of that repo's first FROZEN test issue.
Unused pairs created before the cutoff are candidates for extra DEV, the others
for extra TEST (so test stays newer than dev). Up to --dev-cap / --test-cap are
drawn per repo with a seeded random sample. Nothing depends on method results.

    python -m eval.extend_split --repos encode/httpx pallets/click pallets/flask

Writes eval/datasets/issues_dev_ext.jsonl, issues_test_ext.jsonl and
extension_summary.json. Refuses to overwrite them unless --force (and never run
it again after any test-split result exists).
"""

import argparse
import json
import random
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent / "datasets"
FILTERED = DATA / "filtered"


def build_extension(frozen_dev, frozen_test, pool, dev_cap, test_cap, seed):
    used = {(r["repo"], r["issue_number"]) for r in frozen_dev + frozen_test}
    out_dev, out_test, info = [], [], {}
    for repo in sorted({r["repo"] for r in frozen_test}):
        cutoff = min(r["created_at"] for r in frozen_test if r["repo"] == repo)
        cand = [r for r in pool if r["repo"] == repo and (repo, r["issue_number"]) not in used]
        before = [r for r in cand if r["created_at"] < cutoff]
        after = [r for r in cand if r["created_at"] >= cutoff]
        rng = random.Random(f"{seed}:{repo}")
        d = rng.sample(before, min(dev_cap, len(before)))
        t = rng.sample(after, min(test_cap, len(after)))
        out_dev += d
        out_test += t
        info[repo] = {"cutoff": cutoff[:10], "unused_before_cutoff": len(before),
                      "unused_after_cutoff": len(after), "added_dev": len(d), "added_test": len(t)}
    key = lambda r: r["created_at"]
    return sorted(out_dev, key=key), sorted(out_test, key=key), info


def read_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", nargs="+", required=True)
    ap.add_argument("--dev-cap", type=int, default=18)
    ap.add_argument("--test-cap", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    dev_ext, test_ext = DATA / "issues_dev_ext.jsonl", DATA / "issues_test_ext.jsonl"
    if (dev_ext.exists() or test_ext.exists()) and not args.force:
        sys.exit("Extension files already exist (frozen). Use --force only if no results use them yet.")

    frozen_dev = read_jsonl(DATA / "issues_dev.jsonl")
    frozen_test = read_jsonl(DATA / "issues_test.jsonl")
    pool = []
    for slug in args.repos:
        path = FILTERED / f"{slug.replace('/', '__')}.jsonl"
        if not path.exists():
            sys.exit(f"Missing {path}. Run build_dataset for {slug} first.")
        pool += read_jsonl(path)

    d, t, info = build_extension(frozen_dev, frozen_test, pool, args.dev_cap, args.test_cap, args.seed)
    for rows, path in ((d, dev_ext), (t, test_ext)):
        with path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps({**r, "origin": "ext"}) + "\n")
    (DATA / "extension_summary.json").write_text(json.dumps(
        {"seed": args.seed, "dev_cap": args.dev_cap, "test_cap": args.test_cap, "repos": info}, indent=2),
        encoding="utf-8")

    print(f"{'repo':16s} {'cutoff':10s} {'unused<':>8s} {'unused>=':>9s} {'+dev':>5s} {'+test':>6s}")
    for repo, i in info.items():
        print(f"{repo:16s} {i['cutoff']:10s} {i['unused_before_cutoff']:8d} {i['unused_after_cutoff']:9d} "
              f"{i['added_dev']:5d} {i['added_test']:6d}")
    print(f"\nadded dev={len(d)} test={len(t)}; totals before verification: "
          f"dev={len(frozen_dev) + len(d)} test={len(frozen_test) + len(t)}")
    print("Commit the new files now. Next: python -m eval.prepare_repos")


if __name__ == "__main__":
    main()
