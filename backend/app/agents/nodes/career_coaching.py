import logging
import re
from app.agents.state import JobHunterState
from app.agents.llm_utils import _invoke_llm

logger = logging.getLogger(__name__)

CAREER_COACH_SYSTEM = "You are a senior career coach for tech professionals in Latin America. Provide actionable, ROI-focused advice. Prioritize recommendations with high ROI (low effort, high impact)."

CAREER_COACH_PROMPT = """You are a career coach for a tech professional in the Latin American market.

MUST respond in {language}. {no_mix_rule}

UNICODE RULES: Use correct Spanish characters: ñ, á, é, í, ó, ú, ü. Use en-dash – for ranges.

CANDIDATE CV:
{cv_text}

TARGET ROLE: {target_role}

CURRENT SKILLS: {current_skills}
MISSING SKILLS: {missing_skills}
SKILL MATCH: {match_pct}%

Provide a comprehensive career coaching plan. Be specific, actionable, and market-aware.

CAREER_COACHING_OUTPUT:
The output must follow this EXACT format with UPPERCASE section headers:

ROADMAP: 3-5 learning steps ordered by priority (highest ROI first). Each step: skill name + timeline (weeks) + resource type
CERTIFICATIONS: 2-3 recommended certifications with provider and estimated cost in USD
FREE_COURSES: 3-4 free courses. Format: Course Name — Platform — X/10 score — Brief reason
PAID_COURSES: 2-3 paid courses. Format: Course Name — Platform — X/10 score — Brief reason
QUICK_WINS: 2-3 improvements that take less than 1 week each
NICHES: 1-2 market niches with high demand and low competition in LatAm
ALERTS: Any career risks (overqualification, skill obsolescence, market shifts)
NEXT_STEP: Single most important action for THIS WEEK. Must be specific and time-bound.

Consider the Argentine and Latin American job market. If the candidate is overqualified, say so clearly."""


async def career_coaching_node(state: JobHunterState) -> dict:
    cv_text = state.get("cv_text", "")
    target_role = state.get("target_role", "")
    language = resolve_language(state)
    model_id = state.get("model_id", "") or None
    skill_gap = state.get("skill_gap", {})

    if not cv_text or not target_role:
        return {"career_coaching": {}, "pipeline_step": state.get("pipeline_step", 9) + 1}

    current_skills = ", ".join(skill_gap.get("matched_skills", []))[:500] if skill_gap else "Not analyzed"
    missing_skills = ", ".join(skill_gap.get("top_gaps", []))[:300] if skill_gap else "Not analyzed"
    match_pct = skill_gap.get("match_percentage", 0) if skill_gap else 0

    result = {}
    try:
        content = await _invoke_llm(
            CAREER_COACH_PROMPT.format(
                language=lang_label(language),
                no_mix_rule=NO_MIX_RULE.format(language=lang_label(language)),
                cv_text=cv_text[:2500],
                target_role=target_role,
                current_skills=current_skills,
                missing_skills=missing_skills,
                match_pct=match_pct,
            ),
            system_msg=CAREER_COACH_SYSTEM,
            model_id=model_id,
        )
        result = _parse_coaching_response(content)
    except Exception as e:
        logger.error(f"Career coaching failed: {e}")

    if not result:
        result = {"raw": "Career coaching analysis unavailable - LLM call failed"}

    return {"career_coaching": result, "pipeline_step": state.get("pipeline_step", 9) + 1}


def _parse_coaching_response(text: str) -> dict:
    sections = re.split(r"\n(?=[A-Z_]{3,}:)", text)
    result = {}
    for section in sections:
        match = re.match(r"^([A-Z_]+):\s*(.*)", section.strip(), re.DOTALL)
        if match:
            key = match.group(1).lower()
            value = match.group(2).strip()
            if key in ("roadmap", "certifications", "free_courses", "paid_courses", "quick_wins", "niches", "alerts", "next_step"):
                items = _parse_list_block(value)
                result[key] = items if items else [value]
    if not result:
        result["raw"] = text[:2000]
    return result


def _parse_list_block(text: str) -> list[str]:
    items = []
    for line in text.split("\n"):
        cleaned = re.sub(r"^[\s]*[-•*\d.)]+\s*", "", line).strip()
        if cleaned and len(cleaned) > 3:
            items.append(cleaned)
    return items[:10]
