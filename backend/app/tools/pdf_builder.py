"""Professional PDF rendering for CVs and cover letters.

Two-pass renderer: first parse the (markdown or plain) CV text into logical
items — header, section titles, job titles, company lines, dates, bullets
with wrapped continuations — then lay them out with consistent styling.
Full Unicode via DejaVu fonts.
"""

import re

from fpdf import FPDF

FONT_DIR = "/usr/share/fonts/TTF"

ACCENT = (217, 119, 6)      # amber-600, prints well on white
DARK = (17, 24, 39)
GRAY = (107, 114, 128)
LIGHT_GRAY = (156, 163, 175)
RULE_GRAY = (229, 231, 235)

_BULLET_RE = re.compile(r"^[•\-\*▸▪‣o]\s+")
_CONTACT_HINT_RE = re.compile(r"@|\+\d|linkedin\.com|github\.com|\bwww\.|\s\|\s")
_SINGLE_STAR_RE = re.compile(r"(?<!\*)\*(?!\*)([^*\n]+?)\*(?!\*)")
_DATE_HINT_RE = re.compile(
    r"\b(19|20)\d{2}\b|actualidad|presente|present|current|"
    r"enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre|"
    r"january|february|march|april|may|june|july|august|september|october|november|december|"
    r"\d+\s*(meses|mes|años|año|anos|ano|months|month|years|year)",
    re.IGNORECASE,
)

_SECTION_KEYWORDS = {
    "summary": ["resumen", "summary", "perfil", "profile", "objetivo", "about"],
    "experience": ["experiencia", "experience", "laboral", "employment", "work history", "trayectoria"],
    "education": ["educaci", "education", "formaci", "academic", "estudios"],
    "skills": ["habilidad", "skill", "tecnolog", "competenc", "stack", "herramientas", "tools"],
    "certs": ["certificacion", "certification", "certificados", "licencias", "cursos"],
    "languages": ["idioma", "language"],
}


def _clean_inline(text: str) -> str:
    """Normalize LLM markdown to what fpdf2's markdown mode understands."""
    text = text.replace("```", "")
    text = _SINGLE_STAR_RE.sub(r"__\1__", text)
    return text.strip()


# ─── Spanish accent restoration ─────────────────────────────────────────────
# Many source PDFs lose accents on text extraction ("ano" instead of "año").
# Restore them for clearly-Spanish documents only.

_ES_MARKERS = (
    "experiencia", "educacion", "educación", "habilidades", "desarrollo",
    "laboral", "conocimientos", "pruebas", "certificaciones", "idiomas",
    "resumen", "empresa", "equipo", "puesto",
)

# lowercase word -> accented form. Words that overlap with common English
# tech terms ("Computer Vision", "Version Control") only fix the lowercase form.
_WORD_FIXES = {
    "ano": "año", "anos": "años", "mas": "más",
    "agil": "ágil", "agiles": "ágiles",
    "tecnica": "técnica", "tecnicas": "técnicas", "tecnico": "técnico", "tecnicos": "técnicos",
    "practica": "práctica", "practicas": "prácticas", "practico": "práctico",
    "metodologia": "metodología", "metodologias": "metodologías",
    "tecnologia": "tecnología", "tecnologias": "tecnologías",
    "analisis": "análisis", "ingenieria": "ingeniería",
    "gestion": "gestión", "revision": "revisión", "comprension": "comprensión",
    "sesion": "sesión", "decision": "decisión", "dimension": "dimensión",
    "diseno": "diseño", "disenos": "diseños", "disenar": "diseñar",
    "disenada": "diseñada", "disenado": "diseñado", "disenadas": "diseñadas", "disenados": "diseñados",
    "espanol": "español", "ensenanza": "enseñanza", "interes": "interés",
    "titulo": "título", "titulos": "títulos", "codigo": "código", "codigos": "códigos",
    "basico": "básico", "basica": "básica", "basicos": "básicos", "basicas": "básicas",
    "logica": "lógica", "numero": "número", "numeros": "números",
    "rapido": "rápido", "rapida": "rápida", "ultimo": "último", "ultima": "última",
    "area": "área", "areas": "áreas", "linea": "línea", "lineas": "líneas",
    "pagina": "página", "paginas": "páginas",
    "informatica": "informática", "informatico": "informático",
    "electronica": "electrónica", "electronico": "electrónico",
    "tambien": "también", "ingles": "inglés", "frances": "francés", "portugues": "portugués",
}
_LOWERCASE_ONLY = {"vision", "version", "mision"}
_LOWERCASE_FIXES = {"vision": "visión", "version": "versión", "mision": "misión"}

