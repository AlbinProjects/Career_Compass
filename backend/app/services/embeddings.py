"""Local sentence embeddings for RAG. The model is downloaded once and cached by Hugging Face."""
from __future__ import annotations

from functools import lru_cache
from fastapi import HTTPException

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

@lru_cache(maxsize=1)
def _model():
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="RAG embedding dependencies are missing. Install backend/requirements.txt.") from exc
    try:
        return SentenceTransformer(MODEL_NAME)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="The embedding model could not be loaded. Check network access for the first model download, then retry.") from exc

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    vectors = _model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return [[float(value) for value in vector] for vector in vectors]
