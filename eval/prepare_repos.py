"""
eval/prepare_repos.py

Clones each repo (into repos_cache/, gitignored) and verifies every pair in the
frozen dev/test files against git:

  base_commit_missing    base_sha is not in the clone
  merge_commit_missing   merge_sha is not in the clone
  gold_missing_at_base   a gold file does not exist at the base commit
  gold_not_in_diff       a gold file is not changed between base_sha and
                         merge_sha (catches most rebase-merge wrong-base cases)

The frozen split files are NOT modified. Results go to
eval/datasets/verification.json; run_eval skips failed issues and reports
how many were skipped.

Usage:  python -m eval.prepare_repos
"""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
REPOS_DIR = ROOT.parent / "repos_cache"
DATA = ROOT / "datasets"


def git(repo_dir, *args):
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def ensure_clone(slug):
    d = REPOS_DIR / slug.replace("/", "__")
    if not d.exists():
        REPOS_DIR.mkdir(exist_ok=True)
        print(f"cloning {slug} (full history, one-time) ...")
        r = subprocess.run(["git", "clone", "--quiet", f"https://github.com/{slug}.git", str(d)])
        if r.returncode != 0:
            sys.exit(f"git clone failed for {slug}")
    else:
        git(d, "fetch", "--quiet", "origin")
    return d


def verify(rec, d):
    """Return None if the pair is valid, else a reason string."""
    base, merge = rec["base_sha"], rec["merge_sha"]
    if git(d, "cat-file", "-e", f"{base}^{{commit}}").returncode != 0:
        return "base_commit_missing"
    if git(d, "cat-file", "-e", f"{merge}^{{commit}}").returncode != 0:
        return "merge_commit_missing"
    changed = set(git(d, "diff", "--name-only", base, merge).stdout.split())
    for path in rec["gold_files"]:
        if git(d, "cat-file", "-e", f"{base}:{path}").returncode != 0:
            return "gold_missing_at_base"
        if path not in changed:
            return "gold_not_in_diff"
    return None


def main():
    records = []
    for split in ("dev", "test"):
        path = DATA / f"issues_{split}.jsonl"
        if not path.exists():
            sys.exit(f"Missing {path}. Run make_split first.")
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                r["split"] = split
                records.append(r)

    dirs = {slug: ensure_clone(slug) for slug in sorted({r["repo"] for r in records})}

    items, stats = {}, Counter()
    for r in records:
        reason = verify(r, dirs[r["repo"]])
        key = f"{r['repo']}#{r['issue_number']}"
        items[key] = {"split": r["split"], "ok": reason is None, "reason": reason}
        stats[(r["repo"], r["split"], "ok" if reason is None else reason)] += 1

    (DATA / "verification.json").write_text(json.dumps(items, indent=2), encoding="utf-8")

    print(f"\n{'repo':22s} {'split':5s} {'ok':>4s} {'failed':>7s}")
    for repo in dirs:
        for split in ("dev", "test"):
            ok = stats[(repo, split, "ok")]
            bad = sum(v for (rp, sp, rs), v in stats.items() if rp == repo and sp == split and rs != "ok")
            print(f"{repo:22s} {split:5s} {ok:4d} {bad:7d}")
    for rs, v in Counter(
        rs for (_, _, rs), n in stats.items() if rs != "ok" for _ in range(n)
    ).most_common():
        print(f"  failed: {v:3d}  {rs}")
    print("\nWrote", DATA / "verification.json")


if __name__ == "__main__":
    main()