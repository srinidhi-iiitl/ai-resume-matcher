"""Reproducible Playwright E2E verification for ResAi 2.0 onboarding, dashboard,
auth invalidation, and privacy flows against a running deployment.

Usage:
    RESAI_E2E_BASE_URL=http://localhost:8080 CAPTURE_SCREENSHOTS=1 python backend/tests/e2e_onboarding_docker.py

Uses only disposable synthetic accounts and cleans them up automatically.
Never stores credentials, real personal data, or database backups in Git.
"""
import json
import os
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = os.getenv("RESAI_E2E_BASE_URL", "http://localhost:8080").rstrip("/")
CAPTURE = os.getenv("CAPTURE_SCREENSHOTS", "0") == "1"
ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / "docs" / "screenshots"

opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api_req(method: str, path: str, data=None, token: str | None = None):
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(f"{BASE}{path}", data=body, headers=headers, method=method)
    try:
        with opener.open(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw}


def launch_browser(pw):
    chrome_win = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if chrome_win.exists():
        return pw.chromium.launch(headless=True, executable_path=str(chrome_win))
    return pw.chromium.launch(headless=True)


def cleanup_disposable(accounts: list[tuple[str, str]]) -> None:
    for email, pw in accounts:
        st, d = api_req("POST", "/api/auth/login", {"email": email, "password": pw})
        if st == 200 and d.get("access_token"):
            api_req("DELETE", "/api/auth/data", {"password": pw}, token=d["access_token"])


