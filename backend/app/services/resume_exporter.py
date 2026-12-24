"""
ATS-Friendly Resume Builder Exporter (PDF via ReportLab & DOCX via python-docx).
Supports 'classic' (traditional clean typography) and 'modern' (subtle blue accent bar).
Strictly uses single-column selectable text so exported resumes remain ATS-safe.
"""
from __future__ import annotations

import io
import re
from xml.sax.saxutils import escape

_PLACEHOLDER_RE = re.compile(
    r"\[(?:INSERT|YOUR|CONFIRM|ADD ONE|PLACEHOLDER|X%|N\+|Y\s)[^\]]*\]",
    re.IGNORECASE,
)


def find_unresolved_placeholders(resume: dict) -> list[str]:
    """Scan a structured resume dict for unresolved AI bracketed placeholders."""
    text = resume_dict_to_plain_text(resume)
    return sorted(set(_PLACEHOLDER_RE.findall(text)))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer


def _esc(val: object) -> str:
    return escape(str(val or "")).replace("\n", "<br/>")


def _contact_line(resume: dict) -> str:
    c = resume.get("contact", {}) or {}
    parts = [p.strip() for p in [c.get("email"), c.get("phone"), c.get("location")] if p and str(p).strip()]
    for lnk in (resume.get("links") or [])[:3]:
        u = lnk.get("url") if isinstance(lnk, dict) else str(lnk)
        if u and u.strip():
            parts.append(u.strip())
    return "  |  ".join(parts)


def build_resume_pdf_bytes(resume: dict, template: str = "modern") -> bytes:
    """Render structured resume dict into an ATS-friendly single-column A4 PDF."""
    is_modern = template.lower() == "modern"
    accent = colors.HexColor("#1D4ED8") if is_modern else colors.HexColor("#0F172A")
    dark = colors.HexColor("#0F172A")
    muted = colors.HexColor("#475569")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"{(resume.get('contact') or {}).get('name') or 'Optimized'} Resume",
    )

    styles = getSampleStyleSheet()
    s_name = ParagraphStyle("Name", parent=styles["Heading1"], fontSize=18, textColor=dark, spaceAfter=2, leading=21)
    s_contact = ParagraphStyle("Contact", parent=styles["Normal"], fontSize=8.5, textColor=muted, spaceAfter=8, leading=11)
    s_h2 = ParagraphStyle("Section", parent=styles["Heading2"], fontSize=10.5, textColor=accent, spaceBefore=9, spaceAfter=2, leading=13)
    s_body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.2, textColor=dark, spaceAfter=3, leading=12.5)
    s_item = ParagraphStyle("ItemTitle", parent=styles["Normal"], fontSize=9.5, textColor=dark, spaceBefore=4, spaceAfter=1, leading=12)
    s_bullet = ParagraphStyle("Bullet", parent=styles["Normal"], fontSize=9.0, textColor=dark, leftIndent=12, firstLineIndent=-7, spaceAfter=1.5, leading=12)

    story = []
    name = (resume.get("contact") or {}).get("name") or "Your Name"
    story.append(Paragraph(f"<b>{_esc(name)}</b>", s_name))
    contact = _contact_line(resume)
    if contact:
        story.append(Paragraph(_esc(contact), s_contact))
    story.append(HRFlowable(width="100%", thickness=1.2 if is_modern else 0.8, color=accent, spaceAfter=4))

    def _section_header(title: str) -> None:
        story.append(Paragraph(f"<b>{_esc(title.upper())}</b>", s_h2))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceAfter=3))

    if (resume.get("summary") or "").strip():
        _section_header("Professional Summary")
        story.append(Paragraph(_esc(resume["summary"].strip()), s_body))

    skills = resume.get("skills") or []
    if skills:
        _section_header("Technical Skills")
        skill_names = [s.get("display_name") if isinstance(s, dict) else str(s) for s in skills]
        skill_names = [s for s in skill_names if s and s.strip()]
        story.append(Paragraph(_esc(", ".join(skill_names)), s_body))

    for sec_key, sec_title in (("experience", "Experience"), ("internships", "Internships"), ("projects", "Projects")):
        entries = resume.get(sec_key) or []
        if not entries:
            continue
        _section_header(sec_title)
        for entry in entries:
            title = (entry.get("title") or "").strip()
            dr = (entry.get("date_range") or "").strip()
            header_html = f"<b>{_esc(title)}</b>" + (f" &nbsp;&nbsp;<font color='#64748B' size='8.5'>{_esc(dr)}</font>" if dr else "")
            story.append(Paragraph(header_html, s_item))
            for b in entry.get("bullets") or []:
                bt = str(b).strip()
                if bt:
                    story.append(Paragraph(f"• &nbsp;{_esc(bt)}", s_bullet))

    edu = resume.get("education") or []
    if edu:
        _section_header("Education")
        for ed in edu:
            det = ed.get("details") or ed.get("degree") or ""
            dr = ed.get("date_range") or ""
            if det:
                story.append(Paragraph(f"<b>{_esc(det)}</b>" + (f" &nbsp;<font color='#64748B' size='8.5'>({_esc(dr)})</font>" if dr else ""), s_body))

    certs = [str(x).strip() for x in (resume.get("certifications") or []) if str(x).strip()]
    if certs:
        _section_header("Certifications")
        for c in certs:
            story.append(Paragraph(f"• &nbsp;{_esc(c)}", s_bullet))

    achs = [str(x).strip() for x in (resume.get("achievements") or []) if str(x).strip()]
    if achs:
        _section_header("Achievements")
        for a in achs:
            story.append(Paragraph(f"• &nbsp;{_esc(a)}", s_bullet))

    story.append(Spacer(1, 2))
    doc.build(story)
    return buf.getvalue()


