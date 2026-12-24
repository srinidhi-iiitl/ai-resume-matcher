"""
Job Description Analyzer.
Extracts required/preferred skills, experience expectations, education,
certifications, responsibilities, seniority level, role category,
important keywords, and a plain-language summary.
"""
from __future__ import annotations

import re
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.security import sanitize_text_input
from app.services.skill_extractor import classify_jd_skills

_SENIORITY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("intern", re.compile(r"\b(intern|internship|trainee|apprentice)\b", re.IGNORECASE)),
    ("entry", re.compile(r"\b(entry[\s\-]level|junior|fresher|new\s+grad|graduate|associate|sde[\s\-]?1|0[\s\-]2\s*years?)\b", re.IGNORECASE)),
    ("lead", re.compile(r"\b(staff|principal|architect|director|vp|head\s+of|engineering\s+manager|lead\s+engineer|tech\s+lead)\b", re.IGNORECASE)),
    ("senior", re.compile(r"\b(senior|sr\.?|sde[\s\-]?[23]|5\+?\s*years?|6\+?\s*years?|7\+?\s*years?|8\+?\s*years?)\b", re.IGNORECASE)),
    ("mid", re.compile(r"\b(mid[\s\-]level|intermediate|2[\s\-]5\s*years?|3\+?\s*years?|4\+?\s*years?)\b", re.IGNORECASE)),
]

_ROLE_CATEGORY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AI / ML Engineer", re.compile(r"\b(machine\s+learning|ai\s+engineer|ml\s+engineer|deep\s+learning|nlp\s+engineer|genai|generative\s+ai|llm)\b", re.IGNORECASE)),
    ("Data Scientist", re.compile(r"\b(data\s+scientist|data\s+science|applied\s+scientist|research\s+scientist)\b", re.IGNORECASE)),
    ("Data Engineer", re.compile(r"\b(data\s+engineer|etl|data\s+pipeline|spark|airflow|snowflake|bigquery)\b", re.IGNORECASE)),
    ("Data Analyst", re.compile(r"\b(data\s+analyst|business\s+analyst|bi\s+analyst|analytics\s+engineer|tableau|power\s*bi)\b", re.IGNORECASE)),
    ("DevOps / SRE Engineer", re.compile(r"\b(devops|sre|site\s+reliability|platform\s+engineer|ci/cd|kubernetes)\b", re.IGNORECASE)),
    ("Cloud Engineer", re.compile(r"\b(cloud\s+engineer|cloud\s+architect|aws\s+engineer|gcp|azure\s+engineer)\b", re.IGNORECASE)),
    ("Frontend Developer", re.compile(r"\b(frontend|front[\s\-]end|ui\s+developer|react\s+developer|web\s+designer)\b", re.IGNORECASE)),
    ("Backend Developer", re.compile(r"\b(backend|back[\s\-]end|api\s+developer|server[\s\-]side)\b", re.IGNORECASE)),
    ("Full-Stack Developer", re.compile(r"\b(full[\s\-]?stack|mern|mean|software\s+developer)\b", re.IGNORECASE)),
    ("Software Development Engineer", re.compile(r"\b(software\s+(?:development\s+)?engineer|sde|swe|software\s+engineering)\b", re.IGNORECASE)),
]

_CERT_PATTERNS = re.compile(
    r"\b("
    r"aws\s+certified[^\n,;.]*|"
    r"google\s+cloud\s+certified[^\n,;.]*|"
    r"azure\s+certified[^\n,;.]*|"
    r"ckad|cka|cks|"
    r"cissp|ceh|security\+|comptia[^\n,;.]*|"
    r"pmp|scrum\s+master|csm|"
    r"oracle\s+certified[^\n,;.]*"
    r")",
    re.IGNORECASE,
)

_EDU_RE = re.compile(
    r"\b("
    r"b\.?tech|b\.?e\.?|b\.?s\.?|b\.?sc|bachelor(?:'s)?(?:\s+degree)?|"
    r"m\.?tech|m\.?e\.?|m\.?s\.?|m\.?sc|master(?:'s)?(?:\s+degree)?|"
    r"ph\.?d|doctorate|mba|computer\s+science|data\s+science|software\s+engineering|related\s+field"
    r")[^\n]{0,75}",
    re.IGNORECASE,
)


