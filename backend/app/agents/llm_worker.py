#!/usr/bin/env python3
"""Subprocess helper for LLM calls — writes result to file."""
import sys
import json
import signal
import os


def main():
    payload = json.loads(sys.argv[1])
    model_id = payload["model_id"]
    system_msg = payload["system_msg"]
    prompt = payload["prompt"]
    max_tokens = payload["max_tokens"]
    timeout = payload.get("timeout", 30)
    result_file = payload.get("result_file")

    try:
        signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("alarm")))
        signal.alarm(timeout + 5)
    except (OSError, ValueError):
        pass

    import requests

    try:
        from app.config import LLM_PROVIDERS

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

        r = requests.post(url, headers=headers, json=body, timeout=timeout)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        result = {"ok": True, "content": content}
    except Exception as e:
        result = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    finally:
        try:
            signal.alarm(0)
        except (OSError, ValueError):
            pass

    if result_file:
        tmp = result_file + ".tmp"
        with open(tmp, "w") as f:
            json.dump(result, f, ensure_ascii=False)
        os.rename(tmp, result_file)
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
