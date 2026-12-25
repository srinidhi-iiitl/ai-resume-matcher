from types import SimpleNamespace

from app.core.errors import RateLimitError
from app.core.rate_limit import SlidingWindowRateLimiter, resolve_client_ip


def _fake_request(peer_ip: str, headers: dict | None = None):
    return SimpleNamespace(
        client=SimpleNamespace(host=peer_ip),
        headers={k.lower(): v for k, v in (headers or {}).items()},
    )


def test_jwt_invalidated_on_logout(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "logout_test@resai.dev", "full_name": "Logout Test", "password": "LogoutPass!123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Valid before logout
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    # Logout revokes the token server-side
    lo = client.post("/api/auth/logout", headers=headers)
    assert lo.status_code == 200
    assert lo.json()["logged_out"] is True

    # Same token MUST now be rejected
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    # Fresh login works and allows clean deletion
    login = client.post("/api/auth/login", json={"email": "logout_test@resai.dev", "password": "LogoutPass!123"})
    assert login.status_code == 200
    h2 = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.request("DELETE", "/api/auth/data", headers=h2, json={"password": "LogoutPass!123"}).status_code == 200
    assert client.get("/api/auth/me", headers=h2).status_code == 401


def test_jwt_invalidated_on_password_change_and_new_token_works(client):
    reg = client.post(
        "/api/auth/register",
        json={"email": "tv_test@resai.dev", "full_name": "Token Version User", "password": "FirstPassword!1"},
    )
    assert reg.status_code == 201
    old_token = reg.json()["access_token"]
    old_headers = {"Authorization": f"Bearer {old_token}"}

    # Second concurrent session token
    login2 = client.post("/api/auth/login", json={"email": "tv_test@resai.dev", "password": "FirstPassword!1"})
    second_headers = {"Authorization": f"Bearer {login2.json()['access_token']}"}
    assert client.get("/api/auth/me", headers=old_headers).status_code == 200
    assert client.get("/api/auth/me", headers=second_headers).status_code == 200

    # Change password returns a fresh token and increments token_version
    cp = client.post(
        "/api/auth/change-password",
        headers=old_headers,
        json={"current_password": "FirstPassword!1", "new_password": "SecondPassword!2"},
    )
    assert cp.status_code == 200
    fresh_token = cp.json()["access_token"]
    assert fresh_token and fresh_token != old_token
    fresh_headers = {"Authorization": f"Bearer {fresh_token}"}

    # BOTH previously issued tokens are immediately rejected
    assert client.get("/api/auth/me", headers=old_headers).status_code == 401
    assert client.get("/api/auth/me", headers=second_headers).status_code == 401

    # Fresh token remains valid
    assert client.get("/api/auth/me", headers=fresh_headers).status_code == 200

    # Cleanup
    assert client.request("DELETE", "/api/auth/data", headers=fresh_headers, json={"password": "SecondPassword!2"}).status_code == 200
    assert client.get("/api/auth/me", headers=fresh_headers).status_code == 401


def test_unauthenticated_list_endpoints_never_leak_guest_rows(client):
    # Create an unowned guest analysis
    res = client.post(
        "/api/analyze/text",
        json={
            "resume_text": "Guest Resume\nSKILLS\nPython, SQL, Docker",
            "job_description": "Required: Python, FastAPI, Docker, SQL.",
            "job_title": "Guest Only Analysis",
        },
    )
    assert res.status_code == 200

    # Unauthenticated list calls must return empty arrays, never leaking prior guest rows
    assert client.get("/api/analyses").json()["analyses"] == []
    assert client.get("/api/resumes").json()["resumes"] == []
    assert client.get("/api/jds").json()["job_descriptions"] == []
    assert client.get("/api/assistant/cover-letters").json()["cover_letters"] == []
    assert client.get("/api/interview/sessions").json()["sessions"] == []


def test_resolve_client_ip_anti_spoofing_and_trusted_proxy():
    trusted = "127.0.0.1,172.16.0.0/12"

    # Untrusted peer spoofing X-Forwarded-For MUST be ignored
    req_spoof = _fake_request("198.51.100.42", {"X-Forwarded-For": "1.2.3.4", "X-Real-IP": "5.6.7.8"})
    assert resolve_client_ip(req_spoof, trusted) == "198.51.100.42"

    # Trusted proxy with attacker-prepended fake XFF hop -> picks rightmost untrusted hop
    req_proxy_spoof = _fake_request("172.19.0.3", {"X-Forwarded-For": "9.9.9.9, 203.0.113.25"})
    assert resolve_client_ip(req_proxy_spoof, trusted) == "203.0.113.25"

    # Multi-hop trusted proxies -> skips internal hops cleanly
    req_multi = _fake_request("172.19.0.3", {"X-Forwarded-For": "203.0.113.77, 172.19.0.2"})
    assert resolve_client_ip(req_multi, trusted) == "203.0.113.77"

    # Independent clients behind same reverse proxy resolve to distinct IPs
    a = resolve_client_ip(_fake_request("172.19.0.3", {"X-Forwarded-For": "203.0.113.10"}), trusted)
    b = resolve_client_ip(_fake_request("172.19.0.3", {"X-Forwarded-For": "203.0.113.20"}), trusted)
    assert a != b


def test_rate_limiter_buckets_independent_users_and_retry_after():
    limiter = SlidingWindowRateLimiter()
    limiter.check("auth_login:203.0.113.10", limit=2, window_seconds=60)
    limiter.check("auth_login:203.0.113.10", limit=2, window_seconds=60)

    # Third attempt for same IP & bucket raises 429 with retry_after_seconds
    try:
        limiter.check("auth_login:203.0.113.10", limit=2, window_seconds=60)
        assert False, "Expected RateLimitError"
    except RateLimitError as exc:
        assert exc.status_code == 429
        assert exc.retry_after_seconds is not None and exc.retry_after_seconds >= 1

    # Different bucket for same user is unaffected
    limiter.check("auth_delete:203.0.113.10", limit=2, window_seconds=60)

    # Different user behind same proxy is unaffected
    limiter.check("auth_login:203.0.113.20", limit=2, window_seconds=60)
