"""
Professional PDF Analysis Report Generator using ReportLab.
Produces a clean, readable report containing score breakdown, skill gap,
quality findings, improvement suggestions, career recommendations, and interview prep.
"""
from __future__ import annotations

import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BRAND_DARK = colors.HexColor("#0F172A")
BRAND_ACCENT = colors.HexColor("#2563EB")
BRAND_MUTED = colors.HexColor("#64748B")
BRAND_BG = colors.HexColor("#F1F5F9")
GREEN = colors.HexColor("#059669")
AMBER = colors.HexColor("#D97706")
RED = colors.HexColor("#DC2626")


def _safe(text: object) -> str:
    return escape(str(text or "")).replace("\n", "<br/>")


def build_analysis_pdf_bytes(
    title: str,
    match_result: dict,
    quality_result: dict | None = None,
    ai_feedback: dict | None = None,
    career_recs: dict | None = None,
    interview_pack: dict | None = None,
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="ResAi 2.0 Analysis Report",
    )

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("Title", parent=styles["Heading1"], fontSize=20, textColor=BRAND_DARK, spaceAfter=4)
    s_sub = ParagraphStyle("Sub", parent=styles["Normal"], fontSize=9.5, textColor=BRAND_MUTED, spaceAfter=12)
    s_h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, textColor=BRAND_ACCENT, spaceBefore=14, spaceAfter=6)
    s_body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, textColor=BRAND_DARK, leading=13, spaceAfter=4)
    s_small = ParagraphStyle("Small", parent=styles["Normal"], fontSize=8.2, textColor=BRAND_MUTED, leading=11, spaceAfter=4)

    story = []
    story.append(Paragraph("ResAi 2.0 — Resume Intelligence Report", s_title))
    gen_ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Paragraph(f"{_safe(title)} &nbsp;|&nbsp; Generated {gen_ts} &nbsp;|&nbsp; Engine: {_safe(match_result.get('embedding_backend', 'hybrid'))}", s_sub))
    story.append(HRFlowable(width="100%", thickness=1, color=BRAND_ACCENT, spaceAfter=10))

    # Overall Score Hero Table
    overall = match_result.get("overall_score", 0)
    tier = match_result.get("match_tier", "")
    cov = match_result.get("coverage", {})
    req_cov = cov.get("required_skill_coverage")
    pref_cov = cov.get("preferred_skill_coverage")
    score_color = GREEN if overall >= 75 else (AMBER if overall >= 50 else RED)

    hero_data = [[
        Paragraph(f"<font size='24' color='{score_color.hexval()}'><b>{overall}%</b></font><br/><font size='8' color='#64748B'>Estimated Relevance Score</font>", s_body),
        Paragraph(f"<b>Tier:</b> {_safe(tier)}<br/><b>Required Skill Coverage:</b> {f'{req_cov}%' if req_cov is not None else 'N/A'}<br/><b>Preferred Skill Coverage:</b> {f'{pref_cov}%' if pref_cov is not None else 'N/A'}", s_body),
    ]]
    hero_tbl = Table(hero_data, colWidths=[2.3 * inch, 4.9 * inch])
    hero_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BRAND_BG),
        ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(hero_tbl)
    story.append(Spacer(1, 6))
    story.append(Paragraph(_safe(match_result.get("disclaimer", "")), s_small))

    # Detailed Scoring Breakdown
    story.append(Paragraph("1. Detailed Scoring Breakdown", s_h2))
    bd_rows = [["Component", "Score", "Weight", "Contribution", "Explanation"]]
    for comp in match_result.get("breakdown", {}).values():
        sc = f"{comp['score']}%" if comp.get("available") and comp.get("score") is not None else "N/A"
        bd_rows.append([
            Paragraph(f"<b>{_safe(comp.get('label'))}</b>", s_small),
            Paragraph(_safe(sc), s_small),
            Paragraph(f"{comp.get('effective_weight', 0)}%", s_small),
            Paragraph(f"{comp.get('weighted_contribution', 0):.1f}", s_small),
            Paragraph(_safe(comp.get("explanation", "")[:170]), s_small),
        ])
    bd_tbl = Table(bd_rows, colWidths=[1.45 * inch, 0.65 * inch, 0.65 * inch, 0.8 * inch, 3.65 * inch])
    bd_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BRAND_DARK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_BG]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(bd_tbl)

    # Skill Gap Summary
    story.append(Paragraph("2. Skill-Gap Analysis", s_h2))
    sg = match_result.get("skill_gap", {})
    matched_list = ", ".join(s["display_name"] for s in sg.get("matched_skills", [])) or "None detected"
    miss_req = ", ".join(s["display_name"] for s in sg.get("missing_required_skills", [])) or "None"
    miss_pref = ", ".join(s["display_name"] for s in sg.get("missing_preferred_skills", [])) or "None"
    story.append(Paragraph(f"<b>Matched Skills:</b> {_safe(matched_list)}", s_body))
    story.append(Paragraph(f"<b>Missing Required Skills:</b> <font color='#DC2626'>{_safe(miss_req)}</font>", s_body))
    story.append(Paragraph(f"<b>Missing Preferred Skills:</b> <font color='#D97706'>{_safe(miss_pref)}</font>", s_body))

    negated = sg.get("negated_resume_skills", [])
    if negated:
        story.append(Paragraph(f"<b>Negated Mentions (Not Counted):</b> {_safe(', '.join(n['display_name'] for n in negated))}", s_small))

    # Resume Quality
    if quality_result:
        story.append(Paragraph("3. Resume Quality Analysis", s_h2))
        m = quality_result.get("metrics", {})
        story.append(Paragraph(
            f"<b>Quality Score:</b> {quality_result.get('quality_score', 'N/A')}/100 &nbsp;|&nbsp; "
            f"<b>Words:</b> {m.get('word_count', 0)} &nbsp;|&nbsp; "
            f"<b>Quantified Bullets:</b> {m.get('quantified_bullets', 0)}/{m.get('bullet_count', 0)} &nbsp;|&nbsp; "
            f"<b>Weak Verb Starters:</b> {m.get('weak_verb_count', 0)}",
            s_body,
        ))
        for issue in quality_result.get("issues", [])[:8]:
            story.append(Paragraph(f"• [{_safe(issue.get('severity', '').upper())}] <b>{_safe(issue.get('title'))}:</b> {_safe(issue.get('suggestion'))}", s_small))

    # Improvement Suggestions
    if ai_feedback and ai_feedback.get("suggestions"):
        story.append(Paragraph("4. Personalized Improvement Suggestions", s_h2))
        if ai_feedback.get("overall_feedback"):
            story.append(Paragraph(_safe(ai_feedback["overall_feedback"]), s_body))
        for s in ai_feedback["suggestions"][:6]:
            story.append(Paragraph(
                f"<b>{_safe(s.get('title'))}</b> ({_safe(s.get('section'))})<br/>"
                f"<i>Suggested:</i> {_safe(s.get('suggested_text', '')[:320])}<br/>"
                f"<font color='#64748B'>Why: {_safe(s.get('reason', '')[:200])}</font>",
                s_small,
            ))

    # Career Recommendations
    if career_recs and career_recs.get("recommendations"):
        story.append(Paragraph("5. Top Career Role Recommendations", s_h2))
        for rec in career_recs["recommendations"][:5]:
            story.append(Paragraph(
                f"• <b>{_safe(rec['title'])}</b> — {rec['compatibility_score']}% compatibility "
                f"(Missing core: {_safe(', '.join(rec.get('missing_core_skills', [])[:4]) or 'None')})",
                s_small,
            ))

    # Interview Preparation
    if interview_pack and interview_pack.get("questions"):
        story.append(Paragraph("6. Personalized Interview Preparation Questions", s_h2))
        for idx, q in enumerate(interview_pack["questions"][:6], start=1):
            story.append(Paragraph(
                f"<b>Q{idx} [{_safe(q.get('category'))} / {_safe(q.get('difficulty'))}]:</b> {_safe(q.get('question'))}<br/>"
                f"<font color='#475569'><i>Focus:</i> {_safe(', '.join(q.get('concepts_to_revise', [])))}</font>",
                s_small,
            ))

    doc.build(story)
    return buf.getvalue()
