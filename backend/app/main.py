import json
import logging
import time
import typing

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.models.database import init_db, close_db
from app.routers import cv, jobs, pipeline, applications, score
from app.routers import cv_generate
from app.config import get_available_models
from app.agents.circuit_breaker import breaker
from app.rag.llm_cache import llm_cache

logger = logging.getLogger(__name__)

_db_ready = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _db_ready
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    )
    try:
        await init_db()
        _db_ready = True
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database init failed: {e}")
    yield
    try:
        await close_db()
        logger.info("Database closed")
    except Exception as e:
        logger.error(f"Database close failed: {e}")


class UnicodeJSONResponse(JSONResponse):
    def render(self, content: typing.Any) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")


app = FastAPI(
    title="AI Job Hunter API",
    description="RAG-powered job search and CV optimization with NVIDIA NIM + LangGraph",
    version="2.0.0",
    lifespan=lifespan,
    default_response_class=UnicodeJSONResponse,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    logger.debug(f"{request.method} {request.url.path} {response.status_code} {duration:.2f}s")
    return response


app.include_router(cv.router, prefix="/api/cv", tags=["CV"])
app.include_router(jobs.router, prefix="/api/jobs", tags=["Jobs"])
app.include_router(score.router, prefix="/api/score", tags=["Scoring"])
app.include_router(pipeline.router, prefix="/api/pipeline", tags=["Pipeline"])
app.include_router(applications.router, prefix="/api/applications", tags=["Applications"])
app.include_router(cv_generate.router, prefix="/api/cv", tags=["CV Generate"])


@app.get("/api/health")
async def health():
    checks = {"status": "ok", "llm_model": settings.llm_model}
    checks["db"] = "ok" if _db_ready else "error"
    checks["chromadb"] = "ok" if settings.nvidia_api_key or settings.deepseek_api_key else "no_keys"
    checks["llm_cache"] = llm_cache.stats()
    return checks


@app.get("/api/models")
async def list_models():
    return {"models": get_available_models(), "active": settings.llm_model, "circuit_breaker": breaker.get_status()}


@app.get("/api/test-llm")
def test_llm(model: str = "z-ai/glm-5.1"):
    from app.agents.llm_utils import _llm_call
    t0 = time.time()
    try:
        result = _llm_call(model, "You are helpful.", "Say hello in 5 words", 30)
        return {"ok": True, "response": result[:100], "seconds": round(time.time() - t0, 1)}
    except Exception as e:
        return {"ok": False, "error": str(e), "seconds": round(time.time() - t0, 1)}
