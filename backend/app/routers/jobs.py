from fastapi import APIRouter

from app.models.schemas import JobSearchRequest
from app.tools.web_scraper import search_all_sources

router = APIRouter()


@router.post("/search")
async def search_jobs(request: JobSearchRequest):
    jobs = await search_all_sources(
        role=request.role,
        location=request.location,
        remote=request.remote,
        max_results=request.max_results,
    )
    return {"results": jobs, "total": len(jobs)}
