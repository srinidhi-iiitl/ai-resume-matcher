from unittest.mock import patch


def test_onboarding_completion_and_preferences_persistence(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "newbie@resai.dev",
            "full_name": "Priya Nair",
            "password": "InitialPassword!1",
        },
    )
    assert reg.status_code == 201
    body = reg.json()
    assert body["user"]["onboarding_completed"] is False
    assert body["user"]["onboarding_skipped"] is False
    assert body["user"]["ai_consent"] is False
    assert body["user"]["career_preferences"] is None

    headers = {"Authorization": f"Bearer {body['access_token']}"}

    # Complete onboarding with optional career preferences; keep AI consent off
    onb = client.post(
        "/api/auth/onboarding",
        headers=headers,
        json={
            "completed": True,
            "skipped": False,
            "ai_consent": False,
            "career_preferences": {
                "target_role": "Software Engineer Intern",
                "experience_level": "intern",
                "preferred_location": "Bengaluru, India",
                "job_type": "INTERN",
            },
        },
    )
    assert onb.status_code == 200
    u = onb.json()["user"]
    assert u["onboarding_completed"] is True
    assert u["onboarding_skipped"] is False
    assert u["ai_consent"] is False
    assert u["career_preferences"]["target_role"] == "Software Engineer Intern"

    # Returning login keeps onboarding_completed=True
    login = client.post(
        "/api/auth/login",
        json={"email": "newbie@resai.dev", "password": "InitialPassword!1"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["onboarding_completed"] is True
    assert login.json()["user"]["career_preferences"]["preferred_location"] == "Bengaluru, India"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={
            "email": "newbie@resai.dev",
            "full_name": "Duplicate Priya",
            "password": "AnotherPassword!1",
        },
    )
    assert dup.status_code == 409

    # Cleanup
    assert client.request("DELETE", "/api/auth/data", headers=headers, json={"password": "InitialPassword!1"}).status_code == 200


def test_onboarding_skip_persists(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "skipper@resai.dev",
            "full_name": "Skip User",
            "password": "SkipPassword!1",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    res = client.post(
        "/api/auth/onboarding",
        headers=headers,
        json={"completed": True, "skipped": True},
    )
    assert res.status_code == 200
    assert res.json()["user"]["onboarding_completed"] is True
    assert res.json()["user"]["onboarding_skipped"] is True

    # Cleanup
    client.request("DELETE", "/api/auth/data", headers=headers, json={"password": "SkipPassword!1"})


def test_change_password_and_display_name(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "security@resai.dev",
            "full_name": "Old Name",
            "password": "OldPassword!123",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Update display name
    upd = client.patch("/api/auth/settings", headers=headers, json={"full_name": "New Name"})
    assert upd.status_code == 200
    assert upd.json()["user"]["full_name"] == "New Name"

    # Reject wrong current password
    bad = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "WrongPassword!", "new_password": "BrandNewPassword!1"},
    )
    assert bad.status_code == 401

    # Reject identical password
    same = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "OldPassword!123", "new_password": "OldPassword!123"},
    )
    assert same.status_code == 400

    # Valid password change succeeds
    ok = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "OldPassword!123", "new_password": "NewPassword!456"},
    )
    assert ok.status_code == 200

    # Old password no longer works; new password works
    assert client.post("/api/auth/login", json={"email": "security@resai.dev", "password": "OldPassword!123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "security@resai.dev", "password": "NewPassword!456"}).status_code == 200

    # Previously issued token MUST now be rejected (token_version incremented)
    assert client.request("DELETE", "/api/auth/data", headers=headers, json={"password": "NewPassword!456"}).status_code == 401

    # Fresh token returned from change-password works and enforces NEW password
    fresh_headers = {"Authorization": f"Bearer {ok.json()['access_token']}"}
    assert client.request("DELETE", "/api/auth/data", headers=fresh_headers, json={"password": "OldPassword!123"}).status_code == 401
    assert client.request("DELETE", "/api/auth/data", headers=fresh_headers, json={"password": "NewPassword!456"}).status_code == 200


def test_personal_data_export_is_user_scoped_and_excludes_hash(client):
    reg_a = client.post("/api/auth/register", json={"email": "exp_a@resai.dev", "full_name": "Export A", "password": "ExportPassA!1"})
    reg_b = client.post("/api/auth/register", json={"email": "exp_b@resai.dev", "full_name": "Export B", "password": "ExportPassB!1"})
    h_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
    h_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    # Unauthenticated export rejected
    assert client.get("/api/auth/export").status_code == 401

    client.post(
        "/api/analyze/text",
        headers=h_a,
        json={
            "resume_text": "Export A\nexp_a@resai.dev\nSKILLS\nPython, SQL, Git",
            "job_description": "Required: Python, SQL, Git, Docker.",
            "job_title": "User A Private Role",
        },
    )
    client.post(
        "/api/analyze/text",
        headers=h_b,
        json={
            "resume_text": "Export B\nexp_b@resai.dev\nSKILLS\nJava, Spring",
            "job_description": "Required: Java, Spring Boot, PostgreSQL.",
            "job_title": "User B Private Role",
        },
    )

    exp_a = client.get("/api/auth/export", headers=h_a)
    assert exp_a.status_code == 200
    assert "attachment" in exp_a.headers.get("content-disposition", "")
    data = exp_a.json()
    assert data["profile"]["email"] == "exp_a@resai.dev"
    assert "password_hash" not in data["profile"]
    assert "password_hash" not in str(data)
    titles = [a["job_title"] for a in data["analyses"]]
    assert "User A Private Role" in titles
    assert "User B Private Role" not in titles

    # Cleanup
    client.request("DELETE", "/api/auth/data", headers=h_a, json={"password": "ExportPassA!1"})
    client.request("DELETE", "/api/auth/data", headers=h_b, json={"password": "ExportPassB!1"})


def test_revoked_db_ai_consent_blocks_payload_override(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "consent@resai.dev", "full_name": "Consent User", "password": "ConsentPass!1"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert reg.json()["user"]["ai_consent"] is False

    # Even if client passes ai_consent=True in request body, DB consent=False MUST win!
    with patch("app.services.ai_assistant.call_gemini_json") as mock_gemini:
        res = client.post(
            "/api/assistant/optimize",
            headers=headers,
            json={
                "resume_text": "Consent User\nSKILLS\nPython, SQL\nEXPERIENCE\n- Worked on APIs.",
                "job_description": "Required: Python, FastAPI, Docker, SQL.",
                "use_gemini": True,
                "ai_consent": True,
            },
        )
        assert res.status_code == 200
        assert res.json()["gemini_used"] is False
        assert res.json()["mode"] == "deterministic_fallback"
        mock_gemini.assert_not_called()

    # Cleanup
    client.request("DELETE", "/api/auth/data", headers=headers, json={"password": "ConsentPass!1"})
