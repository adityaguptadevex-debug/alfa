"""Helpers for preserving DOCX formatting while updating resume content."""

from __future__ import annotations

import io
import re
from typing import Iterable

from docx import Document
from docx.document import Document as DocumentObject
from docx.table import _Cell, Table
from docx.text.paragraph import Paragraph

from app.models.resume import ResumeData
from app.services.transformer import DiffEntry


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _iter_paragraphs(parent: DocumentObject | _Cell) -> Iterable[Paragraph]:
    for paragraph in parent.paragraphs:
        yield paragraph
    for table in parent.tables:
        yield from _iter_table_paragraphs(table)


def _iter_table_paragraphs(table: Table) -> Iterable[Paragraph]:
    for row in table.rows:
        for cell in row.cells:
            yield from _iter_paragraphs(cell)


def _replace_paragraph_text(paragraph: Paragraph, new_text: str) -> None:
    if paragraph.runs:
        paragraph.runs[0].text = new_text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(new_text)


def _find_exact_match(
    paragraphs: list[Paragraph], target: str, used: set[int]
) -> Paragraph | None:
    normalized_target = _normalize(target)
    if not normalized_target:
        return None

    for paragraph in paragraphs:
        if id(paragraph) in used:
            continue
        if _normalize(paragraph.text) == normalized_target:
            return paragraph
    return None


def _find_skills_paragraph(
    paragraphs: list[Paragraph], skills: list[str], used: set[int]
) -> Paragraph | None:
    lowered = [skill.lower() for skill in skills if skill.strip()]
    if not lowered:
        return None

    best_paragraph = None
    best_score = 0
    for paragraph in paragraphs:
        if id(paragraph) in used:
            continue
        text = paragraph.text.lower()
        score = sum(1 for skill in lowered if skill in text)
        if score > best_score:
            best_paragraph = paragraph
            best_score = score

    return best_paragraph if best_score >= min(2, len(lowered)) else None


def preserve_docx_formatting(
    original_docx: bytes,
    original_resume: ResumeData,
    modified_resume: ResumeData,
    diffs: list[DiffEntry],
) -> bytes:
    """Apply text replacements to the original DOCX while keeping layout/styles."""
    document = Document(io.BytesIO(original_docx))
    paragraphs = list(_iter_paragraphs(document))
    used: set[int] = set()

    for diff in diffs:
        if diff.section not in {"experience", "summary"}:
            continue

        paragraph = _find_exact_match(paragraphs, diff.original, used)
        if paragraph is None:
            continue

        _replace_paragraph_text(paragraph, diff.modified)
        used.add(id(paragraph))

    if original_resume.skills != modified_resume.skills:
        paragraph = _find_exact_match(paragraphs, ", ".join(original_resume.skills), used)
        if paragraph is None:
            paragraph = _find_skills_paragraph(paragraphs, original_resume.skills, used)
        if paragraph is not None:
            _replace_paragraph_text(paragraph, ", ".join(modified_resume.skills))
            used.add(id(paragraph))

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
