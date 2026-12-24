"""
Advanced structured resume parser supporting:
- PDF (multi-page, single-column and multi-column aware via pdfplumber layout heuristics)
- DOCX (paragraphs + tables via python-docx)
- Plain text (UTF-8 / Latin-1)
- Optional OCR hook for scanned PDFs (pytesseract when enabled & installed)

Returns structured JSON with per-section extraction confidence and source evidence.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from typing import Optional

from app.core.config import get_settings
from app.core.errors import FileValidationError
from app.core.logging import get_logger
from app.core.security import sanitize_text_input
from app.services.skill_extractor import extract_skills_with_context

logger = get_logger("resume_parser")

# Canonical section header patterns
_SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "summary": re.compile(
        r"^(?:professional\s+summary|executive\s+summary|summary|profile|about(?:\s+me)?|objective|career\s+objective)\s*[:\-]?$",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(?:technical\s+skills|skills(?:\s+&\s+(?:tools|technologies|competencies))?|core\s+competencies|technologies|tech\s+stack|tools\s+(?:&|and)\s+technologies|skills\s+summary)\s*[:\-]?$",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(?:work\s+experience|professional\s+experience|experience|employment(?:\s+history)?|relevant\s+experience|career\s+history)\s*[:\-]?$",
        re.IGNORECASE,
    ),
    "internships": re.compile(
        r"^(?:internships?|internship\s+experience|industrial\s+training)\s*[:\-]?$",
        re.IGNORECASE,
    ),
    "projects": re.compile(
        r"^(?:projects?|academic\s+projects?|personal\s+projects?|selected\s+projects?|key\s+projects?|notable\s+projects?|project\s+experience)\s*[:\-]?$",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:education|academic\s+background|academics|educational\s+qualifications?)\s*[:\-]?$",
        re.IGNORECASE,
    ),
    "certifications": re.compile(
        r"^(?:certifications?|certificates?|licenses?\s*(?:&|and)\s*certifications?|professional\s+certifications?|courses?\s*(?:&|and)\s*certifications?)\s*[:\-]?$",
        re.IGNORECASE,
    ),
    "achievements": re.compile(
        r"^(?:achievements?|awards?|honors?(?:\s*(?:&|and)\s*awards?)?|accomplishments?|publications?|extracurricular(?:\s+activities)?)\s*[:\-]?$",
        re.IGNORECASE,
    ),
}

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.\-]?)?(?:\(?\d{2,5}\)?[\s.\-]?)\d{3,5}[\s.\-]?\d{3,5}\b")
_URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com|linkedin\.com|gitlab\.com|portfolio|leetcode\.com|kaggle\.com|huggingface\.co)/[^\s|,;)]+|https?://[^\s|,;)]+", re.IGNORECASE)
_DATE_RANGE_RE = re.compile(
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{4}|\d{4})\s*(?:[\-–—]|to)\s*(?:present|current|now|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{4}|\d{4})",
    re.IGNORECASE,
)
_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[•▪▸◦‣\-\*–—]|o\s+|\d+\.)\s+")


@dataclass
class ParsedResume:
    raw_text: str
    file_type: str
    page_count: int = 1
    is_multi_column: bool = False
    ocr_used: bool = False
    warnings: list[str] = field(default_factory=list)
    contact: dict = field(default_factory=dict)
    summary: str = ""
    skills: list[dict] = field(default_factory=list)
    experience: list[dict] = field(default_factory=list)
    internships: list[dict] = field(default_factory=list)
    projects: list[dict] = field(default_factory=list)
    education: list[dict] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)
    links: list[dict] = field(default_factory=list)
    sections_raw: dict[str, str] = field(default_factory=dict)
    estimated_years_experience: float = 0.0
    confidence: dict[str, float] = field(default_factory=dict)
    evidence: dict[str, list[str]] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "file_type": self.file_type,
            "page_count": self.page_count,
            "word_count": len(self.raw_text.split()),
            "is_multi_column": self.is_multi_column,
            "ocr_used": self.ocr_used,
            "warnings": self.warnings,
            "contact": self.contact,
            "summary": self.summary,
            "skills": self.skills,
            "experience": self.experience,
            "internships": self.internships,
            "projects": self.projects,
            "education": self.education,
            "certifications": self.certifications,
            "achievements": self.achievements,
            "links": self.links,
            "sections_present": sorted([k for k, v in self.sections_raw.items() if v.strip()]),
            "sections_raw": self.sections_raw,
            "estimated_years_experience": round(self.estimated_years_experience, 1),
            "confidence": {k: round(v, 2) for k, v in self.confidence.items()},
            "evidence": self.evidence,
            "raw_text": self.raw_text,
        }


def _detect_and_extract_pdf_page(page) -> tuple[str, bool]:
    """
    Extract text from a single pdfplumber page, handling common two-column layouts
    by checking for a vertical gutter near the horizontal midpoint.
    """
    width = page.width or 0
    height = page.height or 0
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False) or []

    if not words or width <= 0 or height <= 0:
        return page.extract_text() or "", False

    # Ignore header/footer bands when detecting column gutter
    body_words = [w for w in words if height * 0.10 < w["top"] < height * 0.92]
    if len(body_words) >= 24:
        mid = width / 2.0
        # Check if a clear gutter exists around 34%-66% of the page width
        best_split: Optional[float] = None
        best_min_cross = 10**9
        for frac in (0.34, 0.38, 0.42, 0.46, 0.50, 0.54, 0.58):
            split_x = width * frac
            crossing = sum(1 for w in body_words if w["x0"] < split_x - 4 and w["x1"] > split_x + 4)
            left_count = sum(1 for w in body_words if w["x1"] <= split_x)
            right_count = sum(1 for w in body_words if w["x0"] >= split_x)
            if left_count >= 12 and right_count >= 12 and crossing < best_min_cross:
                best_min_cross = crossing
                best_split = split_x

        # Treat as two-column only if very few words cross the vertical gutter
        if best_split is not None and best_min_cross <= max(2, int(len(body_words) * 0.03)):
            left_crop = page.crop((0, 0, best_split, height))
            right_crop = page.crop((best_split, 0, width, height))
            left_txt = (left_crop.extract_text(layout=False) or "").strip()
            right_txt = (right_crop.extract_text(layout=False) or "").strip()
            if left_txt and right_txt:
                return f"{left_txt}\n\n{right_txt}", True

    return (page.extract_text() or "").strip(), False


def _try_ocr_pdf(pdf_bytes: bytes) -> tuple[str, list[str]]:
    """Optional OCR fallback for scanned image-only PDFs."""
    settings = get_settings()
    if not settings.enable_ocr:
        return "", [
            "No embedded text found in this PDF. It appears to be scanned/image-based. "
            "Enable OCR (ENABLE_OCR=true with Tesseract installed) or upload a searchable PDF/DOCX/TXT."
        ]
    try:
        import pypdfium2 as pdfium
        import pytesseract
    except ImportError:
        return "", [
            "OCR is enabled but pytesseract/pypdfium2 is not installed. Upload a text-based PDF, DOCX, or TXT."
        ]

    pages_text: list[str] = []
    warnings: list[str] = []
    try:
        doc = pdfium.PdfDocument(pdf_bytes)
        for i in range(min(len(doc), 10)):
            bitmap = doc[i].render(scale=2.0)
            pil_image = bitmap.to_pil()
            txt = pytesseract.image_to_string(pil_image)
            if txt and txt.strip():
                pages_text.append(txt.strip())
    except Exception as exc:
        logger.warning("OCR fallback failed", extra={"extra_data": {"reason": str(exc)[:120]}})
        warnings.append("OCR attempted on scanned PDF but failed. Please ensure Tesseract is installed.")
    return "\n\n".join(pages_text), warnings


def extract_text_from_pdf(data: bytes) -> tuple[str, int, bool, bool, list[str]]:
    import pdfplumber

    warnings: list[str] = []
    pages_text: list[str] = []
    any_multi_col = False
    ocr_used = False

    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            page_count = len(pdf.pages)
            if page_count == 0:
                raise FileValidationError("PDF contains no pages.")
            for idx, page in enumerate(pdf.pages):
                try:
                    txt, is_mc = _detect_and_extract_pdf_page(page)
                    if is_mc:
                        any_multi_col = True
                    if txt:
                        pages_text.append(txt)
                    else:
                        warnings.append(f"Page {idx + 1} had no extractable text.")
                except Exception:
                    warnings.append(f"Page {idx + 1} could not be fully parsed.")
    except FileValidationError:
        raise
    except Exception as exc:
        msg = str(exc).lower()
        if "password" in msg or "encrypt" in msg:
            raise FileValidationError("This PDF is password-protected or encrypted. Please upload an unlocked copy.") from exc
        raise FileValidationError("Unable to parse this PDF file. It may be corrupted or malformed.") from exc

    full_text = "\n\n".join(pages_text).strip()
    if not full_text:
        ocr_text, ocr_warnings = _try_ocr_pdf(data)
        warnings.extend(ocr_warnings)
        if ocr_text.strip():
            full_text = ocr_text.strip()
            ocr_used = True
        else:
            raise FileValidationError(
                warnings[-1] if warnings else "Could not extract text from PDF. It may be image-only or empty."
            )

    if any_multi_col:
        warnings.append("Multi-column layout detected; column text was reordered sequentially. Review extracted sections for accuracy.")

    return sanitize_text_input(full_text), page_count, any_multi_col, ocr_used, warnings


def extract_text_from_docx(data: bytes) -> tuple[str, int, list[str]]:
    from docx import Document

    warnings: list[str] = []
    lines: list[str] = []
    try:
        doc = Document(io.BytesIO(data))
        for para in doc.paragraphs:
            txt = para.text.strip()
            if txt:
                lines.append(txt)
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text.strip()]
                if cells:
                    lines.append(" | ".join(dict.fromkeys(cells)))
    except Exception as exc:
        raise FileValidationError("Unable to parse DOCX document. It may be corrupted.") from exc

    full_text = "\n".join(lines).strip()
    if not full_text:
        raise FileValidationError("The DOCX file contains no readable text.")

    est_pages = max(1, (len(full_text.split()) + 449) // 450)
    return sanitize_text_input(full_text), est_pages, warnings


def extract_text_from_txt(data: bytes) -> tuple[str, int, list[str]]:
    warnings: list[str] = []
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1", errors="replace")
        warnings.append("File was decoded using Latin-1 fallback encoding.")

    text = sanitize_text_input(text)
    if not text:
        raise FileValidationError("The uploaded text file is empty.")
    est_pages = max(1, (len(text.split()) + 449) // 450)
    return text, est_pages, warnings


def _split_into_sections(text: str) -> tuple[str, dict[str, str]]:
    """Split resume text into header block + recognized canonical sections."""
    lines = text.splitlines()
    header_lines: list[str] = []
    sections: dict[str, list[str]] = {}
    current_section: Optional[str] = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            if current_section:
                sections[current_section].append("")
            continue

        # Normalize header candidate (strip trailing decorations/markdown hashes)
        candidate = re.sub(r"^[#*\-=_:|]+\s*|\s*[#*\-=_:|]+$", "", line).strip()
        matched_section: Optional[str] = None

        if 2 <= len(candidate) <= 48:
            for sec_name, pat in _SECTION_PATTERNS.items():
                if pat.match(candidate):
                    matched_section = sec_name
                    break

        if matched_section:
            current_section = matched_section
            sections.setdefault(current_section, [])
            continue

        if current_section is None:
            header_lines.append(line)
        else:
            sections[current_section].append(line)

    sec_strings = {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}
    return "\n".join(header_lines).strip(), sec_strings


def _extract_contact_and_links(header_text: str, full_text: str) -> tuple[dict, list[dict], float]:
    emails = _EMAIL_RE.findall(full_text)
    email = emails[0] if emails else None

    phones_raw = _PHONE_RE.findall(header_text or full_text[:600])
    phone = None
    for p in phones_raw:
        digits = re.sub(r"\D", "", p)
        if 8 <= len(digits) <= 15:
            phone = p.strip()
            break

    # Guess candidate name from first non-contact line of header
    name = None
    location = None
    for line in (header_text or full_text[:400]).splitlines():
        l = line.strip()
        if not l or "@" in l or "http" in l.lower() or "linkedin" in l.lower() or "github" in l.lower():
            continue
        if any(ch.isdigit() for ch in l) and len(re.findall(r"\d", l)) >= 4:
            continue
        if not name and 2 <= len(l.split()) <= 5 and len(l) <= 60:
            if not re.search(r"resume|curriculum|vitae|summary|experience|skills", l, re.IGNORECASE):
                name = l
                continue
        elif name and not location and len(l) <= 60 and ("," in l or re.search(r"\b(india|usa|uk|canada|remote|city|state)\b", l, re.IGNORECASE)):
            location = l

    links: list[dict] = []
    seen_urls: set[str] = set()
    for match in _URL_RE.findall(full_text):
        url = match.rstrip(".,;:)")
        if url.lower() in seen_urls:
            continue
        seen_urls.add(url.lower())
        low = url.lower()
        if "github.com" in low:
            ltype = "github"
        elif "linkedin.com" in low:
            ltype = "linkedin"
        elif "leetcode.com" in low:
            ltype = "leetcode"
        elif "kaggle.com" in low:
            ltype = "kaggle"
        else:
            ltype = "portfolio"
        links.append({"type": ltype, "url": url if url.startswith("http") else f"https://{url}"})

    conf = 0.0
    if name:
        conf += 0.35
    if email:
        conf += 0.35
    if phone:
        conf += 0.15
    if links:
        conf += 0.15

    return {"name": name, "email": email, "phone": phone, "location": location}, links, min(1.0, conf)


def _estimate_years_from_ranges(text: str) -> float:
    """Estimate total experience duration from year ranges, merging overlaps."""
    if not text:
        return 0.0
    current_year = 2026
    intervals: list[tuple[int, int]] = []
    for m in _DATE_RANGE_RE.findall(text):
        years = re.findall(r"\d{4}", m)
        if not years:
            continue
        start_y = int(years[0])
        if re.search(r"present|current|now", m, re.IGNORECASE):
            end_y = current_year
        elif len(years) >= 2:
            end_y = int(years[1])
        else:
            end_y = start_y + 1
        if 1985 <= start_y <= current_year and start_y <= end_y <= current_year + 1:
            intervals.append((start_y, max(start_y + 1 if end_y == start_y else end_y, start_y)))

    if not intervals:
        # Check explicit statement like "3+ years of experience"
        exp_m = re.search(r"(\d+(?:\.\d+)?)\+?\s*years?\s+(?:of\s+)?(?:professional\s+|industry\s+)?experience", text, re.IGNORECASE)
        if exp_m:
            return min(40.0, float(exp_m.group(1)))
        return 0.0

    intervals.sort()
    merged: list[list[int]] = [[intervals[0][0], intervals[0][1]]]
    for s, e in intervals[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    total = sum(e - s for s, e in merged)
    return float(min(40, max(0, total)))


def _parse_block_entries(section_text: str, default_kind: str = "entry") -> list[dict]:
    """Parse experience, internship, or project sections into structured blocks with bullets."""
    if not section_text:
        return []

    lines = [l.strip() for l in section_text.splitlines() if l.strip()]
    entries: list[dict] = []
    current: Optional[dict] = None

    for line in lines:
        is_bullet = bool(_BULLET_PREFIX_RE.match(line))
        has_date = bool(_DATE_RANGE_RE.search(line))
        # Detect a new header entry (non-bullet line with a date, pipe separator, or short title)
        if not is_bullet and (
            current is None
            or has_date
            or ("|" in line and len(line) <= 120)
            or (len(current["bullets"]) >= 2 and len(line) <= 85 and not line.endswith("."))
        ):
            if current is not None:
                entries.append(current)
            date_m = _DATE_RANGE_RE.search(line)
            date_str = date_m.group(0) if date_m else None
            title_clean = line.replace(date_str, "").strip(" |–—,-") if date_str else line
            current = {
                "title": title_clean[:140],
                "date_range": date_str,
                "kind": default_kind,
                "bullets": [],
                "raw": line,
            }
        else:
            cleaned = _BULLET_PREFIX_RE.sub("", line).strip()
            if current is None:
                current = {"title": cleaned[:100], "date_range": None, "kind": default_kind, "bullets": [], "raw": line}
            else:
                if is_bullet or len(cleaned) > 35:
                    current["bullets"].append(cleaned)
                else:
                    # Subtitle/organization line
                    current["subtitle"] = cleaned
                current["raw"] += "\n" + line

    if current is not None:
        entries.append(current)
    return entries


def _parse_education(section_text: str) -> list[dict]:
    if not section_text:
        return []
    degree_re = re.compile(
        r"\b(b\.?tech|b\.?e\.?|b\.?s\.?|b\.?sc|bachelor|m\.?tech|m\.?e\.?|m\.?s\.?|m\.?sc|master|mba|ph\.?d|doctorate|diploma)\b",
        re.IGNORECASE,
    )
    gpa_re = re.compile(r"\b(?:cgpa|gpa)\s*[:\-]?\s*(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?)", re.IGNORECASE)
    entries: list[dict] = []
    for block in re.split(r"\n{2,}", section_text):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        joined = " | ".join(lines)
        deg_m = degree_re.search(joined)
        date_m = _DATE_RANGE_RE.search(joined) or re.search(r"\b(19|20)\d{2}\b", joined)
        gpa_m = gpa_re.search(joined)
        entries.append(
            {
                "degree": deg_m.group(0) if deg_m else None,
                "details": joined[:240],
                "date_range": date_m.group(0) if date_m else None,
                "gpa": gpa_m.group(1) if gpa_m else None,
            }
        )
    return entries


def _parse_bullet_list(section_text: str) -> list[str]:
    if not section_text:
        return []
    items: list[str] = []
    for line in section_text.splitlines():
        cleaned = _BULLET_PREFIX_RE.sub("", line.strip()).strip()
        if cleaned:
            items.append(cleaned)
    return items


def parse_resume_text(text: str, file_type: str = "txt", page_count: int = 1, is_multi_column: bool = False, ocr_used: bool = False, warnings: Optional[list[str]] = None) -> ParsedResume:
    """Parse cleaned resume text into structured sections with confidence & evidence."""
    cleaned_text = sanitize_text_input(text)
    if not cleaned_text:
        raise FileValidationError("Resume text is empty.")

    header_text, sections_raw = _split_into_sections(cleaned_text)
    contact, links, contact_conf = _extract_contact_and_links(header_text, cleaned_text)

    summary = sections_raw.get("summary", "")
    experience = _parse_block_entries(sections_raw.get("experience", ""), default_kind="work")
    internships = _parse_block_entries(sections_raw.get("internships", ""), default_kind="internship")
    projects = _parse_block_entries(sections_raw.get("projects", ""), default_kind="project")
    education = _parse_education(sections_raw.get("education", ""))
    certifications = _parse_bullet_list(sections_raw.get("certifications", ""))
    achievements = _parse_bullet_list(sections_raw.get("achievements", ""))

    # Extract skills with section provenance
    skill_matches = extract_skills_with_context(cleaned_text, sections=sections_raw, include_negated=False)
    skills = [m.to_dict() for m in sorted(skill_matches.values(), key=lambda x: x.display_name)]

    # Experience duration based primarily on work experience (internships counted at 0.5x max)
    work_years = _estimate_years_from_ranges(sections_raw.get("experience", ""))
    if work_years == 0.0:
        work_years = _estimate_years_from_ranges(summary)
    intern_years = _estimate_years_from_ranges(sections_raw.get("internships", ""))
    estimated_years = work_years + (0.5 * intern_years if work_years == 0 else 0.0)

    # Per-section extraction confidence & short source evidence
    confidence = {
        "contact": contact_conf,
        "summary": 0.9 if summary else 0.0,
        "skills": min(0.95, 0.5 + 0.03 * len(skills)) if skills else 0.0,
        "experience": 0.9 if experience else (0.6 if internships else 0.0),
        "internships": 0.85 if internships else 0.0,
        "projects": 0.9 if projects else 0.0,
        "education": 0.9 if education else 0.0,
        "certifications": 0.85 if certifications else 0.0,
        "achievements": 0.85 if achievements else 0.0,
    }
    evidence: dict[str, list[str]] = {
        "contact": [x for x in [contact.get("name"), contact.get("email"), contact.get("phone")] if x],
        "summary": [summary[:180]] if summary else [],
        "experience": [e["title"] for e in experience[:3]],
        "internships": [e["title"] for e in internships[:3]],
        "projects": [p["title"] for p in projects[:3]],
        "education": [ed["details"][:140] for ed in education[:2]],
        "certifications": certifications[:3],
        "achievements": achievements[:3],
    }

    return ParsedResume(
        raw_text=cleaned_text,
        file_type=file_type,
        page_count=page_count,
        is_multi_column=is_multi_column,
        ocr_used=ocr_used,
        warnings=list(warnings or []),
        contact=contact,
        summary=summary,
        skills=skills,
        experience=experience,
        internships=internships,
        projects=projects,
        education=education,
        certifications=certifications,
        achievements=achievements,
        links=links,
        sections_raw=sections_raw,
        estimated_years_experience=estimated_years,
        confidence=confidence,
        evidence=evidence,
    )


def parse_resume_bytes(data: bytes, extension: str) -> ParsedResume:
    ext = extension.lower()
    if ext == ".pdf":
        text, pages, is_mc, ocr_used, warns = extract_text_from_pdf(data)
        return parse_resume_text(text, file_type="pdf", page_count=pages, is_multi_column=is_mc, ocr_used=ocr_used, warnings=warns)
    if ext == ".docx":
        text, pages, warns = extract_text_from_docx(data)
        return parse_resume_text(text, file_type="docx", page_count=pages, warnings=warns)
    if ext == ".txt":
        text, pages, warns = extract_text_from_txt(data)
        return parse_resume_text(text, file_type="txt", page_count=pages, warnings=warns)
    raise FileValidationError(f"Unsupported file extension: {ext}")
