"""
localizer/pipeline.py

One entry point: Pipeline(cfg, repos_dir).run(issue) -> ranked files + timings.
`issue` is a dict with: repo, base_sha, title, body.
Later components (BM25, fusion, issue parser, reranker, graph) plug in here.
"""

import time
from pathlib import Path

from localizer.aggregate import chunks_to_files
from localizer.baselines import filename_baseline, mention_baseline
from localizer.index import ChunkSource, EmbeddingStore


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
        if method == "dense":
            ranked = self._dense(chunks, issue, timings)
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
        return {"ranked": ranked, "timings": timings, "n_chunks": len(chunks),"n_files": len({c.file for c in chunks})}

    def _dense(self, chunks, issue, timings):
        store = self._get_store()
        t = time.perf_counter()
        matrix = store.matrix(chunks)          # embeds only chunks not cached yet
        timings["index_embed"] = time.perf_counter() - t

        t = time.perf_counter()
        q = self.embedder.encode([query_text(issue)])[0]
        timings["embed_query"] = time.perf_counter() - t

        t = time.perf_counter()
        scores = matrix @ q if len(chunks) else []
        ranked = chunks_to_files(chunks, scores, self.cfg.get("aggregation", "max"))
        timings["score"] = time.perf_counter() - t
        timings["query_total"] = timings["embed_query"] + timings["score"]
        return ranked
