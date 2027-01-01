"""
localizer/baselines.py

Trivial baselines that give the real systems a floor to beat. Both only return
files they have evidence for (so they can return an empty list); that is
deliberate: padding the list with arbitrary files would add accidental hits.

filename_baseline  token overlap (Jaccard) between the issue TITLE and the
                   file path, ignoring path tokens common to most files
mention_baseline   files whose path, dotted module path or file name is written
                   in the issue text (title + body)
"""

import re
from collections import Counter

_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def tokenize(text):
    """Lowercase word tokens; splits snake_case and camelCase."""
    toks = []
    for word in re.findall(r"[A-Za-z0-9]+", text):
        toks += [p.lower() for p in _CAMEL.split(word) if p]
    return toks


def filename_baseline(title, files):
    title_tokens = set(tokenize(title))
    path_tokens = {f: set(tokenize(f.rsplit(".", 1)[0])) for f in files}
    df = Counter(t for toks in path_tokens.values() for t in toks)
    common = {t for t, n in df.items() if n > 0.5 * len(files)}
    scored = []
    for f, toks in path_tokens.items():
        toks = toks - common
        union = title_tokens | toks
        score = len(title_tokens & toks) / len(union) if union else 0.0
        if score > 0:
            scored.append((f, score))
    return sorted(scored, key=lambda kv: (-kv[1], kv[0]))


def _mentioned(text, needle):
    pattern = r"(?<![a-z0-9_])" + re.escape(needle) + r"(?![a-z0-9_])"
    return re.search(pattern, text) is not None


def mention_baseline(text, files):
    text = text.lower().replace("\\", "/")
    scored = []
    for f in files:
        parts = f.lower().split("/")
        stem_parts = parts[:-1] + [parts[-1][:-3] if parts[-1].endswith(".py") else parts[-1]]
        score = 0
        for k in range(2, len(parts) + 1):                      # path suffixes
            if _mentioned(text, "/".join(parts[-k:])):
                score = max(score, 3)
            if _mentioned(text, ".".join(stem_parts[-k:])):      # dotted module
                score = max(score, 2)
        if parts[-1] != "__init__.py" and _mentioned(text, parts[-1]):
            score = max(score, 1)                                # bare file name
        if score:
            scored.append((f, score))
    return sorted(scored, key=lambda kv: (-kv[1], kv[0]))
