"""Single source of truth for the pipeline output language.

Every content-generating node must call resolve_language(state) so the whole
run (optimized CV, cover letter, interview prep, skill gap, coaching, ATS
messages) comes out in ONE language. The CV's language wins on auto-detect:
the artifacts describe the candidate, so they follow the candidate's document
— not the job posting's language.
"""

import re

_ES_HINTS = {
    "el", "la", "los", "las", "de", "en", "con", "por", "para", "del", "que",
    "un", "una", "experiencia", "habilidades", "educación", "educacion",
    "desarrollo", "pruebas", "laboral", "conocimientos", "años", "anos",
    "idiomas", "resumen", "certificaciones", "actualidad",
}
_EN_HINTS = {
    "the", "and", "for", "with", "you", "will", "have", "must", "years",
    "experience", "knowledge", "required", "skills", "team", "working",
    "ability", "summary", "education", "present", "professional",
}

_ACCENTS_RE = re.compile(r"[áéíóúñÁÉÍÓÚÑ¿¡]")


def detect_lang(text: str) -> str:
    """Best-effort es/en detection for CV or JD text."""
    if not text:
        return "en"
    if len(_ACCENTS_RE.findall(text)) >= 5:
        return "es"
    words = set(text.lower().split())
    return "es" if len(words & _ES_HINTS) > len(words & _EN_HINTS) else "en"


def resolve_language(state: dict) -> str:
    """Explicit user setting wins; otherwise the CV's language; then the JD's."""
    explicit = (state.get("language") or "").strip().lower()
    if explicit in ("es", "en"):
        return explicit
    cv_text = state.get("cv_text", "")
    if cv_text:
        return detect_lang(cv_text)
    return state.get("selected_job", {}).get("language") or "en"


def lang_label(lang: str) -> str:
    """Unambiguous language name for LLM prompts."""
    return "Spanish (español)" if lang == "es" else "English"


# Reusable prompt clause that stops language mixing
NO_MIX_RULE = (
    "LANGUAGE RULE (CRITICAL): write EVERYTHING in {language} — every header, "
    "label, category name, and sentence. NEVER mix languages in the output. "
    "Only proper nouns, company names, and technology names (Python, Scrum, "
    "CI/CD) stay as-is."
)
