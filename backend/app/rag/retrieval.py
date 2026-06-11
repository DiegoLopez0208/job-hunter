import logging
import numpy as np
from functools import lru_cache
from typing import Optional
from sentence_transformers import SentenceTransformer
from app.config import settings
from app.rag.vector_store import get_or_create_collections

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_embedder():
    return SentenceTransformer(settings.embedding_model)


def search_cv_chunks(
    query: str,
    user_id: str,
    k: int = 10,
    section: Optional[str] = None,
) -> list[str]:
    try:
        collections = get_or_create_collections()
        cv_collection = collections["curriculums"]
        embedder = _get_embedder()
        query_embedding = embedder.encode(query).tolist()

        where_filter = {"user_id": user_id}
        if section:
            where_filter["section"] = section

        results = cv_collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where=where_filter,
            include=["documents", "metadatas"],
        )
        if results["documents"] and results["documents"][0]:
            return results["documents"][0]
    except Exception as e:
        logger.error(f"CV chunk search failed: {e}")
    return []


def search_cv_chunks_with_metadata(
    query: str,
    user_id: str,
    k: int = 10,
) -> list[dict]:
    try:
        collections = get_or_create_collections()
        cv_collection = collections["curriculums"]
        embedder = _get_embedder()
        query_embedding = embedder.encode(query).tolist()

        results = cv_collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where={"user_id": user_id},
            include=["documents", "metadatas", "distances"],
        )
        chunks = []
        if results["documents"] and results["documents"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                chunks.append({
                    "text": doc,
                    "section": meta.get("section", "unknown"),
                    "distance": dist,
                })
        return chunks
    except Exception as e:
        logger.error(f"CV chunk search with metadata failed: {e}")
    return []


def get_relevant_cv_context(
    user_id: str,
    jd_text: str,
    max_chars: int = 4000,
) -> str:
    chunks = search_cv_chunks(jd_text, user_id, k=15)
    if not chunks:
        return ""

    context = ""
    for chunk in chunks:
        candidate = f"{context}\n\n{chunk}" if context else chunk
        if len(candidate) <= max_chars:
            context = candidate
        else:
            break

    return context.strip()


def semantic_match_score(user_id: str, jd_text: str) -> float:
    user_chunks = search_cv_chunks(jd_text, user_id, k=20)
    if not user_chunks:
        return 0.0

    user_profile = " ".join(user_chunks)
    embedder = _get_embedder()

    try:
        user_embedding = np.array(embedder.encode(user_profile))
        jd_embedding = np.array(embedder.encode(jd_text))

        user_norm = np.linalg.norm(user_embedding)
        jd_norm = np.linalg.norm(jd_embedding)

        if user_norm == 0 or jd_norm == 0:
            return 0.0

        similarity = np.dot(user_embedding, jd_embedding) / (user_norm * jd_norm)
        return float(similarity * 100)
    except Exception as e:
        logger.error(f"Semantic match score failed: {e}")
        return 0.0
