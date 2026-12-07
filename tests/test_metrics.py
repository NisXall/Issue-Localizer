import math

import pytest

from eval.metrics import (
    aggregate, bootstrap_ci, chance_metrics, hit_at_k, ndcg_at_k, paired_bootstrap,
    per_issue_metrics, recall_at_k, reciprocal_rank,
)

RANKED = ["a.py", "b.py", "c.py", "d.py", "e.py"]


def test_hit_at_k():
    assert hit_at_k(RANKED, {"c.py"}, 3) == 1.0
    assert hit_at_k(RANKED, {"c.py"}, 2) == 0.0
    assert hit_at_k(RANKED, {"x.py"}, 5) == 0.0


def test_recall_at_k():
    assert recall_at_k(RANKED, {"a.py", "d.py"}, 1) == 0.5
    assert recall_at_k(RANKED, {"a.py", "d.py"}, 5) == 1.0
    assert recall_at_k(RANKED, {"a.py", "x.py"}, 5) == 0.5


def test_reciprocal_rank():
    assert reciprocal_rank(RANKED, {"a.py"}) == 1.0
    assert reciprocal_rank(RANKED, {"c.py", "e.py"}) == pytest.approx(1 / 3)
    assert reciprocal_rank(RANKED, {"x.py"}) == 0.0


def test_duplicates_are_ignored():
    dup = ["a.py", "a.py", "b.py"]
    assert reciprocal_rank(dup, {"b.py"}) == 0.5
    assert hit_at_k(dup, {"b.py"}, 2) == 1.0


def test_ndcg():
    assert ndcg_at_k(RANKED, {"a.py"}, 10) == 1.0
    assert ndcg_at_k(RANKED, {"b.py"}, 10) == pytest.approx(1 / math.log2(3))
    assert ndcg_at_k(RANKED, {"x.py"}, 10) == 0.0
    assert ndcg_at_k(["a.py", "b.py"], {"a.py", "b.py"}, 10) == 1.0


def test_empty_gold_raises():
    with pytest.raises(ValueError):
        recall_at_k(RANKED, set(), 5)


def test_aggregate():
    p1 = per_issue_metrics(["a.py"], {"a.py"})
    p2 = per_issue_metrics(["b.py"], {"a.py"})
    agg = aggregate([p1, p2])
    assert agg["hit@1"] == 0.5
    assert agg["mrr"] == 0.5
    assert agg["n"] == 2


def test_bootstrap_ci_contains_mean_and_is_ordered():
    vals = [1, 0, 1, 1, 0, 1, 0, 1, 1, 1]
    mean, lo, hi = bootstrap_ci(vals, n_boot=2000, seed=1)
    assert lo <= mean <= hi
    assert 0 <= lo and hi <= 1


def test_paired_bootstrap_detects_clear_gain():
    a = [0] * 30
    b = [1] * 30
    diff, lo, hi = paired_bootstrap(a, b, n_boot=2000, seed=1)
    assert diff == 1.0 and lo == 1.0 and hi == 1.0


def test_paired_bootstrap_no_difference():
    a = [1, 0, 1, 0, 1, 0, 1, 0]
    diff, lo, hi = paired_bootstrap(a, a, n_boot=1000, seed=1)
    assert diff == 0.0 and lo == 0.0 and hi == 0.0

def test_chance_single_gold_matches_k_over_n():
    ch = chance_metrics(20, 1)
    assert ch["hit@1"] == pytest.approx(1 / 20)
    assert ch["hit@5"] == pytest.approx(5 / 20)
    assert ch["hit@10"] == pytest.approx(10 / 20)


def test_chance_mrr_known_values():
    assert chance_metrics(2, 1)["mrr"] == pytest.approx(0.75)       # ranks 1,2 equally likely
    assert chance_metrics(1, 1)["mrr"] == pytest.approx(1.0)


def test_chance_more_gold_is_easier():
    assert chance_metrics(20, 3)["hit@10"] > chance_metrics(20, 1)["hit@10"]
    assert chance_metrics(5, 1)["hit@10"] == pytest.approx(1.0)       # k larger than file count