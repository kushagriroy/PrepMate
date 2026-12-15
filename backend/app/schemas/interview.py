from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class InterviewType(str, Enum):
    TECHNICAL = "technical"
    HR = "hr"
    BEHAVIORAL = "behavioral"
    MIXED = "mixed"


class DifficultyLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


ALLOWED_DOMAINS = [
    "Java",
    "Python",
    "SQL",
    "Data Structures and Algorithms",
    "Machine Learning",
    "Backend Development",
    "Computer Science Fundamentals",
]


class InterviewCreate(BaseModel):
    interview_type: InterviewType
    difficulty: DifficultyLevel
    domain: str = Field(..., min_length=2, max_length=80)
    num_questions: int = Field(default=5, ge=1, le=15)


class QuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    interview_id: str
    question_text: str
    expected_concepts: list[str]
    topic: str
    category: str
    difficulty: str
    sequence_number: int
    is_followup: bool


class InterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    interview_type: str
    difficulty: str
    domain: str
    num_questions: int
    status: str
    is_demo: bool
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    questions: list[QuestionResponse] = Field(default_factory=list)
    overall_score: Optional[float] = None


class InterviewListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    interview_type: str
    difficulty: str
    domain: str
    num_questions: int
    status: str
    is_demo: bool
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    overall_score: Optional[float] = None


class PaginatedInterviewsResponse(BaseModel):
    items: list[InterviewListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class TextAnswerCreate(BaseModel):
    question_id: str
    answer_text: str = Field(..., min_length=1, max_length=15000)


class AnswerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    interview_id: str
    question_id: str
    answer_text: Optional[str] = None
    raw_transcript: Optional[str] = None
    cleaned_transcript: Optional[str] = None
    transcript_timestamps: Optional[list[dict[str, Any]]] = None
    speech_metrics: Optional[dict[str, Any]] = None
    nlp_features: Optional[dict[str, Any]] = None
    audio_url: Optional[str] = None
    audio_duration_seconds: Optional[float] = None
    transcript_status: str
    created_at: datetime


class AudioUploadResponse(BaseModel):
    answer_id: str
    interview_id: str
    question_id: str
    recording_id: str
    audio_url: str
    transcript_status: str
    job_id: str
    event_id: str
    message: str


class ProcessingJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    interview_id: str
    event_id: str
    job_type: str
    status: str
    retry_count: int
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class InterviewStatusResponse(BaseModel):
    interview_id: str
    interview_status: str
    stage: str
    progress_percent: int
    answered_questions: int
    total_questions: int
    jobs: list[ProcessingJobResponse]
    report_ready: bool