def _extract_experience_years(text: str) -> tuple[Optional[float], Optional[float], Optional[str]]:
    # Pattern like "2-4 years" or "3 to 5 years"
    range_m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:[\-–—]|to)\s*(\d+(?:\.\d+)?)\s*\+?\s*years?\b", text, re.IGNORECASE)
    if range_m:
        return float(range_m.group(1)), float(range_m.group(2)), range_m.group(0)
    # Pattern like "3+ years" or "minimum 2 years"
    min_m = re.search(r"(?:minimum|at\s+least)?\s*\b(\d+(?:\.\d+)?)\s*\+?\s*years?\s+(?:of\s+)?(?:relevant\s+|professional\s+|hands-on\s+|industry\s+)?experience\b", text, re.IGNORECASE)
    if min_m:
        return float(min_m.group(1)), None, min_m.group(0).strip()
    plus_m = re.search(r"\b(\d+)\+\s*years?\b", text, re.IGNORECASE)
    if plus_m:
        return float(plus_m.group(1)), None, plus_m.group(0)
    return None, None, None


def _extract_responsibilities(text: str) -> list[str]:
    lines = text.splitlines()
    resp_lines: list[str] = []
    in_resp = False
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if re.match(r"^(?:responsibilities|key\s+responsibilities|what\s+you(?:'ll|\s+will)\s+do|your\s+role|duties)\s*[:\-]?$", s, re.IGNORECASE):
            in_resp = True
            continue
        if in_resp and re.match(r"^(?:requirements?|qualifications?|preferred|nice[\s\-]to[\s\-]have|benefits|about\s+us|skills?)\s*[:\-]?$", s, re.IGNORECASE):
            in_resp = False
            continue
        if in_resp:
            cleaned = re.sub(r"^\s*[•▪▸\-\*–—\d.]+\s*", "", s).strip()
            if len(cleaned) >= 15:
                resp_lines.append(cleaned)
    # Fallback: pick action-oriented bullet lines
    if not resp_lines:
        for line in lines:
            s = line.strip()
            if re.match(r"^[•▪▸\-\*]", s):
                cleaned = re.sub(r"^\s*[•▪▸\-\*]+\s*", "", s).strip()
                if 20 <= len(cleaned) <= 220:
                    resp_lines.append(cleaned)
    return resp_lines[:12]


def _extract_top_keywords(text: str, top_k: int = 18) -> list[str]:
    try:
        vec = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=80,
            token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9+#.\-]{1,}\b",
        )
        matrix = vec.fit_transform([text])
        features = vec.get_feature_names_out()
        scores = matrix.toarray()[0]
        ranked = sorted(zip(features, scores), key=lambda kv: -kv[1])
        return [term for term, _ in ranked[:top_k]]
    except ValueError:
        return []


