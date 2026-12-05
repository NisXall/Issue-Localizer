"""
eval/metrics.py

Ranking metrics for file-level localization, plus bootstrap confidence intervals.

Inputs are always:
    ranked: list of file paths, best first (duplicates are ignored, first kept)
    gold:   collection of gold file paths (files the fix changed)
"""

import math
from math import comb
import numpy as np

KS = (1, 5, 10)


def _dedup(ranked):
    seen, out = set(), []
    for f in ranked:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return out


def hit_at_k(ranked, gold, k):
    """1.0 if at least one gold file is in the top k, else 0.0."""
    gold = set(gold)
    return float(any(f in gold for f in _dedup(ranked)[:k]))


def recall_at_k(ranked, gold, k):
    """Fraction of gold files found in the top k."""
    gold = set(gold)
    if not gold:
        raise ValueError("gold set is empty")
    return len(gold & set(_dedup(ranked)[:k])) / len(gold)


def reciprocal_rank(ranked, gold):
    """1 / rank of the first gold file, 0.0 if none is retrieved."""
    gold = set(gold)
    for i, f in enumerate(_dedup(ranked), start=1):
        if f in gold:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked, gold, k=10):
    """Binary-relevance nDCG@k."""
    gold = set(gold)
    if not gold:
        raise ValueError("gold set is empty")
    dcg = sum(
        1.0 / math.log2(i + 1)
        for i, f in enumerate(_dedup(ranked)[:k], start=1)
        if f in gold
    )
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(gold), k) + 1))
    return dcg / ideal


def per_issue_metrics(ranked, gold):
    """All metrics for one issue, as a flat dict."""
    m = {}
    for k in KS:
        m[f"hit@{k}"] = hit_at_k(ranked, gold, k)
        m[f"recall@{k}"] = recall_at_k(ranked, gold, k)
    m["mrr"] = reciprocal_rank(ranked, gold)
    m["ndcg@10"] = ndcg_at_k(ranked, gold, 10)
    return m


def aggregate(per_issue):
    """Mean of each metric over a list of per-issue metric dicts."""
    if not per_issue:
        raise ValueError("no issues to aggregate")
    keys = per_issue[0].keys()
    out = {k: float(np.mean([p[k] for p in per_issue])) for k in keys}
    out["n"] = len(per_issue)
    return out


def bootstrap_ci(values, n_boot=10000, alpha=0.05, seed=0):
    """Percentile bootstrap CI of the mean. Returns (mean, lo, hi)."""
    v = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), size=(n_boot, len(v)))
    means = v[idx].mean(axis=1)
    lo, hi = np.percentile(means, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(v.mean()), float(lo), float(hi)


def paired_bootstrap(a, b, n_boot=10000, alpha=0.05, seed=0):
    """
    CI for the mean per-issue difference (b - a), resampling issues jointly.
    a and b must be per-issue values for the SAME issues in the SAME order.
    If the CI excludes 0, config b differs from config a beyond noise.
    Returns (mean_diff, lo, hi).
    """
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.shape != b.shape:
        raise ValueError("a and b must be aligned per issue")
    return bootstrap_ci(b - a, n_boot=n_boot, alpha=alpha, seed=seed)

def chance_metrics(n_files, n_gold):
    """
    Expected metrics of a uniformly RANDOM ranking of n_files files when n_gold
    of them are gold. This is the floor any real method must beat; with small
    repositories it is surprisingly high at larger k.
    """
    n_gold = min(n_gold, n_files)
    out = {}
    for k in KS:
        kk = min(k, n_files)
        out[f"hit@{k}"] = 1.0 - comb(n_files - n_gold, kk) / comb(n_files, kk)
        out[f"recall@{k}"] = kk / n_files
    # P(first gold file is at rank r) = C(n - r, g - 1) / C(n, g)
    out["mrr"] = sum(
        (1.0 / r) * comb(n_files - r, n_gold - 1) / comb(n_files, n_gold)
        for r in range(1, n_files - n_gold + 2)
    )
    return out