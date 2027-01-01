from eval.compare import build_report


def fake_run(values, chance=None):
    rows = [{"key": f"r#{i}", "metrics": {"hit@1": v, "hit@5": v, "hit@10": v, "mrr": v, "ndcg@10": v}}
            for i, v in enumerate(values)]
    run = {"issues": rows}
    if chance:
        run["chance"] = chance
    return run


def test_report_flags_clear_difference_and_no_difference():
    chance = {"hit@1": 0.1, "hit@5": 0.3, "hit@10": 0.5, "mrr": 0.2}
    runs = {"A": fake_run([0.0] * 30, chance), "B": fake_run([1.0] * 30), "A2": fake_run([0.0] * 30)}
    md = build_report(runs, [("A", "B"), ("A", "A2")], "dev")
    assert "n = 30" in md
    assert "| A | B | mrr | +1.000" in md and "yes" in md
    assert "| A | A2 | mrr | +0.000" in md
    assert md.count("| no |") == 2            # A vs A2 on both metrics


def test_report_excludes_issues_missing_from_a_config():
    a = fake_run([1.0] * 10)
    b = fake_run([1.0] * 8)
    md = build_report({"A": a, "B": b}, [("A", "B")], "dev")
    assert "n = 8" in md and "2 issue(s)" in md
