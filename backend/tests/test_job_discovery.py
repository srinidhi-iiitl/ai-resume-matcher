"""Mocked unit tests for JSearch /search-v2 integration, caching, dedup, and error handling."""
from unittest.mock import MagicMock, patch

from app.core.config import get_settings
from app.services.job_discovery import clear_job_cache, search_and_rank_jobs
from app.services.resume_parser import parse_resume_text


_FAKE_V2_PAYLOAD = {
    "status": "OK",
    "request_id": "req-test-1",
    "data": {
        "jobs": [
            {
                "job_id": "job_1",
                "job_title": "Software Engineering Intern",
                "employer_name": "Acme Labs",
                "employer_logo": "https://example.com/logo.png",
                "job_location": "Bengaluru, India",
                "job_country": "IN",
                "job_is_remote": False,
                "job_employment_type": "Internship",
                "job_posted_at": "2 days ago",
                "job_posted_at_datetime_utc": "2026-12-22T00:00:00.000Z",
                "job_salary_string": None,
                "job_description": "Required: Python, FastAPI, SQL, Docker, Git.",
                "job_publisher": "LinkedIn",
                "job_apply_link": "https://example.com/apply/1",
            },
            {
                "job_id": "job_1",  # Duplicate ID must be deduplicated
                "job_title": "Software Engineering Intern",
                "employer_name": "Acme Labs",
                "job_location": "Bengaluru, India",
                "job_description": "Duplicate posting.",
                "job_apply_link": "https://example.com/apply/1",
            },
            {
                "job_id": "job_2",
                "job_title": "Civil Site Supervisor",
                "employer_name": "BuildCorp",
                "job_location": "Mumbai, India",
                "job_country": "IN",
                "job_is_remote": False,
                "job_employment_type": "Full-time",
                "job_posted_at": "5 days ago",
                "job_min_salary": 400000,
                "job_max_salary": 600000,
                "job_salary_period": "year",
                "job_description": "Concrete mixing, surveying, crane operations, site safety.",
                "job_publisher": "Indeed",
                "job_apply_link": "https://example.com/apply/2",
            },
        ],
        "cursor": "next-page-cursor-abc",
    },
}


def _mock_response(status_code=200, json_body=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.headers = {"x-ratelimit-requests-limit": "200", "x-ratelimit-requests-remaining": "195"}
    resp.json.return_value = json_body or {}
    return resp


def test_jsearch_v2_parses_dedups_caches_and_ranks(monkeypatch):
    clear_job_cache()
    monkeypatch.setenv("JSEARCH_API_KEY", "test-mock-key-only")
    get_settings.cache_clear()

    resume = parse_resume_text(
        "Student Dev\ns@example.com\n\nSKILLS\nPython, FastAPI, SQL, Docker, Git\n\n"
        "PROJECTS\nAPI\n- Built REST API with FastAPI and SQL."
    ).to_dict()

    with patch("app.services.job_discovery.httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get.return_value = _mock_response(200, _FAKE_V2_PAYLOAD)
        mock_client_cls.return_value = mock_client

        res1 = search_and_rank_jobs(query="Software Engineer Intern", location="India", resume_parsed=resume)
        assert res1["status"] == "ok"
        assert res1["count"] == 2  # Duplicate removed!
        assert res1["next_cursor"] == "next-page-cursor-abc"
        assert res1["jobs"][0]["title"] == "Software Engineering Intern"  # Ranked #1!
        assert res1["jobs"][0]["salary"] is None  # Never fabricated when missing!
        assert res1["jobs"][1]["salary"] == "400,000–600,000 / year"
        assert mock_client.get.call_count == 1

        # Second identical call hits TTL cache (zero extra API calls!)
        res2 = search_and_rank_jobs(query="Software Engineer Intern", location="India", resume_parsed=resume)
        assert res2["quota"]["cached"] is True
        assert mock_client.get.call_count == 1

    get_settings.cache_clear()


def test_jsearch_v2_handles_rate_limit_gracefully(monkeypatch):
    clear_job_cache()
    monkeypatch.setenv("JSEARCH_API_KEY", "test-mock-key-only")
    get_settings.cache_clear()

    with patch("app.services.job_discovery.httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get.return_value = _mock_response(429, {})
        mock_client_cls.return_value = mock_client

        res = search_and_rank_jobs(query="Python Developer", location="India")
        assert res["status"] == "provider_error"
        assert "rate_limit_exceeded" in res["errors"]
        assert res["jobs"] == []

    get_settings.cache_clear()