def build_resume_docx_bytes(resume: dict, template: str = "modern") -> bytes:
    """Render structured resume dict into a clean single-column ATS-friendly DOCX."""
    is_modern = template.lower() == "modern"
    accent_rgb = RGBColor(0x1D, 0x4E, 0xD8) if is_modern else RGBColor(0x0F, 0x17, 0x2A)
    dark_rgb = RGBColor(0x0F, 0x17, 0x2A)
    muted_rgb = RGBColor(0x47, 0x55, 0x69)

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.55)
        sec.bottom_margin = Inches(0.55)
        sec.left_margin = Inches(0.6)
        sec.right_margin = Inches(0.6)

    name = (resume.get("contact") or {}).get("name") or "Your Name"
    p_name = doc.add_paragraph()
    p_name.paragraph_format.space_after = Pt(2)
    r_name = p_name.add_run(str(name))
    r_name.bold = True
    r_name.font.size = Pt(18)
    r_name.font.color.rgb = dark_rgb

    contact = _contact_line(resume)
    if contact:
        p_c = doc.add_paragraph()
        p_c.paragraph_format.space_after = Pt(8)
        r_c = p_c.add_run(contact)
        r_c.font.size = Pt(9)
        r_c.font.color.rgb = muted_rgb

    def _add_heading(title: str) -> None:
        ph = doc.add_paragraph()
        ph.paragraph_format.space_before = Pt(9)
        ph.paragraph_format.space_after = Pt(2)
        rh = ph.add_run(title.upper())
        rh.bold = True
        rh.font.size = Pt(10.5)
        rh.font.color.rgb = accent_rgb

    if (resume.get("summary") or "").strip():
        _add_heading("Professional Summary")
        ps = doc.add_paragraph(resume["summary"].strip())
        ps.paragraph_format.space_after = Pt(4)
        for run in ps.runs:
            run.font.size = Pt(9.5)

    skills = resume.get("skills") or []
    if skills:
        _add_heading("Technical Skills")
        names = [s.get("display_name") if isinstance(s, dict) else str(s) for s in skills]
        psk = doc.add_paragraph(", ".join(n for n in names if n and n.strip()))
        psk.paragraph_format.space_after = Pt(4)
        for run in psk.runs:
            run.font.size = Pt(9.5)

    for sec_key, sec_title in (("experience", "Experience"), ("internships", "Internships"), ("projects", "Projects")):
        entries = resume.get(sec_key) or []
        if not entries:
            continue
        _add_heading(sec_title)
        for entry in entries:
            pt = doc.add_paragraph()
            pt.paragraph_format.space_before = Pt(3)
            pt.paragraph_format.space_after = Pt(1)
            rt = pt.add_run(str(entry.get("title") or "").strip())
            rt.bold = True
            rt.font.size = Pt(10)
            dr = str(entry.get("date_range") or "").strip()
            if dr:
                rd = pt.add_run(f"  |  {dr}")
                rd.font.size = Pt(8.5)
                rd.font.color.rgb = muted_rgb
            for b in entry.get("bullets") or []:
                bt = str(b).strip()
                if bt:
                    pb = doc.add_paragraph(bt, style="List Bullet")
                    pb.paragraph_format.space_after = Pt(1)
                    for run in pb.runs:
                        run.font.size = Pt(9.2)

    edu = resume.get("education") or []
    if edu:
        _add_heading("Education")
        for ed in edu:
            det = str(ed.get("details") or ed.get("degree") or "").strip()
            dr = str(ed.get("date_range") or "").strip()
            if det:
                pe = doc.add_paragraph(f"{det}{f' ({dr})' if dr else ''}")
                pe.paragraph_format.space_after = Pt(2)
                for run in pe.runs:
                    run.font.size = Pt(9.5)

    for sec_key, sec_title in (("certifications", "Certifications"), ("achievements", "Achievements")):
        items = [str(x).strip() for x in (resume.get(sec_key) or []) if str(x).strip()]
        if items:
            _add_heading(sec_title)
            for item in items:
                pb = doc.add_paragraph(item, style="List Bullet")
                pb.paragraph_format.space_after = Pt(1)
                for run in pb.runs:
                    run.font.size = Pt(9.2)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def resume_dict_to_plain_text(resume: dict) -> str:
    """Convert structured resume editor JSON back into clean plain text for re-analysis."""
    lines: list[str] = []
    c = resume.get("contact") or {}
    if c.get("name"):
        lines.append(str(c["name"]).strip())
    contact_str = _contact_line(resume)
    if contact_str:
        lines.append(contact_str)
    lines.append("")

    if (resume.get("summary") or "").strip():
        lines.extend(["PROFESSIONAL SUMMARY", resume["summary"].strip(), ""])

    skills = resume.get("skills") or []
    if skills:
        names = [s.get("display_name") if isinstance(s, dict) else str(s) for s in skills]
        lines.extend(["TECHNICAL SKILLS", ", ".join(n for n in names if n and n.strip()), ""])

    for key, heading in (("experience", "EXPERIENCE"), ("internships", "INTERNSHIPS"), ("projects", "PROJECTS")):
        entries = resume.get(key) or []
        if not entries:
            continue
        lines.append(heading)
        for e in entries:
            hdr = str(e.get("title") or "").strip()
            dr = str(e.get("date_range") or "").strip()
            lines.append(f"{hdr}{' | ' + dr if dr else ''}")
            for b in e.get("bullets") or []:
                bt = str(b).strip()
                if bt:
                    lines.append(f"- {bt}")
        lines.append("")

    edu = resume.get("education") or []
    if edu:
        lines.append("EDUCATION")
        for ed in edu:
            det = str(ed.get("details") or ed.get("degree") or "").strip()
            dr = str(ed.get("date_range") or "").strip()
            if det:
                lines.append(f"{det}{' | ' + dr if dr else ''}")
        lines.append("")

    for key, heading in (("certifications", "CERTIFICATIONS"), ("achievements", "ACHIEVEMENTS")):
        items = [str(x).strip() for x in (resume.get(key) or []) if str(x).strip()]
        if items:
            lines.append(heading)
            lines.extend([f"- {it}" for it in items])
            lines.append("")

    return "\n".join(lines).strip()
