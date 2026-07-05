"""
embeddings.py — Sentence-transformers wrapper for local, offline embeddings.
"""
from typing import Optional
from sentence_transformers import SentenceTransformer
from app.config import EMBEDDING_MODEL
import numpy as np


class EmbeddingService:
    """Wraps sentence-transformers for local embedding generation. Fully offline."""

    def __init__(self, model_name: Optional[str] = None):
        self._model_name = model_name or EMBEDDING_MODEL
        self._model: Optional[SentenceTransformer] = None

    def _load_model(self) -> SentenceTransformer:
        if self._model is None:
            print(f"[EMBEDDINGS] Loading model '{self._model_name}' (first call, may download)...")
            self._model = SentenceTransformer(self._model_name)
            print(f"[EMBEDDINGS] Model loaded.")
        return self._model

    def embed(self, text: str) -> list[float]:
        """Embed a single text string. Returns a list of floats."""
        model = self._load_model()
        embedding = model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts efficiently."""
        model = self._load_model()
        embeddings = model.encode(texts, convert_to_numpy=True, batch_size=32, show_progress_bar=False)
        return embeddings.tolist()

    def similarity(self, vec_a: list[float], vec_b: list[float]) -> float:
        """Cosine similarity between two embedding vectors."""
        a = np.array(vec_a)
        b = np.array(vec_b)
        denom = (np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0:
            return 0.0
        return float(np.dot(a, b) / denom)


# Module-level singleton
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
