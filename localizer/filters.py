"""
localizer/filters.py

Which files count as source code. MUST match eval/build_dataset.py, so the
index excludes exactly the kinds of files that were excluded from the gold set
(tests/test_chunking.py checks that the two functions agree).
"""

from pathlib import PurePosixPath

NONSOURCE_DIRS = {
    "tests", "test", "testing", "docs", "doc", "docs_src", "examples",
    "example", "scripts", "benchmarks", ".github",
}
NONSOURCE_FILES = {"conftest.py", "setup.py", "noxfile.py", "tasks.py"}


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
