import os
import logging
from typing import Optional

from pydantic_settings import BaseSettings
from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    deepseek_api_key: str = ""
    nvidia_api_key: str = ""

    llm_model: str = "z-ai/glm-5.1"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 4096

    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"
    rerank_model: str = ""

    chroma_path: str = "./chroma_db"
    database_url: str = "sqlite://app.db"

    cors_origins: list[str] = ["http://localhost:3000"]

    max_jobs_per_source: int = 50
    min_match_score: int = 60
    scraping_delay: float = 2.0
    headless_browser: bool = True
    search_timeout: int = 30

    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()

if settings.nvidia_api_key:
    os.environ["NVIDIA_API_KEY"] = settings.nvidia_api_key

LLM_PROVIDERS = {
    "z-ai/glm-5.1": {
        "name": "GLM-5.1",
        "provider": "nvidia",
        "model": "z-ai/glm-5.1",
        "api_key": settings.nvidia_api_key,
        "base_url": "https://integrate.api.nvidia.com/v1",
        "tier": "free",
    },
    "deepseek-v4-pro": {
        "name": "DeepSeek V4 Pro",
        "provider": "deepseek",
        "model": "deepseek-v4-pro",
        "api_key": settings.deepseek_api_key,
        "base_url": "https://api.deepseek.com/v1",
        "tier": "premium",
    },
    "qwen/qwen3.5-122b-a10b": {
        "name": "Qwen 3.5 122B",
        "provider": "nvidia",
        "model": "qwen/qwen3.5-122b-a10b",
        "api_key": settings.nvidia_api_key,
        "base_url": "https://integrate.api.nvidia.com/v1",
        "tier": "free",
    },
    "nvidia/nemotron-3-super-120b-a12b": {
        "name": "Nemotron Super",
        "provider": "nvidia",
        "model": "nvidia/nemotron-3-super-120b-a12b",
        "api_key": settings.nvidia_api_key,
        "base_url": "https://integrate.api.nvidia.com/v1",
        "tier": "free",
    },
}

_llm_cache: dict[str, ChatOpenAI] = {}


def get_llm(model_id: Optional[str] = None, max_tokens: Optional[int] = None) -> ChatOpenAI:
    model_id = model_id or settings.llm_model
    cache_key = f"{model_id}:{max_tokens or settings.llm_max_tokens}"
    if cache_key in _llm_cache:
        return _llm_cache[cache_key]

    cfg = LLM_PROVIDERS.get(model_id, LLM_PROVIDERS["z-ai/glm-5.1"])

    if not cfg["api_key"]:
        logger.warning(f"No API key for {model_id}, falling back to available provider")
        for mid, c in LLM_PROVIDERS.items():
            if c["api_key"]:
                cfg = c
                model_id = mid
                break

    llm = ChatOpenAI(
        model=cfg["model"],
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
        temperature=settings.llm_temperature,
        max_tokens=max_tokens or settings.llm_max_tokens,
        timeout=60,
        max_retries=1,
    )
    _llm_cache[cache_key] = llm
    return llm


def get_available_models() -> list[dict]:
    return [
        {
            "id": mid,
            "name": cfg["name"],
            "provider": cfg["provider"],
            "tier": cfg["tier"],
            "available": bool(cfg["api_key"]),
        }
        for mid, cfg in LLM_PROVIDERS.items()
    ]
