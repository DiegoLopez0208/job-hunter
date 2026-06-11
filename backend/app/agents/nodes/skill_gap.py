import logging
from app.agents.state import JobHunterState
from app.agents.llm_utils import _invoke_llm, _safe_json_parse
from app.agents.lang import resolve_language, lang_label, NO_MIX_RULE

logger = logging.getLogger(__name__)

SKILL_GAP_SYSTEM = "You are a career analyst specializing in tech job markets in Latin America. Analyze skill gaps precisely. Always return valid JSON."

SKILL_GAP_PROMPT = """Analyze the skill gap between this candidate and the current job market for their target role.

MUST respond in {language}. {no_mix_rule}

UNICODE RULES: Use correct Spanish characters: ñ, á, é, í, ó, ú, ü. Use en-dash – for ranges.

CANDIDATE CV:
{cv_text}

TARGET ROLE: {target_role}

CURRENT MARKET SKILLS (extracted from recent job listings):
{market_skills}

TASK:
1. Identify which market skills the candidate already has
2. Identify critical missing skills (gaps)
3. Rate each gap by severity: critical (blocks interviews), important (weakens application), nice_to_have (competitive edge)
4. Calculate overall match percentage

Return ONLY a JSON object:
{{
    "match_percentage": 0-100,
    "matched_skills": ["skill1", "skill2"],
    "missing_skills": [
        {{"skill": "name", "severity": "critical|important|nice_to_have", "impact": "brief explanation"}},
        ...
    ],
    "top_gaps": ["top 3 most critical gaps"],
    "quick_wins": ["skills that can be learned in 1-2 weeks to boost score"],
    "market_insight": "2-3 sentence analysis of the candidate's market position"
}}

No markdown fences, no extra text. Only raw JSON."""


async def skill_gap_node(state: JobHunterState) -> dict:
    cv_text = state.get("cv_text", "")
    target_role = state.get("target_role", "")
    jobs = state.get("jobs", [])
    language = resolve_language(state)
    model_id = state.get("model_id", "") or None

    if not cv_text or not target_role:
        return {"skill_gap": {}, "pipeline_step": state.get("pipeline_step", 8) + 1}

    market_skills = _extract_market_skills(jobs)

    result = {}
    try:
        content = await _invoke_llm(
            SKILL_GAP_PROMPT.format(
                language=lang_label(language),
                no_mix_rule=NO_MIX_RULE.format(language=lang_label(language)),
                cv_text=cv_text[:3000],
                target_role=target_role,
                market_skills=market_skills,
            ),
            system_msg=SKILL_GAP_SYSTEM,
            model_id=model_id,
        )
        parsed = _safe_json_parse(content)
        if parsed and isinstance(parsed, dict):
            result = parsed
    except Exception as e:
        logger.error(f"Skill gap analysis failed: {e}")

    if not result:
        result = {
            "match_percentage": 0,
            "matched_skills": [],
            "missing_skills": [],
            "top_gaps": [],
            "quick_wins": [],
            "market_insight": "Analysis unavailable - LLM call failed",
        }

    return {"skill_gap": result, "pipeline_step": state.get("pipeline_step", 8) + 1}


def _extract_market_skills(jobs: list[dict]) -> str:
    all_skills = set()
    for job in jobs[:10]:
        reqs = job.get("requirements", [])
        if isinstance(reqs, list):
            all_skills.update(reqs)
        title = job.get("title", "")
        if title:
            all_skills.add(title)
    if not all_skills:
        return "No market skills extracted from current job listings"
    return ", ".join(sorted(all_skills)[:30])
