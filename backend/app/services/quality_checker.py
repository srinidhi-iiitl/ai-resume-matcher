"""
Dedicated Resume Quality Checker.
Checks missing sections, weak action verbs, long bullets, repetitive phrasing,
missing measurable impact, formatting consistency, keyword stuffing,
unclear project descriptions, parsing risks, and length vs experience.
"""
from __future__ import annotations

import re
from collections import Counter

WEAK_VERBS: set[str] = {
    "worked", "helped", "assisted", "responsible", "did", "made", "handled",
    "participated", "involved", "tasked", "tried", "used", "learned",
    "supported", "contributed", "was", "were", "managed to", "dealt",
}

STRONG_VERBS: list[str] = [
    "Engineered", "Architected", "Implemented", "Optimized", "Automated",
    "Designed", "Built", "Reduced", "Increased", "Accelerated", "Launched",
    "Led", "Mentored", "Delivered", "Integrated", "Refactored", "Deployed",
]

_METRIC_RE = re.compile(
    r"(\d+(?:\.\d+)?\s*%|\$\s?\d[\d,.]*[KMBkmb]?|\b\d+[xX]\b|\b\d+\s*(?:ms|s|sec|seconds|mins|minutes|hours|days|users|requests|req/s|rps|qps|customers|clients|repos|pipelines|models|endpoints|pages|rows|records|gb|mb|tb|k|m)\+?)",
    re.IGNORECASE,
)


def _extract_all_bullets(resume_parsed: dict) -> list[dict]:
    bullets: list[dict] = []
    for section_key in ("experience", "internships", "projects"):
        for entry in resume_parsed.get(section_key, []):
            title = entry.get("title", section_key.title())
            for b in entry.get("bullets", []):
                if b and b.strip():
                    bullets.append({"section": section_key, "entry": title, "text": b.strip()})
    return bullets