_FIX_WORD_RE = re.compile(
    r"\b(" + "|".join(sorted(set(_WORD_FIXES) | set(_LOWERCASE_FIXES), key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)
# Singular Spanish -cion words always take the accent (plural -ciones doesn't).
# English has no -cion endings, so this rule is safe.
_CION_RE = re.compile(r"\b([A-Za-zÁÉÍÓÚÑáéíóúñ]{2,}?)(cion|CION)\b")


def _match_case(original: str, replacement: str) -> str:
    if original.isupper():
        return replacement.upper()
    if original[0].isupper():
        return replacement[0].upper() + replacement[1:]
    return replacement


def fix_spanish_accents(text: str) -> str:
    lower = text.lower()
    if sum(1 for w in _ES_MARKERS if w in lower) < 3:
        return text

    def _word(m: re.Match) -> str:
        w = m.group(0)
        lw = w.lower()
        if lw in _LOWERCASE_ONLY:
            return _LOWERCASE_FIXES[lw] if w == lw else w
        return _match_case(w, _WORD_FIXES[lw])

    text = _FIX_WORD_RE.sub(_word, text)
    text = _CION_RE.sub(lambda m: m.group(1) + ("CIÓN" if m.group(2) == "CION" else "ción"), text)
    return text


def _strip_md(text: str) -> str:
    return text.replace("**", "").replace("__", "").strip()


def _section_kind(title: str) -> str:
    t = title.lower()
    for kind, words in _SECTION_KEYWORDS.items():
        if any(w in t for w in words):
            return kind
    return "other"


def _is_section_line(line: str) -> bool:
    if line.startswith("## "):
        return True
    bare = _strip_md(line)
    return bare.isupper() and 3 < len(bare) < 60 and not _BULLET_RE.match(bare)


def _is_date_line(line: str) -> bool:
    return len(line) < 75 and bool(_DATE_HINT_RE.search(line)) and not _BULLET_RE.match(line)


# ─── Parsing ────────────────────────────────────────────────────────────────

def _parse(text: str):
    """Return (header, items).

    header: {"name": str|None, "role": str|None, "contact": [str]}
    items: list of (kind, payload) where kind in
        section | title | company | date | bullet | body | skillcat | gap
    """
    raw_lines = [ln.rstrip() for ln in text.strip().split("\n")]

    header = {"name": None, "role": None, "contact": []}
    i = 0

    # Name: "# Name" or a short first line that isn't a section/contact line
    if raw_lines:
        first = raw_lines[0].strip()
        if first.startswith("# "):
            header["name"] = _strip_md(first[2:])
            i = 1
        elif (
            0 < len(first) <= 45
            and not _is_section_line(first)
            and not _CONTACT_HINT_RE.search(first)
            and not _BULLET_RE.match(first)
        ):
            header["name"] = _strip_md(first)
            i = 1

    if header["name"]:
        # Optional role subtitle, then contact lines
        while i < len(raw_lines):
            ln = raw_lines[i].strip()
            if not ln:
                i += 1
                continue
            if _CONTACT_HINT_RE.search(ln) and not _is_section_line(ln):
                header["contact"].append(_strip_md(ln))
                i += 1
            elif (
                header["role"] is None
                and not header["contact"]
                and len(ln) <= 60
                and not _is_section_line(ln)
                and not _BULLET_RE.match(ln)
            ):
                header["role"] = _strip_md(ln)
                i += 1
            else:
                break

    items: list[tuple[str, str]] = []
    section_kind = "other"
    prev_blank = True
    entry_open = False  # inside an experience/education entry (saw a title)

    for ln in raw_lines[i:]:
        stripped = ln.strip()
        if not stripped:
            prev_blank = True
            entry_open = False
            if items and items[-1][0] != "gap":
                items.append(("gap", ""))
            continue

        if stripped.startswith("# "):
            prev_blank = False
            continue

        if _is_section_line(stripped):
            title = _strip_md(stripped[3:] if stripped.startswith("## ") else stripped)
            section_kind = _section_kind(title)
            items.append(("section", title))
            prev_blank = False
            entry_open = False
            continue

        if stripped.startswith("### "):
            items.append(("title", _strip_md(stripped[4:])))
            prev_blank = False
            entry_open = True
            continue

        if _BULLET_RE.match(stripped):
            items.append(("bullet", _BULLET_RE.sub("", stripped)))
            prev_blank = False
            continue

        # Wrapped continuation of the previous bullet/body (no blank line between)
        if not prev_blank and items and items[-1][0] in ("bullet", "body") and not _is_date_line(stripped):
            kind, payload = items[-1]
            items[-1] = (kind, payload + " " + stripped)
            continue

        if _is_date_line(stripped) and section_kind in ("experience", "education", "other"):
            items.append(("date", _strip_md(stripped)))
            prev_blank = False
            continue

        # "Category: a | b | c" lines (skills and similar)
        m = re.match(r"^([^:•]{3,45}):\s+(.+)$", stripped)
        if m and section_kind in ("skills", "languages", "other") and not _CONTACT_HINT_RE.search(m.group(1)):
            items.append(("skillcat", stripped))
            prev_blank = False
            continue

        if section_kind in ("experience", "education"):
            full_bold = stripped.startswith("**") and stripped.endswith("**")
            if not entry_open or full_bold:
                items.append(("title", _strip_md(stripped)))
                entry_open = True
            else:
                items.append(("company", _strip_md(stripped)))
            prev_blank = False
            continue

        items.append(("body", stripped))
        prev_blank = False

    return header, items


# ─── Rendering ──────────────────────────────────────────────────────────────

class _DocPDF(FPDF):
    def __init__(self, margin: float = 16):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=margin)
        self.set_margins(margin, margin, margin)
        self.add_font("Deja", "", f"{FONT_DIR}/DejaVuSans.ttf")
        self.add_font("Deja", "B", f"{FONT_DIR}/DejaVuSans-Bold.ttf")
        self.add_font("Deja", "I", f"{FONT_DIR}/DejaVuSans-Oblique.ttf")
        self.add_page()

    @property
    def usable_w(self) -> float:
        return self.w - self.l_margin - self.r_margin

    def section_header(self, title: str):
        self.ln(3)
        self.set_font("Deja", "B", 10.5)
        self.set_text_color(*ACCENT)
        self.cell(self.usable_w, 5.5, title.upper(), new_x="LMARGIN", new_y="NEXT")
        y = self.get_y() + 0.6
        # Two-tone rule: short accent bar + light gray remainder
        self.set_line_width(0.7)
        self.set_draw_color(*ACCENT)
        self.line(self.l_margin, y, self.l_margin + 11, y)
        self.set_line_width(0.25)
        self.set_draw_color(*RULE_GRAY)
        self.line(self.l_margin + 11, y, self.l_margin + self.usable_w, y)
        self.ln(3.2)
        self.set_text_color(*DARK)

    def entry_title(self, text: str):
        self.ln(0.8)
        self.set_font("Deja", "B", 10.3)
        self.set_text_color(*DARK)
        self.set_x(self.l_margin)
        self.multi_cell(self.usable_w, 5, _clean_inline(text), markdown=True, new_x="LMARGIN", new_y="NEXT")

    def company_line(self, text: str):
        self.set_font("Deja", "", 9)
        self.set_text_color(*GRAY)
        self.set_x(self.l_margin)
        self.multi_cell(self.usable_w, 4.4, text, new_x="LMARGIN", new_y="NEXT")

    def date_line(self, text: str):
        self.set_font("Deja", "I", 8.3)
        self.set_text_color(*LIGHT_GRAY)
        self.set_x(self.l_margin)
        self.multi_cell(self.usable_w, 4.2, text, new_x="LMARGIN", new_y="NEXT")
        self.ln(0.6)

    def bullet(self, text: str):
        self.set_font("Deja", "", 9.3)
        self.set_text_color(*DARK)
        x0 = self.l_margin + 2.5
        self.set_x(x0)
        self.set_text_color(*ACCENT)
        self.cell(3.8, 4.7, "•")
        self.set_text_color(*DARK)
        self.multi_cell(self.usable_w - (self.get_x() - self.l_margin), 4.7, _clean_inline(text), markdown=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(0.7)

    def body(self, text: str, size: float = 9.4, lh: float = 4.8, align: str = "J"):
        self.set_font("Deja", "", size)
        self.set_text_color(*DARK)
        self.set_x(self.l_margin)
        self.multi_cell(self.usable_w, lh, _clean_inline(text), markdown=True, align=align, new_x="LMARGIN", new_y="NEXT")
        self.ln(0.5)

    def skillcat(self, text: str):
        cat, _, rest = text.partition(":")
        self.set_font("Deja", "B", 9.3)
        self.set_text_color(*DARK)
        cat_label = _strip_md(cat) + ":  "
        cat_w = self.get_string_width(cat_label) + 1
        self.set_x(self.l_margin + 1)
        self.cell(cat_w, 4.8, cat_label)
        self.set_font("Deja", "", 9.3)
        self.multi_cell(self.usable_w - (self.get_x() - self.l_margin), 4.8, _strip_md(rest), new_x="LMARGIN", new_y="NEXT")
        self.ln(0.8)


def build_cv_pdf(text: str, banner: str | None = None, summary_block: str | None = None) -> bytes:
    """Render CV text (markdown or plain) into a styled, ATS-friendly PDF."""
    pdf = _DocPDF()
    header, items = _parse(fix_spanish_accents(text))

    if banner:
        pdf.set_font("Deja", "B", 9)
        pdf.set_text_color(*ACCENT)
        pdf.cell(pdf.usable_w, 5, banner, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2.5)

    if header["name"]:
        pdf.set_font("Deja", "B", 21)
        pdf.set_text_color(*DARK)
        pdf.cell(pdf.usable_w, 9.5, header["name"][:70], new_x="LMARGIN", new_y="NEXT", align="C")
        if header["role"]:
            pdf.set_font("Deja", "B", 11)
            pdf.set_text_color(*ACCENT)
            pdf.cell(pdf.usable_w, 6, header["role"][:80], new_x="LMARGIN", new_y="NEXT", align="C")
        if header["contact"]:
            pdf.set_font("Deja", "", 8.4)
            pdf.set_text_color(*GRAY)
            for c in header["contact"]:
                pdf.cell(pdf.usable_w, 4.4, c, new_x="LMARGIN", new_y="NEXT", align="C")
        pdf.ln(2)
        pdf.set_draw_color(*ACCENT)
        pdf.set_line_width(0.6)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.l_margin + pdf.usable_w, pdf.get_y())
        pdf.ln(2.5)

    if summary_block:
        pdf.ln(1)
        pdf.set_fill_color(255, 247, 237)
        pdf.set_font("Deja", "", 9.4)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(pdf.usable_w, 5, _clean_inline(summary_block), fill=True, markdown=True)
        pdf.ln(2)

    for kind, payload in items:
        if kind == "section":
            pdf.section_header(payload)
        elif kind == "title":
            pdf.entry_title(payload)
        elif kind == "company":
            pdf.company_line(payload)
        elif kind == "date":
            pdf.date_line(payload)
        elif kind == "bullet":
            pdf.bullet(payload)
        elif kind == "skillcat":
            pdf.skillcat(payload)
        elif kind == "gap":
            pdf.ln(1.0)
        else:
            pdf.body(payload)

    return bytes(pdf.output())


def build_letter_pdf(text: str) -> bytes:
    """Render a cover letter: generous margins, justified paragraphs."""
    pdf = _DocPDF(margin=24)
    text = fix_spanish_accents(text)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]

    for idx, para in enumerate(paragraphs):
        single = para.replace("\n", " ").strip()
        # Short blocks (greeting, sign-off + name) keep their own line breaks
        if len(single) < 80:
            pdf.set_font("Deja", "", 10.5)
            pdf.set_text_color(*DARK)
            for ln in para.split("\n"):
                pdf.multi_cell(pdf.usable_w, 5.8, _clean_inline(ln), markdown=True)
        else:
            pdf.set_font("Deja", "", 10.5)
            pdf.set_text_color(*DARK)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.usable_w, 5.8, _clean_inline(single), markdown=True, align="J")
        if idx < len(paragraphs) - 1:
            pdf.ln(4)

    return bytes(pdf.output())
