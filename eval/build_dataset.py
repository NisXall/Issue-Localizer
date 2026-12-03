"""
eval/build_dataset.py

Builds issue -> fix pairs from GitHub for the localization study.

For each closed issue it finds the merged PR that closed it (GraphQL field
closedByPullRequestsReferences), records the base commit (first parent of the
PR's merge commit, i.e. the repo state just before the fix) and the Python
source files the PR modified (the gold files).

All raw API responses are cached on disk, so re-running (or changing the
filter rules) costs no API calls.

Usage (from the project root):
    python -m eval.build_dataset                       # all repos in eval/repos.yaml
    python -m eval.build_dataset --only pallets/flask  # one repo
    python -m eval.build_dataset --since 2021-01-01 --max-scan 2000

Needs a GitHub token in the GITHUB_TOKEN environment variable (or in .env).
"""

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path, PurePosixPath

import requests
import yaml

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

API = "https://api.github.com/graphql"
ROOT = Path(__file__).parent
CACHE_DIR = ROOT / "cache"
OUT_DIR = ROOT / "datasets" / "filtered"

# ---- filtering rules (edit here, re-run, no API calls needed) -------------
MIN_GOLD_FILES = 1
MAX_GOLD_FILES = 5
MIN_BODY_CHARS = 60
MIN_BODY_LINES = 2
NONSOURCE_DIRS = {
    "tests", "test", "testing", "docs", "doc", "docs_src", "examples",
    "example", "scripts", "benchmarks", ".github",
}
NONSOURCE_FILES = {"conftest.py", "setup.py", "noxfile.py", "tasks.py"}

QUERY = """
query($owner: String!, $name: String!, $after: String, $n: Int!) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef { name }
    issues(first: $n, after: $after, states: CLOSED,
           orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title body url createdAt closedAt
        author { __typename login }
        closedByPullRequestsReferences(first: 5, includeClosedPrs: false) {
          nodes {
            number url merged mergedAt baseRefName
            commits { totalCount }
            mergeCommit { oid parents(first: 3) { nodes { oid } } }
            files(first: 100) { totalCount nodes { path changeType } }
          }
        }
      }
    }
  }
}
"""


