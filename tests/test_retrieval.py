import os
import subprocess

import numpy as np
import pytest

from localizer.baselines import tokenize
from localizer.chunking import chunk_file
from localizer.fusion import ranking_from_scores, rrf
from localizer.pipeline import Pipeline
from localizer.sparse import Bm25Index, code_tokens


class FakeEmbedder:
    name = "fake"

    def encode(self, texts):
        out = np.zeros((len(texts), 256), dtype=np.float32)
        for i, t in enumerate(texts):
            for tok in tokenize(t):
                out[i, hash(tok) % 256] += 1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(norms == 0, 1, norms)


def _git(d, *args):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", "-C", str(d), *args], check=True, capture_output=True,
                          text=True, env=env).stdout.strip()


def make_repo(tmp_path):
    repo = tmp_path / "repos" / "o__r"
    (repo / "pkg").mkdir(parents=True)
    _git(repo, "init", "-q")
    (repo / "pkg" / "parser.py").write_text(
        "def parse_json(text):\n    '''parse json text into objects'''\n    return text\n")
    (repo / "pkg" / "render.py").write_text(
        "def render_html(page):\n    '''render html page output'''\n    return page\n")
    (repo / "pkg" / "net.py").write_text(
        "def open_socket(host):\n    '''connect to a host'''\n    return host\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "c1")
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "pkg" / "fix.py").write_text("def parse_json_fix():\n    '''the later fix'''\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "c2")
    return tmp_path / "repos", base


ISSUE = {"repo": "o/r", "title": "parse_json fails", "body": "parse json text crashes"}


def test_code_tokens_splits_and_keeps_identifier():
    toks = code_tokens("parseJSON_value get_user")
    assert {"parse", "json", "value", "parsejson_value", "get", "user", "get_user"} <= set(toks)
    assert "x" not in code_tokens("x = 1")             # single characters are dropped


def test_bm25_ranks_matching_chunk_first():
    chunks = (chunk_file("a.py", "def parse_json(t):\n    return t\n")
              + chunk_file("b.py", "def render_html(p):\n    return p\n"))
    scores = Bm25Index(chunks).scores("parse json crash")
    assert int(np.argmax(scores)) == 0
    assert Bm25Index(chunks).scores("zzzz qqqq").max() == 0   # no match -> all zero


def test_ranking_from_scores():
    assert ranking_from_scores([0.1, 0.9, 0.5]) == [1, 2, 0]
    assert ranking_from_scores([0.0, 0.9, 0.0], positive_only=True) == [1]
    assert ranking_from_scores([0.1, 0.9, 0.5], depth=2) == [1, 2]


def test_rrf_rewards_agreement():
    fused = rrf([[1, 2, 3], [2, 3, 4]], k=60)
    assert fused[2] > fused[1] and fused[2] > fused[4]          # item in both lists wins
    assert fused[2] == pytest.approx(1 / 62 + 1 / 61)
    assert rrf([]) == {}


@pytest.mark.parametrize("method,extra", [("bm25", {}), ("hybrid", {"rrf_k": 60})])
def test_pipeline_bm25_and_hybrid(tmp_path, method, extra):
    repos, base = make_repo(tmp_path)
    cfg = {"method": method, "aggregation": "max", **extra}
    pipe = Pipeline(cfg, repos, embedder=FakeEmbedder(), index_root=str(tmp_path / "idx"))
    out = pipe.run({**ISSUE, "base_sha": base})
    files = [f for f, _ in out["ranked"]]
    assert files[0] == "pkg/parser.py"
    assert "pkg/fix.py" not in files                            # no leakage from later commits
    assert out["timings"]["query_total"] >= 0


def test_hybrid_sum_aggregation_runs(tmp_path):
    repos, base = make_repo(tmp_path)
    pipe = Pipeline({"method": "hybrid", "aggregation": "sum"}, repos,
                    embedder=FakeEmbedder(), index_root=str(tmp_path / "idx"))
    out = pipe.run({**ISSUE, "base_sha": base})
    assert out["ranked"][0][0] == "pkg/parser.py"
