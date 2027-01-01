"""
localizer/index.py

ChunkSource     chunks of a repository at one commit (chunking is cached per
                distinct file version, so unchanged files are chunked once)
EmbeddingStore  on-disk cache chunk id -> embedding vector, one cache per
                embedding model; each distinct chunk is embedded only once
"""

import json
import os
import re
from pathlib import Path

import numpy as np

from localizer.chunking import chunk_file
from localizer.gitutil import list_source_files, read_blob


def embedding_text(chunk):
    """What gets embedded: light context (path, kind, name) plus the code."""
    return f"File: {chunk.file}\n{chunk.chunk_type} {chunk.symbol}\n\n{chunk.text}"


class ChunkSource:
    def __init__(self, repo_dir):
        self.repo_dir = Path(repo_dir)
        self._cache = {}  # (path, blob_sha) -> [Chunk]
        self._blobs = {}  # sha -> {path: blob_sha}

    def chunks_at(self, sha):
        out = []
        for path, blob in list_source_files(self.repo_dir, sha):
            key = (path, blob)
            if key not in self._cache:
                self._cache[key] = chunk_file(path, read_blob(self.repo_dir, blob))
            out.extend(self._cache[key])
        return out


    def file_text(self, sha, path):
        """Text of one source file as of commit `sha` (None if it does not exist there)."""
        if sha not in self._blobs:
            self._blobs[sha] = dict(list_source_files(self.repo_dir, sha))
        blob = self._blobs[sha].get(path)
        return read_blob(self.repo_dir, blob) if blob else None


class EmbeddingStore:
    def __init__(self, embedder, root="indexes"):
        slug = re.sub(r"[^A-Za-z0-9._-]+", "_", embedder.name)
        self.dir = Path(root) / slug
        self.dir.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder
        self.ids = []
        self.mat = np.zeros((0, 0), dtype=np.float32)
        self.pos = {}
        self._load()

    def _load(self):
        ids_path, mat_path = self.dir / "ids.json", self.dir / "emb.npy"
        if ids_path.exists() and mat_path.exists():
            self.ids = json.loads(ids_path.read_text(encoding="utf-8"))
            self.mat = np.load(mat_path)
            self.pos = {cid: n for n, cid in enumerate(self.ids)}

    def _save(self):
        tmp_mat, tmp_ids = self.dir / "emb.tmp", self.dir / "ids.tmp"
        with open(tmp_mat, "wb") as f:
            np.save(f, self.mat)
        tmp_ids.write_text(json.dumps(self.ids), encoding="utf-8")
        os.replace(tmp_mat, self.dir / "emb.npy")
        os.replace(tmp_ids, self.dir / "ids.json")

    def matrix(self, chunks):
        """Embedding matrix aligned with `chunks`; embeds only unseen chunk ids."""
        missing = {}
        for c in chunks:
            if c.id not in self.pos and c.id not in missing:
                missing[c.id] = c
        if missing:
            new_ids = list(missing)
            vecs = self.embedder.encode([embedding_text(missing[i]) for i in new_ids])
            start = len(self.ids)
            self.mat = vecs if self.mat.shape[0] == 0 else np.vstack([self.mat, vecs])
            self.ids += new_ids
            for n, cid in enumerate(new_ids, start):
                self.pos[cid] = n
            self._save()
        if not chunks:
            return np.zeros((0, self.mat.shape[1] if self.mat.ndim == 2 else 0), dtype=np.float32)
        return self.mat[[self.pos[c.id] for c in chunks]]
