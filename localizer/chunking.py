"""
localizer/chunking.py

Split one Python source file into chunks, losslessly: every non-blank line of
the file belongs to exactly one chunk.

Chunk types
  function  top-level def / async def (decorators included)
  method    def inside a top-level class, symbol "Class.method"
  class     the rest of a class (header, docstring, attributes, nested classes)
  module    top-level code between functions/classes (imports, constants, ...)

Chunks longer than MAX_LINES are split into consecutive parts (symbol#partN).
A file that does not parse (e.g. very old Python 2 code) becomes module chunks.

Chunk.id = hash(path, symbol, text). It does NOT include line numbers, so a
chunk that only moved keeps its id and its cached embedding. Ids are not
guaranteed unique inside a file (identical text under the same symbol), which
is harmless: same id means same text means same embedding.
"""

import ast
import hashlib
import math
from dataclasses import dataclass
from typing import Optional

MAX_LINES = 120


@dataclass(frozen=True)
class Chunk:
    id: str
    file: str
    symbol: str
    parent: Optional[str]
    chunk_type: str
    start_line: int
    end_line: int
    text: str


def make_id(path, symbol, text):
    return hashlib.sha1(f"{path}\0{symbol}\0{text}".encode("utf-8")).hexdigest()[:16]


def _decorated_start(node):
    return min([d.lineno for d in node.decorator_list] + [node.lineno])


def _emit(out, path, lines, start, end, symbol, parent, ctype):
    """Add the chunk(s) for lines[start..end] (1-indexed, inclusive)."""
    while start <= end and not lines[start - 1].strip():
        start += 1
    while end >= start and not lines[end - 1].strip():
        end -= 1
    if start > end:
        return
    n_parts = math.ceil((end - start + 1) / MAX_LINES)
    for i in range(n_parts):
        s = start + i * MAX_LINES
        e = min(end, s + MAX_LINES - 1)
        sym = symbol if n_parts == 1 else f"{symbol}#part{i + 1}"
        text = "\n".join(lines[s - 1:e])
        out.append(Chunk(make_id(path, sym, text), path, sym, parent, ctype, s, e, text))


def chunk_file(path, source):
    lines = source.splitlines()
    out = []
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        _emit(out, path, lines, 1, len(lines), "<module>", None, "module")
        return out

    cursor = 1
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            s = _decorated_start(node)
            _emit(out, path, lines, cursor, s - 1, "<module>", None, "module")
            _emit(out, path, lines, s, node.end_lineno, node.name, None, "function")
            cursor = node.end_lineno + 1
        elif isinstance(node, ast.ClassDef):
            s = _decorated_start(node)
            _emit(out, path, lines, cursor, s - 1, "<module>", None, "module")
            inner = s
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    cs = _decorated_start(child)
                    _emit(out, path, lines, inner, cs - 1, node.name, node.name, "class")
                    _emit(out, path, lines, cs, child.end_lineno,
                          f"{node.name}.{child.name}", node.name, "method")
                    inner = child.end_lineno + 1
            _emit(out, path, lines, inner, node.end_lineno, node.name, node.name, "class")
            cursor = node.end_lineno + 1
    _emit(out, path, lines, cursor, len(lines), "<module>", None, "module")
    return out
