"""
localizer/sparse.py

BM25 keyword search over the chunks of one commit, with a code-aware tokenizer.

code_tokens("parseJSON_value") -> parse, json, value, parsejson_value
It splits snake_case and camelCase into words AND keeps the whole identifier,
so a query for `get_user` matches both the exact name and the word "user".
The text indexed per chunk is the same text the dense model embeds (file path,
chunk type and symbol, then the code), so path words are searchable too.
"""

import re

import numpy as np
from rank_bm25 import BM25Okapi

from localizer.baselines import tokenize
from localizer.index import embedding_text

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_TOKEN_CACHE = {}  # chunk id -> tokens (a chunk's text never changes under the same id)


def code_tokens(text):
    toks = []
    for word in _IDENT.findall(text):
        parts = [p for p in tokenize(word) if len(p) > 1]
        toks += parts
        if len(word) > 1 and word.lower() not in parts and re.search(r"[A-Za-z0-9]", word):
            toks.append(word.lower())
    return toks


class Bm25Index:
    def __init__(self, chunks):
        docs = []
        for c in chunks:
            toks = _TOKEN_CACHE.get(c.id)
            if toks is None:
                toks = code_tokens(embedding_text(c))
                _TOKEN_CACHE[c.id] = toks
            docs.append(toks)
        self.n = len(docs)
        self.bm25 = BM25Okapi(docs) if docs else None

    def scores(self, query):
        """One BM25 score per chunk, aligned with the chunks given to the constructor."""
        if self.bm25 is None:
            return np.zeros(0)
        q = code_tokens(query)
        if not q:
            return np.zeros(self.n)
        return np.asarray(self.bm25.get_scores(q), dtype=float)
