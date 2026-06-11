import json
import uuid
import logging
import asyncio
import time
import os
import sys
import subprocess

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.models.schemas import JobSearchRequest

logger = logging.getLogger(__name__)

router = APIRouter()

STEP_ORDER = [
    ("job_search", 1, "Job Search"),
    ("jd_parser", 2, "JD Parser"),
    ("cv_analyzer", 3, "CV Analyzer"),
    ("ats_scorer", 4, "ATS Scorer"),
    ("cv_optimizer", 5, "CV Optimizer"),
    ("cover_letter", 6, "Cover Letter"),
    ("interview_prep", 7, "Interview Prep"),
    ("skill_gap", 8, "Skill Gap Analysis"),
    ("career_coaching", 9, "Career Coaching"),
]

_PIPELINE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_VENV_PYTHON = os.path.join(_PIPELINE_DIR, ".venv", "bin", "python")
_RUNNER_SCRIPT = os.path.join(_PIPELINE_DIR, "run_pipeline.py")
_RESULT_DIR = os.path.join(_PIPELINE_DIR, ".pipeline_results")


def _j(data) -> str:
    return json.dumps(data, ensure_ascii=False)


def _safe_serialize(obj):
    if obj is None:
        return None
    if isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [_safe_serialize(i) for i in obj]
    if isinstance(obj, dict):
        return {str(k): _safe_serialize(v) for k, v in obj.items()}
    return str(obj)


def _read_new_data(result_file: str, last_pos: int) -> tuple[str, int]:
    if not os.path.isfile(result_file):
        return "", last_pos
    with open(result_file, "r") as f:
        f.seek(last_pos)
        new_data = f.read()
    return new_data, last_pos + len(new_data)


@router.post("/run")
async def run_pipeline(request: JobSearchRequest):
    os.makedirs(_RESULT_DIR, exist_ok=True)
    run_id = str(uuid.uuid4())[:8]
    result_file = os.path.join(_RESULT_DIR, f"{run_id}.jsonl")

    initial_state = {
        "messages": [],
        "user_id": request.user_id or "default",
        "target_role": request.role,
        "target_location": request.location,
        "target_remote": request.remote,
        "cv_text": request.cv_text or "",
        "cv_sections": {},
        "language": request.language or "",
        "num_questions": getattr(request, "num_questions", 5) or 5,
        "model_id": getattr(request, "model_id", "") or "",
        "jd_text": "",
        "jd_keywords": [],
        "jobs": [],
        "selected_job": request.selected_job or {},
        "ats_score": 0,
        "ats_breakdown": {},
        "ats_flags": [],
        "ats_keywords_matched": [],
        "ats_keywords_missing": [],
        "ats_strengths": [],
        "ats_weaknesses": [],
        "optimized_cv": "",
        "cv_diff": {},
        "cover_letter": "",
        "interview_questions": [],
        "include_coaching": request.include_coaching,
        "skill_gap": {},
        "career_coaching": {},
        "pipeline_step": 0,
        "error": None,
    }

    payload = json.dumps({
        "initial_state": initial_state,
        "result_file": result_file,
    }, ensure_ascii=False)

    python_exe = _VENV_PYTHON if os.path.isfile(_VENV_PYTHON) else sys.executable
    env = os.environ.copy()
    env["HF_HUB_OFFLINE"] = "1"
    env["PYTHONPATH"] = _PIPELINE_DIR

    proc = subprocess.Popen(
        [python_exe, _RUNNER_SCRIPT, payload],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=_PIPELINE_DIR,
        env=env,
        start_new_session=True,
    )

    async def event_stream():
        current_step = 0
        start_time = time.time()
        pipeline_max_seconds = 900
        last_pos = 0

        while True:
            elapsed = time.time() - start_time
            if elapsed > pipeline_max_seconds:
                yield f"data: {_j({'step': current_step, 'name': 'timeout', 'status': 'error', 'error': f'Pipeline timed out after {pipeline_max_seconds}s'})}\n\n"
                yield f"data: {_j({'status': 'done'})}\n\n"
                proc.kill()
                break

            new_data, last_pos = await asyncio.to_thread(_read_new_data, result_file, last_pos)

            for line in new_data.strip().split("\n"):
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue

                ev_type = ev.get("type", "")
                if ev_type == "step":
                    node_name = ev.get("node", "")
                    for internal_name, idx, dn in STEP_ORDER:
                        if internal_name == node_name:
                            current_step = max(current_step, idx)
                            node_name = dn
                            break

                    if ev.get("error"):
                        yield f"data: {_j({'step': current_step, 'name': node_name, 'status': 'error', 'error': ev['error']})}\n\n"
                        yield f"data: {_j({'status': 'done'})}\n\n"
                        proc.kill()
                        return

                    step_data = _j(_safe_serialize({
                        "step": current_step,
                        "name": node_name,
                        "status": "completed",
                        "data": ev.get("data", {}),
                    }))
                    yield f"data: {step_data}\n\n"

                elif ev_type == "done":
                    yield f"data: {_j({'status': 'done'})}\n\n"
                    return

                elif ev_type == "error":
                    yield f"data: {_j({'step': current_step, 'name': 'error', 'status': 'error', 'error': ev.get('error', 'unknown')})}\n\n"
                    yield f"data: {_j({'status': 'done'})}\n\n"
                    proc.kill()
                    return

            proc.poll()
            if proc.returncode is not None:
                if not os.path.isfile(result_file) or last_pos == 0:
                    stderr_out = ""
                    try:
                        stderr_out = proc.stderr.read().decode()[:500]
                    except Exception:
                        pass
                    yield f"data: {_j({'step': 0, 'name': 'error', 'status': 'error', 'error': f'Pipeline process exited {proc.returncode}: {stderr_out}'})}\n\n"
                    yield f"data: {_j({'status': 'done'})}\n\n"
                    return

            yield f"data: {_j({'status': 'heartbeat', 'elapsed': int(elapsed), 'step': current_step})}\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream; charset=utf-8",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
