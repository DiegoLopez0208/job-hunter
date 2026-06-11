import logging

from app.agents.state import JobHunterState
from app.agents.llm_utils import _invoke_llm, _safe_json_parse
from app.agents.lang import resolve_language, lang_label, NO_MIX_RULE

logger = logging.getLogger(__name__)

INTERVIEW_PROMPT = """Generate {num} detailed interview questions with comprehensive model answers for a {role} position at {company}.

Job description: {jd_text}
Candidate background: {cv_text}

MUST write all questions and answers in {language}. {no_mix_rule}
UNICODE: Use correct Spanish characters when relevant: ñ (not n), á, é, í, ó, ú.

NEVER RULES:
- NEVER generate generic questions like "Tell me about yourself" or "What are your strengths?"
- NEVER include AI meta-language in answers
- NEVER invent experience the candidate doesn't have — base answers on the CV provided
- NEVER give one-sentence answers — every answer must be 4-6 sentences with specifics

Return a JSON array with this exact format:
[
  {{"category": "technical", "question": "Specific, detailed question about a technology or skill from the JD — must reference a concrete tool, framework, or methodology", "model_answer": "Comprehensive 4-6 sentence answer that demonstrates deep knowledge, references specific tools/technologies from the CV, includes a concrete example or metric, and shows impact. Use STAR format where applicable."}},
  {{"category": "behavioral", "question": "STAR-method behavioral question relevant to the role — must reference a specific scenario type from the JD", "model_answer": "Detailed STAR-format answer: Situation (context from CV), Task (what needed to be done), Action (specific steps taken with tools/technologies), Result (quantified outcome with metrics). 4-6 sentences."}},
  {{"category": "culture_fit", "question": "Question about work style, collaboration, or company values alignment — must reference something specific about the role/company", "model_answer": "Thoughtful 3-5 sentence answer showing cultural awareness, collaboration skills, and genuine interest. Include specific examples of teamwork or adaptation from the CV."}}
]

Mix of categories: roughly 40% technical, 30% behavioral, 30% culture_fit.
Questions must be SPECIFIC to this role and company, not generic.
Model answers must be DETAILED (4-6 sentences) with specific examples, tools, and metrics from the candidate's CV.

IMPORTANT: Return ONLY the JSON array. No markdown fences, no extra text."""

INTERVIEW_SYSTEM = "You are an interview preparation expert. Generate realistic, specific interview questions tailored to the candidate's CV and the job. NEVER invent qualifications. Always return valid JSON arrays."


def _fallback_questions(role: str, lang: str = "en") -> list[dict]:
    if lang == "es":
        return [
            {"category": "technical", "question": f"¿Cuáles son las habilidades técnicas clave para un {role}?", "model_answer": "Tengo experiencia práctica con las tecnologías principales del puesto y entregué proyectos a escala usándolas."},
            {"category": "behavioral", "question": "Contame sobre un problema técnico desafiante que hayas resuelto recientemente.", "model_answer": "Identifiqué un cuello de botella crítico en nuestro pipeline, propuse una optimización y reduje el tiempo de procesamiento un 40%."},
            {"category": "culture_fit", "question": f"¿Por qué te interesa esta posición de {role}?", "model_answer": "El rol se alinea con mis objetivos de carrera y me entusiasma la misión y el impacto de la empresa."},
            {"category": "technical", "question": f"¿Cómo encarás el testing y el aseguramiento de calidad como {role}?", "model_answer": "Sigo prácticas de TDD, escribo suites de prueba completas e implemento pipelines de CI/CD para validación automatizada."},
            {"category": "behavioral", "question": "Contame de una vez que tuviste que aprender una tecnología nueva rápido.", "model_answer": "Cuando el equipo adoptó un framework nuevo, dediqué tiempo enfocado a estudiarlo, armé una prueba de concepto y después acompañé al resto del equipo."},
        ]
    return [
        {"category": "technical", "question": f"What are the key technical skills required for a {role}?", "model_answer": "I have hands-on experience with the core technologies and have delivered projects at scale using them."},
        {"category": "behavioral", "question": "Describe a challenging technical problem you solved recently.", "model_answer": "I identified a critical bottleneck in our pipeline, proposed an optimization, and reduced processing time by 40%."},
        {"category": "culture_fit", "question": f"Why are you interested in this {role} position?", "model_answer": "The role aligns with my career goals and I am excited about the company's mission and impact."},
        {"category": "technical", "question": f"How do you approach testing and quality assurance as a {role}?", "model_answer": "I follow TDD practices, write comprehensive test suites, and implement CI/CD pipelines for automated validation."},
        {"category": "behavioral", "question": "Tell me about a time you had to learn a new technology quickly.", "model_answer": "When our team adopted a new framework, I dedicated focused time to study it, built a proof of concept, and then mentored the team."},
    ]


async def interview_prep_node(state: JobHunterState) -> dict:
    selected_job = state.get("selected_job", {})
    cv_text = state.get("cv_text", "") or state.get("optimized_cv", "")
    jd_text = state.get("jd_text", "")
    num = state.get("num_questions", 5) or 5
    role = selected_job.get("title", "the position")
    company = selected_job.get("company", "the company")
    model_id = state.get("model_id", "") or None
    lang = resolve_language(state)

    questions = []

    try:
        content = await _invoke_llm(
            INTERVIEW_PROMPT.format(
                num=num,
                role=role,
                company=company,
                language=lang_label(lang),
                no_mix_rule=NO_MIX_RULE.format(language=lang_label(lang)),
                jd_text=jd_text[:1500],
                cv_text=cv_text[:800] if cv_text else "QA, CI/CD, Python, Automation",
            ),
            system_msg=INTERVIEW_SYSTEM,
            model_id=model_id,
        )
        result = _safe_json_parse(content)

        if isinstance(result, list):
            questions = result
        elif isinstance(result, dict):
            if "questions" in result and isinstance(result["questions"], list):
                questions = result["questions"]
            elif "interview_questions" in result and isinstance(result["interview_questions"], list):
                questions = result["interview_questions"]

        questions = [
            q for q in questions
            if isinstance(q, dict) and "question" in q and "model_answer" in q
        ]

    except Exception as e:
        logger.error(f"Interview prep LLM call failed: {e}")

    if not questions:
        questions = _fallback_questions(role, lang)

    return {"interview_questions": questions[:num], "pipeline_step": 7}
