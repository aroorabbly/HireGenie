"""
vector_store.py — ChromaDB wrapper for local, file-based vector storage.
"""
from typing import Optional
import chromadb
from chromadb.config import Settings
from app.config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, SCREEN_TOP_K
from app.services.embeddings import get_embedding_service


class VectorStore:
    """Local ChromaDB-backed vector store for resume embeddings."""

    def __init__(
        self,
        persist_dir: Optional[str] = None,
        collection_name: Optional[str] = None,
    ):
        self._persist_dir = persist_dir or CHROMA_PERSIST_DIR
        self._collection_name = collection_name or CHROMA_COLLECTION_NAME
        self._client = chromadb.PersistentClient(
            path=self._persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_resume(self, resume_id: str, text: str, metadata: dict) -> None:
        """Embed and store a resume in the collection."""
        embedding = get_embedding_service().embed(text)
        # ChromaDB requires metadata values to be str/int/float/bool only
        safe_meta = {k: (v if isinstance(v, (str, int, float, bool)) else str(v)) for k, v in metadata.items()}
        self._collection.upsert(
            ids=[resume_id],
            embeddings=[embedding],
            documents=[text],
            metadatas=[safe_meta],
        )

    def query(self, query_text: str, top_k: Optional[int] = None) -> list[dict]:
        """
        Retrieve top-k most similar resumes.
        Returns list of dicts: {id, document, metadata, distance}
        """
        k = top_k or SCREEN_TOP_K
        query_embedding = get_embedding_service().embed(query_text)
        count = self._collection.count()
        if count == 0:
            return []
        k = min(k, count)
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for i in range(len(results["ids"][0])):
            hits.append({
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i],
            })
        return hits

    def count(self) -> int:
        """Return total number of resumes stored."""
        return self._collection.count()

    def clear(self) -> None:
        """Remove all documents from collection (useful for testing)."""
        self._client.delete_collection(self._collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def get_all_ids(self) -> list[str]:
        """Return all stored resume IDs."""
        result = self._collection.get()
        return result["ids"]


# Module-level singleton
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
