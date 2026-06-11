import logging

from app.agents.state import JobHunterState
from app.agents.llm_utils import _invoke_llm
from app.agents.lang import resolve_language, lang_label, NO_MIX_RULE

logger = logging.getLogger(__name__)

COVER_LETTER_PROMPT = """Write a DETAILED, COMPELLING professional cover letter.

REQUIREMENTS:
- MUST write in {language}. {no_mix_rule}
- 3-4 paragraphs, 300-400 words total
- Do NOT use JSON or markdown formatting, just plain text paragraphs
- Use CORRECT Spanish characters when writing in Spanish: ñ (NOT n or ano), á, é, í, ó, ú, ü. Use en-dash – for date ranges.

NEVER RULES (CRITICAL):
- NEVER use AI meta-language: "As an AI", "I am writing to apply for the position of...", "busco personal para", "APLICANDO A"
- NEVER copy job description text verbatim — always rephrase naturally
- NEVER invent skills, achievements, or experience not supported by the CV
- NEVER use generic filler phrases: "I am a hard worker", "team player", "detail-oriented"
- NEVER repeat the same achievement twice

STRUCTURE:
- Opening: specific reference to the role and company, why you are excited (1 sentence about company mission/product)
- Body paragraph 1: Your most relevant achievements with SPECIFIC metrics and tools (STAR format: Situation → Task → Action → Result)
- Body paragraph 2: How your background directly addresses the job requirements — mention specific technologies and projects from your CV
- Closing: Express enthusiasm, mention you would like to discuss further, professional sign-off

Job: {role} at {company}
Key requirements from job description: {jd_text}
Candidate's specific highlights (use these EXACTLY): {cv_highlights}

Write the cover letter:"""

COVER_SYSTEM = "You are a professional cover letter writer. Write compelling, concise cover letters. NEVER invent qualifications. Return ONLY plain text, never JSON or markdown."


async def cover_letter_node(state: JobHunterState) -> dict:
    selected_job = state.get("selected_job", {})
    cv_text = state.get("cv_text", "") or state.get("optimized_cv", "")
    jd_text = state.get("jd_text", "")
    lang = resolve_language(state)
    company = selected_job.get("company", "the company")
    role = selected_job.get("title", "the position")
    cv_highlights = cv_text[:1200] if cv_text else "Python, CI/CD, Automation, Testing"
    model_id = state.get("model_id", "") or None

    letter = ""
    try:
        letter = await _invoke_llm(
            COVER_LETTER_PROMPT.format(
                language=lang_label(lang),
                no_mix_rule=NO_MIX_RULE.format(language=lang_label(lang)),
                role=role,
                company=company,
                jd_text=jd_text[:1000],
                cv_highlights=cv_highlights,
            ),
            system_msg=COVER_SYSTEM,
            model_id=model_id,
        )
    except Exception as e:
        logger.error(f"Cover letter generation failed: {e}")

    if not letter or not letter.strip():
        if lang == "es":
            letter = (
                f"Estimado equipo de selección:\n\n"
                f"Me dirijo a ustedes para expresar mi interés en la posición de {role} en {company}. "
                f"Mi experiencia con las tecnologías requeridas y mi historial de resultados concretos "
                f"me permitirían aportar valor a su equipo desde el primer día.\n\n"
                f"Quedo a disposición para conversar sobre cómo mi perfil se alinea con sus necesidades.\n\n"
                f"Saludos cordiales"
            )
        else:
            letter = (
                f"Dear Hiring Manager,\n\n"
                f"I am writing to express my interest in the {role} position at {company}. "
                f"With my background in the required technologies and proven track record of delivering results, "
                f"I am confident I would be a strong addition to your team.\n\n"
                f"I look forward to discussing how my skills align with your needs.\n\n"
                f"Best regards"
            )

    return {"cover_letter": letter, "pipeline_step": 7}