def analyze_job_description(jd_text: str, resume_parsed: Optional[dict] = None) -> dict:
    """
    Analyze a job description into structured fields.
    When `resume_parsed` is provided, also classify requirements as supported, missing, or undetermined.
    """
    cleaned = sanitize_text_input(jd_text)
    if not cleaned:
        return {
            "required_skills": [],
            "preferred_skills": [],
            "experience_years_min": None,
            "experience_years_max": None,
            "experience_evidence": None,
            "education_requirements": [],
            "certifications": [],
            "responsibilities": [],
            "seniority_level": "unspecified",
            "role_category": "General Technical Role",
            "important_keywords": [],
            "plain_language_summary": "No job description text provided.",
            "requirement_status": [],
        }

    jd_skills = classify_jd_skills(cleaned)
    req_skills = [m.to_dict() for m in sorted(jd_skills.values(), key=lambda x: x.display_name) if m.importance == "required"]
    pref_skills = [m.to_dict() for m in sorted(jd_skills.values(), key=lambda x: x.display_name) if m.importance == "preferred"]

    exp_min, exp_max, exp_ev = _extract_experience_years(cleaned)

    seniority = "mid"
    # Prefer heading/first 350 chars for title-level seniority
    title_block = cleaned[:350]
    for label, pat in _SENIORITY_PATTERNS:
        if pat.search(title_block):
            seniority = label
            break
    else:
        for label, pat in _SENIORITY_PATTERNS:
            if pat.search(cleaned):
                seniority = label
                break
        if exp_min is not None:
            if exp_min == 0:
                seniority = "entry"
            elif exp_min >= 5:
                seniority = "senior"
            elif exp_min >= 2:
                seniority = "mid"
            else:
                seniority = "entry"

    role_category = "Software Development Engineer"
    for label, pat in _ROLE_CATEGORY_PATTERNS:
        if pat.search(title_block):
            role_category = label
            break
    else:
        for label, pat in _ROLE_CATEGORY_PATTERNS:
            if pat.search(cleaned):
                role_category = label
                break

    edu_reqs: list[str] = []
    for m in _EDU_RE.finditer(cleaned):
        snippet = re.sub(r"\s+", " ", m.group(0)).strip(" ,;.")
        if snippet and snippet.lower() not in {e.lower() for e in edu_reqs}:
            edu_reqs.append(snippet)
    edu_reqs = edu_reqs[:5]

    certs = list(dict.fromkeys([re.sub(r"\s+", " ", m).strip(" ,;.") for m in _CERT_PATTERNS.findall(cleaned)]))[:8]
    responsibilities = _extract_responsibilities(cleaned)
    keywords = _extract_top_keywords(cleaned)

    # Plain-language summary
    req_names = [s["display_name"] for s in req_skills if s.get("is_technical")][:6]
    pref_names = [s["display_name"] for s in pref_skills if s.get("is_technical")][:4]
    exp_phrase = (
        f"{exp_min:g}–{exp_max:g} years of experience"
        if exp_min is not None and exp_max is not None
        else (f"{exp_min:g}+ years of experience" if exp_min is not None else "unspecified experience duration")
    )
    summary_parts = [
        f"This appears to be a {seniority}-level {role_category} role expecting {exp_phrase}."
    ]
    if req_names:
        summary_parts.append(f"Core technical expectations include {', '.join(req_names)}.")
    if pref_names:
        summary_parts.append(f"Bonus/preferred skills include {', '.join(pref_names)}.")
    if edu_reqs:
        summary_parts.append(f"Education mentions: {edu_reqs[0]}.")
    plain_summary = " ".join(summary_parts)

    # Requirement status against resume
    requirement_status: list[dict] = []
    if resume_parsed is not None:
        res_skill_set = {s["canonical"] for s in resume_parsed.get("skills", [])}
        res_years = float(resume_parsed.get("estimated_years_experience", 0.0) or 0.0)
        res_edu_text = " ".join(e.get("details", "") for e in resume_parsed.get("education", [])).lower()
        res_cert_text = " ".join(resume_parsed.get("certifications", [])).lower()

        for s in req_skills + pref_skills:
            status = "supported" if s["canonical"] in res_skill_set else "missing"
            requirement_status.append(
                {
                    "type": f"{s['importance']}_skill",
                    "requirement": s["display_name"],
                    "status": status,
                    "detail": (
                        f"Confirmed in resume."
                        if status == "supported"
                        else f"Not confirmed in extracted resume text."
                    ),
                }
            )
        if exp_min is not None:
            if res_years <= 0.0:
                status, detail = "undetermined", "Could not reliably extract total work duration from resume dates."
            elif res_years >= exp_min:
                status, detail = "supported", f"Estimated {res_years:g} yrs vs {exp_min:g}+ yrs expected."
            else:
                status, detail = "missing", f"Estimated {res_years:g} yrs vs {exp_min:g}+ yrs expected."
            requirement_status.append(
                {"type": "experience", "requirement": f"{exp_min:g}+ years experience", "status": status, "detail": detail}
            )
        if edu_reqs:
            if not res_edu_text:
                status, detail = "undetermined", "No education section detected in the resume."
            elif any(tok in res_edu_text for tok in ("b.tech", "b.e", "b.s", "bachelor", "m.tech", "m.s", "master", "phd", "computer science", "engineering")):
                status, detail = "supported", "Education credentials appear aligned; verify exact degree requirement manually."
            else:
                status, detail = "undetermined", "Education present, manual review recommended to verify degree match."
            requirement_status.append(
                {"type": "education", "requirement": edu_reqs[0], "status": status, "detail": detail}
            )
        for c in certs:
            c_low = c.lower()
            if not res_cert_text:
                status, detail = "missing", "No certifications section found."
            elif any(word in res_cert_text for word in c_low.split() if len(word) > 3):
                status, detail = "supported", "Related certification detected in resume."
            else:
                status, detail = "missing", "Certification not found in resume."
            requirement_status.append(
                {"type": "certification", "requirement": c, "status": status, "detail": detail}
            )

    return {
        "required_skills": req_skills,
        "preferred_skills": pref_skills,
        "experience_years_min": exp_min,
        "experience_years_max": exp_max,
        "experience_evidence": exp_ev,
        "education_requirements": edu_reqs,
        "certifications": certs,
        "responsibilities": responsibilities,
        "seniority_level": seniority,
        "role_category": role_category,
        "important_keywords": keywords,
        "plain_language_summary": plain_summary,
        "requirement_status": requirement_status,
    }
