import hashlib
import threading
import time
import logging
from collections import OrderedDict
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_MAX_ENTRIES = 200
DEFAULT_TTL_SECONDS = 3600


class LLMCache:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, max_entries: int = DEFAULT_MAX_ENTRIES, ttl_seconds: int = DEFAULT_TTL_SECONDS):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._cache = OrderedDict()
                cls._instance._max_entries = max_entries
                cls._instance._ttl_seconds = ttl_seconds
                cls._instance._cache_lock = threading.Lock()
                cls._instance._hits = 0
                cls._instance._misses = 0
            return cls._instance

    @staticmethod
    def _make_key(model_id: str, system_msg: str, user_prompt: str) -> str:
        raw = f"{model_id}|{system_msg}|{user_prompt}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, model_id: str, system_msg: str, user_prompt: str) -> Optional[str]:
        key = self._make_key(model_id, system_msg, user_prompt)
        with self._cache_lock:
            if key not in self._cache:
                self._misses += 1
                return None
            entry = self._cache[key]
            if time.time() - entry["ts"] > self._ttl_seconds:
                del self._cache[key]
                self._misses += 1
                logger.debug(f"Cache EXPIRED for key {key[:12]}...")
                return None
            self._cache.move_to_end(key)
            self._hits += 1
            logger.debug(f"Cache HIT for key {key[:12]}...")
            return entry["value"]

    def put(self, model_id: str, system_msg: str, user_prompt: str, value: str):
        key = self._make_key(model_id, system_msg, user_prompt)
        with self._cache_lock:
            if key in self._cache:
                self._cache.move_to_end(key)
            self._cache[key] = {"value": value, "ts": time.time()}
            while len(self._cache) > self._max_entries:
                evicted_key = next(iter(self._cache))
                del self._cache[evicted_key]
                logger.debug(f"Cache EVICTED key {evicted_key[:12]}...")

    def stats(self) -> dict:
        with self._cache_lock:
            total = self._hits + self._misses
            return {
                "entries": len(self._cache),
                "max_entries": self._max_entries,
                "ttl_seconds": self._ttl_seconds,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(self._hits / total, 3) if total > 0 else 0.0,
            }

    def clear(self):
        with self._cache_lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0
        logger.info("LLM cache cleared")


llm_cache = LLMCache()