def check_resume_quality(resume_parsed: dict) -> dict:
    """Run deterministic automated resume quality checks with clear limitation notes."""
    issues: list[dict] = []
    raw_text = resume_parsed.get("raw_text", "")
    word_count = len(raw_text.split())
    sections_present = set(resume_parsed.get("sections_present", []))
    years_exp = float(resume_parsed.get("estimated_years_experience", 0.0) or 0.0)
    page_count = int(resume_parsed.get("page_count", 1) or 1)
    bullets = _extract_all_bullets(resume_parsed)

    # 1. Missing important sections
    recommended_sections = [
        ("summary", "Professional Summary", "medium"),
        ("skills", "Technical Skills", "high"),
        ("projects", "Projects", "medium"),
        ("education", "Education", "high"),
    ]
    missing_sections = []
    for key, label, sev in recommended_sections:
        if key not in sections_present:
            missing_sections.append(label)
            issues.append(
                {
                    "category": "missing_section",
                    "severity": sev,
                    "title": f"Missing {label} section",
                    "detail": f"Could not detect a dedicated '{label}' heading in the resume.",
                    "suggestion": f"Add a clearly labeled '{label}' section heading using standard text (not an image).",
                }
            )
    if "experience" not in sections_present and "internships" not in sections_present:
        missing_sections.append("Experience / Internships")
        issues.append(
            {
                "category": "missing_section",
                "severity": "high",
                "title": "Missing Experience or Internships section",
                "detail": "No work experience or internship heading was detected.",
                "suggestion": "Add an Experience or Internships section. If you are a student, emphasize substantial academic/open-source projects.",
            }
        )

    # 2. Weak action verbs
    weak_verb_hits: list[dict] = []
    for b in bullets:
        first_word = re.sub(r"[^a-zA-Z]", "", b["text"].split()[0]).lower() if b["text"].split() else ""
        low = b["text"].lower()
        hit = None
        if first_word in WEAK_VERBS:
            hit = first_word
        elif low.startswith("responsible for"):
            hit = "responsible for"
        elif low.startswith("worked on"):
            hit = "worked on"
        elif low.startswith("helped to") or low.startswith("helped with"):
            hit = "helped"
        if hit:
            weak_verb_hits.append({"section": b["section"], "bullet": b["text"], "weak_verb": hit})

    if weak_verb_hits:
        issues.append(
            {
                "category": "weak_action_verbs",
                "severity": "medium",
                "title": f"{len(weak_verb_hits)} bullet(s) start with weak or passive phrasing",
                "detail": f"Examples: '{weak_verb_hits[0]['weak_verb']}' in \"{weak_verb_hits[0]['bullet'][:90]}...\"",
                "suggestion": f"Lead bullets with strong ownership verbs such as {', '.join(STRONG_VERBS[:6])}.",
            }
        )

    # 3. Excessively long bullets
    long_bullets = [b for b in bullets if len(b["text"].split()) > 32]
    if long_bullets:
        issues.append(
            {
                "category": "long_bullets",
                "severity": "medium",
                "title": f"{len(long_bullets)} excessively long bullet point(s)",
                "detail": f"Bullets over 32 words hurt scannability. Longest has {max(len(b['text'].split()) for b in long_bullets)} words.",
                "suggestion": "Split dense bullets into concise 1–2 line achievements (roughly 12–28 words each).",
            }
        )

    # 4. Missing measurable achievements
    unquantified = [b for b in bullets if not _METRIC_RE.search(b["text"])]
    quantified_count = len(bullets) - len(unquantified)
    if bullets and quantified_count / len(bullets) < 0.35:
        issues.append(
            {
                "category": "missing_metrics",
                "severity": "high",
                "title": "Low use of measurable outcomes",
                "detail": f"Only {quantified_count} of {len(bullets)} extracted bullet points contain numbers, percentages, latency, scale, or counts.",
                "suggestion": "Add real, verifiable metrics where available (e.g., '[X]% latency reduction', '[N]+ active users', '[Y] tests added'). Never fabricate metrics.",
            }
        )

    # 5. Repetitive content / overused bullet openers
    opener_counts = Counter(
        re.sub(r"[^a-zA-Z]", "", b["text"].split()[0]).lower()
        for b in bullets
        if b["text"].split()
    )
    repeated_openers = [(w, c) for w, c in opener_counts.items() if w and c >= 3]
    repeated_phrases: list[str] = []
    # Check duplicate/near-duplicate bullets
    seen_norm: set[str] = set()
    dup_count = 0
    for b in bullets:
        norm = re.sub(r"\W+", " ", b["text"].lower()).strip()
        if norm in seen_norm:
            dup_count += 1
        seen_norm.add(norm)
    if repeated_openers:
        repeated_phrases.extend([f"'{w}' used to start {c} bullets" for w, c in repeated_openers[:4]])
    if repeated_openers or dup_count:
        issues.append(
            {
                "category": "repetitive_content",
                "severity": "low" if not dup_count else "medium",
                "title": "Repetitive wording detected",
                "detail": "; ".join(repeated_phrases + ([f"{dup_count} duplicate bullet(s)"] if dup_count else [])),
                "suggestion": "Vary action verbs and remove redundant statements so each bullet adds unique signal.",
            }
        )

    # 6. Keyword stuffing heuristic
    words_alpha = re.findall(r"\b[a-zA-Z]{4,}\b", raw_text.lower())
    stop = {"with", "that", "this", "from", "have", "using", "used", "into", "over", "across", "their", "your", "team", "work", "built", "developed"}
    filtered_words = [w for w in words_alpha if w not in stop]
    stuffed_terms: list[dict] = []
    if len(filtered_words) >= 80:
        wc = Counter(filtered_words)
        for term, cnt in wc.most_common(10):
            density = cnt / len(filtered_words)
            if cnt >= 12 and density >= 0.045:
                stuffed_terms.append({"term": term, "count": cnt, "density_percent": round(density * 100, 1)})
    if stuffed_terms:
        issues.append(
            {
                "category": "keyword_stuffing",
                "severity": "medium",
                "title": "Possible keyword stuffing detected",
                "detail": ", ".join(f"'{t['term']}' ({t['count']}x, {t['density_percent']}%)" for t in stuffed_terms[:4]),
                "suggestion": "Weave keywords naturally inside accomplishments rather than repeating them excessively.",
            }
        )

    # 7. Unclear project descriptions
    unclear_projects = []
    for p in resume_parsed.get("projects", []):
        p_bullets = p.get("bullets", [])
        if not p_bullets or sum(len(x.split()) for x in p_bullets) < 12:
            unclear_projects.append(p.get("title", "Unnamed project"))
    if unclear_projects:
        issues.append(
            {
                "category": "unclear_projects",
                "severity": "medium",
                "title": f"{len(unclear_projects)} project(s) lack detailed technical descriptions",
                "detail": f"Projects needing context: {', '.join(unclear_projects[:3])}",
                "suggestion": "For each project, state: (1) problem solved, (2) stack & design choice, and (3) verifiable outcome/scale.",
            }
        )

    # 8. Parsing & formatting risks
    if resume_parsed.get("is_multi_column"):
        issues.append(
            {
                "category": "parsing_difficulty",
                "severity": "medium",
                "title": "Multi-column layout detected",
                "detail": "Multi-column PDFs can scramble reading order in legacy ATS parsers.",
                "suggestion": "Consider keeping an ATS-friendly single-column version for online portals.",
            }
        )
    if resume_parsed.get("ocr_used"):
        issues.append(
            {
                "category": "parsing_difficulty",
                "severity": "high",
                "title": "Scanned/image-based PDF detected",
                "detail": "Text had to be extracted via OCR, which frequently introduces typos and drops symbols.",
                "suggestion": "Export your resume directly from Word, Google Docs, or LaTeX as selectable text PDF.",
            }
        )
    if not resume_parsed.get("contact", {}).get("email"):
        issues.append(
            {
                "category": "formatting_consistency",
                "severity": "high",
                "title": "No email address detected",
                "detail": "Contact email was not extracted from the document text.",
                "suggestion": "Place your email in standard body text (avoid embedding it inside header graphics/icons).",
            }
        )

    # 9. Length vs experience heuristic
    if word_count < 160:
        issues.append(
            {
                "category": "length",
                "severity": "medium",
                "title": "Resume appears unusually brief",
                "detail": f"Extracted {word_count} words across {page_count} page(s).",
                "suggestion": "Expand descriptions of your key projects, technical decisions, and measurable results (typically 350–650 words for 1 page).",
            }
        )
    elif years_exp < 5 and (page_count >= 3 or word_count > 950):
        issues.append(
            {
                "category": "length",
                "severity": "medium",
                "title": "Resume may be too long for estimated experience",
                "detail": f"Extracted ~{word_count} words across {page_count} page(s) with ~{years_exp:g} estimated year(s) of experience.",
                "suggestion": "Tighten older or low-signal items to target 1 page (students/early-career) or 1–2 concise pages.",
            }
        )
    elif word_count > 1400:
        issues.append(
            {
                "category": "length",
                "severity": "low",
                "title": "Very dense resume text",
                "detail": f"Extracted {word_count} words across {page_count} page(s).",
                "suggestion": "Trim redundant phrases to keep the most role-relevant impact prominent.",
            }
        )

    # Compute transparent quality score (deductions capped sensibly)
    penalties = {"high": 12.0, "medium": 6.5, "low": 3.0}
    total_penalty = sum(penalties.get(i["severity"], 5.0) for i in issues)
    quality_score = round(max(20.0, min(100.0, 100.0 - total_penalty)), 1)

    return {
        "quality_score": quality_score,
        "metrics": {
            "word_count": word_count,
            "page_count": page_count,
            "bullet_count": len(bullets),
            "quantified_bullets": quantified_count,
            "quantified_ratio_percent": round((quantified_count / len(bullets)) * 100, 1) if bullets else 0.0,
            "weak_verb_count": len(weak_verb_hits),
            "long_bullet_count": len(long_bullets),
            "missing_section_count": len(missing_sections),
        },
        "weak_verb_bullets": weak_verb_hits[:12],
        "long_bullets": [
            {"section": b["section"], "words": len(b["text"].split()), "bullet": b["text"]}
            for b in long_bullets[:8]
        ],
        "unquantified_bullets": [b["text"] for b in unquantified[:10]],
        "repeated_openers": [{"word": w, "count": c} for w, c in repeated_openers],
        "stuffed_terms": stuffed_terms,
        "issues": issues,
        "limitations_note": (
            "Automated text-based checks cannot inspect visual typography, exact margins, font pairings, "
            "whitespace balance, or embedded vector graphics inside PDFs. Always visually review your final export."
        ),
    }
