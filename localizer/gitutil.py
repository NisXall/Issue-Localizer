"""
localizer/gitutil.py

Read a repository at a given commit straight from git, without checking it out.
"""

import subprocess

from localizer.filters import is_source_py


def _run(repo_dir, *args):
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, check=True).stdout


def list_source_files(repo_dir, sha):
    """Return [(path, blob_sha), ...] for source .py files at commit `sha`.
    The blob sha identifies the file's content: identical across commits when
    the file did not change, which lets us chunk and embed it only once."""
    raw = _run(repo_dir, "ls-tree", "-r", "-z", sha).decode("utf-8", errors="replace")
    out = []
    for entry in raw.split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        mode, kind, blob = meta.split()
        if kind == "blob" and is_source_py(path):
            out.append((path, blob))
    return out


def read_blob(repo_dir, blob_sha):
    return _run(repo_dir, "cat-file", "blob", blob_sha).decode("utf-8", errors="replace")
