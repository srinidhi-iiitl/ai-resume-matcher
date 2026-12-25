export interface CareerPreferences {
  target_role?: string
  experience_level?: string
  preferred_location?: string
  job_type?: string
}

export interface User {
  id: string
  email: string
  full_name: string
  ai_consent: boolean
  onboarding_completed: boolean
  onboarding_skipped: boolean
  career_preferences: CareerPreferences | null
  preferred_weights: Record<string, number> | null
  created_at: string | null
}

export interface SkillItem {
  canonical: string
  display_name: string
  category: string
  category_label: string
  matched_terms: string[]
  evidence: string[]
  resume_evidence?: string[]
  resume_sections?: string[]
  sections: string[]
  negated: boolean
  contradictory?: boolean
  positive_evidence?: string[]
  negated_evidence?: string[]
  is_technical: boolean
  importance: string
  confidence: number
  learning_tip?: string
}

export interface ScoreComponent {
  label: string
  score: number | null
  available: boolean
  configured_weight: number
  effective_weight: number
  weighted_contribution: number
  explanation: string
  evidence: string[]
}

export interface AnalysisResponse {
  analysis_id: string | null
  resume_id: string | null
  job_title: string
  company: string
  guest_mode?: boolean
  jd_text?: string
  parsed_resume: {
    file_type: string
    page_count: number
    word_count: number
    is_multi_column: boolean
    ocr_used: boolean
    warnings: string[]
    contact: { name: string | null; email: string | null; phone: string | null; location: string | null }
    summary: string
    skills: SkillItem[]
    experience: Array<{ title: string; date_range?: string | null; bullets: string[] }>
    internships: Array<{ title: string; date_range?: string | null; bullets: string[] }>
    projects: Array<{ title: string; date_range?: string | null; bullets: string[] }>
    education: Array<{ degree?: string | null; details: string; date_range?: string | null; gpa?: string | null }>
    certifications: string[]
    achievements: string[]
    links: Array<{ type: string; url: string }>
    sections_present: string[]
    estimated_years_experience: number
    confidence: Record<string, number>
    evidence: Record<string, string[]>
    text_preview?: string
  }
  match: {
    overall_score: number
    match_tier: string
    disclaimer: string
    embedding_backend: string
    weights_configured: Record<string, number>
    unavailable_components: string[]
    breakdown: Record<string, ScoreComponent>
    coverage: {
      required_skill_coverage: number | null
      preferred_skill_coverage: number | null
      matched_keywords: string[]
      missing_keywords: string[]
    }
    skill_gap: {
      technical_skill_score: number | null
      required_coverage: number | null
      preferred_coverage: number | null
      counts: Record<string, number>
      matched_skills: SkillItem[]
      missing_required_skills: SkillItem[]
      missing_preferred_skills: SkillItem[]
      matched_soft_skills: SkillItem[]
      missing_soft_skills: SkillItem[]
      related_transferable_skills: Array<{
        missing_skill: string
        missing_canonical: string
        category: string
        related_resume_skills: string[]
        note: string
      }>
      negated_resume_skills: SkillItem[]
      additional_resume_skills: string[]
      improvement_priorities: Array<{
        skill: string
        canonical: string
        category: string
        priority: string
        reason: string
        recommendation: string
      }>
      category_breakdown: Array<{
        category: string
        label: string
        required_count: number
        matched_count: number
        coverage_percent: number
      }>
    }
    jd_analysis: {
      required_skills: SkillItem[]
      preferred_skills: SkillItem[]
      experience_years_min: number | null
      experience_years_max: number | null
      experience_evidence: string | null
      education_requirements: string[]
      certifications: string[]
      responsibilities: string[]
      seniority_level: string
      role_category: string
      important_keywords: string[]
      plain_language_summary: string
      requirement_status: Array<{ type: string; requirement: string; status: string; detail: string }>
    }
    requirement_matches: Array<{
      requirement: string
      similarity: number
      cross_encoder_score: number | null
      alignment: string
      best_resume_evidence: string
      evidence_status?: 'confirmed' | 'inferred' | 'uncertain' | 'missing'
    }>
  }
  quality: {
    quality_score: number
    metrics: Record<string, number>
    weak_verb_bullets: Array<{ section: string; bullet: string; weak_verb: string }>
    long_bullets: Array<{ section: string; words: number; bullet: string }>
    issues: Array<{ category: string; severity: string; title: string; detail: string; suggestion: string }>
    limitations_note: string
  }
}

export interface OptimizerSuggestion {
  id: string
  category: string
  section: string
  title: string
  original_text: string
  suggested_text: string
  reason: string
  severity: string
}

export interface OptimizerResponse {
  mode: string
  gemini_used: boolean
  fallback_reason: string | null
  overall_feedback: string
  suggestions: OptimizerSuggestion[]
  ats_formatting_tips: string[]
  grammar_and_clarity_notes: string[]
  tailoring_checklist: string[]
  technical_depth_tips: string[]
  prompt_injection_warnings: string[]
  grounding_notice: string
}

export interface InterviewQuestion {
  id: string
  category: string
  difficulty: string
  question: string
  suggested_answer: string
  concepts_to_revise: string[]
  targeted_from: string
}

export interface CareerRecommendation {
  role_id: string
  title: string
  summary: string
  compatibility_score: number
  core_skill_coverage: number
  matched_skills: string[]
  missing_core_skills: string[]
  missing_bonus_skills: string[]
  roadmap: Array<{ step: number; skill: string; priority: string; action: string }>
  project_ideas: string[]
}

export interface AnalysisHistoryItem {
  id: string
  resume_id: string | null
  job_title: string
  company: string | null
  overall_score: number
  match_tier: string
  embedding_backend: string
  quality_score: number | null
  required_coverage: number | null
  preferred_coverage: number | null
  matched_skill_count: number
  missing_required_count: number
  created_at: string | null
}

export interface ResumeListItem {
  id: string
  label: string
  original_filename: string
  file_type: string
  version_number: number
  skill_count: number
  quality_score: number | null
  created_at: string | null
}
