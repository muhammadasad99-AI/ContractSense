"""
semantic_search.py — real RAG pipeline
"""
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from config import EMBEDDING_MODEL_NAME
from document_processor import chunk_text

_embedder = None

def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedder


class DocumentIndex:
    """Wraps a FAISS index + the raw chunks it was built from, for one document."""

    def __init__(self, chunks: list[str]):
        self.chunks = chunks
        embedder = get_embedder()
        embeddings = embedder.encode(chunks, convert_to_numpy=True, normalize_embeddings=True)
        self.dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(self.dimension)  # cosine similarity via normalized dot product
        self.index.add(embeddings.astype(np.float32))

    def search(self, query: str, top_k: int = 4) -> list[str]:
        embedder = get_embedder()
        query_vec = embedder.encode([query], convert_to_numpy=True, normalize_embeddings=True).astype(np.float32)
        scores, indices = self.index.search(query_vec, min(top_k, len(self.chunks)))
        return [self.chunks[i] for i in indices[0] if i != -1]


def build_index_for_document(document_text: str) -> DocumentIndex:
    chunks = chunk_text(document_text, chunk_size=200, overlap=40)
    if not chunks:
        chunks = [document_text]
    return DocumentIndex(chunks)