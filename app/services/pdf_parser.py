"""PDF and DOCX resume parser – extracts text and builds ResumeData via AI."""

import io
import json
from typing import Optional

import pdfplumber
from app.models.resume import ResumeData
from app.services.ai_client import AIClient
from app.services.utils import parse_ai_json


PARSE_SYSTEM_PROMPT = """You are an expert resume parser. Given the raw text of a resume,
extract structured data into a JSON object that matches this exact schema:

{
  "full_name": "string",
  "email": "string",
  "phone": "string or null",
  "linkedin": "string or null",
  "github": "string or null",
  "portfolio": "string or null",
  "summary": "string or null",
  "experience": [
    {
      "company": "string",
      "title": "string",
      "start_date": "string",
      "end_date": "string or null",
      "location": "string or null",
      "bullets": ["string"],
      "is_current": false
    }
  ],
  "skills": ["string"],
  "education": [
    {
      "institution": "string",
      "degree": "string",
      "field": "string",
      "year": null,
      "gpa": null
    }
  ],
  "certifications": ["string"],
  "languages": ["string"],
  "projects": ["string"]
}

Rules:
- Return ONLY valid JSON. No prose, no markdown.
- If a field cannot be determined, use null or an empty list.
- For dates, use a readable format like "Jan 2020".
- Mark the most recent role as is_current=true if no end date is present."""


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using pdfplumber. Falls back to OCR for scanned pages."""
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text and len(page_text.strip()) > 20:
                text_parts.append(page_text)
            else:
                # OCR fallback for scanned pages
                try:
                    import pytesseract
                    from PIL import Image
                    img = page.to_image(resolution=300)
                    ocr_text = pytesseract.image_to_string(img.original)
                    if ocr_text.strip():
                        text_parts.append(ocr_text)
                except ImportError:
                    text_parts.append("[OCR unavailable – pytesseract not installed]")
    return "\n\n".join(text_parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from DOCX using python-docx."""
    from docx import Document
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


async def parse_resume(
    file_bytes: bytes,
    filename: str,
    ai_client: AIClient,
) -> ResumeData:
    """Parse an uploaded resume file into structured ResumeData.

    Supports PDF and DOCX. Uses AI to structure the extracted raw text.
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext == "pdf":
        raw_text = extract_text_from_pdf(file_bytes)
    elif ext in ("docx", "doc"):
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: .{ext}. Use PDF or DOCX.")

    if not raw_text.strip():
        raise ValueError("Could not extract any text from the uploaded file.")

    # Ask AI to structure the raw text
    response = await ai_client.complete(
        system=PARSE_SYSTEM_PROMPT,
        user=f"Resume text:\n\n{raw_text}",
    )

    data = parse_ai_json(response)
    resume = ResumeData(**data, raw_text=raw_text)
    return resume
