from eval.extend_split import build_extension


def rec(repo, n, date):
    return {"repo": repo, "issue_number": n, "created_at": f"{date}T00:00:00Z"}


def make():
    frozen_dev = [rec("a/x", 1, "2022-01-01"), rec("a/x", 2, "2022-02-01")]
    frozen_test = [rec("a/x", 3, "2023-01-01"), rec("a/x", 4, "2023-03-01")]
    pool = frozen_dev + frozen_test + [rec("a/x", n, f"2021-{n % 12 + 1:02d}-15") for n in range(10, 30)] \
        + [rec("a/x", n, f"2023-{n % 12 + 1:02d}-20") for n in range(30, 50)]
    return frozen_dev, frozen_test, pool


def test_assignment_follows_the_cutoff_and_excludes_frozen_issues():
    fd, ft, pool = make()
    dev, test, info = build_extension(fd, ft, pool, dev_cap=5, test_cap=4, seed=0)
    assert info["a/x"]["cutoff"] == "2023-01-01"
    assert len(dev) == 5 and len(test) == 4
    assert all(r["created_at"] < "2023-01-01" for r in dev)       # extra dev is older than the cutoff
    assert all(r["created_at"] >= "2023-01-01" for r in test)     # extra test is not older
    used = {1, 2, 3, 4}
    assert not any(r["issue_number"] in used for r in dev + test)  # frozen issues never reused


def test_deterministic_and_seed_dependent():
    fd, ft, pool = make()
    a = build_extension(fd, ft, pool, 5, 4, seed=0)
    b = build_extension(fd, ft, pool, 5, 4, seed=0)
    c = build_extension(fd, ft, pool, 5, 4, seed=1)
    assert [r["issue_number"] for r in a[0]] == [r["issue_number"] for r in b[0]]
    assert [r["issue_number"] for r in a[0]] != [r["issue_number"] for r in c[0]]


def test_caps_and_small_pools():
    fd, ft, pool = make()
    dev, test, _ = build_extension(fd, ft, pool[:8], dev_cap=50, test_cap=50, seed=0)
    assert len(dev) + len(test) <= 4                               # only 4 unused pairs in pool[:8]
