def test_health_and_taxonomy(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    ready = client.get("/api/health/ready")
    assert ready.status_code == 200

    tax = client.get("/api/meta/taxonomy")
    assert tax.status_code == 200
    assert tax.json()["total_skills"] >= 140


def test_full_auth_and_analyze_pdf_export_lifecycle(client):
    # Register user
    reg = client.post("/api/auth/register", json={
        "email": "tester@resai.dev",
        "full_name": "Test Engineer",
        "password": "StrongPassword!123",
    })
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify /me requires valid token
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    # Analyze text resume (v1)
    r1 = client.post("/api/analyze/text", headers=headers, json={
        "resume_text": (
            "Test Engineer\ntester@resai.dev\n\nSKILLS\nPython, SQL, Git\n\n"
            "EXPERIENCE\nIntern | Alpha | 2024 - 2025\n- Worked on SQL queries.\n\n"
            "EDUCATION\nB.Tech CS | 2020 - 2024"
        ),
        "job_description": "Required: Python, FastAPI, PostgreSQL, Docker, Git, SQL. Preferred: AWS, Redis.",
        "job_title": "Backend Engineer",
        "resume_label": "Resume v1",
    })
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["analysis_id"] is not None
    assert d1["resume_id"] is not None

    # Analyze improved resume (v2)
    r2 = client.post("/api/analyze/text", headers=headers, json={
        "resume_text": (
            "Test Engineer\ntester@resai.dev\n\nSKILLS\nPython, FastAPI, PostgreSQL, Docker, Git, SQL, AWS\n\n"
            "EXPERIENCE\nEngineer | Alpha | 2024 - Present\n- Engineered FastAPI APIs serving 10,000+ daily requests.\n\n"
            "PROJECTS\nCloud API\n- Deployed containerized Docker service on AWS.\n\nEDUCATION\nB.Tech CS | 2020 - 2024"
        ),
        "job_description": "Required: Python, FastAPI, PostgreSQL, Docker, Git, SQL. Preferred: AWS, Redis.",
        "job_title": "Backend Engineer",
        "resume_label": "Resume v2",
    })
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["match"]["overall_score"] > d1["match"]["overall_score"]

    # Compare v1 vs v2
    cmp_res = client.post("/api/resumes/compare", headers=headers, json={
        "resume_id_a": d1["resume_id"],
        "resume_id_b": d2["resume_id"],
        "job_description": "Required: Python, FastAPI, PostgreSQL, Docker, Git, SQL. Preferred: AWS, Redis.",
    })
    assert cmp_res.status_code == 200
    assert cmp_res.json()["overall_delta"] > 0
    assert "FastAPI" in cmp_res.json()["skills_added"]

    # Download PDF report
    pdf_res = client.get(f"/api/reports/{d2['analysis_id']}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    # Optimizer + Interview + Cover letter + Career
    opt = client.post("/api/assistant/optimize", headers=headers, json={"analysis_id": d2["analysis_id"]})
    assert opt.status_code == 200
    assert opt.json()["mode"] == "deterministic_fallback"

    iv = client.post("/api/interview/generate", headers=headers, json={"analysis_id": d2["analysis_id"], "count": 5})
    assert iv.status_code == 200
    assert len(iv.json()["questions"]) >= 3

    cl = client.post("/api/assistant/cover-letter", headers=headers, json={
        "analysis_id": d2["analysis_id"],
        "company_name": "Acme",
        "job_role": "Backend Engineer",
        "tone": "professional",
    })
    assert cl.status_code == 200

    cr = client.post("/api/career/recommendations", headers=headers, json={"resume_id": d2["resume_id"]})
    assert cr.status_code == 200
    assert len(cr.json()["recommendations"]) == 10

    # Invalid file upload rejected cleanly (400, not 500)
    bad = client.post(
        "/api/analyze",
        headers=headers,
        files={"resume": ("fake.pdf", b"not a pdf", "application/pdf")},
        data={"job_description": "Need Python developer with SQL experience for backend role."},
    )
    assert bad.status_code == 400

    # Delete user data requires password reauthentication and cleans everything
    bad_del = client.request("DELETE", "/api/auth/data", headers=headers, json={"password": "WrongPassword"})
    assert bad_del.status_code == 401
    del_res = client.request("DELETE", "/api/auth/data", headers=headers, json={"password": "StrongPassword!123"})
    assert del_res.status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_cross_user_privacy_isolation(client):
    reg_a = client.post("/api/auth/register", json={
        "email": "alice@resai.dev",
        "full_name": "Alice Dev",
        "password": "AlicePassword!123",
    })
    reg_b = client.post("/api/auth/register", json={
        "email": "bob@resai.dev",
        "full_name": "Bob Dev",
        "password": "BobPassword!123",
    })
    assert reg_a.status_code == 201 and reg_b.status_code == 201
    h_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}
    h_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    a_res = client.post("/api/analyze/text", headers=h_a, json={
        "resume_text": (
            "Alice Private\nalice@resai.dev\n\nSKILLS\nPython, FastAPI, PostgreSQL, Docker\n\n"
            "EXPERIENCE\nEngineer | Secret Corp | 2023 - Present\n- Built internal APIs."
        ),
        "job_description": "Required: Python, FastAPI, PostgreSQL, Docker, SQL.",
        "job_title": "Alice Secret Role",
    })
    assert a_res.status_code == 200
    aid = a_res.json()["analysis_id"]
    rid = a_res.json()["resume_id"]

    # Bob must NOT see Alice's analysis/resume/PDF/delete
    assert client.get(f"/api/analyses/{aid}", headers=h_b).status_code == 404
    assert client.get(f"/api/reports/{aid}/pdf", headers=h_b).status_code == 404
    assert client.delete(f"/api/analyses/{aid}", headers=h_b).status_code == 404
    assert client.delete(f"/api/resumes/{rid}", headers=h_b).status_code == 404
    assert client.get("/api/analyses", headers=h_b).json()["analyses"] == []
    assert client.get("/api/resumes", headers=h_b).json()["resumes"] == []

    # Guest must NOT see Alice's private records either
    assert client.get(f"/api/analyses/{aid}").status_code == 404
    assert client.get(f"/api/reports/{aid}/pdf").status_code == 404

    # Cleanup
    client.request("DELETE", "/api/auth/data", headers=h_a, json={"password": "AlicePassword!123"})
    client.request("DELETE", "/api/auth/data", headers=h_b, json={"password": "BobPassword!123"})

