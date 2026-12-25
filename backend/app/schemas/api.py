from typing import Optional
from pydantic import BaseModel, Field


class WeightsInput(BaseModel):
    semantic_similarity: Optional[float] = Field(None, ge=0.0, le=1.0)
    technical_skills: Optional[float] = Field(None, ge=0.0, le=1.0)
    experience_relevance: Optional[float] = Field(None, ge=0.0, le=1.0)
    project_relevance: Optional[float] = Field(None, ge=0.0, le=1.0)
    keyword_matching: Optional[float] = Field(None, ge=0.0, le=1.0)
    resume_structure: Optional[float] = Field(None, ge=0.0, le=1.0)


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class CareerPreferencesInput(BaseModel):
    target_role: Optional[str] = Field(None, max_length=140)
    experience_level: Optional[str] = Field(None, max_length=60)
    preferred_location: Optional[str] = Field(None, max_length=140)
    job_type: Optional[str] = Field(None, max_length=60)


class OnboardingUpdateRequest(BaseModel):
    completed: bool = True
    skipped: bool = False
    career_preferences: Optional[CareerPreferencesInput] = None
    ai_consent: Optional[bool] = None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class DeleteAccountRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=128)


class UserSettingsUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    ai_consent: Optional[bool] = None
    preferred_weights: Optional[WeightsInput] = None
    career_preferences: Optional[CareerPreferencesInput] = None


class AnalyzeTextRequest(BaseModel):
    resume_text: str = Field(..., min_length=20, max_length=80000)
    job_description: str = Field(..., min_length=20, max_length=40000)
    job_title: str = Field("Target Role", max_length=180)
    company: str = Field("", max_length=140)
    resume_label: str = Field("Pasted Resume", max_length=160)
    custom_weights: Optional[WeightsInput] = None
    save_to_history: bool = True


class MultiJDItem(BaseModel):
    title: str = Field(..., max_length=180)
    company: str = Field("", max_length=140)
    text: str = Field(..., min_length=20, max_length=40000)


class MultiJDRequest(BaseModel):
    resume_id: Optional[str] = None
    resume_text: Optional[str] = Field(None, max_length=80000)
    job_descriptions: list[MultiJDItem] = Field(..., min_length=1, max_length=15)


class OptimizeRequest(BaseModel):
    analysis_id: Optional[str] = None
    resume_text: Optional[str] = Field(None, max_length=80000)
    job_description: Optional[str] = Field(None, max_length=40000)
    use_gemini: bool = False
    ai_consent: bool = False


class CoverLetterRequest(BaseModel):
    analysis_id: Optional[str] = None
    resume_text: Optional[str] = Field(None, max_length=80000)
    job_description: Optional[str] = Field(None, max_length=40000)
    company_name: str = Field(..., min_length=1, max_length=160)
    job_role: str = Field(..., min_length=1, max_length=160)
    tone: str = Field("professional", pattern="^(professional|concise|enthusiastic)$")
    additional_notes: str = Field("", max_length=2000)
    use_gemini: bool = False
    ai_consent: bool = False


class InterviewGenerateRequest(BaseModel):
    analysis_id: Optional[str] = None
    resume_text: Optional[str] = Field(None, max_length=80000)
    job_description: Optional[str] = Field(None, max_length=40000)
    difficulty: str = Field("intermediate", pattern="^(beginner|intermediate|advanced)$")
    categories: Optional[list[str]] = None
    count: int = Field(10, ge=3, le=20)
    use_gemini: bool = False
    ai_consent: bool = False


class InterviewEvaluateRequest(BaseModel):
    session_id: Optional[str] = None
    question_id: Optional[str] = None
    question: str = Field(..., min_length=5, max_length=2000)
    user_answer: str = Field(..., min_length=1, max_length=8000)
    suggested_answer: str = Field("", max_length=4000)
    concepts_to_revise: list[str] = Field(default_factory=list)
    use_gemini: bool = False
    ai_consent: bool = False


class CareerRecommendRequest(BaseModel):
    resume_id: Optional[str] = None
    resume_text: Optional[str] = Field(None, max_length=80000)
    interests: list[str] = Field(default_factory=list)
    use_gemini: bool = False
    ai_consent: bool = False


class CompareResumesRequest(BaseModel):
    resume_id_a: str
    resume_id_b: str
    job_description: str = Field(..., min_length=20, max_length=40000)


class SaveJDRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=180)
    company: str = Field("", max_length=140)
    raw_text: str = Field(..., min_length=20, max_length=40000)


class ResumeExportRequest(BaseModel):
    resume: dict
    template: str = Field("modern", pattern="^(modern|classic)$")


class ResumeSaveVersionRequest(BaseModel):
    resume: dict
    label: str = Field("Optimized Resume", min_length=1, max_length=160)
    parent_resume_id: Optional[str] = None
    job_description: Optional[str] = Field(None, max_length=40000)
    job_title: str = Field("Target Role", max_length=180)
    company: str = Field("", max_length=140)


class ChatAssistantRequest(BaseModel):
    analysis_id: str
    question: str = Field(..., min_length=2, max_length=1500)
    use_gemini: bool = False
    ai_consent: bool = False
