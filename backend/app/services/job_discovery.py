"""
Real Job & Internship Discovery Service.
Integrates legitimate public job listing APIs:
  - RapidAPI JSearch `/search-v2` (verified live schema: data.jobs + data.cursor)
  - Adzuna API (fallback/optional, supports India 'in')

STRICT INTEGRITY RULE:
  - NEVER fabricates job listings, companies, salaries, vacancies, or application URLs.
  - Uses a bounded TTL cache (15 min) to conserve free-tier RapidAPI quotas.
  - Deduplicates listings and ranks them against the user's real resume using ResAi 2.0's
    existing Sentence-BERT + skill-gap hybrid engine.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.embeddings import embedding_service
from app.services.matcher import SCORE_DISCLAIMER, calibrate_cosine_similarity
from app.services.skill_extractor import analyze_skill_gap_detailed

logger = get_logger("job_discovery")

_CACHE_TTL_SECONDS = 900  # 15 minutes
_CACHE_MAX_ENTRIES = 64
_cache_lock = threading.Lock()
_job_cache: dict[str, tuple[float, list[dict], Optional[str], dict]] = {}


def clear_job_cache() -> None:
    with _cache_lock:
        _job_cache.clear()


def _detect_work_mode(text: str, is_remote: bool = False) -> str:
    if is_remote:
        return "remote"
    low = (text or "").lower()
    if "remote" in low or "work from home" in low or "wfh" in low:
        return "remote"
    if "hybrid" in low:
        return "hybrid"
    return "on-site"


def _format_salary(job: dict) -> Optional[str]:
    """Return salary string ONLY when genuinely provided by the API."""
    if job.get("job_salary_string"):
        return str(job["job_salary_string"]).strip()
    if job.get("job_salary"):
        return str(job["job_salary"]).strip()
    mn = job.get("job_min_salary")
    mx = job.get("job_max_salary")
    period = (job.get("job_salary_period") or "").strip().lower()
    if mn is not None or mx is not None:
        if mn is not None and mx is not None:
            base = f"{mn:,.0f}–{mx:,.0f}"
        elif mn is not None:
            base = f"{mn:,.0f}+"
        else:
            base = f"Up to {mx:,.0f}"
        return f"{base}{(' / ' + period) if period else ''}"
    return None


def _deduplicate_jobs(jobs: list[dict]) -> list[dict]:
    seen_ids: set[str] = set()
    seen_keys: set[str] = set()
    out: list[dict] = []
    for j in jobs:
        jid = (j.get("external_id") or "").strip().lower()
        sig = f"{(j.get('title') or '').strip().lower()}|{(j.get('company') or '').strip().lower()}|{(j.get('location') or '').strip().lower()}"
        if (jid and jid in seen_ids) or sig in seen_keys:
            continue
        if jid:
            seen_ids.add(jid)
        seen_keys.add(sig)
        out.append(j)
    return out


def _fetch_jsearch_v2(
    query: str,
    location: str,
    country: str,
    employment_type: str,
    date_posted: str,
    work_mode: str,
    cursor: Optional[str],
    limit: int,
) -> tuple[list[dict], Optional[str], dict, Optional[str]]:
    """
    Query verified JSearch `/search-v2` endpoint.
    Returns (jobs, next_cursor, quota_info, error_code).
    """
    settings = get_settings()
    q_parts = [query.strip()]
    if location.strip() and location.strip().lower() not in query.lower():
        q_parts.append(f"in {location.strip()}")
    if work_mode == "remote" and "remote" not in query.lower():
        q_parts.append("remote")
    full_query = " ".join(q_parts)

    url = "https://jsearch.p.rapidapi.com/search-v2"
    headers = {
        "x-rapidapi-key": settings.jsearch_api_key.strip(),
        "x-rapidapi-host": "jsearch.p.rapidapi.com",
    }
    params: dict[str, str] = {
        "query": full_query,
        "num_pages": "1",
    }
    if country and country.lower() != "any":
        params["country"] = country.lower().strip()[:2]
    if employment_type and employment_type.upper() != "ALL":
        params["employment_types"] = employment_type.upper().strip()
    if date_posted and date_posted.lower() != "all":
        params["date_posted"] = date_posted.lower().strip()
    if work_mode == "remote":
        params["work_from_home"] = "true"
    if cursor:
        params["cursor"] = cursor

    cache_key = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()
    now = time.monotonic()
    with _cache_lock:
        hit = _job_cache.get(cache_key)
        if hit and (now - hit[0]) < _CACHE_TTL_SECONDS:
            return [dict(x) for x in hit[1]], hit[2], {**hit[3], "cached": True}, None

    try:
        with httpx.Client(timeout=25.0) as client:
            r = client.get(url, headers=headers, params=params)

        quota = {
            "limit": r.headers.get("x-ratelimit-requests-limit"),
            "remaining": r.headers.get("x-ratelimit-requests-remaining"),
            "cached": False,
        }
        if r.status_code == 429:
            return [], None, quota, "rate_limit_exceeded"
        if r.status_code in (401, 403):
            return [], None, quota, "invalid_api_key_or_subscription"
        if r.status_code != 200:
            logger.warning("JSearch /search-v2 error", extra={"extra_data": {"status": r.status_code}})
            return [], None, quota, f"jsearch_http_{r.status_code}"

        payload = r.json() or {}
        data = payload.get("data")
        # Support both /search-v2 dict envelope {jobs, cursor} and legacy list fallback
        if isinstance(data, dict):
            raw_jobs = data.get("jobs") or []
            next_cursor = data.get("cursor")
        elif isinstance(data, list):
            raw_jobs = data
            next_cursor = None
        else:
            raw_jobs = []
            next_cursor = None

        items: list[dict] = []
        for job in raw_jobs[: min(25, max(1, limit))]:
            city = (job.get("job_city") or "").strip()
            state = (job.get("job_state") or "").strip()
            ctry = (job.get("job_country") or "").strip()
            loc_display = (job.get("job_location") or "").strip() or ", ".join(x for x in [city, state, ctry] if x) or "Unspecified"
            desc = (job.get("job_description") or "").strip()
            emp_type = job.get("job_employment_type") or (
                (job.get("job_employment_types") or [None])[0]
            )
            items.append(
                {
                    "external_id": f"jsearch_{job.get('job_id') or job.get('job_uid') or len(items)}",
                    "title": (job.get("job_title") or "Untitled Role").strip(),
                    "company": (job.get("employer_name") or "Unknown Company").strip(),
                    "company_logo": job.get("employer_logo") or None,
                    "location": loc_display,
                    "country": ctry or None,
                    "work_mode": _detect_work_mode(f"{job.get('job_title', '')} {loc_display} {desc[:500]}", bool(job.get("job_is_remote"))),
                    "employment_type": str(emp_type).strip() if emp_type else None,
                    "posted_at": job.get("job_posted_at") or job.get("job_posted_at_datetime_utc") or None,
                    "posted_at_iso": job.get("job_posted_at_datetime_utc") or None,
                    "salary": _format_salary(job),
                    "description": desc,
                    "source": (job.get("job_publisher") or "JSearch").strip(),
                    "apply_url": (job.get("job_apply_link") or "").strip(),
                }
            )

        deduped = _deduplicate_jobs(items)
        with _cache_lock:
            if len(_job_cache) >= _CACHE_MAX_ENTRIES:
                oldest_key = min(_job_cache, key=lambda k: _job_cache[k][0])
                _job_cache.pop(oldest_key, None)
            _job_cache[cache_key] = (now, [dict(x) for x in deduped], next_cursor, quota)
        return deduped, next_cursor, quota, None
    except httpx.TimeoutException:
        return [], None, {"cached": False}, "timeout"
    except Exception as exc:
        logger.warning("JSearch lookup failed", extra={"extra_data": {"reason": type(exc).__name__}})
        return [], None, {"cached": False}, type(exc).__name__


def _fetch_adzuna(query: str, location: str, page: int, limit: int) -> tuple[list[dict], Optional[str]]:
    settings = get_settings()
    country = (settings.adzuna_country or "in").lower().strip()
    url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
    params = {
        "app_id": settings.adzuna_app_id.strip(),
        "app_key": settings.adzuna_app_key.strip(),
        "what": query,
        "results_per_page": min(25, max(5, limit)),
        "content-type": "application/json",
    }
    if location.strip():
        params["where"] = location.strip()
    try:
        with httpx.Client(timeout=20.0) as client:
            r = client.get(url, params=params)
        if r.status_code == 429:
            return [], "rate_limit_exceeded"
        if r.status_code != 200:
            return [], f"adzuna_http_{r.status_code}"
        items = []
        for job in r.json().get("results", []):
            desc = (job.get("description") or "").strip()
            loc_name = (job.get("location") or {}).get("display_name") or location or "India"
            items.append(
                {
                    "external_id": f"adzuna_{job.get('id')}",
                    "title": job.get("title") or "Untitled Role",
                    "company": (job.get("company") or {}).get("display_name") or "Unknown Company",
                    "company_logo": None,
                    "location": loc_name,
                    "country": country.upper(),
                    "work_mode": _detect_work_mode(f"{job.get('title', '')} {loc_name} {desc}"),
                    "employment_type": job.get("contract_time") or None,
                    "posted_at": job.get("created"),
                    "posted_at_iso": job.get("created"),
                    "salary": _format_salary({"job_min_salary": job.get("salary_min"), "job_max_salary": job.get("salary_max")}),
                    "description": desc,
                    "source": "Adzuna",
                    "apply_url": job.get("redirect_url") or "",
                }
            )
        return _deduplicate_jobs(items), None
    except httpx.TimeoutException:
        return [], "timeout"
    except Exception as exc:
        logger.warning("Adzuna lookup failed", extra={"extra_data": {"reason": type(exc).__name__}})
        return [], type(exc).__name__


def _filter_by_experience(jobs: list[dict], experience_level: str) -> list[dict]:
    lvl = (experience_level or "all").lower().strip()
    if lvl == "all":
        return jobs
    out = []
    for j in jobs:
        hay = f"{j.get('title', '')} {j.get('employment_type', '')} {(j.get('description') or '')[:600]}".lower()
        if lvl == "intern" and any(k in hay for k in ("intern", "trainee", "apprentice")):
            out.append(j)
        elif lvl == "entry" and any(k in hay for k in ("entry", "fresher", "graduate", "junior", "0-2", "0–2", "associate", "intern", "sde 1", "sde-1")):
            out.append(j)
        elif lvl == "mid" and not any(k in hay for k in ("principal", "staff", "director", "vp")):
            out.append(j)
        elif lvl == "senior" and any(k in hay for k in ("senior", "sr.", "lead", "staff", "principal", "architect")):
            out.append(j)
    return out


def search_and_rank_jobs(
    query: str,
    location: str = "India",
    country: str = "in",
    work_mode: str = "all",
    employment_type: str = "all",
    date_posted: str = "all",
    experience_level: str = "all",
    page: int = 1,
    cursor: Optional[str] = None,
    limit: int = 15,
    resume_parsed: Optional[dict] = None,
) -> dict:
    settings = get_settings()
    jsearch_ok = bool(settings.jsearch_api_key.strip())
    adzuna_ok = bool(settings.adzuna_app_id.strip() and settings.adzuna_app_key.strip())

    if not jsearch_ok and not adzuna_ok:
        return {
            "status": "credentials_required",
            "providers_configured": {"jsearch": False, "adzuna": False},
            "jobs": [],
            "disclaimer": SCORE_DISCLAIMER,
            "setup_instructions": [
                "No job listing API credentials are configured. ResAi never fabricates job openings or application URLs.",
                "Set JSEARCH_API_KEY (RapidAPI JSearch) or ADZUNA_APP_ID/ADZUNA_APP_KEY in backend/.env and restart the backend.",
            ],
        }

    jobs: list[dict] = []
    errors: list[str] = []
    provider_used = ""
    next_cursor: Optional[str] = None
    quota: dict = {}

    if jsearch_ok:
        provider_used = "JSearch (/search-v2)"
        jobs, next_cursor, quota, err = _fetch_jsearch_v2(
            query=query,
            location=location,
            country=country,
            employment_type=employment_type,
            date_posted=date_posted,
            work_mode=work_mode,
            cursor=cursor,
            limit=limit,
        )
        if err:
            errors.append(err)

    if (not jobs) and adzuna_ok:
        provider_used = "Adzuna"
        jobs, err = _fetch_adzuna(query, location, page, limit)
        if err:
            errors.append(err)

    if work_mode in ("remote", "hybrid", "on-site"):
        filtered_wm = [j for j in jobs if j.get("work_mode") == work_mode]
        jobs = filtered_wm

    if experience_level and experience_level != "all":
        jobs = _filter_by_experience(jobs, experience_level)

    # Rank retrieved real postings using existing hybrid NLP engine (Sentence-BERT + skill-gap)
    ranking_backend = "none"
    if resume_parsed and jobs:
        resume_text = resume_parsed.get("raw_text", "")
        sections = resume_parsed.get("sections_raw", {})
        descs = [f"{j['title']}. {j['description'][:1800]}" for j in jobs]
        sem_scores, ranking_backend = embedding_service.rank_texts(resume_text, descs)

        for job, raw_sem in zip(jobs, sem_scores):
            gap = analyze_skill_gap_detailed(
                resume_text,
                f"{job['title']}\n{job['description']}",
                resume_sections=sections,
            )
            sem_cal = calibrate_cosine_similarity(raw_sem, ranking_backend)
            skill_sc = gap["technical_skill_score"]
            combined = sem_cal if skill_sc is None else (0.50 * sem_cal + 0.50 * skill_sc)
            matched = [s["display_name"] for s in gap["matched_skills"] if s.get("is_technical")]
            missing = [s["display_name"] for s in gap["missing_required_skills"]]
            job["match_score"] = round(combined, 1)
            job["semantic_score"] = round(sem_cal, 1)
            job["skill_score"] = round(skill_sc, 1) if skill_sc is not None else None
            job["matched_skills"] = matched[:10]
            job["missing_skills"] = missing[:8]
            job["recommendations"] = [
                f"Review {p['skill']}: {p['recommendation']}"
                for p in gap.get("improvement_priorities", [])[:2]
            ]
            reason_parts = [f"Semantic fit {round(sem_cal, 1)}%"]
            if skill_sc is not None:
                reason_parts.append(f"technical skill match {round(skill_sc, 1)}% ({len(matched)} matched, {len(missing)} missing required)")
            job["relevance_reason"] = "; ".join(reason_parts) + "."
        jobs.sort(key=lambda j: j.get("match_score", 0), reverse=True)

    return {
        "status": "ok" if jobs else ("provider_error" if errors else "no_results"),
        "provider_used": provider_used,
        "ranking_backend": ranking_backend,
        "providers_configured": {"jsearch": jsearch_ok, "adzuna": adzuna_ok},
        "quota": quota,
        "next_cursor": next_cursor,
        "errors": errors,
        "count": len(jobs),
        "disclaimer": SCORE_DISCLAIMER,
        "jobs": jobs,
    }
