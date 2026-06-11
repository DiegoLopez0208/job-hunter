#!/usr/bin/env python3
"""
LLM Proxy Daemon — runs as a separate process outside uvicorn.
Accepts JSON requests on a Unix socket, calls NVIDIA NIM, returns results.
This avoids the uvicorn network I/O blocking issue.
"""
import json
import socket
import os
import sys
import signal
import threading

SOCKET_PATH = "/tmp/job-hunter-llm.sock"
TIMEOUT = 60


def handle_request(conn):
    import requests as req
    from app.config import LLM_PROVIDERS

    try:
        data = b""
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            data += chunk
            if b"\n" in data:
                break

        payload = json.loads(data.decode().strip())
        model_id = payload["model_id"]
        system_msg = payload.get("system_msg", "You are helpful.")
        prompt = payload["prompt"]
        max_tokens = payload.get("max_tokens", 4096)
        timeout = payload.get("timeout", 30)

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

        r = req.post(url, headers=headers, json=body, timeout=timeout)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        result = json.dumps({"ok": True, "content": content}, ensure_ascii=False) + "\n"
    except Exception as e:
        result = json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False) + "\n"

    try:
        conn.sendall(result.encode())
    except Exception:
        pass
    finally:
        conn.close()


def main():
    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path.insert(0, backend_dir)
    os.chdir(backend_dir)

    if os.path.exists(SOCKET_PATH):
        os.unlink(SOCKET_PATH)

    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.bind(SOCKET_PATH)
    sock.listen(10)
    sock.settimeout(1.0)

    def shutdown(sig, frame):
        sock.close()
        if os.path.exists(SOCKET_PATH):
            os.unlink(SOCKET_PATH)
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    print(f"LLM Proxy Daemon listening on {SOCKET_PATH}", flush=True)

    while True:
        try:
            conn, _ = sock.accept()
            threading.Thread(target=handle_request, args=(conn,), daemon=True).start()
        except socket.timeout:
            continue
        except OSError:
            break


if __name__ == "__main__":
    main()
