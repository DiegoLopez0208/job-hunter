import io
import logging

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.agents.llm_utils import _invoke_llm, _safe_json_parse
from app.tools import pdf_renderer

logger = logging.getLogger(__name__)

DEJAVU = "/usr/share/fonts/TTF/DejaVuSans.ttf"
DEJAVU_BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

router = APIRouter()


class CVGenerateRequest(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    role: str = ""
    years: str = ""
    skills: str = ""
    education: str = ""
    languages: str = ""
    experience: str = ""
    certifications: str = ""
    model_id: str = None


class CVGenerateResponse(BaseModel):
    cv_data: dict


CV_GENERATE_PROMPT = """You are generating a COMPLETE, DETAILED, ATS-OPTIMIZED CV for this person. This must look like a real professional CV, not a skeleton.

PERSON INFORMATION:
- Name: {name}
- Email: {email}
- Phone: {phone}
- Location: {location}
- LinkedIn: {linkedin}
- Target role: {role}
- Years of experience: {years}
- Skills: {skills}
- Education: {education}
- Languages: {languages}
- Experience notes: {experience}
- Certifications: {certifications}

Return a JSON object with these EXACT keys and structure:
{{
  "name": "Full Name",
  "contact": {{
    "email": "email",
    "phone": "phone",
    "location": "City, Country",
    "linkedin": "linkedin URL"
  }},
  "summary": "A RICH, DETAILED professional summary of 4-6 sentences. Include: years of experience, key industries, primary technical expertise, standout achievements with metrics, methodologies used, and what makes this candidate unique. Pack it with ATS keywords relevant to the target role.",
  "experience": [
    {{
      "title": "Exact Job Title",
      "company": "Company Name",
      "location": "City, Country",
      "dates": "Month Year - Month Year (X months/years)",
      "bullets": [
        "STRONG action verb + specific task + tool/technology + quantified result (e.g. Automated regression suite with Python Tavern covering 15+ cases per endpoint, reducing execution time by 30%)",
        "6-8 bullets per position, each with metrics",
        "Include specific tools, frameworks, and technologies used",
        "Show progression and impact, not just responsibilities"
      ]
    }}
  ],
  "education": [
    {{
      "degree": "Full Degree Name",
      "school": "Institution Name",
      "year": "Start Year - End Year or Expected",
      "details": "Relevant coursework, honors, GPA if notable, projects, thesis"
    }}
  ],
  "skills": {{
    "testing_automation": ["Tool1", "Tool2", "Tool3"],
    "incident_management": ["Tool1", "Tool2"],
    "cicd_version_control": ["Tool1", "Tool2"],
    "methodologies": ["Methodology1", "Methodology2"],
    "development": ["Lang1", "Framework1", "DB1"],
    "other": ["Skill1", "Skill2"]
  }},
  "languages": ["Spanish (Native)", "English (Professional Working)", "Portuguese (Elementary)"],
  "certifications": ["Full Certification Name - Issuer", "Full Certification Name - Issuer"]
}}

CRITICAL RULES:
1. EVERY experience bullet MUST start with a strong action verb: Led, Built, Automated, Reduced, Increased, Designed, Implemented, Optimized, Delivered, Managed, Coordinated, Developed, Configured, Monitored, Validated, Generated
2. EVERY experience bullet MUST include at least ONE quantifiable metric: %, $, x users, number of endpoints/integrations/tickets/defects/cases, time saved
3. Include 6-8 bullets per experience entry - this is a FULL CV, not a summary
4. Skills must be organized into CATEGORIES (not a flat list) for ATS scanning and readability
5. The summary must be 4-6 sentences long with concrete achievements and keywords
6. Education entries must include details (coursework, projects, relevant info)
7. Certifications must include the full name AND issuing organization
8. If the input is in Spanish, write the ENTIRE CV in Spanish with CORRECT Spanish characters: use ñ (NOT n or ano), á, é, í, ó, ú, ü, and use en-dash – for date ranges (NOT hyphen -). For example: "año" not "ano", "Febrero 2026 – Actualidad" not "Febrero 2026 - Actualidad"
9. Include ALL experience entries provided, do not skip or merge any
10. Each experience entry must include location field
11. Use bullet character • for experience bullets in the JSON bullets array
12. Return ONLY raw JSON, no markdown fences, no explanation text"""

CV_GENERATE_SYSTEM = "You are a professional ATS CV writer. Generate structured, keyword-rich CVs with quantified achievements. Always return valid JSON."


def _build_ats_pdf(data: dict) -> bytes:
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    w = pdf.w - 2 * pdf.l_margin
    l = pdf.l_margin

    pdf.add_font("DejaVu", "", DEJAVU)
    pdf.add_font("DejaVu", "B", DEJAVU_BOLD)

    is_spanish = data.get("language") == "es" or any(
        kw in str(data).lower() for kw in ["\u00f1", "\u00e1", "\u00e9", "\u00ed", "\u00f3", "\u00fa", "experiencia", "habilidades", "educacion"]
    )

    SECTIONS = {
        True: {"summary": "RESUMEN PROFESIONAL", "experience": "EXPERIENCIA LABORAL", "education": "EDUCACI\u00d3N", "skills": "HABILIDADES T\u00c9CNICAS", "languages": "IDIOMAS", "certifications": "CERTIFICACIONES"},
        False: {"summary": "PROFESSIONAL SUMMARY", "experience": "PROFESSIONAL EXPERIENCE", "education": "EDUCATION", "skills": "TECHNICAL SKILLS", "languages": "LANGUAGES", "certifications": "CERTIFICATIONS"},
    }
    S = SECTIONS[is_spanish]

    name = str(data.get("name", "Candidate"))[:60]
    pdf.set_font("DejaVu", "B", 20)
    pdf.cell(w, 10, name, new_x="LMARGIN", new_y="NEXT", align="C")

    contact = data.get("contact", {})
    contact_parts = []
    if contact.get("email"):
        contact_parts.append(str(contact["email"]))
    if contact.get("phone"):
        contact_parts.append(str(contact["phone"]))
    if contact.get("location"):
        contact_parts.append(str(contact["location"]))
    if contact.get("linkedin"):
        contact_parts.append(str(contact["linkedin"]))
    if contact_parts:
        pdf.set_font("DejaVu", "", 8.5)
        pdf.cell(w, 4.5, " | ".join(contact_parts), new_x="LMARGIN", new_y="NEXT", align="C")

    pdf.ln(2)
    pdf.set_draw_color(245, 158, 11)
    pdf.set_line_width(0.6)
    pdf.line(l, pdf.get_y(), l + w, pdf.get_y())
    pdf.ln(3)

    def section_header(title: str):
        pdf.ln(1.5)
        pdf.set_font("DejaVu", "B", 11)
        pdf.set_text_color(245, 158, 11)
        pdf.cell(w, 5.5, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        pdf.set_draw_color(200, 200, 200)
        pdf.set_line_width(0.15)
        pdf.line(l, pdf.get_y(), l + w, pdf.get_y())
        pdf.ln(1.5)

    def body_text(text: str, indent: float = 0):
        pdf.set_font("DejaVu", "", 9.5)
        pdf.set_x(l + indent)
        pdf.multi_cell(w - indent, 4.8, text)

    def bullet_text(text: str, indent: float = 4):
        pdf.set_font("DejaVu", "", 9.5)
        pdf.set_x(l + indent)
        pdf.multi_cell(w - indent, 4.8, "\u2022 " + text)
        pdf.ln(0.3)

    summary = data.get("summary", "")
    if summary:
        section_header(S["summary"])
        body_text(str(summary))

    experience = data.get("experience", [])
    if experience:
        section_header(S["experience"])
        for exp in experience:
            title = str(exp.get("title", ""))
            company = str(exp.get("company", ""))
            dates = str(exp.get("dates", ""))
            exp_loc = str(exp.get("location", ""))
            header_line = f"{title} | {company}" if company else title
            pdf.set_font("DejaVu", "B", 10)
            pdf.cell(w, 5, header_line[:90], new_x="LEFT", new_y="NEXT")
            pdf.set_font("DejaVu", "", 8.5)
            pdf.set_text_color(100, 100, 100)
            date_loc = dates
            if exp_loc:
                date_loc = f"{exp_loc} | {dates}" if dates else exp_loc
            pdf.cell(w, 4, date_loc, new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
            pdf.ln(0.5)
            for bullet in exp.get("bullets", []):
                bullet_text(str(bullet))
            pdf.ln(1.5)

    education = data.get("education", [])
    if education:
        section_header(S["education"])
        for edu in education:
            degree = str(edu.get("degree", ""))
            school = str(edu.get("school", ""))
            year = str(edu.get("year", ""))
            details = str(edu.get("details", ""))
            line = f"{degree} | {school}"
            if year:
                line += f" | {year}"
            pdf.set_font("DejaVu", "B", 9.5)
            pdf.cell(w, 4.5, line[:100], new_x="LMARGIN", new_y="NEXT")
            if details:
                pdf.set_font("DejaVu", "", 8.5)
                pdf.set_x(l + 4)
                pdf.multi_cell(w - 4, 4, details)
            pdf.ln(1.5)

    skills = data.get("skills", [])
    if skills:
        section_header(S["skills"])
        if isinstance(skills, list):
            body_text(", ".join(str(s) for s in skills))
        elif isinstance(skills, dict):
            for category, items in skills.items():
                cat_label = category.replace("_", " ").title()
                items_str = " | ".join(str(i) for i in items) if isinstance(items, list) else str(items)
                pdf.set_font("DejaVu", "B", 9.5)
                pdf.set_x(l + 2)
                cat_w = pdf.get_string_width(cat_label + ": ") + 2
                pdf.cell(cat_w, 4.8, cat_label + ": ", new_x="RIGHT", new_y="TOP")
                pdf.set_font("DejaVu", "", 9.5)
                pdf.multi_cell(w - (pdf.get_x() - l), 4.8, items_str)
                pdf.ln(0.5)

    languages = data.get("languages", [])
    if languages:
        section_header(S["languages"])
        body_text(" | ".join(str(lg) for lg in languages))

    certs = data.get("certifications", [])
    if certs:
        section_header(S["certifications"])
        for cert in certs:
            bullet_text(str(cert))

    return bytes(pdf.output())


async def _render_structured(data: dict) -> bytes:
    try:
        return await pdf_renderer.build_cv_pdf_from_data(data)
    except Exception as e:
        logger.warning(f"Chromium CV render failed, using fpdf fallback: {e}")
        return _build_ats_pdf(data)


@router.post("/generate", response_model=CVGenerateResponse)
async def generate_cv(request: CVGenerateRequest):
    try:
        content = await _invoke_llm(
            CV_GENERATE_PROMPT.format(
                name=request.name or "Candidate",
                email=request.email or "",
                phone=request.phone or "",
                location=request.location or "",
                linkedin=request.linkedin or "",
                role=request.role or "Professional",
                years=request.years or "5+",
                skills=request.skills or "Python, Git, Agile, CI/CD",
                education=request.education or "Bachelor's Degree",
                languages=request.languages or "English, Spanish",
                experience=request.experience or "",
                certifications=request.certifications or "",
            ),
            system_msg=CV_GENERATE_SYSTEM,
            model_id=request.model_id,
        )
        result = _safe_json_parse(content)
        if result and isinstance(result, dict):
            return CVGenerateResponse(cv_data=result)
        logger.warning("CV generate returned invalid JSON, using fallback")
    except Exception as e:
        logger.error(f"CV generation failed: {e}")

    fallback = {
        "name": request.name or "Candidate",
        "contact": {
            "email": request.email or "",
            "phone": request.phone or "",
            "location": request.location or "",
            "linkedin": request.linkedin or "",
        },
        "summary": f"Experienced {request.role or 'Professional'} with {request.years or '5+'} years of hands-on experience delivering high-quality results.",
        "experience": [
            {
                "title": request.role or "Professional",
                "company": "Company",
                "dates": f"2020 - Present",
                "bullets": [
                    "Led key initiatives resulting in measurable improvements",
                    "Collaborated with cross-functional teams to deliver projects on time",
                    "Automated critical processes reducing manual effort by 50%",
                ],
            }
        ],
        "education": [
            {
                "degree": request.education or "Bachelor's Degree",
                "school": "University",
                "year": "",
                "details": "",
            }
        ],
        "skills": (request.skills or "Python, Git, Agile, CI/CD, Docker").split(", "),
        "languages": (request.languages or "Spanish (Native), English (Professional)").split(", "),
        "certifications": [],
    }
    return CVGenerateResponse(cv_data=fallback)


@router.post("/generate-pdf")
async def generate_cv_pdf(request: CVGenerateRequest):
    try:
        content = await _invoke_llm(
            CV_GENERATE_PROMPT.format(
                name=request.name or "Candidate",
                email=request.email or "",
                phone=request.phone or "",
                location=request.location or "",
                linkedin=request.linkedin or "",
                role=request.role or "Professional",
                years=request.years or "5+",
                skills=request.skills or "Python, Git, Agile, CI/CD",
                education=request.education or "Bachelor's Degree",
                languages=request.languages or "English, Spanish",
                experience=request.experience or "",
                certifications=request.certifications or "",
            ),
            system_msg=CV_GENERATE_SYSTEM,
            model_id=request.model_id,
        )
        result = _safe_json_parse(content)
        if result and isinstance(result, dict):
            pdf_bytes = await _render_structured(result)
            return StreamingResponse(
                io.BytesIO(pdf_bytes),
                media_type="application/pdf",
                headers={"Content-Disposition": 'attachment; filename="cv_ats.pdf"'},
            )
    except Exception as e:
        logger.error(f"CV PDF generation failed: {e}")

    fallback = {
        "name": request.name or "Candidate",
        "contact": {
            "email": request.email or "",
            "phone": request.phone or "",
            "location": request.location or "",
            "linkedin": request.linkedin or "",
        },
        "summary": f"Experienced {request.role or 'Professional'} with {request.years or '5+'} years of experience.",
        "experience": [
            {
                "title": request.role or "Professional",
                "company": "Company",
                "dates": "2020 - Present",
                "bullets": [
                    "Led key initiatives resulting in measurable improvements",
                    "Collaborated with cross-functional teams to deliver projects on time",
                ],
            }
        ],
        "education": [{"degree": request.education or "Bachelor's Degree", "school": "University", "year": "", "details": ""}],
        "skills": (request.skills or "Python, Git, Agile, CI/CD").split(", "),
        "languages": (request.languages or "Spanish, English").split(", "),
        "certifications": [],
    }
    pdf_bytes = await _render_structured(fallback)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="cv_ats.pdf"'},
    )


class AdaptPDFRequest(BaseModel):
    cv_text: str
    job_title: str
    company: str = ""
    jd_keywords: list[str] = []
    job_description: str = ""
    language: str = ""  # "es" | "en" | "" (keep CV language)
    optimized_summary: str = ""
    model_id: str = None


@router.post("/adapt-pdf")
async def adapt_cv_pdf(request: AdaptPDFRequest):
    # No banner: the PDF must look like a normal CV, with no AI/tool markings
    banner = None

    pdf_bytes = None
    data = await pdf_renderer.adapt_cv_structured(
        request.cv_text,
        job_title=request.job_title,
        company=request.company,
        keywords=request.jd_keywords,
        job_description=request.job_description,
        target_language=request.language,
        model_id=request.model_id,
    )
    if data:
        if request.optimized_summary:
            data["summary"] = request.optimized_summary
        try:
            pdf_bytes = await pdf_renderer.build_cv_pdf_from_data(data, banner=banner)
        except Exception as e:
            logger.warning(f"Chromium adapted-CV render failed: {e}")

    if pdf_bytes is None:
        # Adaptation failed: render the CV as-is (faithful structuring, then fpdf)
        pdf_bytes = await pdf_renderer.build_cv_pdf_from_text(
            request.cv_text,
            banner=banner,
            summary_override=request.optimized_summary or None,
            model_id=request.model_id,
        )

    buf = io.BytesIO(pdf_bytes)
    filename = f"cv_adapted_{request.job_title.replace(' ', '_')[:30]}.pdf"
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
