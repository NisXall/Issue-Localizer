"""
localizer/fusion.py

Reciprocal Rank Fusion: merge several ranked lists into one score per item.

    score(item) = sum over lists of 1 / (k + rank of item in that list)

Only ranks matter, not the raw scores, so lists with very different score
scales (cosine similarity vs BM25) can be combined without normalising.
Items are chunk POSITIONS in the chunk list (not chunk ids, which can repeat).
"""

import numpy as np


def ranking_from_scores(scores, positive_only=False, depth=None):
    """Indices sorted best first; ties keep their original order."""
    scores = np.asarray(scores, dtype=float)
    order = np.argsort(-scores, kind="stable")
    if positive_only:
        order = order[scores[order] > 0]   # a chunk with no match is "not ranked"
    if depth:
        order = order[:depth]
    return order.tolist()


def rrf(rankings, k=60):
    """rankings: list of lists of item ids, best first. Returns {item: fused score}."""
    fused = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            fused[item] = fused.get(item, 0.0) + 1.0 / (k + rank)
    return fused
