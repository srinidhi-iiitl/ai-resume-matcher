from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
# Assuming your skill analysis is in a local module
from skills import analyze_skill_gap 

def calculate_match_profile(resume_text: str, jd_text: str):
    
    """
Calculates a weighted match score by combining
semantic similarity and hard skill matching.
"""

    # 1. Validation check
    if not resume_text.strip() or not jd_text.strip():
        return {"error": "Missing input text", "final_score": 0}

    # 2. Semantic Similarity (The "Vibe" check)
    # We use n-grams (1,2) to catch phrases like "Machine Learning" 
    # instead of just "Machine" and "Learning"
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    
    try:
        tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
        text_sim_score = cosine_similarity(tfidf_matrix[0], tfidf_matrix[1])[0][0]
    except ValueError:
        # Handles cases where text contains only stop words
        text_sim_score = 0

    # 3. Hard Skill Analysis (The "Technical" check)
    skill_results = analyze_skill_gap(resume_text, jd_text)
    skill_score = skill_results['match_score'] / 100 # Normalize to 0.0 - 1.0

    # 4. Weighted Scoring Logic
    # Humans value skills more. Let's give skills 70% weight and text 30%.
    weight_skills = 0.7
    weight_text = 0.3
    
    final_weighted_score = (skill_score * weight_skills) + (text_sim_score * weight_text)

    return {
        "overall_match_percent": round(final_weighted_score * 100, 2),
        "breakdown": {
            "keyword_similarity": round(text_sim_score * 100, 2),
            "skill_match_accuracy": round(skill_score * 100, 2)
        },
        "matched_skills": skill_results['matched_skills'],
        "missing_skills": skill_results['missing_skills']
    }