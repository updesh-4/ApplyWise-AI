"""Build downloadable resume files (PDF / DOCX) from a tailored analysis."""
from __future__ import annotations

import io
from html import escape


def _contact_line(profile: dict) -> str:
    bits = [profile.get("name", "").strip()]
    extras = []
    for key in ("target_role", "education"):
        v = (profile.get(key) or "").strip()
        if v:
            extras.append(v)
    return " — ".join([b for b in [bits[0], extras[0] if extras else ""] if b])


def build_resume_pdf(profile: dict, analysis: dict) -> bytes:
    from reportlab.lib.enums import TA_JUSTIFY
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        HRFlowable, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer,
    )

    name = (profile.get("name") or "Candidate").strip()
    role = (analysis.get("role_title") or profile.get("target_role") or "").strip()

    name_style = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=20, leading=23, spaceAfter=2)
    sub_style = ParagraphStyle("sub", fontName="Helvetica", fontSize=9.5, textColor="#444444", leading=13, spaceAfter=4)
    h_style = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=11, leading=13, spaceBefore=8, spaceAfter=1)
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=12.5, alignment=TA_JUSTIFY)

    story = [Paragraph(escape(name), name_style)]
    sub = " | ".join([x for x in [role, (profile.get("education") or "").strip()] if x])
    if sub:
        story.append(Paragraph(escape(sub), sub_style))

    def section(title, items, bullets=True):
        story.append(Paragraph(escape(title), h_style))
        story.append(HRFlowable(width="100%", thickness=0.7, color="#000000", spaceBefore=1, spaceAfter=4))
        if bullets:
            story.append(ListFlowable(
                [ListItem(Paragraph(escape(str(i)), body), leftIndent=10, value="•") for i in items],
                bulletType="bullet", start="•", leftIndent=12, bulletFontSize=8,
            ))
        else:
            for i in items:
                story.append(Paragraph(escape(str(i)).replace("\n", "<br/>"), body))
        story.append(Spacer(1, 2))

    for sec in analysis.get("resume_sections", []):
        section(sec.get("title", "Section"), sec.get("content", []))

    if analysis.get("cover_letter"):
        section("Cover Letter", [analysis["cover_letter"]], bullets=False)
    if analysis.get("interview_questions"):
        section("Interview Questions", analysis["interview_questions"])

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=13 * mm, bottomMargin=13 * mm, title=f"{name} - Resume",
    )
    doc.build(story)
    return buf.getvalue()


def build_resume_docx(profile: dict, analysis: dict) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor

    name = (profile.get("name") or "Candidate").strip()
    role = (analysis.get("role_title") or profile.get("target_role") or "").strip()

    document = Document()
    style = document.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)

    h = document.add_paragraph()
    run = h.add_run(name)
    run.bold = True
    run.font.size = Pt(20)

    sub_text = " | ".join([x for x in [role, (profile.get("education") or "").strip()] if x])
    if sub_text:
        sub = document.add_paragraph()
        r = sub.add_run(sub_text)
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

    def heading(title):
        p = document.add_paragraph()
        r = p.add_run(title.upper())
        r.bold = True
        r.font.size = Pt(11)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(2)
        # bottom border
        pPr = p._p.get_or_add_pPr()
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        pbdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "000000")
        pbdr.append(bottom)
        pPr.append(pbdr)

    for sec in analysis.get("resume_sections", []):
        heading(sec.get("title", "Section"))
        for item in sec.get("content", []):
            document.add_paragraph(str(item), style="List Bullet")

    if analysis.get("cover_letter"):
        heading("Cover Letter")
        for para in str(analysis["cover_letter"]).split("\n\n"):
            document.add_paragraph(para.strip())

    if analysis.get("interview_questions"):
        heading("Interview Questions")
        for q in analysis["interview_questions"]:
            document.add_paragraph(str(q), style="List Bullet")

    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()
