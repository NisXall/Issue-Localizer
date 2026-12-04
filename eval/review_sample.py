"""
eval/review_sample.py

Draws a random sample of the frozen dataset for the manual label-noise check.
Writes:
  eval/review/review_sample.md   (read this: issue, gold files, PR link)
  eval/review/review_labels.csv  (fill in the verdict column)

Verdict rubric (judge the LABEL, not how hard the issue is):
  good = the gold files plausibly contain the fix for this issue
  ok   = gold files include the fix but also unrelated incidental files
  bad  = gold files do not correspond to the issue (refactor, unrelated change,
         PR only loosely linked, issue closed by a different fix)
Noise rate = (bad) / N. Also report the ok share. Do NOT edit the dataset
afterwards: report the rate, don't cherry-pick.

Usage:  python -m eval.review_sample --n 30 --seed 0
"""

import argparse
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "datasets"
OUT = ROOT / "review"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    rows = []
    for name in ("issues_dev.jsonl", "issues_test.jsonl"):
        for line in (DATA / name).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                r["split"] = name.split("_")[1].split(".")[0]
                rows.append(r)

    sample = random.Random(args.seed).sample(rows, min(args.n, len(rows)))
    OUT.mkdir(exist_ok=True)

    with (OUT / "review_labels.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "repo", "issue", "split", "verdict", "note"])
        for i, r in enumerate(sample, 1):
            w.writerow([i, r["repo"], r["issue_number"], r["split"], "", ""])

    with (OUT / "review_sample.md").open("w", encoding="utf-8") as f:
        for i, r in enumerate(sample, 1):
            body = (r["body"] or "").strip()
            if len(body) > 1200:
                body = body[:1200] + " ...[truncated]"
            f.write(f"## {i}. {r['repo']}#{r['issue_number']} ({r['split']})\n\n")
            f.write(f"**{r['title']}**\n\n{body}\n\n")
            f.write(f"- Issue: {r['issue_url']}\n- Fix PR: {r['pr_url']}\n")
            f.write("- Gold files: " + ", ".join(r["gold_files"]) + "\n")
            f.write(f"- Other changed files in PR (tests/docs): {r['n_other_changed_files']}\n\n---\n\n")

    print(f"Wrote {len(sample)} items to {OUT}. Fill in review_labels.csv.")


if __name__ == "__main__":
    main()