from datetime import datetime
from pydantic import BaseModel, field_validator


class CVUploadResponse(BaseModel):
    user_id: str
    filename: str
    sections: dict
    keywords: list[str]
    full_text: str = ""


class JobSearchRequest(BaseModel):
    role: str
    location: str = "argentina"
    remote: bool = False
    max_results: int = 10
    user_id: str = "default"
    cv_text: str = ""
    language: str = ""
    num_questions: int = 5
    model_id: str = ""
    include_coaching: bool = False
    selected_job: dict = {}


class JobResult(BaseModel):
    title: str
    company: str
    location: str
    salary_range: str | None = None
    requirements: list[str] = []
    posting_date: datetime | str
    freshness_score: int = 0
    url: str = ""
    source: str = ""
    description: str = ""


class ATSScoreResponse(BaseModel):
    total_score: float
    breakdown: dict
    keywords_found: list[str] = []
    keywords_missing: list[str] = []
    rejection_flags: list[str] = []


class PipelineStep(BaseModel):
    step: int
    name: str
    status: str
    data: dict | None = None
    error: str | None = None


class CoverLetterRequest(BaseModel):
    company_name: str
    role: str
    job_description: str
    cv_highlights: str
    tone: str = "formal"


class InterviewPrepRequest(BaseModel):
    role: str
    company_name: str
    jd_text: str
    cv_text: str


APPLICATION_STATUSES = {"saved", "applied", "interview", "offer", "rejected"}


class ApplicationResponse(BaseModel):
    id: int
    user_id: str
    job_title: str
    company: str
    location: str
    status: str
    ats_score: int
    job_url: str
    cover_letter: str | None = None
    optimized_cv: str | None = None
    interview_questions: list | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class ApplicationCreate(BaseModel):
    user_id: str
    job_title: str
    company: str = ""
    location: str = ""
    job_url: str = ""
    status: str = "saved"
    ats_score: int = 0
    cover_letter: str | None = None
    optimized_cv: str | None = None
    interview_questions: list | None = None
    notes: str | None = None

    @field_validator("status")
    @classmethod
    def _valid_status(cls, v: str) -> str:
        if v not in APPLICATION_STATUSES:
            raise ValueError(f"status must be one of {sorted(APPLICATION_STATUSES)}")
        return v


class ApplicationUpdate(BaseModel):
    status: str | None = None
    ats_score: int | None = None
    cover_letter: str | None = None
    optimized_cv: str | None = None
    interview_questions: list | None = None
    notes: str | None = None

    @field_validator("status")
    @classmethod
    def _valid_status(cls, v: str | None) -> str | None:
        if v is not None and v not in APPLICATION_STATUSES:
            raise ValueError(f"status must be one of {sorted(APPLICATION_STATUSES)}")
        return v
