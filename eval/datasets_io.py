"""
eval/datasets_io.py

One place that knows where the split files are. The ORIGINAL frozen files
(issues_dev.jsonl / issues_test.jsonl) are never modified; the extension adds
issues_dev_ext.jsonl / issues_test_ext.jsonl, which are read together with them.
"""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "datasets"


def read_split(split, include_ext=True):
    """All records of a split. Each gets an 'origin': 'original' or 'ext'."""
    rows = []
    names = [f"issues_{split}.jsonl"] + ([f"issues_{split}_ext.jsonl"] if include_ext else [])
    for name in names:
        path = DATA / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                r.setdefault("origin", "ext" if name.endswith("_ext.jsonl") else "original")
                rows.append(r)
    return rows
