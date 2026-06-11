import logging
from functools import lru_cache
from sentence_transformers import SentenceTransformer
from app.config import settings
from app.rag.vector_store import get_or_create_collections
from app.rag.cv_chunker import chunk_cv_by_sections, extract_section_metadata

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _get_embedder():
    return SentenceTransformer(settings.embedding_model)


def ingest_cv(text: str, user_id: str) -> int:
    try:
        collections = get_or_create_collections()
        cv_collection = collections["curriculums"]
        embedder = _get_embedder()

        existing = cv_collection.get(where={"user_id": user_id})
        if existing and existing["ids"]:
            cv_collection.delete(ids=existing["ids"])
            logger.info(f"Cleared {len(existing['ids'])} existing CV chunks for user {user_id}")

        chunks = chunk_cv_by_sections(text, chunk_size=800)
        ids = []
        documents = []
        embeddings = []
        metadatas = []

        for i, chunk in enumerate(chunks):
            chunk_text = chunk["text"]
            section_meta = extract_section_metadata(chunk_text)
            embedding = embedder.encode(chunk_text).tolist()

            chunk_id = f"{user_id}_cv_{i}_{hash(chunk_text) % 100000}"
            ids.append(chunk_id)
            documents.append(chunk_text)
            embeddings.append(embedding)
            metadatas.append({
                "user_id": user_id,
                "chunk_index": i,
                "source": "cv",
                "section": section_meta.get("section", "unknown"),
            })

        if ids:
            cv_collection.add(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)

        logger.info(f"Ingested {len(chunks)} section-aware CV chunks for user {user_id}")
        return len(chunks)
    except Exception as e:
        logger.error(f"CV ingestion failed for user {user_id}: {e}")
        raise


def ingest_jd(jd_id: str, text: str, metadata: dict) -> int:
    try:
        collections = get_or_create_collections()
        jd_collection = collections["job_descriptions"]
        embedder = _get_embedder()

        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = splitter.split_text(text)

        ids = []
        documents = []
        embeddings_list = []
        metadatas = []

        for i, chunk in enumerate(chunks):
            embedding = embedder.encode(chunk).tolist()
            ids.append(f"{jd_id}_jd_{i}")
            documents.append(chunk)
            embeddings_list.append(embedding)
            metadatas.append({**metadata, "chunk_index": i, "jd_id": jd_id})

        if ids:
            jd_collection.add(ids=ids, documents=documents, embeddings=embeddings_list, metadatas=metadatas)

        logger.info(f"Ingested {len(chunks)} JD chunks for {jd_id}")
        return len(chunks)
    except Exception as e:
        logger.error(f"JD ingestion failed for {jd_id}: {e}")
        raise
