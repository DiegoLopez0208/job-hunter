import asyncio
import logging

from fastapi import APIRouter
from pydantic import BaseModel
from app.rag.retrieval import semantic_match_score

logger = logging.getLogger(__name__)

router = APIRouter()


class ScoreRequest(BaseModel):
    jd_text: str
    user_id: str


@router.post("/score")
async def score_job(request: ScoreRequest):
    if not request.jd_text or len(request.jd_text.strip()) < 10:
        return {"score": 0, "matched": [], "missing": []}

    if not request.user_id or request.user_id == "":
        return {"score": 0, "matched": [], "missing": []}

    if len(request.jd_text) > 5000:
        request.jd_text = request.jd_text[:5000]

    try:
        score = await asyncio.to_thread(semantic_match_score, request.user_id, request.jd_text)
    except Exception as e:
        logger.error(f"Scoring failed: {e}")
        score = 0.0

    return {
        "score": min(100, max(0, round(score))),
        "matched": [],
        "missing": [],
    }
