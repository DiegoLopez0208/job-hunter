import logging
import re

from app.agents.state import JobHunterState
from app.agents.llm_utils import _invoke_llm, _safe_json_parse
from app.agents.lang import resolve_language, lang_label, NO_MIX_RULE

logger = logging.getLogger(__name__)

SECTION_HEADERS = {
    "es": {
        "summary": "## Resumen Profesional",
        "experience": "## Experiencia Laboral",
        "skills": "## Habilidades Técnicas",
        "education": "## Educación",
        "certifications": "## Certificaciones",
    },
    "en": {
        "summary": "## Professional Summary",
        "experience": "## Experience",
        "skills": "## Skills",
        "education": "## Education",
        "certifications": "## Certifications",
    },
}

_CONTACT_HINT_RE = re.compile(r"@|\+\d|linkedin\.com|github\.com|\bwww\.|\s\|\s")
_SECTIONISH_RE = re.compile(r"^#+\s|^[A-ZÁÉÍÓÚÑ\s]{6,}$")


def _extract_cv_header(cv_text: str) -> str:
    """Pull the profile block (name + contact lines) verbatim from the original CV.

    The optimizer prompt only returns content sections, so without this the
    name/email/phone header would be lost from the optimized output.
    """
    name = ""
    headline = ""
    contact: list[str] = []
    for ln in [l.strip() for l in cv_text.strip().splitlines()[:10]]:
        if not ln:
            if name and (headline or contact):
                break
            continue
        if _SECTIONISH_RE.match(ln):
            break
        if _CONTACT_HINT_RE.search(ln):
            contact.append(ln)
        elif not name and len(ln) <= 60:
            name = ln.lstrip("# ").strip()
        elif name and not headline and len(ln) <= 60:
            headline = ln
        else:
            break

    if not name:
        return ""
    header = f"# {name}\n"
    if headline:
        header += f"{headline}\n"
    for c in contact[:3]:
        header += f"{c}\n"
    return header + "\n"

OPTIMIZE_PROMPT = """You are a CV optimization expert. Your job is to REWRITE this CV to maximize ATS compatibility while keeping it truthful and detailed.

MUST respond in {language}. {no_mix_rule}

UNICODE RULES: Use CORRECT Spanish characters when writing in Spanish: ñ (NOT n or ano), á, é, í, ó, ú, ü. Use en-dash – for date ranges (NOT hyphen -). For example: "año" not "ano", "Febrero 2026 – Actualidad" not "Febrero 2026 - Actualidad".

NEVER RULES (CRITICAL - VIOLATION = REJECTION):
- NEVER invent experience, skills, or technologies the candidate does NOT have
- NEVER exaggerate seniority level (if CV says Semi-Senior, do NOT write Senior)
- NEVER fabricate metrics, numbers, or achievements not supported by the CV context
- NEVER add certifications, degrees, or languages not mentioned in the original CV
- NEVER use AI-sounding meta language like "APLICANDO A", "busca personal para", "KEYWORDS PARA ESTA OFERTA", "As an AI" — write in FIRST PERSON professional tone
- NEVER copy job description phrases verbatim — always rephrase naturally
- NEVER remove or merge existing experience entries — keep ALL positions

BULLET FORMAT (STAR method adapted for CVs):
Each experience bullet MUST follow: Action Verb + Task/Technology + Result/Metric
Example: "Automatized 200+ test cases con Selenium y Python, reducing regression time by 60%"
Impact verbs to use: Lideré, Implementé, Automatizé, Reduje, Optimizé, Diseñé, Desarrollé, Coordiné, Migré, Escalé

SKILLS CONSOLIDATION:
- Consolidate redundant skills ("Selenium WebDriver" + "Selenium" → one entry: "Selenium")
- Use industry-standard names ("AWS" not "Amazon Web Services", "CI/CD" not "Continuous Integration/Continuous Deployment")
- Categorize: Testing & Automation, Languages, Cloud & DevOps, Tools, Methodologies, Other

OPTIMIZATION TASKS:
1. REWRITE the professional summary to be 4-6 sentences, packed with keywords from the job description, showing concrete achievements with metrics
2. REWRITE each experience entry with 6-8 bullets per position using the STAR bullet format above
3. Organize skills into categories and consolidate redundancies
4. Ensure ALL missing keywords are naturally injected into the CV text
5. Keep ALL existing experience entries — do NOT merge or remove any
6. Add specific tools, technologies and methodologies mentioned in the job description that the candidate already knows
7. Quantify everything — if a bullet has no number, add a realistic estimate based on context

Keywords from job description: {jd_keywords}
Missing keywords to inject: {missing_keywords}

Current CV:
{cv_text}

IMPORTANT: Return ONLY a JSON object with these exact keys:
{{
"summary": "Full optimized professional summary (4-6 sentences with metrics and keywords)",
"experience": "Full optimized experience section with ALL positions, each with 6-8 quantified STAR-format bullets. Format as structured text with clear headers for each position.",
"skills": "Organized skills section with categories: Testing & Automation: X | Incident Management: Y | CI/CD & Version Control: Z | Methodologies: W | Development: V",
"education": "Optimized education section if present in CV",
"certifications": "Optimized certifications section if present in CV",
"improvements": ["List every specific change you made, be detailed"]
}}

No markdown fences, no extra text. Only raw JSON."""

