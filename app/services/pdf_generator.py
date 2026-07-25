"""PDF Generator – lightweight wrapper with WeasyPrint → xhtml2pdf fallback."""

import io


def generate_pdf(html_content: str, base_url: str = None) -> bytes:
    """Convert HTML content to PDF bytes.

    Tries WeasyPrint first (best quality). Falls back to xhtml2pdf
    if WeasyPrint is unavailable (e.g. missing GTK+ on Windows).

    Args:
        html_content: A string containing HTML markup.
        base_url: Optional base URL for resolving relative links/images.
    Returns:
        PDF file as bytes.
    """
    try:
        from weasyprint import HTML
        kwargs = {"string": html_content}
        if base_url:
            kwargs["base_url"] = base_url
        return HTML(**kwargs).write_pdf()
    except Exception:
        # Fallback to xhtml2pdf
        try:
            from xhtml2pdf import pisa
        except ImportError as exc:
            raise RuntimeError(
                "PDF export is unavailable: neither WeasyPrint nor xhtml2pdf could be loaded."
            ) from exc

        result = io.BytesIO()
        pisa_status = pisa.CreatePDF(html_content, dest=result, encoding="utf-8")
        if pisa_status.err:
            raise RuntimeError(f"xhtml2pdf generation failed: {pisa_status.err}")
        return result.getvalue()
