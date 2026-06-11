#!/usr/bin/env python3
"""
Pipeline runner — runs as a separate process outside uvicorn/gunicorn.
Runs the LangGraph pipeline and writes step results to a JSONL file.
"""
import sys
import json
import os
import asyncio
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("pipeline_runner")


async def main():
    payload = json.loads(sys.argv[1])
    initial_state = payload["initial_state"]
    result_file = payload["result_file"]

    os.makedirs(os.path.dirname(result_file), exist_ok=True)

    from app.agents.graph import compile_graph

    graph = compile_graph()
    thread_id = str(hash(result_file))
    config = {"configurable": {"thread_id": thread_id}}

    def write_event(event: dict):
        with open(result_file, "a") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    try:
        async for chunk in graph.astream(initial_state, config, stream_mode="updates"):
            for node_name, node_output in chunk.items():
                write_event({
                    "type": "step",
                    "node": node_name,
                    "data": {
                        "ats_score": node_output.get("ats_score", 0),
                        "ats_breakdown": node_output.get("ats_breakdown", {}),
                        "ats_flags": node_output.get("ats_flags", []),
                        "ats_matched": node_output.get("ats_keywords_matched", []),
                        "ats_missing": node_output.get("ats_keywords_missing", []),
                        "ats_strengths": node_output.get("ats_strengths", []),
                        "ats_weaknesses": node_output.get("ats_weaknesses", []),
                        "interview_questions": node_output.get("interview_questions", []),
                        "cover_letter": node_output.get("cover_letter", ""),
                        "optimized_cv": node_output.get("optimized_cv", ""),
                        "cv_diff": node_output.get("cv_diff", {}),
                        "jobs": node_output.get("jobs", []),
                        "selected_job": node_output.get("selected_job", {}),
                        "jd_keywords": node_output.get("jd_keywords", []),
                    },
                    "error": node_output.get("error"),
                })

        write_event({"type": "done"})
    except Exception as e:
        logger.error(f"Pipeline error: {e}", exc_info=True)
        write_event({"type": "error", "error": str(e)})


if __name__ == "__main__":
    asyncio.run(main())
