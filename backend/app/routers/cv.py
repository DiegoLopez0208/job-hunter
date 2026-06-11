import os
import re
import io
import logging

import aiofiles
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.models.schemas import CVUploadResponse
from app.tools.pdf_reader import parse_cv_pdf
from app.tools import pdf_renderer
from app.tools.keyword_extractor import extract_skills_from_text
from app.rag.ingestion import ingest_cv

logger = logging.getLogger(__name__)

router = APIRouter()

UPLOAD_DIR = os.path.abspath("uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024


def _sanitize_filename(filename: str) -> str:
    filename = os.path.basename(filename)
    filename = re.sub(r"[^\w\s\.\-]", "_", filename)
    filename = re.sub(r"\.{2,}", ".", filename)
    if not filename:
        filename = "upload.pdf"
    return filename


class ExportPDFRequest(BaseModel):
    text: str
    filename: str = "cv.pdf"
    doc_type: str = "cv"  # "cv" | "letter"


@router.post("/export-pdf")
async def export_pdf(request: ExportPDFRequest):
    if request.doc_type == "letter":
        pdf_bytes = await pdf_renderer.build_letter_pdf(request.text)
    else:
        pdf_bytes = await pdf_renderer.build_cv_pdf_from_text(request.text)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{request.filename}"'},
    )


@router.post("/upload", response_model=CVUploadResponse)
async def upload_cv(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    safe_name = _sanitize_filename(file.filename)
    file_path = os.path.join(UPLOAD_DIR, safe_name)

    if not os.path.realpath(file_path).startswith(UPLOAD_DIR):
        raise HTTPException(status_code=400, detail="Invalid filename")

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    import uuid

    sections = parse_cv_pdf(file_path)
    user_id = str(uuid.uuid4())[:8]
    keywords = extract_skills_from_text(sections.get("full_text", ""))

    try:
        ingest_cv(sections.get("full_text", ""), user_id)
    except Exception as e:
        logger.error(f"RAG ingestion failed for user {user_id}: {e}")

    return CVUploadResponse(
        user_id=user_id,
        filename=file.filename,
        sections={k: v for k, v in sections.items() if k != "full_text"},
        keywords=keywords,
        full_text=sections.get("full_text", ""),
    )