def main():
    if CAPTURE:
        SHOTS.mkdir(parents=True, exist_ok=True)

    run_id = uuid.uuid4().hex[:8]
    user1_email = f"e2e.user1.{run_id}@example.com"
    user2_email = f"e2e.user2.{run_id}@example.com"
    pass1 = f"Init-{run_id}-Aa1!"
    pass2 = f"Next-{run_id}-Bb2!"

    console_errors: list[str] = []
    page_errors: list[str] = []
    bad_5xx: list[tuple[int, str]] = []

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_resume = Path(tmpdir) / "synthetic_resume.txt"
            tmp_resume.write_text(
                "Jordan Test\njordan.test@example.com\n\n"
                "SUMMARY\nComputer science student building backend APIs with Python and FastAPI.\n\n"
                "SKILLS\nPython, FastAPI, PostgreSQL, SQL, Docker, Git, pytest, REST API\n\n"
                "PROJECTS\nTask Tracker API\n"
                "- Built REST API endpoints using FastAPI, PostgreSQL, and Docker.\n"
                "- Implemented pytest integration checks.\n\n"
                "EDUCATION\nB.Tech Computer Science | 2022 - 2026\n",
                encoding="utf-8",
            )

            with sync_playwright() as p:
                browser = launch_browser(p)
                # Completely fresh incognito context: no cookies, localStorage, or sessionStorage
                context = browser.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True)
                page = context.new_page()

                page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))
                page.on("response", lambda res: bad_5xx.append((res.status, res.url)) if res.status >= 500 else None)

                # 1. Fresh unauthenticated landing page MUST have zero fabricated scores/stats
                page.goto(f"{BASE}/", wait_until="networkidle")
                storage_ls = page.evaluate("Object.keys(localStorage)")
                storage_ss = page.evaluate("Object.keys(sessionStorage)")
                # Only UI theme preference may exist in localStorage before authentication
                assert set(storage_ls) <= {"resai_theme"}, f"Unexpected localStorage before login: {storage_ls}"
                assert storage_ss == [], f"Unexpected sessionStorage before login: {storage_ss}"
                body_text = page.locator("body").inner_text()
                for forbidden in ("Illustrative Example", "78%", "70%", "68%", "163 Skills", "566 Aliases", "demoScore"):
                    assert forbidden not in body_text, f"Fabricated/static demo text found on landing page: {forbidden}"
                page.get_by_role("link", name="Sign in", exact=True).wait_for()
                page.get_by_role("link", name="Register", exact=True).wait_for()
                if CAPTURE:
                    page.screenshot(path=str(SHOTS / "27_landing_unauthenticated.png"), full_page=True)
                print("E2E 1 PASS: Fresh unauthenticated landing page clean (zero fabricated data)")

                # 2. Protected routes redirect unauthenticated visitors to /login
                for route in ("/dashboard", "/history", "/compare", "/profile", "/onboarding"):
                    page.goto(f"{BASE}{route}", wait_until="networkidle")
                    assert "/login" in page.url, f"Expected /login redirect for {route}, got {page.url}"
                print("E2E 2 PASS: All protected routes enforce authentication")

                # 3. Register User 1 -> auto sign-in -> /onboarding (AI consent OFF)
                page.goto(f"{BASE}/register", wait_until="networkidle")
                assert page.get_by_text("Danger Zone").count() == 0
                page.fill("#auth-full-name", "Jordan Test")
                page.fill("#auth-email", user1_email)
                page.fill("#auth-password", pass1)
                page.get_by_role("button", name="Create Account & Continue").click()
                page.wait_for_url("**/onboarding", timeout=15000)
                page.get_by_role("heading", name="Welcome, Jordan!").wait_for()
                sw = page.get_by_role("switch", name="Enable optional Gemini external AI consent")
                assert sw.get_attribute("aria-checked") == "false"

                # Save career preferences & complete onboarding
                page.fill("#onb-role", "Backend Engineer Intern")
                page.select_option("#onb-level", "intern")
                page.fill("#onb-location", "Bengaluru, India")
                page.select_option("#onb-type", "INTERN")
                page.get_by_role("button", name="Get Started").click()
                print("E2E 3 PASS: Registration -> Onboarding with AI consent OFF")

                # 4. Empty personalized dashboard (zero fake scores/charts/jobs)
                page.wait_for_url("**/dashboard", timeout=15000)
                page.get_by_role("heading", name="Welcome, Jordan").wait_for()
                page.get_by_text("Upload your first resume to get real insights").wait_for()
                assert page.get_by_text("ATS-Style Compatibility (Estimated)").count() == 0
                if CAPTURE:
                    page.screenshot(path=str(SHOTS / "28_dashboard_new_user_empty.png"), full_page=True)
                print("E2E 4 PASS: New-user empty dashboard verified (zero fake scores)")

                # Capture initial token for post-password-change invalidation check
                tok_before_pw = page.evaluate("localStorage.getItem('resai_token')")
                assert tok_before_pw

                # 5. Page refresh keeps auth & prevents onboarding loop
                page.reload(wait_until="networkidle")
                assert "/dashboard" in page.url
                page.goto(f"{BASE}/onboarding", wait_until="networkidle")
                page.wait_for_url("**/dashboard", timeout=10000)
                print("E2E 5 PASS: Auth persists across refresh; onboarding not repeated")

                # 6. Upload synthetic resume & run real Sentence-BERT analysis
                page.get_by_role("navigation", name="Main navigation").get_by_role("link", name="New Analysis").click()
                page.wait_for_url("**/analyze", timeout=10000)
                # Wait for lazy-loaded AnalyzePage to mount so file attaches to AnalyzePage, not DashboardPage
                page.get_by_role("heading", name="Analyze Resume").wait_for(timeout=10000)
                page.locator('input[type="file"]').set_input_files(str(tmp_resume))
                page.fill("#job-title", "Python Backend Intern")
                page.fill("#jd-text", "Required: Python, FastAPI, PostgreSQL, SQL, Git, Docker, pytest. Preferred: Redis.")
                page.get_by_role("button", name="Run Full Analysis").click()
                page.get_by_text("Explainable Score Breakdown").wait_for(timeout=60000)
                print("E2E 6 PASS: Genuine resume upload & hybrid NLP analysis completed")

                # 7. Dashboard populated & mobile responsive check
                page.get_by_role("navigation", name="Main navigation").get_by_role("link", name="Dashboard").click()
                page.wait_for_url("**/dashboard", timeout=10000)
                page.get_by_text("ATS-Style Compatibility (Estimated)").wait_for()
                page.set_viewport_size({"width": 390, "height": 844})
                page.wait_for_timeout(200)
                overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                assert not overflow, "Mobile horizontal overflow detected!"
                page.set_viewport_size({"width": 1440, "height": 900})
                print("E2E 7 PASS: Populated dashboard & mobile layout verified")

                # 8. Change password -> old token MUST fail (401), active session keeps working!
                page.get_by_role("button", name="Account menu").click()
                page.get_by_role("menuitem", name="Profile & Privacy").click()
                page.wait_for_url("**/profile", timeout=10000)
                page.fill("#sec-current", pass1)
                page.fill("#sec-new", pass2)
                page.fill("#sec-confirm", pass2)
                page.get_by_role("button", name="Update Password").click()
                page.get_by_text("Password updated successfully").wait_for(timeout=10000)

                old_st, _ = api_req("GET", "/api/auth/me", token=tok_before_pw)
                assert old_st == 401, f"Expected 401 for pre-password-change JWT, got {old_st}"
                tok_after_pw = page.evaluate("localStorage.getItem('resai_token')")
                assert tok_after_pw and tok_after_pw != tok_before_pw
                new_st, _ = api_req("GET", "/api/auth/me", token=tok_after_pw)
                assert new_st == 200
                print("E2E 8 PASS: Password change invalidates old JWT immediately & keeps active session")

                # 9. Export JSON omits password_hash
                with page.expect_download(timeout=10000) as dl_info:
                    page.get_by_role("button", name="Export My Data (JSON)").click()
                exp_file = Path(tmpdir) / "export.json"
                dl_info.value.save_as(str(exp_file))
                exp_raw = exp_file.read_text(encoding="utf-8")
                assert "password_hash" not in exp_raw
                print("E2E 9 PASS: Personal data export excludes password_hash")

                # 10. Logout invalidates token server-side!
                page.get_by_role("button", name="Account menu").click()
                page.get_by_role("menuitem", name="Sign Out").click()
                page.wait_for_url(f"{BASE}/", timeout=10000)
                time.sleep(0.4)
                lo_st, _ = api_req("GET", "/api/auth/me", token=tok_after_pw)
                assert lo_st == 401, f"Expected 401 for logged-out JWT, got {lo_st}"
                print("E2E 10 PASS: Logout revokes JWT server-side immediately")

                # 11. User 2 registers & skips onboarding -> empty dashboard (zero cross-user leakage)
                page.goto(f"{BASE}/register", wait_until="networkidle")
                page.fill("#auth-full-name", "Sam Skip")
                page.fill("#auth-email", user2_email)
                page.fill("#auth-password", pass1)
                page.get_by_role("button", name="Create Account & Continue").click()
                page.wait_for_url("**/onboarding", timeout=15000)
                page.get_by_role("button", name="Skip for now").click()
                page.wait_for_url("**/dashboard", timeout=15000)
                page.get_by_text("Upload your first resume to get real insights").wait_for()
                assert page.get_by_text("Python Backend Intern").count() == 0

                # Delete User 2 via UI modal
                page.get_by_role("button", name="Account menu").click()
                page.get_by_role("menuitem", name="Profile & Privacy").click()
                page.wait_for_url("**/profile", timeout=10000)
                page.get_by_role("button", name="Permanently Delete Account").click()
                page.fill("#confirm-phrase", "DELETE")
                page.fill("#confirm-password", pass1)
                page.get_by_role("button", name="Delete My Account Forever").click()
                page.wait_for_url(f"{BASE}/", timeout=10000)
                print("E2E 11 PASS: Skip onboarding, cross-user isolation, and account deletion verified")

                browser.close()

        assert len(page_errors) == 0, f"Page errors: {page_errors}"
        assert len(bad_5xx) == 0, f"5xx responses: {bad_5xx}"
        print("ALL_REPRODUCIBLE_E2E_CHECKS: PASS")
    finally:
        cleanup_disposable([(user1_email, pass2), (user1_email, pass1), (user2_email, pass1)])


if __name__ == "__main__":
    main()
