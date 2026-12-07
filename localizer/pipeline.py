"""
localizer/pipeline.py

One entry point: Pipeline(cfg, repos_dir).run(issue) -> ranked files + timings.
`issue` is a dict with: repo, base_sha, title, body.

Methods (cfg["method"]):
  filename, mention   trivial baselines
  dense               config A: embedding similarity
  bm25                config B: keyword search
  hybrid              config C: dense + bm25 merged with RRF (cfg rrf_k, depth)
All chunk-based methods end with chunks_to_files(cfg aggregation: max | sum).
Later components (issue parser, reranker, graph) plug in here.

query_total = the work done per query. Building the BM25 index and embedding
the corpus are indexing costs and are reported separately (index_bm25, index_embed).
"""

import time
from pathlib import Path

import numpy as np

from localizer.aggregate import chunks_to_files
from localizer.baselines import filename_baseline, mention_baseline
from localizer.fusion import ranking_from_scores, rrf
from localizer.index import ChunkSource, EmbeddingStore
from localizer.sparse import Bm25Index

CHUNK_METHODS = ("dense", "bm25", "hybrid")


def query_text(issue):
    return f"{issue['title']}\n\n{issue.get('body') or ''}".strip()


class Pipeline:
    def __init__(self, cfg, repos_dir, embedder=None, index_root="indexes"):
        self.cfg = cfg
        self.repos_dir = Path(repos_dir)
        self.embedder = embedder
        self.index_root = index_root
        self._sources = {}
        self._store = None

    def _source(self, repo):
        if repo not in self._sources:
            self._sources[repo] = ChunkSource(self.repos_dir / repo.replace("/", "__"))
        return self._sources[repo]

    def _get_store(self):
        if self._store is None:
            if self.embedder is None:
                from localizer.embedder import Embedder
                self.embedder = Embedder(self.cfg["embedding_model"])
            self._store = EmbeddingStore(self.embedder, self.index_root)
        return self._store

    def run(self, issue):
        timings = {}
        t = time.perf_counter()
        chunks = self._source(issue["repo"]).chunks_at(issue["base_sha"])
        timings["load_chunks"] = time.perf_counter() - t
        method = self.cfg["method"]

        if method in CHUNK_METHODS:
            scores = self._chunk_scores(method, chunks, issue, timings)
            t = time.perf_counter()
            ranked = chunks_to_files(chunks, scores, self.cfg.get("aggregation", "max"))
            timings["aggregate"] = time.perf_counter() - t
            timings["query_total"] += timings["aggregate"]
        else:
            files = sorted({c.file for c in chunks})
            t = time.perf_counter()
            if method == "filename":
                ranked = filename_baseline(issue["title"], files)
            elif method == "mention":
                ranked = mention_baseline(query_text(issue), files)
            else:
                raise ValueError(f"unknown method: {method}")
            timings["score"] = timings["query_total"] = time.perf_counter() - t
        return {"ranked": ranked, "timings": timings, "n_chunks": len(chunks),
                "n_files": len({c.file for c in chunks})}

    # ------------------------------------------------------------ chunk scorers
    def _dense_scores(self, chunks, issue, timings):
        store = self._get_store()
        t = time.perf_counter()
        matrix = store.matrix(chunks)          # embeds only chunks not cached yet
        timings["index_embed"] = time.perf_counter() - t

        t = time.perf_counter()
        q = self.embedder.encode([query_text(issue)])[0]
        timings["embed_query"] = time.perf_counter() - t

        t = time.perf_counter()
        scores = matrix @ q if len(chunks) else np.zeros(0)
        timings["score_dense"] = time.perf_counter() - t
        return scores

    def _bm25_scores(self, chunks, issue, timings):
        t = time.perf_counter()
        index = Bm25Index(chunks)
        timings["index_bm25"] = time.perf_counter() - t

        t = time.perf_counter()
        scores = index.scores(query_text(issue))
        timings["score_bm25"] = time.perf_counter() - t
        return scores

    def _chunk_scores(self, method, chunks, issue, timings):
        if method == "dense":
            scores = self._dense_scores(chunks, issue, timings)
            timings["query_total"] = timings["embed_query"] + timings["score_dense"]
            return scores
        if method == "bm25":
            scores = self._bm25_scores(chunks, issue, timings)
            timings["query_total"] = timings["score_bm25"]
            return scores

        # hybrid: reciprocal rank fusion of the dense and BM25 chunk rankings
        dense = self._dense_scores(chunks, issue, timings)
        sparse = self._bm25_scores(chunks, issue, timings)
        t = time.perf_counter()
        depth = self.cfg.get("depth")
        fused = rrf([ranking_from_scores(dense, depth=depth),
                     ranking_from_scores(sparse, positive_only=True, depth=depth)],
                    k=self.cfg.get("rrf_k", 60))
        scores = np.zeros(len(chunks))
        for i, v in fused.items():
            scores[i] = v
        timings["fuse"] = time.perf_counter() - t
        timings["query_total"] = (timings["embed_query"] + timings["score_dense"]
                                  + timings["score_bm25"] + timings["fuse"])
        return scores