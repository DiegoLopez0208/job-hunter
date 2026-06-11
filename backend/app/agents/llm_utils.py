import json
import re
import logging
import unicodedata
import os
import socket
import time
from typing import Optional

from app.config import LLM_PROVIDERS
from app.agents.circuit_breaker import breaker, FALLBACK_ORDER
from app.rag.llm_cache import llm_cache

logger = logging.getLogger(__name__)

LLM_TIMEOUT = 30
LLM_CONNECT_TIMEOUT = 8
LLM_SOCKET = "/tmp/job-hunter-llm.sock"


def _normalize_unicode(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _strip_json(content: str) -> str:
    if not content:
        return content
    content = content.strip()
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", content, re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()
    brace_match = re.search(r"(\{.*\}|\[.*\])", content, re.DOTALL)
    if brace_match:
        return brace_match.group(1).strip()
    return content


def _call_via_socket(model_id: str, system_msg: str, prompt: str, max_tokens: int, timeout: int = LLM_TIMEOUT) -> str:
    payload = json.dumps({
        "model_id": model_id,
        "system_msg": system_msg,
        "prompt": prompt,
        "max_tokens": max_tokens,
        "timeout": timeout,
    }, ensure_ascii=False) + "\n"

    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout + 15)
    sock.connect(LLM_SOCKET)
    sock.sendall(payload.encode())

    data = b""
    while True:
        chunk = sock.recv(4096)
        if not chunk:
            break
        data += chunk
        if data.endswith(b"\n"):
            break

    sock.close()
    result = json.loads(data.decode().strip())
    if result.get("ok"):
        return result["content"]
    raise RuntimeError(result.get("error", "socket proxy error"))


def _call_direct(model_id: str, system_msg: str, prompt: str, max_tokens: int, timeout: int = LLM_TIMEOUT) -> str:
    import requests
    cfg = LLM_PROVIDERS.get(model_id, LLM_PROVIDERS["z-ai/glm-5.1"])
    url = cfg["base_url"].rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg['api_key']}",
        "Content-Type": "application/json",
    }
    body = {
        "model": cfg["model"],
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.3,
    }
    r = requests.post(url, headers=headers, json=body, timeout=(LLM_CONNECT_TIMEOUT, timeout))
    r.raise_for_status()
    msg = r.json()["choices"][0]["message"]
    content = msg.get("content")
    if not content:
        # Reasoning models can burn the whole budget thinking and return no content
        raise RuntimeError("empty content (model likely exhausted max_tokens while reasoning)")
    return content


def _llm_call(model_id: str, system_msg: str, prompt: str, max_tokens: int, timeout: int = LLM_TIMEOUT) -> str:
    if os.path.exists(LLM_SOCKET):
        try:
            return _call_via_socket(model_id, system_msg, prompt, max_tokens, timeout)
        except Exception as e:
            logger.warning(f"Socket call failed, falling back to direct: {e}")
    return _call_direct(model_id, system_msg, prompt, max_tokens, timeout)


