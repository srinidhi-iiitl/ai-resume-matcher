"""
Context-aware NLP skill extraction engine.
Fixes regex boundaries for special skills (C++, C#, .NET, Node.js, etc.),
supports alias normalization, negation detection, spaCy noun-chunk hints,
required vs preferred classification, and transferable/related skill mapping.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.taxonomy import (
    ALIAS_TO_CANONICAL,
    CATEGORY_LABELS,
    SKILL_BY_CANONICAL,
    SKILL_ENTRIES,
)

logger = get_logger("skill_extractor")


# Recruiting/screening/non-hands-on context (e.g., "Screened resumes mentioning Python, FastAPI, Docker")
_RECRUITING_CONTEXT_RE = re.compile(
    r"\b("
    r"screened|screening|sourced|sourcing|shortlisted|shortlisting|recruited|recruiting|"
    r"hired\s+for|hiring\s+for|hiring\s+pipeline|resumes?\s+mentioning|profiles?\s+with|"
    r"candidates?\s+(?:with|skilled\s+in|experienced\s+in|having|knowing)|"
    r"applicants?\s+(?:with|skilled\s+in|experienced\s+in)|"
    r"coordinated\s+interviews?\s+for|scheduled\s+interviews?\s+for|"
    r"talent\s+acquisition\s+for|headhunted|job\s+descriptions?\s+(?:requiring|mentioning|for)"
    r")\b",
    re.IGNORECASE,
)

# Currently learning / aspirational context (not yet confirmed hands-on proficiency)
_LEARNING_CONTEXT_RE = re.compile(
    r"\b("
    r"currently\s+learning|still\s+learning|learning\s+to\s+use|want\s+to\s+learn|"
    r"looking\s+to\s+learn|planning\s+to\s+learn|eager\s+to\s+learn|hoping\s+to\s+learn|"
    r"studying\s+(?:the\s+basics\s+of|fundamentals\s+of)?|exploring\s+(?:the\s+basics\s+of)?"
    r")\b",
    re.IGNORECASE,
)

# Negation phrases that indicate LACK of a skill/experience rather than presence
_NEGATION_BEFORE_RE = re.compile(
    r"\b("
    r"no|not|without|lack|lacks|lacking|never|none|zero|absent|"
    r"no\s+experience\s+(?:in|with)|"
    r"not\s+(?:experienced|familiar|proficient|skilled|versed)\s+(?:in|with)|"
    r"little\s+(?:or\s+no\s+)?experience\s+(?:in|with)|"
    r"unfamiliar\s+with|"
    r"exposure\s+needed\s+to|"
    r"still\s+learning|"
    r"looking\s+to\s+learn|"
    r"want\s+to\s+learn|"
    r"have\s+not\s+used|"
    r"haven't\s+used|"
    r"don't\s+have|"
    r"do\s+not\s+have|"
    r"didn't\s+use|"
    r"missing"
    r")\b",
    re.IGNORECASE,
)

# Short ambiguous aliases that require extra context to avoid false positives
_CONTEXT_SENSITIVE_ALIASES = {
    "r": re.compile(
        r"(?:\bprogramming\s+(?:in|with)\s+r\b|\br\s+(?:language|programming|studio|shiny|packages?)\b|\bpython\s*(?:,|/|and|or)\s*r\b|\br\s*(?:,|/|and|or)\s*python\b|\bsql\s*(?:,|/|and|or)\s*r\b|\br\s*(?:,|/|and|or)\s*sql\b|\bstatistics\s+in\s+r\b|\b(?:r/python|python/r)\b)",
        re.IGNORECASE,
    ),
    "c": re.compile(
        r"(?:\bc\s*(?:,|/|and|or)\s*c\+\+|\bc/c\+\+|\bc\s+programming\b|\bc\s+language\b|\bprogramming\s+in\s+c\b|\bansi\s+c\b|\bembedded\s+c\b|\bc\s*(?:,|/|and)\s*python\b|\blanguages?\s*[:\-]\s*[^\n]{0,40}\bc\b(?![\+#]))",
        re.IGNORECASE,
    ),
    "go": re.compile(
        r"(?:\bgolang\b|\bgo\s+(?:programming|language|backend|services?|microservices?|api|routines?)\b|\blanguages?\s*[:\-][^\n]{0,60}\bgo\b|\bpython\s*(?:,|/|and|or)\s*go\b|\bgo\s*(?:,|/|and|or)\s*(?:python|rust|java|node)\b|\b(?:in|using|with)\s+go\b(?=\s*[,.;\n)]|\s+to\s+build|\s+for\s+backend))",
        re.IGNORECASE,
    ),
    "sh": re.compile(r"\bbash/sh\b|\bshell\b", re.IGNORECASE),
    "ml": re.compile(r"\bml\b(?!\s*(?:of|bottle|water|solution|per))", re.IGNORECASE),
    "cv": re.compile(r"(?:\bcomputer\s+vision\b|\bcv\s*(?:models?|pipelines?|tasks?|engineer)\b|\b(?:nlp|ml)\s*(?:,|/|and)\s*cv\b)", re.IGNORECASE),
    "dp": re.compile(r"(?:\bdynamic\s+programming\b|\bdp\s+(?:problems?|algorithms?|solutions?)\b)", re.IGNORECASE),
    "ir": re.compile(r"(?:\binformation\s+retrieval\b|\bir\s+systems?\b)", re.IGNORECASE),
    "node": re.compile(r"\bnode\.?js\b|\bnode\s+(?:backend|server|api|express|runtime)\b|\breact\s*(?:,|/|and)\s*node\b|\bnode\s*(?:,|/|and)\s*(?:express|react|mongodb|typescript)\b", re.IGNORECASE),
    "elastic": re.compile(r"\belastic\s*search\b|\belastic\s+stack\b", re.IGNORECASE),
    "spring": re.compile(r"\bspring\s+boot\b|\bspring\s+(?:framework|mvc|security|data|cloud)\b|\bjava\s*(?:,|/|and)\s*spring\b", re.IGNORECASE),
    "swift": re.compile(r"\bswift\s*(?:ui|ios|xcode|programming)\b|\b(?:ios|xcode|kotlin)\s*[,/&]\s*swift\b|\blanguages?\s*[:\-][^\n]{0,60}\bswift\b", re.IGNORECASE),
    "react": re.compile(r"\breact(?:\.?js)?\b(?!\s+(?:to|quickly|well|under|against))", re.IGNORECASE),
    "spark": re.compile(r"\b(?:apache\s+)?spark\b|\bpyspark\b|\b(?:kafka|hadoop|sql|airflow)\s*[,/&]\s*spark\b|\bspark\s*[,/&]\s*(?:kafka|hadoop|sql|airflow|scala)\b", re.IGNORECASE),
    "dag": re.compile(r"\bairflow\s+dags?\b", re.IGNORECASE),
    "dl": re.compile(r"\b(?:deep\s+learning|dl\s+(?:models?|frameworks?|engineer)|(?:ml|nlp)\s*[,/&]\s*dl)\b", re.IGNORECASE),
    "solid": re.compile(r"\bsolid\s+principles?\b|\bsolid\s+design\b", re.IGNORECASE),
    "ownership": re.compile(r"\b(?:take|took|end-to-end|strong|project)\s+ownership\b", re.IGNORECASE),
    "next js": re.compile(r"\bnext\.?\s*js\b", re.IGNORECASE),
}

# Preferred / bonus indicator phrases in job descriptions
_PREFERRED_INDICATORS_RE = re.compile(
    r"\b("
    r"preferred|nice\s+to\s+have|nice-to-have|bonus|plus|optional|"
    r"good\s+to\s+have|ideally|desirable|advantageous|familiarity\s+with|"
    r"exposure\s+to|knowledge\s+of\s+.*?\s+is\s+a\s+plus|a\s+plus|preferred\s+qualifications?"
    r")\b",
    re.IGNORECASE,
)
_REQUIRED_INDICATORS_RE = re.compile(
    r"\b("
    r"required|must\s+have|must-have|essential|mandatory|minimum\s+qualifications?|"
    r"strong\s+proficiency|proficient\s+in|hands-on\s+experience|expertise\s+in|"
    r"deep\s+understanding|solid\s+experience|requirements?"
    r")\b",
    re.IGNORECASE,
)


def _compile_skill_pattern(term: str) -> re.Pattern[str]:
    """
    Build a boundary-safe regex for any technical term, including terms that
    start or end with non-word characters (C++, C#, .NET, Node.js, F#, etc.).

    Standard \\b fails on `c++` (ending in `+`) and `.net` (starting with `.`).
    Lookaround boundaries against ASCII alphanumeric/underscore/+/hash solve this cleanly.
    """
    escaped = re.escape(term)
    # Prevent matching inside another alphanumeric identifier
    # Special guard: 'java' must not match 'javascript'; 'c' must not match 'c++' or 'c#'
    left = r"(?<![A-Za-z0-9_])"
    if term == "c":
        right = r"(?![A-Za-z0-9_\+#])"
    elif term in ("c++", "c#"):
        right = r"(?![A-Za-z0-9_\+#])"
    elif term == ".net":
        left = r"(?<![A-Za-z0-9_])"
        right = r"(?![A-Za-z0-9_])"
    elif term == "r":
        right = r"(?![A-Za-z0-9_])"
    elif term == "node.js" or term.endswith(".js"):
        right = r"(?![A-Za-z0-9_])"
    elif term == "sql":
        # Allow SQL even near slashes/commas, avoid matching 'nosql', 'mysql', 'postgresql'
        left = r"(?<![A-Za-z0-9_])"
        right = r"(?![A-Za-z0-9_])"
    else:
        right = r"(?![A-Za-z0-9_])"
    return re.compile(rf"{left}{escaped}{right}", re.IGNORECASE)


# Precompile all patterns once at import time, ordered longest-first
_COMPILED_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = []
for _term, _canonical in sorted(ALIAS_TO_CANONICAL.items(), key=lambda kv: -len(kv[0])):
    if len(_term) == 1 and _term not in ("c", "r"):
        continue
    _COMPILED_PATTERNS.append((_term, _canonical, _compile_skill_pattern(_term)))


@lru_cache(maxsize=1)
def get_spacy_nlp():
    """Lazy-load spaCy model if enabled and installed."""
    settings = get_settings()
    if not settings.enable_spacy:
        return None
    try:
        import spacy

        nlp = spacy.load(settings.spacy_model_name, disable=["ner"])
        logger.info("Loaded spaCy model", extra={"extra_data": {"model": settings.spacy_model_name}})
        return nlp
    except Exception as exc:
        logger.warning("spaCy model unavailable, using regex+rule pipeline", extra={"extra_data": {"reason": str(exc)[:120]}})
        return None


@dataclass
class SkillMatch:
    canonical: str
    display_name: str
    category: str
    category_label: str
    matched_terms: list[str] = field(default_factory=list)
    evidence: list[str] = field(default_factory=list)
    sections: list[str] = field(default_factory=list)
    negated: bool = False
    contradictory: bool = False
    context_status: str = "confirmed"  # confirmed | negated | contradictory | recruiting_context | learning_in_progress
    positive_evidence: list[str] = field(default_factory=list)
    negated_evidence: list[str] = field(default_factory=list)
    is_technical: bool = True
    importance: str = "unspecified"  # required | preferred | unspecified
    confidence: float = 0.85

    def to_dict(self) -> dict:
        return {
            "canonical": self.canonical,
            "display_name": self.display_name,
            "category": self.category,
            "category_label": self.category_label,
            "matched_terms": sorted(set(self.matched_terms)),
            "evidence": self.evidence[:3],
            "sections": sorted(set(self.sections)),
            "negated": self.negated,
            "contradictory": self.contradictory,
            "context_status": self.context_status,
            "positive_evidence": self.positive_evidence[:3],
            "negated_evidence": self.negated_evidence[:3],
            "is_technical": self.is_technical,
            "importance": self.importance,
            "confidence": round(self.confidence, 2),
        }


def _is_negated_in_context(line: str, match_start: int, match_end: int) -> bool:
    """Detect whether a skill mention in a line is negated (e.g., 'no experience with Kubernetes')."""
    # Look at clause preceding the match (up to 65 chars, stopping at sentence/clause boundaries)
    prefix = line[max(0, match_start - 70) : match_start]
    # Trim to latest sentence/contrast boundary (., ;, 'but', 'however', 'although')
    split_parts = re.split(r"[.;!?]|\b(?:but|however|although|though)\b", prefix)
    local_prefix = split_parts[-1] if split_parts else prefix

    # Avoid false negation on phrases like "not only Python but also Go"
    if re.search(r"\bnot\s+only\b", local_prefix, re.IGNORECASE):
        return False

    if _NEGATION_BEFORE_RE.search(local_prefix):
        return True

    # Look at immediate suffix (e.g., "Docker not required", "Kubernetes experience: none")
    suffix = line[match_end : min(len(line), match_end + 30)]
    if re.search(r"^\s*(?:experience\s*)?(?::\s*none|\bnot\s+(?:used|known|present)\b)", suffix, re.IGNORECASE):
        return True

    return False


def _extract_snippet(text: str, start: int, end: int, window: int = 55) -> str:
    s = max(0, start - window)
    e = min(len(text), end + window)
    snippet = text[s:e].replace("\n", " ").strip()
    snippet = re.sub(r"\s+", " ", snippet)
    if s > 0:
        snippet = "..." + snippet
    if e < len(text):
        snippet = snippet + "..."
    return snippet


def extract_skills_with_context(
    text: str,
    sections: Optional[dict[str, str]] = None,
    include_negated: bool = False,
) -> dict[str, SkillMatch]:
    """
    Extract normalized canonical skills with source evidence, section labels,
    alias hits, and negation awareness.
    """
    if not text or not text.strip():
        return {}

    # Build list of (section_name, section_text) to preserve evidence provenance
    chunks: list[tuple[str, str]] = []
    if sections:
        for sec_name, sec_text in sections.items():
            if sec_text and sec_text.strip():
                chunks.append((sec_name, sec_text))
    if not chunks:
        chunks.append(("full_text", text))

    # Track confirmed matches and negated-only mentions separately
    found: dict[str, SkillMatch] = {}
    negated_only: dict[str, SkillMatch] = {}

    # Avoid double-counting overlapping substrings (e.g., 'javascript' covers 'java')
    for sec_name, sec_text in chunks:
        for line in sec_text.splitlines():
            line_clean = line.strip()
            if not line_clean:
                continue

            occupied_spans: list[tuple[int, int]] = []

            for term, canonical, pattern in _COMPILED_PATTERNS:
                # Apply extra contextual guard for highly ambiguous short aliases
                if term in _CONTEXT_SENSITIVE_ALIASES:
                    if not _CONTEXT_SENSITIVE_ALIASES[term].search(line_clean):
                        continue

                for m in pattern.finditer(line_clean):
                    span = (m.start(), m.end())
                    # Skip if fully inside an already matched longer skill span
                    if any(s <= span[0] and span[1] <= e for s, e in occupied_spans):
                        continue

                    entry = SKILL_BY_CANONICAL[canonical]
                    neg = _is_negated_in_context(line_clean, span[0], span[1])
                    # Check line/clause-level non-hands-on context ONLY outside a dedicated Skills heading
                    is_skills_sec = sec_name in ("skills", "technical_skills", "required_skills", "preferred_skills")
                    local_prefix = line_clean[max(0, span[0] - 120) : span[0]]
                    local_clause = re.split(r"[.;!?]", local_prefix)[-1]
                    is_recruiting = (not is_skills_sec) and bool(_RECRUITING_CONTEXT_RE.search(local_clause))
                    is_learning = (not is_skills_sec) and (not neg) and bool(_LEARNING_CONTEXT_RE.search(local_clause))

                    snippet = _extract_snippet(line_clean, span[0], span[1])
                    matched_raw = m.group(0)

                    # Higher confidence for exact canonical match or inside dedicated skills section
                    conf = 0.92 if matched_raw.lower() == entry.display_name.lower() else 0.84
                    if is_skills_sec:
                        conf = min(0.98, conf + 0.06)
                    if term in _CONTEXT_SENSITIVE_ALIASES:
                        conf = max(0.75, conf - 0.06)

                    occupied_spans.append(span)

                    if is_recruiting or is_learning:
                        # Exclude from confirmed hands-on skills and record transparently
                        if canonical not in negated_only:
                            negated_only[canonical] = SkillMatch(
                                canonical=canonical,
                                display_name=entry.display_name,
                                category=entry.category,
                                category_label=CATEGORY_LABELS.get(entry.category, entry.category),
                                matched_terms=[matched_raw],
                                evidence=[snippet],
                                sections=[sec_name],
                                negated=False,
                                context_status="recruiting_context" if is_recruiting else "learning_in_progress",
                                is_technical=entry.is_technical,
                                confidence=0.35,
                            )
                        continue

                    if neg:
                        target = negated_only
                    else:
                        target = found

                    if canonical not in target:
                        target[canonical] = SkillMatch(
                            canonical=canonical,
                            display_name=entry.display_name,
                            category=entry.category,
                            category_label=CATEGORY_LABELS.get(entry.category, entry.category),
                            matched_terms=[matched_raw],
                            evidence=[snippet],
                            sections=[sec_name],
                            negated=neg,
                            context_status="negated" if neg else "confirmed",
                            is_technical=entry.is_technical,
                            confidence=conf,
                        )
                    else:
                        existing = target[canonical]
                        if matched_raw not in existing.matched_terms:
                            existing.matched_terms.append(matched_raw)
                        if sec_name not in existing.sections:
                            existing.sections.append(sec_name)
                        if len(existing.evidence) < 3 and snippet not in existing.evidence:
                            existing.evidence.append(snippet)
                        existing.confidence = max(existing.confidence, conf)

    # Handle contradictory evidence conservatively: if a skill is explicitly denied
    # anywhere in the document (even if an alias like 'k8s' appeared positively),
    # exclude it from confirmed skills and flag it transparently as contradictory.
    # Recruiting-only or learning-only mentions stay excluded unless genuinely confirmed elsewhere.
    for canonical in list(negated_only.keys()):
        nm = negated_only[canonical]
        if nm.context_status in ("recruiting_context", "learning_in_progress"):
            if canonical in found:
                # Candidate genuinely confirmed it hands-on elsewhere (e.g., Skills/Experience); keep confirmed
                negated_only.pop(canonical, None)
            continue
        if canonical in found:
            pos_match = found.pop(canonical)
            nm.contradictory = True
            nm.context_status = "contradictory"
            nm.positive_evidence = list(pos_match.evidence[:3])
            nm.negated_evidence = list(nm.evidence[:3])
            nm.evidence = list(dict.fromkeys(nm.negated_evidence + nm.positive_evidence))[:3]
            nm.matched_terms = sorted(set(nm.matched_terms + pos_match.matched_terms))
            nm.sections = sorted(set(nm.sections + pos_match.sections))
            nm.confidence = 0.40
        else:
            nm.negated_evidence = list(nm.evidence[:3])

    # Optionally include negated/contradictory/excluded-context mentions so UI/engine can warn transparently
    if include_negated:
        for canonical, neg_match in negated_only.items():
            if canonical not in found:
                found[canonical] = neg_match

    return found


def extract_negated_skills(text: str, sections: Optional[dict[str, str]] = None) -> list[dict]:
    """Return skills explicitly denied, contradictory, or excluded due to recruiting/learning-only context."""
    all_with_neg = extract_skills_with_context(text, sections=sections, include_negated=True)
    return [
        m.to_dict()
        for m in sorted(all_with_neg.values(), key=lambda x: x.display_name)
        if m.negated or m.context_status in ("recruiting_context", "learning_in_progress", "contradictory")
    ]


def classify_jd_skills(jd_text: str, jd_sections: Optional[dict[str, str]] = None) -> dict[str, SkillMatch]:
    """
    Extract skills from a job description and classify each as 'required' or 'preferred'
    using section headings and line-level cue phrases.
    """
    if not jd_text:
        return {}

    matches: dict[str, SkillMatch] = {}
    lines = jd_text.splitlines()
    current_mode = "required"

    # Heading patterns that switch the active JD mode
    pref_heading_re = re.compile(
        r"^\s*(?:preferred|nice[\s\-]to[\s\-]have|bonus|good[\s\-]to[\s\-]have|desired|optional|additional|plus)\b",
        re.IGNORECASE,
    )
    req_heading_re = re.compile(
        r"^\s*(?:required|requirements?|qualifications?|must[\s\-]have|minimum|essential|what\s+you(?:'ll)?\s+bring|skills?|responsibilities|about\s+the\s+role)\b",
        re.IGNORECASE,
    )

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Update section context on heading-like lines
        if len(stripped) <= 65 and (stripped.endswith(":") or stripped.isupper() or re.match(r"^[#*•\-]*\s*(?:preferred|nice|bonus|required|must|minimum|qualifications?|skills?)", stripped, re.IGNORECASE)):
            if pref_heading_re.search(stripped):
                current_mode = "preferred"
            elif req_heading_re.search(stripped):
                current_mode = "required"

        # Inline override on individual bullets/lines
        line_mode = current_mode
        if _PREFERRED_INDICATORS_RE.search(stripped):
            # Only treat as preferred if it's not clearly preceded by "required"
            if not re.search(r"\b(must\s+have|required|mandatory)\b", stripped, re.IGNORECASE):
                line_mode = "preferred"
        elif _REQUIRED_INDICATORS_RE.search(stripped):
            line_mode = "required"

        line_skills = extract_skills_with_context(stripped, sections={"jd": stripped}, include_negated=False)
        for canonical, sm in line_skills.items():
            if canonical not in matches:
                sm.importance = line_mode
                sm.sections = [f"jd_{line_mode}"]
                matches[canonical] = sm
            else:
                existing = matches[canonical]
                # If a skill appears as required anywhere, required wins over preferred
                if line_mode == "required":
                    existing.importance = "required"
                if f"jd_{line_mode}" not in existing.sections:
                    existing.sections.append(f"jd_{line_mode}")
                for t in sm.matched_terms:
                    if t not in existing.matched_terms:
                        existing.matched_terms.append(t)
                for ev in sm.evidence:
                    if len(existing.evidence) < 3 and ev not in existing.evidence:
                        existing.evidence.append(ev)

    return matches


def find_related_transferable_skills(
    missing_canonicals: list[str],
    resume_canonicals: set[str],
) -> list[dict]:
    """
    Identify related/transferable skills present on the resume that are adjacent
    to missing JD skills. NEVER counts these as confirmed matched skills.
    """
    transferable: list[dict] = []
    for missing in missing_canonicals:
        entry = SKILL_BY_CANONICAL.get(missing)
        if not entry:
            continue
        bridges: list[str] = []
        # Direct declared neighbors
        for rel in entry.related:
            if rel in resume_canonicals and rel != missing:
                rel_entry = SKILL_BY_CANONICAL.get(rel)
                bridges.append(rel_entry.display_name if rel_entry else rel)
        # Reverse neighbors (resume skill declares missing skill as related)
        for r_canon in sorted(resume_canonicals):
            r_entry = SKILL_BY_CANONICAL.get(r_canon)
            if r_entry and missing in r_entry.related:
                if r_entry.display_name not in bridges:
                    bridges.append(r_entry.display_name)
        if bridges:
            transferable.append(
                {
                    "missing_skill": entry.display_name,
                    "missing_canonical": missing,
                    "category": CATEGORY_LABELS.get(entry.category, entry.category),
                    "related_resume_skills": bridges[:4],
                    "note": (
                        f"Related background detected ({', '.join(bridges[:3])}), "
                        f"but {entry.display_name} is NOT confirmed as a matched skill."
                    ),
                }
            )
    return transferable


def analyze_skill_gap_detailed(
    resume_text: str,
    jd_text: str,
    resume_sections: Optional[dict[str, str]] = None,
) -> dict:
    """
    Full explainable skill-gap analysis separating required vs preferred skills,
    confirmed vs negated vs transferable skills, priorities, and learning advice.
    """
    resume_matches = extract_skills_with_context(resume_text, sections=resume_sections, include_negated=False)
    negated_resume = extract_negated_skills(resume_text, sections=resume_sections)
    jd_matches = classify_jd_skills(jd_text)

    # Focus coverage scoring on technical skills; keep soft skills visible separately
    jd_req_tech = {k: v for k, v in jd_matches.items() if v.importance == "required" and v.is_technical}
    jd_pref_tech = {k: v for k, v in jd_matches.items() if v.importance == "preferred" and v.is_technical}
    jd_all_tech = {k: v for k, v in jd_matches.items() if v.is_technical}
    jd_soft = {k: v for k, v in jd_matches.items() if not v.is_technical}

    matched_req = sorted([k for k in jd_req_tech if k in resume_matches])
    missing_req = sorted([k for k in jd_req_tech if k not in resume_matches])
    matched_pref = sorted([k for k in jd_pref_tech if k in resume_matches])
    missing_pref = sorted([k for k in jd_pref_tech if k not in resume_matches])
    matched_soft = sorted([k for k in jd_soft if k in resume_matches])
    missing_soft = sorted([k for k in jd_soft if k not in resume_matches])

    all_matched_canon = sorted([k for k in jd_matches if k in resume_matches])
    all_missing_tech = sorted(missing_req + missing_pref)

    # Coverage calculations (handle empty JD sections gracefully -> None rather than 0%)
    req_coverage: Optional[float] = (
        round((len(matched_req) / len(jd_req_tech)) * 100, 1) if jd_req_tech else None
    )
    pref_coverage: Optional[float] = (
        round((len(matched_pref) / len(jd_pref_tech)) * 100, 1) if jd_pref_tech else None
    )

    # Weighted technical skill score: required counts 80%, preferred 20% when both present
    if jd_req_tech and jd_pref_tech:
        tech_score: Optional[float] = round(0.8 * req_coverage + 0.2 * pref_coverage, 1)  # type: ignore[operator]
    elif jd_req_tech:
        tech_score = req_coverage
    elif jd_pref_tech:
        tech_score = pref_coverage
    else:
        tech_score = None

    # Build enriched item payloads
    def _serialize(keys: list[str], source_map: dict[str, SkillMatch], include_resume_evidence: bool = True) -> list[dict]:
        out: list[dict] = []
        for k in keys:
            entry = SKILL_BY_CANONICAL[k]
            item = source_map[k].to_dict()
            if include_resume_evidence and k in resume_matches:
                item["resume_evidence"] = resume_matches[k].evidence[:3]
                item["resume_sections"] = sorted(set(resume_matches[k].sections))
            else:
                item["resume_evidence"] = []
                item["resume_sections"] = []
            item["learning_tip"] = entry.learning_tip
            out.append(item)
        return out

    # Related / transferable skills (strictly NOT counted as matched)
    related_transferable = find_related_transferable_skills(all_missing_tech, set(resume_matches.keys()))

    # Improvement priorities: required missing first, then preferred missing
    priorities: list[dict] = []
    for k in missing_req:
        entry = SKILL_BY_CANONICAL[k]
        priorities.append(
            {
                "skill": entry.display_name,
                "canonical": k,
                "category": CATEGORY_LABELS.get(entry.category, entry.category),
                "priority": "high",
                "reason": "Listed as a required technical skill in the job description and not confirmed in your resume.",
                "recommendation": entry.learning_tip,
            }
        )
    for k in missing_pref:
        entry = SKILL_BY_CANONICAL[k]
        priorities.append(
            {
                "skill": entry.display_name,
                "canonical": k,
                "category": CATEGORY_LABELS.get(entry.category, entry.category),
                "priority": "medium",
                "reason": "Listed as a preferred or bonus skill in the job description.",
                "recommendation": entry.learning_tip,
            }
        )
    for k in missing_soft[:5]:
        entry = SKILL_BY_CANONICAL[k]
        priorities.append(
            {
                "skill": entry.display_name,
                "canonical": k,
                "category": CATEGORY_LABELS.get(entry.category, entry.category),
                "priority": "low",
                "reason": "Soft/professional skill emphasized in the job description.",
                "recommendation": entry.learning_tip,
            }
        )

    # Category breakdown for charts
    category_breakdown: list[dict] = []
    cats_in_jd = sorted({v.category for v in jd_matches.values()})
    for cat in cats_in_jd:
        cat_jd = [k for k, v in jd_matches.items() if v.category == cat]
        cat_matched = [k for k in cat_jd if k in resume_matches]
        category_breakdown.append(
            {
                "category": cat,
                "label": CATEGORY_LABELS.get(cat, cat),
                "required_count": len(cat_jd),
                "matched_count": len(cat_matched),
                "coverage_percent": round((len(cat_matched) / len(cat_jd)) * 100, 1) if cat_jd else 0.0,
            }
        )

    # Extract extra non-skill domain phrases via spaCy noun chunks (lightweight)
    extra_resume_terms = [
        resume_matches[k].display_name
        for k in sorted(resume_matches.keys())
        if k not in jd_matches and resume_matches[k].is_technical
    ]

    return {
        "technical_skill_score": tech_score,
        "required_coverage": req_coverage,
        "preferred_coverage": pref_coverage,
        "counts": {
            "jd_required_technical": len(jd_req_tech),
            "jd_preferred_technical": len(jd_pref_tech),
            "jd_total_technical": len(jd_all_tech),
            "matched_required": len(matched_req),
            "matched_preferred": len(matched_pref),
            "missing_required": len(missing_req),
            "missing_preferred": len(missing_pref),
            "resume_total_skills": len(resume_matches),
        },
        "matched_skills": _serialize(all_matched_canon, jd_matches, include_resume_evidence=True),
        "missing_required_skills": _serialize(missing_req, jd_matches, include_resume_evidence=False),
        "missing_preferred_skills": _serialize(missing_pref, jd_matches, include_resume_evidence=False),
        "matched_soft_skills": _serialize(matched_soft, jd_matches, include_resume_evidence=True),
        "missing_soft_skills": _serialize(missing_soft, jd_matches, include_resume_evidence=False),
        "related_transferable_skills": related_transferable,
        "negated_resume_skills": negated_resume,
        "additional_resume_skills": extra_resume_terms[:30],
        "resume_skills_all": [m.to_dict() for m in sorted(resume_matches.values(), key=lambda x: x.display_name)],
        "improvement_priorities": priorities,
        "category_breakdown": category_breakdown,
    }
