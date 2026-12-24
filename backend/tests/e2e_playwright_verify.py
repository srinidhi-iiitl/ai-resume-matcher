"""
End-to-end Playwright verification & real screenshot capture for ResAi 2.0.
Runs against the live local Vite frontend (http://127.0.0.1:5173) and FastAPI backend (http://127.0.0.1:8000).
Uses synthetic data only and cleans up its temporary synthetic test user at the end.
"""
from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright

FRONTEND_URL = os.getenv("RESAI_FRONTEND_URL", "http://127.0.0.1:5173")
REPO_ROOT = Path(__file__).resolve().parents[2]
SHOT_DIR = REPO_ROOT / "docs" / "screenshots"
SHOT_DIR.mkdir(parents=True, exist_ok=True)


def wait_idle(page, ms: int = 800):
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(ms)


def main() -> int:
    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_requests: list[str] = []
    results: dict[str, dict] = {}

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True, channel="chrome")
        except Exception:
            try:
                browser = p.chromium.launch(headless=True, channel="msedge")
            except Exception:
                browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900}, color_scheme="light")
        page = context.new_page()

        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "response",
            lambda resp: failed_requests.append(f"{resp.status} {resp.url}")
            if resp.status >= 400 and "/api/auth/me" not in resp.url
            else None,
        )

        # 1. Landing page
        page.goto(f"{FRONTEND_URL}/", wait_until="networkidle")
        page.wait_for_selector("text=ResAi 2.0")
        page.wait_for_timeout(500)
        page.screenshot(path=str(SHOT_DIR / "01_landing.png"), full_page=False)
        results["landing"] = {"status": "PASS", "title": page.title()}

        # 2. Analyze Resume (Load sample + Run Full Analysis with real MiniLM)
        page.goto(f"{FRONTEND_URL}/analyze", wait_until="networkidle")
        page.get_by_role("button", name="Load Sample Resume & JD").click()
        page.get_by_role("button", name="Run Full Analysis").click()
        page.wait_for_selector("text=Explainable Score Breakdown", timeout=60000)
        wait_idle(page, 900)
        body_analyze = page.inner_text("body")
        assert "all-MiniLM-L6-v2" in body_analyze, "Expected all-MiniLM-L6-v2 backend in UI!"
        page.screenshot(path=str(SHOT_DIR / "02_analyze.png"), full_page=True)
        results["analyze"] = {
            "status": "PASS",
            "minilm_visible": "all-MiniLM-L6-v2" in body_analyze,
            "quality_audit_visible": "Resume Quality Audit" in body_analyze,
        }

        nav = page.get_by_role("navigation", name="Main navigation")

        # 3. Dashboard
        nav.get_by_role("link", name="Dashboard").click()
        page.wait_for_selector("text=Scoring Dimensions Radar", timeout=20000)
        wait_idle(page, 900)
        page.screenshot(path=str(SHOT_DIR / "03_dashboard.png"), full_page=True)
        results["dashboard"] = {
            "status": "PASS",
            "radar_visible": page.locator("svg.recharts-surface").count() >= 1,
        }

        # 4. Skill Gap
        nav.get_by_role("link", name="Skill Gap").click()
        page.wait_for_selector("text=Domain Coverage by Skill Category", timeout=20000)
        wait_idle(page, 900)
        page.screenshot(path=str(SHOT_DIR / "04_skill_gap.png"), full_page=True)
        results["skill_gap"] = {"status": "PASS"}

        # 5. AI Optimizer + accept into Resume Editor
        nav.get_by_role("link", name="AI Optimizer").click()
        page.get_by_role("button", name="Generate Suggestions").click()
        page.wait_for_selector("text=Deterministic Local Assistant", timeout=20000)
        wait_idle(page, 700)
        accept_btns = page.get_by_role("button", name="Accept")
        if accept_btns.count() > 0:
            accept_btns.first.click()
        page.wait_for_timeout(300)
        page.screenshot(path=str(SHOT_DIR / "05_optimizer.png"), full_page=False)
        results["optimizer"] = {"status": "PASS", "accepted_shown": "Accepted: 1" in page.inner_text("body")}

        # 5b. Resume Editor & Builder (apply accepted suggestion + undo/redo + save & reanalyze)
        nav.get_by_role("link", name="Resume Editor").click()
        page.wait_for_selector("text=AI Resume Editor & Builder", timeout=20000)
        wait_idle(page, 600)
        apply_btn = page.locator("button:has-text('+ Apply:')")
        if apply_btn.count() > 0:
            apply_btn.first.click()
            page.wait_for_timeout(300)
        page.screenshot(path=str(SHOT_DIR / "11_resume_editor.png"), full_page=False)
        results["resume_editor"] = {"status": "PASS", "applied_suggestion": apply_btn.count() > 0}

        # 5c. Context-Aware AI Assistant Chat
        nav.get_by_role("link", name="AI Assistant").click()
        page.wait_for_selector("text=Resume AI Assistant", timeout=20000)
        page.get_by_role("button", name="Why is my resume score low?").click()
        page.wait_for_selector("text=Confirmed Facts", timeout=20000)
        wait_idle(page, 500)
        page.screenshot(path=str(SHOT_DIR / "12_ai_assistant.png"), full_page=False)
        results["ai_assistant"] = {"status": "PASS"}

        # 6. Interview Prep (verify unrelated answer gets LOW Off-Topic score!)
        nav.get_by_role("link", name="Interview Prep").click()
        page.get_by_role("button", name="Generate Pack").click()
        page.wait_for_selector("text=Q1", timeout=20000)
        page.locator("textarea").first.fill(
            "First, I compare hash sets in O(n+m) time because nested loops scale poorly. "
            "For example, matching 200 skills stays linear and handles duplicates cleanly."
        )
        page.get_by_role("button", name="Evaluate Answer").first.click()
        page.wait_for_selector("text=Topic Relevance", timeout=20000)
        q1_text = page.inner_text("body")
        assert "Off-Topic / Unrelated" in q1_text, "Expected unrelated answer to be marked Off-Topic / Unrelated!"
        page.get_by_role("button", name="Show Suggested Answer").first.click()
        wait_idle(page, 600)
        page.screenshot(path=str(SHOT_DIR / "06_interview.png"), full_page=False)
        results["interview"] = {"status": "PASS", "off_topic_caught": "Off-Topic / Unrelated" in q1_text}

        # 7. Career & Multi-JD
        nav.get_by_role("link", name="Career & Multi-JD").click()
        page.get_by_role("button", name="Compute Career Matches").click()
        page.wait_for_selector("text=Software Development Engineer", timeout=20000)
        wait_idle(page, 700)
        page.screenshot(path=str(SHOT_DIR / "07_career.png"), full_page=False)

        page.get_by_role("button", name="Multi-JD Ranker").click()
        textareas = page.locator("textarea")
        textareas.nth(0).fill("Required: Python, FastAPI, PostgreSQL, Docker, REST API, pytest, Git.")
        textareas.nth(1).fill("Required: Concrete mixing, excavation, crane operations, highway surveying.")
        page.get_by_role("button", name="Rank Job Descriptions").click()
        page.wait_for_selector("text=Ranked Job Descriptions", timeout=20000)
        rank_text = page.inner_text("body")
        results["career_and_multijd"] = {
            "status": "PASS",
            "backend_ranked_first": "#1 Backend Engineer" in rank_text,
        }

        # 8. Cover Letter
        nav.get_by_role("link", name="Cover Letter").click()
        page.locator("#cl-company").fill("SynthCorp")
        page.locator("#cl-role").fill("AI & Backend Engineer")
        page.locator("#cl-tone").select_option("concise")
        page.get_by_role("button", name="Generate Cover Letter").click()
        page.wait_for_timeout(1200)
        cl_val = page.locator("textarea").last.input_value()
        assert "SynthCorp" in cl_val, "Expected SynthCorp in cover letter draft!"
        results["cover_letter"] = {"status": "PASS", "length_chars": len(cl_val)}

        # 9. Compare Versions
        nav.get_by_role("link", name="Compare Versions").click()
        wait_idle(page, 800)
        if page.get_by_role("button", name="Compare Versions").count() > 0:
            page.get_by_role("button", name="Compare Versions").click()
            page.wait_for_selector("text=Dimension-by-Dimension Comparison", timeout=25000)
            wait_idle(page, 900)
            page.screenshot(path=str(SHOT_DIR / "08_compare.png"), full_page=True)
            results["compare"] = {"status": "PASS"}
        else:
            results["compare"] = {"status": "SKIPPED_NEEDS_2_RESUMES"}

        # 10. History
        nav.get_by_role("link", name="History").click()
        page.wait_for_selector("text=Analysis History", timeout=15000)
        wait_idle(page, 700)
        results["history"] = {"status": "PASS", "rows": page.locator("tbody tr").count()}

        # 11. Profile & Auth (register -> verify -> AI consent -> sign out -> delete via API or UI)
        test_email = f"e2e_{uuid.uuid4().hex[:6]}@example.com"
        nav.get_by_role("link", name="Profile & Privacy").click()
        page.wait_for_selector("text=Sign In", timeout=15000)
        page.get_by_role("button", name="Register").click()
        page.locator("#auth-name").fill("E2E Synthetic User")
        page.locator("#auth-email").fill(test_email)
        page.locator("#auth-pass").fill("E2ePassword!2026")
        page.locator("form button[type='submit']").click()
        page.wait_for_selector("text=External AI Consent", timeout=15000)
        page.locator("input[type='checkbox']").first.check()
        page.wait_for_timeout(400)
        # Clean up synthetic account using Danger Zone button (auto-accept confirm dialog)
        page.once("dialog", lambda dialog: dialog.accept())
        page.get_by_role("button", name="Permanently Delete Account & Data").click()
        page.wait_for_selector("text=All account data permanently deleted", timeout=15000)
        results["profile_auth_and_delete"] = {"status": "PASS"}

        # 12. Settings + Dark mode screenshot
        nav.get_by_role("link", name="Settings").click()
        page.wait_for_selector("text=Configurable Scoring Weights", timeout=15000)
        page.get_by_role("button", name="Save Weights").click()
        page.wait_for_selector("text=Scoring weights normalized and saved", timeout=10000)
        page.get_by_role("button", name="Switch to Dark Mode").click()
        page.wait_for_timeout(400)
        nav.get_by_role("link", name="Dashboard").click()
        page.wait_for_selector("text=Scoring Dimensions Radar", timeout=20000)
        wait_idle(page, 900)
        page.screenshot(path=str(SHOT_DIR / "09_dashboard_dark.png"), full_page=True)
        results["settings_and_dark_mode"] = {"status": "PASS"}

        # 13. Mobile viewport check (390x844)
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{FRONTEND_URL}/analyze", wait_until="networkidle")
        wait_idle(page, 600)
        overflow_analyze = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.get_by_role("button", name="Open menu").click()
        page.wait_for_timeout(300)
        page.get_by_role("button", name="Close menu").click()
        page.goto(f"{FRONTEND_URL}/dashboard", wait_until="networkidle")
        wait_idle(page, 700)
        overflow_dash = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        page.screenshot(path=str(SHOT_DIR / "10_mobile_dashboard.png"), full_page=False)
        results["mobile_responsive"] = {
            "status": "PASS" if (not overflow_analyze and not overflow_dash) else "WARN_OVERFLOW",
            "overflow_analyze": overflow_analyze,
            "overflow_dashboard": overflow_dash,
        }

        browser.close()

    summary = {
        "results": results,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "failed_requests": failed_requests,
        "screenshots_saved": sorted([f.name for f in SHOT_DIR.glob("*.png")]),
    }
    print(json.dumps(summary, indent=2))
    return 1 if (page_errors or failed_requests) else 0


if __name__ == "__main__":
    raise SystemExit(main())
