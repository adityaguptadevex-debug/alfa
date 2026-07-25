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


def parse_skill_style_overrides(skill_content: str) -> dict:
    """Extract DOCX style overrides from YAML front-matter in a skill .md file.

    Expected front-matter format:
    ---
    font: Arial
    font_size: 11
    heading_color: "1B4F72"
    heading_size: 14
    margin_inches: 0.75
    ---
    # Rest of the skill content (AI guidance)...

    Returns a dict of style overrides (may be empty).
    """
    import yaml

    if not skill_content or not skill_content.strip().startswith("---"):
        return {}

    parts = skill_content.split("---", 2)
    if len(parts) < 3:
        return {}

    try:
        front_matter = yaml.safe_load(parts[1])
        if isinstance(front_matter, dict):
            return front_matter
    except Exception:
        pass
    return {}


def export_docx(resume: ResumeData, style_overrides: dict = None) -> bytes:
    """Export resume as DOCX bytes using python-docx.

    Args:
        resume: The resume data to export.
        style_overrides: Optional dict with keys like 'font', 'font_size',
            'heading_color', 'heading_size', 'margin_inches' to customize DOCX output.
    """
    import io
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    overrides = style_overrides or {}

    doc = Document()

    # -- Page margins --
    margin_inches = float(overrides.get("margin_inches", os.getenv("RESUME_MARGIN_INCHES", "1.0")))
    for section in doc.sections:
        section.top_margin = Inches(margin_inches)
        section.bottom_margin = Inches(margin_inches)
        section.left_margin = Inches(margin_inches)
        section.right_margin = Inches(margin_inches)

    # -- Normal text styles --
    style = doc.styles["Normal"]
    font = style.font
    default_font = overrides.get("font", os.getenv("RESUME_FONT", "Calibri"))
    default_size = float(overrides.get("font_size", os.getenv("RESUME_FONT_SIZE", "10.5")))
    font.name = default_font
    font.size = Pt(default_size)

    # -- Heading styles --
    heading_size = float(overrides.get("heading_size", "14"))
    heading_color_hex = overrides.get("heading_color", "1B4F72")
    try:
        heading_rgb = RGBColor.from_string(heading_color_hex)
    except Exception:
        heading_rgb = RGBColor(0x1B, 0x4F, 0x72)

    # Apply heading styles for levels 1 and 2
    for level in [1, 2]:
        heading_style_name = f"Heading {level}"
        if heading_style_name in doc.styles:
            h_style = doc.styles[heading_style_name]
            h_font = h_style.font
            h_font.name = default_font
            h_font.color.rgb = heading_rgb
            if level == 1:
                h_font.size = Pt(heading_size + 4)
            else:
                h_font.size = Pt(heading_size)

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
        skill_content: str = None,
    ) -> tuple[bytes, str]:
        """Export resume. Returns (file_bytes, suggested_filename).

        Args:
            skill_content: Optional raw content from a .md skill file.
                If it contains YAML front-matter with DOCX styling keys,
                those are applied to DOCX output.
        """
        safe_name = resume.full_name.replace(" ", "_").lower()
        if format == "pdf":
            data = export_pdf(resume, template_name)
            return data, f"{safe_name}_resume.pdf"
        elif format == "docx":
            style_overrides = parse_skill_style_overrides(skill_content) if skill_content else None
            data = export_docx(resume, style_overrides=style_overrides)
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
