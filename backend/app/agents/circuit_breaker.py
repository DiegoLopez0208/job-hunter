import time
import logging
import threading
from typing import Optional

logger = logging.getLogger(__name__)

FALLBACK_ORDER = [
    "z-ai/glm-5.1",
    "qwen/qwen3.5-122b-a10b",
    "nvidia/nemotron-3-super-120b-a12b",
    "deepseek-v4-pro",
]

FAILURE_THRESHOLD = 2
COOLDOWN_SECONDS = 45
HALF_OPEN_MAX = 1


class ModelCircuitBreaker:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._models = {}
                cls._instance._models_lock = threading.Lock()
            return cls._instance

    def _get_state(self, model_id: str) -> dict:
        with self._models_lock:
            if model_id not in self._models:
                self._models[model_id] = {
                    "failures": 0,
                    "state": "closed",
                    "opened_at": 0.0,
                    "half_open_attempts": 0,
                    "last_failure_time": 0.0,
                }
            return self._models[model_id]

    def is_available(self, model_id: str) -> bool:
        st = self._get_state(model_id)
        now = time.time()

        if st["state"] == "closed":
            return True

        if st["state"] == "open":
            if now - st["opened_at"] >= COOLDOWN_SECONDS:
                with self._models_lock:
                    st["state"] = "half-open"
                    st["half_open_attempts"] = 0
                logger.info(f"Circuit breaker HALF-OPEN for {model_id}")
                return True
            return False

        if st["state"] == "half-open":
            return st["half_open_attempts"] < HALF_OPEN_MAX

        return False

    def record_success(self, model_id: str):
        st = self._get_state(model_id)
        with self._models_lock:
            st["failures"] = 0
            st["state"] = "closed"
            st["half_open_attempts"] = 0
        logger.debug(f"Circuit breaker CLOSED for {model_id} after success")

    def record_failure(self, model_id: str):
        st = self._get_state(model_id)
        now = time.time()
        with self._models_lock:
            st["failures"] += 1
            st["last_failure_time"] = now

            if st["state"] == "half-open":
                st["state"] = "open"
                st["opened_at"] = now
                logger.warning(f"Circuit breaker re-OPENED for {model_id} (half-open probe failed)")
                return

            if st["failures"] >= FAILURE_THRESHOLD:
                st["state"] = "open"
                st["opened_at"] = now
                logger.warning(
                    f"Circuit breaker OPENED for {model_id} after {st['failures']} failures"
                )

    def record_half_open_attempt(self, model_id: str):
        st = self._get_state(model_id)
        with self._models_lock:
            st["half_open_attempts"] += 1

    def get_fallback_model(self, preferred_model_id: str) -> Optional[str]:
        from app.config import LLM_PROVIDERS

        start_idx = -1
        if preferred_model_id in FALLBACK_ORDER:
            start_idx = FALLBACK_ORDER.index(preferred_model_id)

        for i in range(start_idx + 1, len(FALLBACK_ORDER)):
            candidate = FALLBACK_ORDER[i]
            cfg = LLM_PROVIDERS.get(candidate, {})
            if not cfg.get("api_key"):
                continue
            if self.is_available(candidate):
                logger.info(f"Fallback: {preferred_model_id} unavailable, using {candidate}")
                return candidate

        for candidate in FALLBACK_ORDER:
            if candidate == preferred_model_id:
                continue
            cfg = LLM_PROVIDERS.get(candidate, {})
            if not cfg.get("api_key"):
                continue
            if self.is_available(candidate):
                logger.info(f"Fallback (wrap-around): using {candidate}")
                return candidate

        logger.error("No fallback model available!")
        return None

    def get_status(self) -> dict:
        with self._models_lock:
            snapshot = {mid: dict(st) for mid, st in self._models.items()}
        result = {}
        now = time.time()
        for mid, st in snapshot.items():
            available = True
            if st["state"] == "open":
                available = now - st["opened_at"] >= COOLDOWN_SECONDS
            elif st["state"] == "half-open":
                available = st["half_open_attempts"] < HALF_OPEN_MAX
            result[mid] = {
                "state": st["state"],
                "failures": st["failures"],
                "available": available,
            }
        return result


breaker = ModelCircuitBreaker()
