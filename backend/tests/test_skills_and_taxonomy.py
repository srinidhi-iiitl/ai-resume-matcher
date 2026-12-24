from app.services.skill_extractor import (
    analyze_skill_gap_detailed,
    classify_jd_skills,
    extract_negated_skills,
    extract_skills_with_context,
)
from app.services.taxonomy import get_taxonomy_summary


def test_taxonomy_covers_all_17_domains():
    summary = get_taxonomy_summary()
    assert summary["total_skills"] >= 140
    assert len(summary["categories"]) == 17


def test_special_character_skills_regex_fixed():
    text = "Proficient in C++, C#, .NET, Node.js, Next.js, and SQL. Also built services with C and Go."
    skills = extract_skills_with_context(text)
    for expected in ("c++", "c#", ".net", "node.js", "next.js", "sql"):
        assert expected in skills, f"Expected '{expected}' in {sorted(skills.keys())}"


def test_java_does_not_false_match_javascript():
    skills = extract_skills_with_context("Frontend engineer experienced in JavaScript, TypeScript, and React.")
    assert "javascript" in skills
    assert "java" not in skills


def test_skill_aliases_normalized():
    text = "Hands-on experience with JS, TS, ML, DL, k8s, postgres, and sklearn."
    skills = extract_skills_with_context(text)
    for expected in ("javascript", "typescript", "machine learning", "deep learning", "kubernetes", "postgresql", "scikit-learn"):
        assert expected in skills, f"Missing alias normalization for '{expected}'"


def test_negation_detection_excludes_missing_skills():
    resume = (
        "Experienced in Python, FastAPI, and PostgreSQL. "
        "No experience with Kubernetes or Terraform. "
        "Have not used Apache Kafka in production."
    )
    confirmed = extract_skills_with_context(resume)
    negated = extract_negated_skills(resume)
    neg_names = {n["canonical"] for n in negated}

    assert "python" in confirmed
    assert "fastapi" in confirmed
    assert "kubernetes" not in confirmed
    assert "terraform" not in confirmed
    assert "apache kafka" not in confirmed
    assert {"kubernetes", "terraform", "apache kafka"}.issubset(neg_names)


def test_required_vs_preferred_classification():
    jd = (
        "Required Qualifications:\n"
        "- Strong proficiency in Python, SQL, and Docker.\n"
        "Preferred Qualifications:\n"
        "- Nice to have: Kubernetes, Redis, and Terraform.\n"
    )
    classified = classify_jd_skills(jd)
    assert classified["python"].importance == "required"
    assert classified["sql"].importance == "required"
    assert classified["docker"].importance == "required"
    assert classified["kubernetes"].importance == "preferred"
    assert classified["redis"].importance == "preferred"
    assert classified["terraform"].importance == "preferred"


def test_transferable_skills_not_counted_as_matched():
    resume = "Built APIs with Python, Flask, MySQL, and Docker."
    jd = "Required: Python, FastAPI, PostgreSQL, Kubernetes."
    gap = analyze_skill_gap_detailed(resume, jd)

    matched_canon = {s["canonical"] for s in gap["matched_skills"]}
    missing_canon = {s["canonical"] for s in gap["missing_required_skills"]}
    transferable_missing = {t["missing_canonical"] for t in gap["related_transferable_skills"]}

    assert "python" in matched_canon
    assert "kubernetes" in missing_canon
    assert "fastapi" in missing_canon
    assert "kubernetes" in transferable_missing  # Docker bridges to K8s, NOT counted as matched
    assert "kubernetes" not in matched_canon


def test_contradictory_alias_and_negation_not_confirmed():
    text = "Skills: C++, C#, .NET, Node.js, JS, ML, k8s. No experience with Kubernetes."
    confirmed = extract_skills_with_context(text)
    negated = {n["canonical"]: n for n in extract_negated_skills(text)}

    # Other skills still confirmed accurately
    for expected in (".net", "c#", "c++", "javascript", "machine learning", "node.js"):
        assert expected in confirmed, f"Expected '{expected}' confirmed"

    # Explicitly denied Kubernetes MUST NOT be confirmed even though 'k8s' appeared positively
    assert "kubernetes" not in confirmed
    assert "kubernetes" in negated
    assert negated["kubernetes"]["contradictory"] is True
    assert len(negated["kubernetes"]["positive_evidence"]) >= 1
    assert len(negated["kubernetes"]["negated_evidence"]) >= 1


def test_contradictory_skill_across_sections_excluded_from_match():
    resume = (
        "TECHNICAL SKILLS\nPython, FastAPI, k8s, Docker\n\n"
        "EXPERIENCE\nBackend Engineer | 2024 - Present\n"
        "- Built REST APIs with FastAPI and Docker.\n"
        "- Note: I have no experience with Kubernetes in production.\n"
    )
    jd = "Required: Python, FastAPI, Docker, Kubernetes."
    gap = analyze_skill_gap_detailed(resume, jd)

    matched = {s["canonical"] for s in gap["matched_skills"]}
    missing_req = {s["canonical"] for s in gap["missing_required_skills"]}
    negated = {n["canonical"]: n for n in gap["negated_resume_skills"]}

    assert "python" in matched
    assert "kubernetes" not in matched
    assert "kubernetes" in missing_req
    assert "kubernetes" in negated
    assert negated["kubernetes"]["contradictory"] is True


def test_recruiting_and_learning_contexts_not_confirmed():
    recruiter = (
        "SUMMARY\nTechnical recruiter coordinating engineering hiring.\n\n"
        "EXPERIENCE\nSenior Tech Recruiter | HireFast | 2021 - Present\n"
        "- Screened resumes mentioning Python, FastAPI, PostgreSQL, Docker, Kubernetes, AWS, React, and TypeScript.\n"
        "- Currently learning SQL basics to better understand backend role requirements.\n"
    )
    confirmed = extract_skills_with_context(recruiter)
    excluded = {n["canonical"]: n for n in extract_negated_skills(recruiter)}

    # None of the screened/recruited skills or 'currently learning' skills should be confirmed!
    for s in ("python", "fastapi", "postgresql", "docker", "kubernetes", "aws", "react", "typescript", "sql"):
        assert s not in confirmed, f"'{s}' should NOT be confirmed in recruiter/learning context"
        assert s in excluded, f"'{s}' should appear in excluded context warnings"

    assert excluded["python"]["context_status"] == "recruiting_context"
    assert excluded["sql"]["context_status"] == "learning_in_progress"


