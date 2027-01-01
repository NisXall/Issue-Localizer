from eval.build_dataset import is_source_py as dataset_is_source_py
from localizer.chunking import MAX_LINES, chunk_file
from localizer.filters import is_source_py

SRC = '''import os

X = 1


@decorator
def foo(a):
    return a


class Bar:
    """Doc."""

    attr = 2

    def m1(self):
        return 1

    async def m2(self):
        return 2


Y = 3
'''


def nonblank_lines(src):
    return {i for i, l in enumerate(src.splitlines(), 1) if l.strip()}


def covered_lines(chunks):
    cov = []
    for c in chunks:
        cov += list(range(c.start_line, c.end_line + 1))
    return cov


def test_symbols_and_types():
    got = [(c.symbol, c.chunk_type) for c in chunk_file("a.py", SRC)]
    assert got == [
        ("<module>", "module"), ("foo", "function"), ("Bar", "class"),
        ("Bar.m1", "method"), ("Bar.m2", "method"), ("<module>", "module"),
    ]


def test_decorator_is_part_of_function_chunk():
    foo = [c for c in chunk_file("a.py", SRC) if c.symbol == "foo"][0]
    assert foo.text.startswith("@decorator")


def test_text_matches_line_range():
    lines = SRC.splitlines()
    for c in chunk_file("a.py", SRC):
        assert c.text == "\n".join(lines[c.start_line - 1:c.end_line])


def test_lossless_and_no_overlap():
    chunks = chunk_file("a.py", SRC)
    cov = covered_lines(chunks)
    assert len(cov) == len(set(cov))                       # no overlap
    assert nonblank_lines(SRC) <= set(cov)                 # nothing lost


def test_long_function_is_split():
    body = "\n".join(f"    x{i} = {i}" for i in range(MAX_LINES * 2 + 10))
    src = "def big():\n" + body + "\n"
    chunks = chunk_file("a.py", src)
    assert len(chunks) == 3
    assert all(c.end_line - c.start_line + 1 <= MAX_LINES for c in chunks)
    assert chunks[0].symbol == "big#part1"
    assert nonblank_lines(src) <= set(covered_lines(chunks))


def test_syntax_error_falls_back_to_module_chunks():
    src = "print 'python 2'\nx = (\n"
    chunks = chunk_file("old.py", src)
    assert chunks and all(c.chunk_type == "module" for c in chunks)
    assert nonblank_lines(src) <= set(covered_lines(chunks))


def test_id_ignores_line_numbers_but_not_content():
    moved = "import sys\nimport re\n\n" + SRC
    a = {c.symbol: c.id for c in chunk_file("a.py", SRC) if c.symbol == "foo"}
    b = {c.symbol: c.id for c in chunk_file("a.py", moved) if c.symbol == "foo"}
    assert a == b
    changed = SRC.replace("return a", "return a + 1")
    c_ = {c.symbol: c.id for c in chunk_file("a.py", changed) if c.symbol == "foo"}
    assert c_ != a


def test_empty_file():
    assert chunk_file("a.py", "") == []


def test_source_filter_matches_dataset_filter():
    paths = ["src/flask/app.py", "tests/test_app.py", "docs/conf.py", "setup.py",
             "httpx/_models.py", "examples/x.py", "pkg/test_util.py", "pkg/util_test.py",
             "conftest.py", "README.md", "pkg/sub/tests/helper.py"]
    for p in paths:
        assert is_source_py(p) == dataset_is_source_py(p), p
