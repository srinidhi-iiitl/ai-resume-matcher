import re

# Use a set for the library for O(1) lookups if the list grows large
SKILLS_LIBRARY = {
    "python", "java", "c++", "c#", "html", "css", "javascript",
    "react", "node.js", "express", "flask", "django",
    "machine learning", "data science", "nlp", "sql", 
    "mysql", "mongodb", "git", "github", "docker", "linux"
}

def extract_skills(text: str) -> set:
    """
    Extracts skills using word boundaries to avoid false positives.
    e.g., prevents 'Java' matching inside 'JavaScript'.
    """
    if not text:
        return set()

    found_skills = set()
    lowered_text = text.lower()

    for skill in SKILLS_LIBRARY:
        # \b ensures we match the whole word only
        # We escape the skill name in case it has special chars like C++
        skill_esc = re.escape(skill)
        
        pattern = rf'\b{skill_esc}\b'
        
        if re.search(pattern, lowered_text):
            found_skills.add(skill)

    return found_skills

def analyze_skill_gap(resume_text: str, jd_text: str):
    """
    Compares resume against JD and returns a detailed gap analysis.
    """
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    matched = resume_skills.intersection(jd_skills)
    missing = jd_skills - resume_skills
    
    # Calculate a simple percentage score
    score = (len(matched) / len(jd_skills) * 100) if jd_skills else 0

    return {
        "match_score": round(score, 2),
        "matched_skills": list(matched),
        "missing_skills": list(missing)
    }