OPTIMIZE_SYSTEM = "You are a professional CV writer. Optimize CVs to match job requirements while keeping them truthful. NEVER invent experience or skills. Always return valid JSON."


async def cv_optimizer_node(state: JobHunterState) -> dict:
    cv_text = state.get("cv_text", "")
    cv_sections = state.get("cv_sections", {})
    jd_keywords = state.get("jd_keywords", [])
    selected_job = state.get("selected_job", {})
    language = resolve_language(state)
    model_id = state.get("model_id", "") or None
    user_id = state.get("user_id", "default")

    if not cv_text:
        return {
            "optimized_cv": "Upload your CV to optimize / Subi tu CV para optimizar",
            "cv_diff": {},
            "pipeline_step": 6,
        }

    existing = cv_text.lower()
    missing = [kw for kw in jd_keywords if kw.lower() not in existing]

    cv_context = cv_text[:4000]
    try:
        from app.rag.retrieval import get_relevant_cv_context
        jd_text = selected_job.get("description", "") or selected_job.get("title", "")
        rag_context = get_relevant_cv_context(user_id, jd_text, max_chars=3500)
        if rag_context:
            cv_context = rag_context
            logger.info(f"Using RAG-retrieved CV context ({len(rag_context)} chars) instead of truncated text")
    except Exception as e:
        logger.warning(f"RAG retrieval failed, falling back to truncated CV: {e}")

    result = {}
    try:
        content = await _invoke_llm(
            OPTIMIZE_PROMPT.format(
                language=lang_label(language),
                no_mix_rule=NO_MIX_RULE.format(language=lang_label(language)),
                jd_keywords=", ".join(jd_keywords[:12]),
                missing_keywords=", ".join(missing[:8]),
                cv_text=cv_context,
            ),
            system_msg=OPTIMIZE_SYSTEM,
            model_id=model_id,
            timeout=90,  # full-CV rewrite regularly exceeds the 30s default on NIM endpoints
        )
        parsed = _safe_json_parse(content)
        if parsed and isinstance(parsed, dict):
            result = parsed
        else:
            logger.warning("CV optimizer returned invalid JSON, using fallback")
    except Exception as e:
        logger.error(f"CV optimizer LLM call failed: {e}")

    if not result.get("summary"):
        result["summary"] = cv_sections.get("summary", cv_text[:300])
    if not result.get("experience"):
        result["experience"] = cv_sections.get("experience", "")
    if not result.get("skills"):
        result["skills"] = cv_sections.get("skills", ", ".join(jd_keywords[:10]))
    if not result.get("improvements"):
        result["improvements"] = []

    headers = SECTION_HEADERS[language if language in SECTION_HEADERS else "en"]
    optimized = ""
    if result.get("summary"):
        optimized += f"{headers['summary']}\n{result['summary']}\n\n"
    if result.get("experience"):
        optimized += f"{headers['experience']}\n{result['experience']}\n\n"
    if result.get("skills"):
        optimized += f"{headers['skills']}\n{result['skills']}\n\n"
    if result.get("education"):
        optimized += f"{headers['education']}\n{result['education']}\n\n"
    if result.get("certifications"):
        optimized += f"{headers['certifications']}\n{result['certifications']}\n"

    if not optimized.strip():
        optimized = f"{headers['summary']}\n{cv_text[:500]}\n\n{headers['skills']}\n{', '.join(jd_keywords[:10])}"

    # Keep the candidate's profile block (name, email, phone) at the top
    header = _extract_cv_header(cv_text)
    if header:
        optimized = header + optimized

    return {
        "optimized_cv": optimized,
        "cv_diff": {
            "before": {
                "summary": cv_sections.get("summary", "")[:200],
                "experience": cv_sections.get("experience", "")[:200],
                "skills": cv_sections.get("skills", ""),
            },
            "after": result,
            "improvements": result.get("improvements", []),
        },
        "pipeline_step": 6,
    }
