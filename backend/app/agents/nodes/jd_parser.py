import json
import re
import logging

from app.agents.state import JobHunterState
from app.agents.llm_utils import _invoke_llm, _safe_json_parse

logger = logging.getLogger(__name__)

JD_PARSE_PROMPT = """Parse this job description. Return JSON with:
- "language": "en" or "es"
- "hard_skills": list of technical skills
- "soft_skills": list of soft skills
- "must_have": list of required qualifications
- "nice_to_have": list of preferred qualifications
- "tech_stack": list of technologies/tools
- "years_experience": number (integer)
- "industry": string
- "seniority": "Junior" | "Semi-Senior" | "Senior" | "Lead" | "Not specified"
- "summary": 1 sentence summary

NEVER RULES:
- NEVER invent skills or technologies not mentioned in the JD
- NEVER hallucinate requirements — extract ONLY what is explicitly stated
- NEVER combine distinct skills into one entry (e.g., "Selenium" and "Cypress" are separate)

IMPORTANT: Return ONLY raw JSON. No markdown fences, no commentary.

JD: {jd_text}"""

JD_SYSTEM = "You are an expert job description parser. Extract structured data accurately. NEVER invent information. Always return valid JSON."

FALLBACK_TECH = [
    "python", "javascript", "typescript", "java", "go", "rust", "c#", "ruby", "php",
    "react", "angular", "vue", "next.js", "node.js", "django", "flask", "fastapi",
    "sql", "postgresql", "mongodb", "redis", "elasticsearch", "kafka", "rabbitmq",
    "docker", "kubernetes", "terraform", "aws", "azure", "gcp", "ci/cd",
    "git", "agile", "scrum", "kanban", "jira", "selenium", "api", "rest", "graphql",
    "microservices", "cloud", "devops", "testing", "qa", "automation", "linux", "bash",
    "playwright", "cypress", "postman", "pytest", "jenkins", "gitlab", "github actions",
    "pandas", "numpy", "etl", "machine learning", "llm", "rag", "embeddings",
    "grafana", "servicenow", "sap", "tdd", "bdd", "appium", "jmeter",
]


def _detect_language(jd_text: str) -> str:
    es_words = {"el", "la", "los", "las", "de", "en", "con", "por", "para", "del",
                "que", "un", "una", "experiencia", "conocimiento", "requisitos",
                "deseable", "excluyente", "trabajo", "empresa", "salario"}
    en_words = {"the", "and", "for", "with", "you", "will", "have", "must", "years",
                "experience", "knowledge", "required", "plus", "nice", "skills", "team",
                "working", "ability", "strong", "looking"}
    words = set(jd_text.lower().split())
    es_count = len(words & es_words)
    en_count = len(words & en_words)
    return "es" if es_count > en_count else "en"


def _fallback_keywords(jd_text: str) -> list[str]:
    text_lower = jd_text.lower()
    found = []
    for kw in FALLBACK_TECH:
        if re.search(r"\b" + re.escape(kw) + r"\b", text_lower):
            found.append(kw)
    return found


async def jd_parser_node(state: JobHunterState) -> dict:
    selected_job = state.get("selected_job", {})
    jd_text = selected_job.get("description", "")
    model_id = state.get("model_id", "") or None

    if not jd_text:
        jobs = state.get("jobs", [])
        if jobs:
            jd_text = jobs[0].get("description", "") or jobs[0].get("title", "")

    if not jd_text:
        return {"error": "No job description", "pipeline_step": 2}

    language = _detect_language(jd_text)
    parsed = {}

    try:
        content = await _invoke_llm(
            JD_PARSE_PROMPT.format(jd_text=jd_text[:2000]),
            system_msg=JD_SYSTEM,
            model_id=model_id,
            timeout=60,
        )
        result = _safe_json_parse(content)
        if result and isinstance(result, dict):
            parsed = result
        else:
            logger.warning("JD parser returned invalid JSON, using fallback")
    except Exception as e:
        logger.error(f"JD parser LLM call failed: {e}")

    all_keywords = []
    for key in ["hard_skills", "tech_stack", "must_have"]:
        val = parsed.get(key, [])
        if isinstance(val, list):
            all_keywords.extend(str(v) for v in val)

    # Always merge in the regex fallback so keywords never end up empty
    # (and the ATS keyword score stays meaningful) when the LLM fails or
    # returns a sparse list.
    seen = {k.lower() for k in all_keywords}
    for kw in _fallback_keywords(jd_text):
        if kw.lower() not in seen:
            all_keywords.append(kw)
            seen.add(kw.lower())

    # Job boards often return a requirements list even without a description
    for req in selected_job.get("requirements") or []:
        req = str(req).strip()
        if req and len(req) <= 40 and req.lower() not in seen:
            all_keywords.append(req)
            seen.add(req.lower())

    years_exp = parsed.get("years_experience", 3)
    if isinstance(years_exp, str):
        try:
            years_exp = int(re.search(r"\d+", years_exp).group())
        except (AttributeError, ValueError):
            years_exp = 3

    return {
        "jd_text": jd_text,
        "jd_keywords": all_keywords,
        "selected_job": {
            **selected_job,
            "parsed": parsed,
            "language": parsed.get("language", language),
            "years_experience": years_exp,
        },
        "pipeline_step": 3,
    }
