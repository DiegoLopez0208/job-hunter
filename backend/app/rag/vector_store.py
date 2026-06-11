import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings


def get_chroma_client():
    return chromadb.PersistentClient(
        path=settings.chroma_path,
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_or_create_collections():
    client = get_chroma_client()

    cv_collection = client.get_or_create_collection(
        name="curriculums",
        metadata={"hnsw:space": "cosine"},
    )

    jd_collection = client.get_or_create_collection(
        name="job_descriptions",
        metadata={"hnsw:space": "cosine"},
    )

    interview_collection = client.get_or_create_collection(
        name="interview_questions",
        metadata={"hnsw:space": "cosine"},
    )

    return {
        "curriculums": cv_collection,
        "job_descriptions": jd_collection,
        "interview_questions": interview_collection,
    }
