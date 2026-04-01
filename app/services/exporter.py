"""Resume Exporter – renders ResumeData to PDF (WeasyPrint) or DOCX (python-docx)."""

import os
from pathlib import Path
from typing import Literal

from jinja2 import Environment, FileSystemLoader
from app.models.resume import ResumeData
from app.services.docx_preserver import preserve_docx_formatting
from app.services.transformer import DiffEntry


# Resolve templates directory relative to project root
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATES_DIR = _PROJECT_ROOT / "templates"

AVAILABLE_TEMPLATES = ["classic", "modern", "minimal", "executive"]


def _get_jinja_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=True,
    )


def render_html(resume: ResumeData, template_name: str = "classic") -> str:
    """Render resume data to HTML string using a Jinja2 template."""
    if template_name not in AVAILABLE_TEMPLATES:
        raise ValueError(
            f"Unknown template '{template_name}'. Available: {AVAILABLE_TEMPLATES}"
        )

    env = _get_jinja_env()
    template = env.get_template(f"{template_name}.html")
    return template.render(resume=resume)


def export_pdf(resume: ResumeData, template_name: str = "classic") -> bytes:
    """Export resume as PDF bytes. Tries WeasyPrint first, falls back to xhtml2pdf if GTK+ is missing."""
    html_string = render_html(resume, template_name)
    
    try:
        from weasyprint import HTML
        return HTML(
            string=html_string,
            base_url=str(TEMPLATES_DIR),
        ).write_pdf()
    except Exception as e:
        # Fallback to xhtml2pdf if WeasyPrint fails (common on Windows without GTK+)
        print(f"WeasyPrint failed, trying xhtml2pdf fallback: {e}")
        try:
            import io
            from xhtml2pdf import pisa
        except ImportError as exc:
            raise RuntimeError(
                "PDF export is unavailable in this deployment. Please use DOCX output."
            ) from exc
        
        result = io.BytesIO()
        pisa_status = pisa.CreatePDF(html_string, dest=result, encoding='utf-8')
        
        if pisa_status.err:
            raise RuntimeError(f"PDF generation failed: {pisa_status.err}")
            
        return result.getvalue()


def export_docx(resume: ResumeData) -> bytes:
    """Export resume as DOCX bytes using python-docx."""
    import io
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    # -- Styles --
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(10.5)

    # -- Header: Name --
    heading = doc.add_heading(resume.full_name, level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # -- Contact line --
    contact_parts = [resume.email]
    if resume.phone:
        contact_parts.append(resume.phone)
    if resume.linkedin:
        contact_parts.append(resume.linkedin)
    if resume.github:
        contact_parts.append(resume.github)
    if resume.portfolio:
        contact_parts.append(resume.portfolio)
    contact_p = doc.add_paragraph(" | ".join(contact_parts))
    contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact_p.style.font.size = Pt(9)

    # -- Summary --
    if resume.summary:
        doc.add_heading("Professional Summary", level=2)
        doc.add_paragraph(resume.summary)

    # -- Experience --
    if resume.experience:
        doc.add_heading("Experience", level=2)
        for exp in resume.experience:
            title_line = f"{exp.title} – {exp.company}"
            if exp.location:
                title_line += f" ({exp.location})"
            p = doc.add_paragraph()
            run = p.add_run(title_line)
            run.bold = True
            date_str = exp.start_date
            if exp.end_date:
                date_str += f" – {exp.end_date}"
            elif exp.is_current:
                date_str += " – Present"
            doc.add_paragraph(date_str).italic = True
            for bullet in exp.bullets:
                doc.add_paragraph(bullet, style="List Bullet")

    # -- Skills --
    if resume.skills:
        doc.add_heading("Skills", level=2)
        doc.add_paragraph(", ".join(resume.skills))

    # -- Education --
    if resume.education:
        doc.add_heading("Education", level=2)
        for edu in resume.education:
            line = f"{edu.degree} in {edu.field} – {edu.institution}"
            if edu.year:
                line += f" ({edu.year})"
            if edu.gpa:
                line += f" | GPA: {edu.gpa}"
            doc.add_paragraph(line)

    # -- Certifications --
    if resume.certifications:
        doc.add_heading("Certifications", level=2)
        for cert in resume.certifications:
            doc.add_paragraph(cert, style="List Bullet")

    # -- Projects --
    if resume.projects:
        doc.add_heading("Projects", level=2)
        for proj in resume.projects:
            doc.add_paragraph(proj, style="List Bullet")

    # -- Languages --
    if resume.languages:
        doc.add_heading("Languages", level=2)
        doc.add_paragraph(", ".join(resume.languages))

    # Serialize to bytes
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


class ResumeExporter:
    """High-level export interface."""

    @staticmethod
    def export(
        resume: ResumeData,
        format: Literal["pdf", "docx"] = "pdf",
        template_name: str = "classic",
    ) -> tuple[bytes, str]:
        """Export resume. Returns (file_bytes, suggested_filename)."""
        safe_name = resume.full_name.replace(" ", "_").lower()
        if format == "pdf":
            data = export_pdf(resume, template_name)
            return data, f"{safe_name}_resume.pdf"
        elif format == "docx":
            data = export_docx(resume)
            return data, f"{safe_name}_resume.docx"
        else:
            raise ValueError(f"Unsupported format: {format}")

    @staticmethod
    def export_docx_with_preserved_formatting(
        original_docx: bytes,
        original_resume: ResumeData,
        modified_resume: ResumeData,
        diffs: list[DiffEntry],
    ) -> tuple[bytes, str]:
        """Update the uploaded DOCX in place to preserve its original styling."""
        data = preserve_docx_formatting(
            original_docx=original_docx,
            original_resume=original_resume,
            modified_resume=modified_resume,
            diffs=diffs,
        )
        safe_name = modified_resume.full_name.replace(" ", "_").lower()
        return data, f"{safe_name}_resume_preserved.docx"
