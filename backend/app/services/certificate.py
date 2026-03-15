"""Certificate PDF generation using WeasyPrint."""

from datetime import datetime

from app.utils.logger import get_logger

log = get_logger(__name__)


async def generate_certificate_pdf(cert: object) -> bytes:
    """Render a completion certificate as PDF bytes."""
    try:
        from weasyprint import HTML

        html = _render_certificate_html(cert)
        pdf_bytes = HTML(string=html, base_url="/").write_pdf()
        return pdf_bytes
    except Exception as exc:
        log.error("PDF generation failed: %s", exc)
        # Return a minimal placeholder PDF
        return _placeholder_pdf()


def _render_certificate_html(cert: object) -> str:
    learner_name = getattr(getattr(cert, "learner", None), "full_name", None) or getattr(getattr(cert, "learner", None), "username", "Learner")
    course_title = getattr(getattr(cert, "course", None), "title", "Course")
    issued_at: datetime = getattr(cert, "issued_at", datetime.now())
    verify_token = getattr(cert, "verify_token", "")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;700;900&display=swap');
  body {{ font-family: 'Inter', sans-serif; margin: 0; background: #fff; }}
  .page {{ width: 297mm; height: 210mm; padding: 20mm; box-sizing: border-box; position: relative; }}
  .border {{ border: 6px solid #58a6ff; border-radius: 12px; padding: 15mm; height: 100%; box-sizing: border-box; text-align: center; }}
  .title {{ font-size: 11mm; font-weight: 900; color: #0a0e14; margin-bottom: 4mm; }}
  .subtitle {{ font-size: 5mm; color: #8b949e; margin-bottom: 10mm; }}
  .name {{ font-size: 14mm; font-weight: 700; color: #58a6ff; margin: 6mm 0; }}
  .course {{ font-size: 7mm; font-weight: 600; color: #0a0e14; margin-bottom: 6mm; }}
  .date {{ font-size: 4mm; color: #8b949e; }}
  .brand {{ font-size: 8mm; font-weight: 900; margin-top: 10mm; }}
  .brand-hi {{ color: #58a6ff; }} .brand-cain {{ color: #64c8a0; }}
  .verify {{ font-size: 3mm; color: #8b949e; margin-top: 5mm; }}
</style>
</head>
<body>
<div class="page">
  <div class="border">
    <div class="title">Certificate of Completion</div>
    <div class="subtitle">This certifies that</div>
    <div class="name">{learner_name}</div>
    <div class="subtitle">has successfully completed</div>
    <div class="course">{course_title}</div>
    <div class="date">Issued {issued_at.strftime("%B %d, %Y")}</div>
    <div class="brand"><span class="brand-hi">Hi</span><span class="brand-cain">CAIN</span></div>
    <div class="verify">Verify at hicain.io/verify/{verify_token}</div>
  </div>
</div>
</body>
</html>"""


def _placeholder_pdf() -> bytes:
    # Minimal valid PDF
    return b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>endobj
xref
0 4
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
trailer<</Size 4/Root 1 0 R>>
startxref
190
%%EOF"""
