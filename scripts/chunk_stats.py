"""
scripts/chunk_stats.py

Sizes the indexing job before we spend GPU time: for every verified dev/test
issue it lists the source files at the base commit and chunks them (each
distinct file version only once), then reports per repo:

  issues          verified issues used
  files/issue     average source files in the index at a base commit
  chunks/issue    average chunks per index
  unique chunks   distinct chunk ids over all issues = how many we really embed
  naive chunks    chunks if every issue's index were embedded from scratch
  gold missing    gold files NOT present in the index (must be 0)

Run from the project root:  python scripts/chunk_stats.py
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from localizer.chunking import chunk_file  # noqa: E402
from localizer.gitutil import list_source_files, read_blob  # noqa: E402

DATA = ROOT / "eval" / "datasets"


def main():
    verification = {}
    vpath = DATA / "verification.json"
    if vpath.exists():
        verification = json.loads(vpath.read_text(encoding="utf-8"))

    records = []
    for split in ("dev", "test"):
        for line in (DATA / f"issues_{split}.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))

    cache = {}  # (path, blob) -> chunks
    stats = defaultdict(lambda: {"issues": 0, "files": 0, "naive": 0, "ids": set(), "gold_missing": 0})

    for r in records:
        key = f"{r['repo']}#{r['issue_number']}"
        if verification and not verification.get(key, {}).get("ok", False):
            continue
        d = ROOT / "repos_cache" / r["repo"].replace("/", "__")
        files = list_source_files(d, r["base_sha"])
        s = stats[r["repo"]]
        s["issues"] += 1
        s["files"] += len(files)
        paths = {p for p, _ in files}
        s["gold_missing"] += sum(1 for g in r["gold_files"] if g not in paths)
        for path, blob in files:
            if (path, blob) not in cache:
                cache[(path, blob)] = chunk_file(path, read_blob(d, blob))
            chunks = cache[(path, blob)]
            s["naive"] += len(chunks)
            s["ids"].update(c.id for c in chunks)

    print(f"{'repo':16s} {'issues':>6s} {'files/issue':>11s} {'chunks/issue':>12s} "
          f"{'unique':>8s} {'naive':>8s} {'gold missing':>12s}")
    for repo, s in stats.items():
        n = s["issues"]
        print(f"{repo:16s} {n:6d} {s['files'] / n:11.0f} {s['naive'] / n:12.0f} "
              f"{len(s['ids']):8d} {s['naive']:8d} {s['gold_missing']:12d}")
    total_u = len(set().union(*[s["ids"] for s in stats.values()]))
    total_n = sum(s["naive"] for s in stats.values())
    print(f"\nTOTAL unique chunks to embed: {total_u}  (naive: {total_n}, "
          f"saving {total_n / max(total_u, 1):.0f}x)")


if __name__ == "__main__":
    main()