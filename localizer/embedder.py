"""
localizer/embedder.py

Thin wrapper around sentence-transformers. Vectors are L2-normalized, so a dot
product between two vectors is their cosine similarity.
"""

import numpy as np


class Embedder:
    def __init__(self, model_name, device=None, batch_size=64):
        import torch
        from sentence_transformers import SentenceTransformer

        self.name = model_name
        self.batch_size = batch_size
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = SentenceTransformer(model_name, device=self.device)

    def encode(self, texts):
        if not texts:
            dim = self.model.get_sentence_embedding_dimension()
            return np.zeros((0, dim), dtype=np.float32)
        vecs = self.model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=len(texts) > 500,
        )
        return vecs.astype(np.float32)
