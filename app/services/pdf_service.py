"""
PDF generation service using ReportLab.
Produces a clean, professional resume PDF — no AI metadata.
"""

import io
import logging
import re

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

logger = logging.getLogger(__name__)

DARK = HexColor("#1a1a1a")
HEADING = HexColor("#2c3e50")
GRAY = HexColor("#555555")
LIGHT_GRAY = HexColor("#999999")
DIVIDER = HexColor("#cccccc")


def _build_styles():
    base = getSampleStyleSheet()

    return {
        "name": ParagraphStyle(
            "Name", parent=base["Title"],
            fontSize=20, textColor=DARK, spaceAfter=2,
            fontName="Helvetica-Bold", alignment=TA_CENTER,
            leading=24,
        ),
        "contact": ParagraphStyle(
            "Contact", parent=base["Normal"],
            fontSize=9.5, textColor=GRAY, spaceAfter=4,
            fontName="Helvetica", alignment=TA_CENTER,
            leading=13,
        ),
        "section_heading": ParagraphStyle(
            "SectionHeading", parent=base["Heading2"],
            fontSize=11, textColor=HEADING, spaceBefore=12, spaceAfter=4,
            fontName="Helvetica-Bold", leading=14,
            borderWidth=0, borderPadding=0,
        ),
        "summary": ParagraphStyle(
            "Summary", parent=base["Normal"],
            fontSize=10, textColor=DARK, leading=15,
            spaceAfter=2, fontName="Helvetica",
        ),
        "bullet": ParagraphStyle(
            "Bullet", parent=base["Normal"],
            fontSize=10, textColor=DARK, leading=14.5,
            leftIndent=14, spaceAfter=3, fontName="Helvetica",
        ),
        "skill_row": ParagraphStyle(
            "SkillRow", parent=base["Normal"],
            fontSize=10, textColor=DARK,
            leftIndent=10, spaceAfter=2, fontName="Helvetica",
            leading=14,
        ),
        "edu": ParagraphStyle(
            "Education", parent=base["Normal"],
            fontSize=10, textColor=DARK, leading=14,
            leftIndent=10, spaceAfter=3, fontName="Helvetica",
        ),
    }


def _escape(text: str) -> str:
    """Escape XML special characters for ReportLab Paragraph."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_pdf(resume_text: str, detected_role: str) -> bytes:
    """Generate a clean, professional resume PDF. No AI metadata."""
    logger.info("Generating resume PDF")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=22 * mm, rightMargin=22 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
    )

    styles = _build_styles()
    story = []

    lines = resume_text.strip().splitlines()
    current_section = None
    first_line = True

    for line in lines:
        stripped = line.strip()

        # Empty line — small spacer
        if not stripped:
            story.append(Spacer(1, 3))
            continue

        # First non-empty line is the name
        if first_line:
            first_line = False
            story.append(Paragraph(_escape(stripped), styles["name"]))
            continue

        # Contact line (contains | separator or email/phone)
        if ("|" in stripped and not re.search(r"^(SKILLS|EXPERIENCE|EDUCATION|PROFESSIONAL)", stripped, re.I)) \
                or re.search(r"@[\w.-]+\.\w+", stripped):
            story.append(Paragraph(_escape(stripped), styles["contact"]))
            story.append(Spacer(1, 2))
            story.append(HRFlowable(width="100%", thickness=0.75, color=DIVIDER, spaceAfter=4))
            continue

        # Section headings: all-caps short lines
        if stripped.isupper() and 3 < len(stripped) < 40:
            current_section = stripped
            story.append(Spacer(1, 4))
            story.append(Paragraph(_escape(stripped), styles["section_heading"]))
            story.append(HRFlowable(width="100%", thickness=0.5, color=DIVIDER, spaceAfter=4))
            continue

        # Bullet points
        if stripped.startswith("- ") or stripped.startswith("* "):
            text = stripped[2:].strip()
            story.append(Paragraph(f"\u2022  {_escape(text)}", styles["bullet"]))
            continue

        # Skill rows with | separator (inside SKILLS section)
        if "|" in stripped and current_section and "SKILL" in current_section.upper():
            skills = [s.strip() for s in stripped.split("|")]
            text = "   \u2022   ".join(skills)
            story.append(Paragraph(_escape(text), styles["skill_row"]))
            continue

        # Education lines
        if current_section and "EDUCATION" in current_section.upper():
            story.append(Paragraph(_escape(stripped), styles["edu"]))
            continue

        # Summary / body text
        story.append(Paragraph(_escape(stripped), styles["summary"]))

    doc.build(story)
    pdf_bytes = buf.getvalue()
    buf.close()

    logger.info("PDF generated: %d bytes", len(pdf_bytes))
    return pdf_bytes
