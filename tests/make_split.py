"""
eval/make_split.py

Takes the filtered pairs from build_dataset.py for the repos you chose and
writes the FROZEN dev/test files.

Split is by time, per repository: the oldest 60% of each repo's issues go to
dev, the newest 40% to test. (Per repo, so no repo ends up only in test.)
If a repo has more pairs than --per-repo, a seeded random sample is taken first.

Usage:
    python -m eval.make_split --repos pallets/flask pallets/click encode/httpx --per-repo 30
Refuses to overwrite existing split files unless --force is given. Once you
have run any experiment on dev, never regenerate the split.
"""

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).parent
FILTERED = ROOT / "datasets" / "filtered"
OUT = ROOT / "datasets"


def load(slug):
    path = FILTERED / f"{slug.replace('/', '__')}.jsonl"
    if not path.exists():
        sys.exit(f"Missing {path}. Run build_dataset for {slug} first.")
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", nargs="+", required=True)
    ap.add_argument("--per-repo", type=int, default=20)
    ap.add_argument("--dev-frac", type=float, default=0.6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    dev_path, test_path = OUT / "issues_dev.jsonl", OUT / "issues_test.jsonl"
    if (dev_path.exists() or test_path.exists()) and not args.force:
        sys.exit("Split files already exist (frozen). Use --force only if you have not run experiments yet.")

    dev, test, summary = [], [], {}
    for slug in args.repos:
        pairs = load(slug)
        total = len(pairs)
        if total > args.per_repo:
            pairs = random.Random(args.seed).sample(pairs, args.per_repo)
        pairs.sort(key=lambda r: r["created_at"])
        cut = round(len(pairs) * args.dev_frac)
        d, t = pairs[:cut], pairs[cut:]
        dev += d
        test += t
        summary[slug] = {
            "available": total,
            "used": len(pairs),
            "dev": len(d),
            "test": len(t),
            "dev_range": [d[0]["created_at"][:10], d[-1]["created_at"][:10]] if d else None,
            "test_range": [t[0]["created_at"][:10], t[-1]["created_at"][:10]] if t else None,
        }

    for path, rows in ((dev_path, dev), (test_path, test)):
        with path.open("w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
    (OUT / "split_summary.json").write_text(
        json.dumps({"seed": args.seed, "per_repo": args.per_repo, "dev_frac": args.dev_frac,
                    "repos": summary}, indent=2), encoding="utf-8")

    print(f"{'repo':28s} avail  used  dev  test")
    for slug, s in summary.items():
        print(f"{slug:28s} {s['available']:5d} {s['used']:5d} {s['dev']:4d} {s['test']:5d}")
    print(f"\nTOTAL dev={len(dev)} test={len(test)} -> {dev_path.parent}")
    print("Commit these files now: they are frozen.")


if __name__ == "__main__":
    main()