async def _invoke_llm(
    prompt: str,
    system_msg: str = "You are a helpful AI assistant.",
    model_id: Optional[str] = None,
    max_tokens: Optional[int] = None,
    use_cache: bool = True,
    timeout: Optional[int] = None,
) -> str:
    from app.config import settings
    import asyncio
    import threading

    original_model = model_id
    effective_model = model_id or settings.llm_model
    effective_max_tokens = max_tokens or settings.llm_max_tokens
    request_timeout = timeout or LLM_TIMEOUT

    if use_cache:
        cached = llm_cache.get(effective_model, system_msg, prompt)
        if cached is not None:
            logger.info(f"LLM cache hit for {effective_model}")
            return cached

    models_to_try = _get_model_order(model_id)
    last_error = None

    for current_model in models_to_try:
        if not breaker.is_available(current_model):
            logger.info(f"Skipping {current_model} — circuit open")
            continue

        cfg = LLM_PROVIDERS.get(current_model, {})
        if not cfg.get("api_key"):
            logger.info(f"No API key for {current_model}, skipping")
            continue

        is_half_open = breaker.get_status().get(current_model, {}).get("state") == "half-open"
        if is_half_open:
            breaker.record_half_open_attempt(current_model)

        for attempt in range(2):
            try:
                logger.info(f"LLM call: model={current_model} attempt={attempt+1} prompt_len={len(prompt)}")

                result_box = [None, None]
                done_event = threading.Event()

                _cm = current_model
                _sm = system_msg
                _pr = prompt
                _mt = effective_max_tokens

                def _thread_fn(_model=_cm, _sys=_sm, _prompt=_pr, _maxt=_mt, _box=result_box, _evt=done_event):
                    try:
                        _box[0] = _llm_call(_model, _sys, _prompt, _maxt, request_timeout)
                    except Exception as e:
                        _box[1] = e
                    finally:
                        _evt.set()

                t = threading.Thread(target=_thread_fn, daemon=True)
                t.start()

                effective_timeout = request_timeout + 20
                while not done_event.is_set():
                    await asyncio.sleep(0.5)
                    effective_timeout -= 0.5
                    if effective_timeout <= 0:
                        result_box[1] = TimeoutError(f"LLM timeout for {current_model}")
                        break
                
                if result_box[1] is not None:
                    raise result_box[1]
                
                content = result_box[0]
                if content and content.strip():
                    breaker.record_success(current_model)
                    normalized = _normalize_unicode(content)
                    if use_cache:
                        llm_cache.put(current_model, system_msg, prompt, normalized)
                    if current_model != original_model:
                        logger.info(f"Successfully used fallback model {current_model}")
                    logger.info(f"LLM OK: model={current_model} len={len(normalized)}")
                    return normalized
                logger.warning(f"Empty LLM response on attempt {attempt + 1} for {current_model}")
            except (TimeoutError, ConnectionError, asyncio.TimeoutError) as e:
                last_error = e
                logger.warning(f"LLM TIMEOUT attempt {attempt + 1} for {current_model}")
                breaker.record_failure(current_model)
                break
            except Exception as e:
                last_error = e
                logger.warning(f"LLM call failed attempt {attempt + 1} for {current_model}: {type(e).__name__}: {e}")
                if attempt == 1:
                    breaker.record_failure(current_model)
                    logger.info(f"Model {current_model} failed, trying next fallback...")
                    break

    raise RuntimeError(
        f"All LLM models failed (preferred: {original_model}). "
        f"Last error: {last_error}. Circuit breaker: {breaker.get_status()}"
    )


def _invoke_llm_sync(
    prompt: str,
    system_msg: str = "You are a helpful AI assistant.",
    model_id: Optional[str] = None,
    max_tokens: Optional[int] = None,
    use_cache: bool = True,
) -> str:
    from app.config import settings

    original_model = model_id
    effective_model = model_id or settings.llm_model
    effective_max_tokens = max_tokens or settings.llm_max_tokens

    if use_cache:
        cached = llm_cache.get(effective_model, system_msg, prompt)
        if cached is not None:
            return cached

    models_to_try = _get_model_order(model_id)
    last_error = None

    for current_model in models_to_try:
        if not breaker.is_available(current_model):
            continue

        cfg = LLM_PROVIDERS.get(current_model, {})
        if not cfg.get("api_key"):
            continue

        is_half_open = breaker.get_status().get(current_model, {}).get("state") == "half-open"
        if is_half_open:
            breaker.record_half_open_attempt(current_model)

        for attempt in range(3):
            try:
                logger.info(f"LLM sync call: model={current_model} attempt={attempt+1}")
                content = _llm_call(current_model, system_msg, prompt, effective_max_tokens)
                if content and content.strip():
                    breaker.record_success(current_model)
                    normalized = _normalize_unicode(content)
                    if use_cache:
                        llm_cache.put(current_model, system_msg, prompt, normalized)
                    if current_model != original_model:
                        logger.info(f"Successfully used fallback model {current_model}")
                    return normalized
                logger.warning(f"Empty LLM response on attempt {attempt + 1} for {current_model}")
            except Exception as e:
                last_error = e
                logger.warning(f"LLM sync failed attempt {attempt + 1} for {current_model}: {e}")
                if attempt == 2:
                    breaker.record_failure(current_model)
                    break

    raise RuntimeError(
        f"All LLM models failed (preferred: {original_model}). "
        f"Last error: {last_error}. Circuit breaker: {breaker.get_status()}"
    )


def _get_model_order(preferred_model_id: Optional[str]) -> list[str]:
    from app.config import settings

    preferred = preferred_model_id or settings.llm_model
    order = [preferred]

    for candidate in FALLBACK_ORDER:
        if candidate != preferred and candidate not in order:
            cfg = LLM_PROVIDERS.get(candidate, {})
            if cfg.get("api_key"):
                order.append(candidate)

    return order


def _safe_json_parse(content: str) -> dict | list | None:
    cleaned = _strip_json(content)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.debug(f"JSON parse failed, attempting cleanup on: {cleaned[:200]}")
        cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
        cleaned = re.sub(r"'", '"', cleaned)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning(f"JSON parse failed after cleanup")
            return None
