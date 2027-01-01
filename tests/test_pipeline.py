import os
import subprocess

import numpy as np

from localizer.aggregate import chunks_to_files
from localizer.baselines import filename_baseline, mention_baseline, tokenize
from localizer.chunking import chunk_file
from localizer.index import EmbeddingStore
from localizer.pipeline import Pipeline


class FakeEmbedder:
    """Hashed bag-of-words vectors: deterministic, no model download."""
    name = "fake"

    def __init__(self):
        self.calls = 0

    def encode(self, texts):
        self.calls += len(texts)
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
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "c1")
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "pkg" / "fix.py").write_text("def parse_json_fix():\n    '''the later fix'''\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "c2")
    return tmp_path / "repos", base


ISSUE = {"repo": "o/r", "title": "parse_json fails on text", "body": "parse json text crashes"}


def test_dense_ranks_right_file_and_only_sees_base_commit(tmp_path):
    repos, base = make_repo(tmp_path)
    pipe = Pipeline({"method": "dense", "aggregation": "max"}, repos,
                    embedder=FakeEmbedder(), index_root=str(tmp_path / "idx"))
    out = pipe.run({**ISSUE, "base_sha": base})
    files = [f for f, _ in out["ranked"]]
    assert files[0] == "pkg/parser.py"
    assert "pkg/fix.py" not in files            # added after the base commit: no leakage
    assert out["timings"]["query_total"] >= 0


def test_embeddings_are_cached_across_runs(tmp_path):
    repos, base = make_repo(tmp_path)
    emb = FakeEmbedder()
    pipe = Pipeline({"method": "dense"}, repos, embedder=emb, index_root=str(tmp_path / "idx"))
    pipe.run({**ISSUE, "base_sha": base})
    after_first = emb.calls
    pipe.run({**ISSUE, "base_sha": base})
    assert emb.calls == after_first + 1          # only the query was embedded again
    # a fresh store on the same directory must load from disk, not re-embed
    store = EmbeddingStore(emb, str(tmp_path / "idx"))
    chunks = chunk_file("pkg/parser.py", "def parse_json(text):\n    return text\n")
    store.matrix(chunks)
    n = emb.calls
    EmbeddingStore(emb, str(tmp_path / "idx")).matrix(chunks)
    assert emb.calls == n


def test_aggregation_max_and_sum():
    chunks = chunk_file("a.py", "def f():\n    pass\n\n\ndef g():\n    pass\n") + \
             chunk_file("b.py", "def h():\n    pass\n")
    scores = [0.9, 0.1, 0.5]                     # a.py: f=.9 g=.1 ; b.py: h=.5
    assert chunks_to_files(chunks, scores, "max") == [("a.py", 0.9), ("b.py", 0.5)]
    sums = dict(chunks_to_files(chunks, scores, "sum"))
    assert sums["a.py"] == 1.0 and sums["b.py"] == 0.5


def test_tokenize_splits_snake_and_camel():
    assert tokenize("parse_json HTTPResponse getURL") == \
        ["parse", "json", "http", "response", "get", "url"]


def test_filename_baseline():
    files = ["src/app/parser.py", "src/app/render.py", "src/app/utils.py"]
    ranked = filename_baseline("parser crashes on empty input", files)
    assert ranked[0][0] == "src/app/parser.py"
    assert filename_baseline("nothing relevant here", files) == []


def test_mention_baseline():
    files = ["src/flask/app.py", "src/flask/json/provider.py", "src/flask/__init__.py"]
    ranked = mention_baseline("Bug in flask/app.py and also json.provider", files)
    names = [f for f, _ in ranked]
    assert names[0] == "src/flask/app.py"                  # path-suffix mention (score 3)
    assert "src/flask/json/provider.py" in names           # dotted mention (score 2)
    assert "src/flask/__init__.py" not in names
    assert mention_baseline("no file names here", files) == []