# ---------------------------------------------------------------------------
# API access with on-disk caching
# ---------------------------------------------------------------------------
def gql(session, variables):
    key = hashlib.sha1(json.dumps(variables, sort_keys=True).encode()).hexdigest()[:16]
    path = CACHE_DIR / variables["owner"] / variables["name"] / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))

    v = dict(variables)
    for attempt in range(8):
        try:
            r = session.post(API, json={"query": QUERY, "variables": v}, timeout=90)
        except requests.RequestException as e:
            print(f"  network error ({e}); retrying")
            time.sleep(5 * (attempt + 1))
            continue

        if r.status_code == 401:
            sys.exit("GitHub rejected the token (401). Check GITHUB_TOKEN.")
        if r.status_code in (403, 429):
            print("  rate limited; sleeping 60s")
            time.sleep(60)
            continue
        if r.status_code >= 500:
            v["n"] = max(5, v["n"] // 2)
            print(f"  server error {r.status_code}; retrying with page size {v['n']}")
            time.sleep(3 * (attempt + 1))
            continue

        data = r.json()
        if data.get("data") and data["data"].get("repository"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data), encoding="utf-8")
            return data

        errors = data.get("errors") or []
        if any(e.get("type") == "RATE_LIMITED" for e in errors):
            print("  rate limited; sleeping 60s")
            time.sleep(60)
            continue
        # most other failures here are query timeouts: use a smaller page
        v["n"] = max(5, v["n"] // 2)
        print(f"  query failed ({errors[:1]}); retrying with page size {v['n']}")
        time.sleep(3 * (attempt + 1))

    sys.exit("Giving up after repeated API failures.")


def fetch_issues(session, slug, since, max_scan):
    owner, name = slug.split("/")
    after, issues, default_branch = None, [], None
    while len(issues) < max_scan:
        data = gql(session, {"owner": owner, "name": name, "after": after, "n": 25})
        repo = data["data"]["repository"]
        default_branch = repo["defaultBranchRef"]["name"]
        page = repo["issues"]
        reached_cutoff = False
        for issue in page["nodes"]:
            if issue["createdAt"][:10] < since:
                reached_cutoff = True
                break
            issues.append(issue)
        print(f"  {slug}: scanned {len(issues)} issues")
        if reached_cutoff or not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    return default_branch, issues


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------
def is_source_py(path):
    p = PurePosixPath(path)
    if p.suffix != ".py":
        return False
    if any(part in NONSOURCE_DIRS for part in p.parts[:-1]):
        return False
    name = p.name
    if name.startswith("test_") or name.endswith("_test.py") or name in NONSOURCE_FILES:
        return False
    return True


def evaluate(slug, issue, default_branch):
    """Return (record, None) if the pair is kept, else (None, drop_reason)."""
    author = issue.get("author") or {}
    if author.get("__typename") == "Bot" or (author.get("login") or "").endswith("[bot]"):
        return None, "bot_issue"

    body = (issue.get("body") or "").strip()
    lines = [l for l in body.splitlines() if l.strip()]
    if len(body) < MIN_BODY_CHARS or len(lines) < MIN_BODY_LINES:
        return None, "short_body"

    prs = issue["closedByPullRequestsReferences"]["nodes"]
    if not prs:
        return None, "no_closing_pr"
    merged = [p for p in prs if p["merged"]]
    if not merged:
        return None, "no_merged_pr"
    if len(merged) > 1:
        return None, "multiple_merged_prs"
    pr = merged[0]

    if pr["baseRefName"] != default_branch:
        return None, "pr_not_on_default_branch"
    mc = pr.get("mergeCommit")
    if not mc:
        return None, "no_merge_commit"
    parents = [n["oid"] for n in mc["parents"]["nodes"]]
    if not parents:
        return None, "no_parent"
    # NOTE: the API cannot distinguish a squash merge from a rebase merge
    # (both can have 1 parent). For rebase merges the first parent is another
    # commit of the same PR, not the true base. We verify at index time that
    # the base commit exists and that gold files exist at it.
    if pr["files"]["totalCount"] > 100:
        return None, "pr_too_large"
    if pr["mergedAt"] < issue["createdAt"]:
        return None, "merged_before_issue"

    files = pr["files"]["nodes"]
    src = [f for f in files if is_source_py(f["path"])]
    if not src:
        return None, "no_python_source_change"
    if any(f["changeType"] == "RENAMED" for f in src):
        return None, "renamed_source_file"
    gold = [f["path"] for f in src if f["changeType"] in ("MODIFIED", "DELETED")]
    added = [f["path"] for f in src if f["changeType"] == "ADDED"]
    if len(gold) < MIN_GOLD_FILES:
        return None, "only_new_files"
    if len(gold) > MAX_GOLD_FILES:
        return None, "too_many_gold_files"

    return {
        "repo": slug,
        "issue_number": issue["number"],
        "issue_url": issue["url"],
        "title": issue["title"],
        "body": issue["body"],
        "created_at": issue["createdAt"],
        "closed_at": issue["closedAt"],
        "pr_number": pr["number"],
        "pr_url": pr["url"],
        "merged_at": pr["mergedAt"],
        "merge_sha": mc["oid"],
        "base_sha": parents[0],
        "pr_commit_count": pr["commits"]["totalCount"],
        "merge_parent_count": len(parents),
        "gold_files": gold,
        "added_files": added,
        "n_other_changed_files": len(files) - len(src),
    }, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", default=str(ROOT / "repos.yaml"))
    ap.add_argument("--only", nargs="*", help="limit to these owner/name slugs")
    ap.add_argument("--since", default="2020-01-01", help="oldest issue creation date")
    ap.add_argument("--max-scan", type=int, default=1500, help="max issues scanned per repo")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Set GITHUB_TOKEN (env var or .env file).")

    cfg = yaml.safe_load(Path(args.repos).read_text(encoding="utf-8"))
    slugs = [r["slug"] if isinstance(r, dict) else r for r in cfg["repos"]]
    if args.only:
        slugs = [s for s in slugs if s in args.only]

    session = requests.Session()
    session.headers["Authorization"] = f"bearer {token}"
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    summary = {}
    for slug in slugs:
        print(f"\n== {slug}")
        default_branch, issues = fetch_issues(session, slug, args.since, args.max_scan)
        kept, drops = [], Counter()
        for issue in issues:
            rec, reason = evaluate(slug, issue, default_branch)
            if rec:
                kept.append(rec)
            else:
                drops[reason] += 1
        kept.sort(key=lambda r: r["created_at"])

        out = OUT_DIR / f"{slug.replace('/', '__')}.jsonl"
        with out.open("w", encoding="utf-8") as f:
            for rec in kept:
                f.write(json.dumps(rec) + "\n")

        summary[slug] = {"scanned": len(issues), "kept": len(kept), "dropped": dict(drops)}
        print(f"  scanned={len(issues)} kept={len(kept)} -> {out}")
        for reason, n in drops.most_common():
            print(f"    dropped {n:4d}  {reason}")

    (OUT_DIR / "_funnel.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("\nFunnel saved to", OUT_DIR / "_funnel.json")


if __name__ == "__main__":
    main()