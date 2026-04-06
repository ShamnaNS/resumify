from typing import List, Optional

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    file_id: str
    filename: str
    text_preview: str
    word_count: int


class AnalysisRequest(BaseModel):
    resume_text: str = Field(..., min_length=50)
    job_description: str = Field(..., min_length=50)
    file_id: Optional[str] = None


class SkillGap(BaseModel):
    matched_skills: List[str]
    missing_skills: List[str]
    extra_skills: List[str]
    match_percentage: float


class ATSScore(BaseModel):
    overall_score: int = Field(..., ge=0, le=100)
    format_score: int = Field(..., ge=0, le=100)
    keyword_score: int = Field(..., ge=0, le=100)
    section_score: int = Field(..., ge=0, le=100)
    issues: List[str]


class KeywordSuggestion(BaseModel):
    keyword: str
    importance: str
    context: str


class Recommendation(BaseModel):
    category: str
    priority: str
    suggestion: str
    example: Optional[str] = None


class AnalysisResponse(BaseModel):
    overall_match_score: int = Field(..., ge=0, le=100)
    summary: str
    detected_role: str  # NEW: Smart Role Detection
    skill_gap: SkillGap
    ats_score: ATSScore
    keyword_suggestions: List[KeywordSuggestion]
    recommendations: List[Recommendation]
    strengths: List[str]


# NEW: Resume Regeneration schemas
class RegenerateRequest(BaseModel):
    resume_text: str = Field(..., min_length=50)
    job_description: str = Field(..., min_length=50)
    detected_role: Optional[str] = None


class RegenerateResponse(BaseModel):
    regenerated_resume: str
    detected_role: str
    improvements_made: List[str]
