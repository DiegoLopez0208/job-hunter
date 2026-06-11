import logging

from app.agents.state import JobHunterState
from app.agents.llm_utils import _invoke_llm, _safe_json_parse
from app.rag.retrieval import semantic_match_score

logger = logging.getLogger(__name__)

GAP_ANALYSIS_PROMPT = """Compare the candidate's CV with the job description. Identify gaps and strengths.

CV summary: {cv_text}

Job requirements: {jd_text}

Return a JSON object with these exact keys:
- "missing_skills": list of skills in JD not found in CV
- "matched_skills": list of skills found in both
- "weak_areas": list of areas where CV is weak
- "strength_areas": list of areas where CV is strong
- "tone_issues": list of issues with CV language (passive voice, weak verbs, etc)
- "overall_fit": brief assessment (1-3 sentences)

IMPORTANT: Return ONLY valid JSON. No markdown fences, no extra text."""

GAP_SYSTEM = "You are an expert CV analyst. Compare CVs with job descriptions accurately. Always return valid JSON."

FALLBACK_ANALYSIS = {
    "missing_skills": [],
    "matched_skills": [],
    "weak_areas": [],
    "strength_areas": [],
    "tone_issues": [],
    "overall_fit": "Upload your CV to enable full analysis",
}


async def cv_analyzer_node(state: JobHunterState) -> dict:
    cv_text = state.get("cv_text", "")
    jd_text = state.get("jd_text", "")
    user_id = state.get("user_id", "default")
    model_id = state.get("model_id", "") or None

    if not cv_text:
        return {
            "cv_sections": {
                **state.get("cv_sections", {}),
                "gap_analysis": FALLBACK_ANALYSIS.copy(),
                "semantic_match": 0.0,
            },
            "pipeline_step": 4,
        }

    similarity = 0.0
    if jd_text and jd_text.strip():
        try:
            import asyncio
            similarity = await asyncio.to_thread(semantic_match_score, user_id, jd_text)
        except Exception as e:
            logger.error(f"Semantic match failed: {e}")
            similarity = 0.0

    analysis = FALLBACK_ANALYSIS.copy()

    if jd_text and jd_text.strip():
        try:
            content = await _invoke_llm(
                GAP_ANALYSIS_PROMPT.format(
                    cv_text=cv_text[:2500],
                    jd_text=jd_text[:2500],
                ),
                system_msg=GAP_SYSTEM,
                model_id=model_id,
                timeout=60,
            )
            result = _safe_json_parse(content)
            if result and isinstance(result, dict):
                analysis = {
                    "missing_skills": result.get("missing_skills", []),
                    "matched_skills": result.get("matched_skills", []),
                    "weak_areas": result.get("weak_areas", []),
                    "strength_areas": result.get("strength_areas", []),
                    "tone_issues": result.get("tone_issues", []),
                    "overall_fit": result.get("overall_fit", "Analysis complete"),
                }
            else:
                logger.warning("CV analyzer returned invalid JSON, using fallback")
        except Exception as e:
            logger.error(f"CV analyzer LLM call failed: {e}")

    return {
        "cv_sections": {
            **state.get("cv_sections", {}),
            "gap_analysis": analysis,
            "semantic_match": round(similarity, 1),
        },
        "pipeline_step": 4,
    }
