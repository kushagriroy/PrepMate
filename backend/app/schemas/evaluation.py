from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class LLMEvaluationStructuredOutput(BaseModel):
    """Strict schema validated against LLM JSON responses."""

    technical_score: float = Field(..., ge=0.0, le=100.0)
    communication_score: float = Field(..., ge=0.0, le=100.0)
    relevance_score: float = Field(..., ge=0.0, le=100.0)
    structure_score: float = Field(..., ge=0.0, le=100.0)
    behavioral_score: float = Field(default=0.0, ge=0.0, le=100.0)
    feedback: str = Field(..., min_length=5, max_length=3000)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    missing_concepts: list[str] = Field(default_factory=list)
    suggested_answer: str = Field(..., min_length=5, max_length=4000)


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    answer_id: str
    technical_score: float
    communication_score: float
    relevance_score: float
    structure_score: float
    behavioral_score: float
    overall_score: float
    feedback: str
    strengths: list[str]
    weaknesses: list[str]
    missing_concepts: list[str]
    suggested_answer: Optional[str] = None
    scoring_mode: str
    created_at: datetime


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    interview_id: str
    overall_score: float
    report_data: dict[str, Any]
    pdf_url: Optional[str] = None
    generated_at: datetime


class DashboardAnalyticsResponse(BaseModel):
    total_interviews_completed: int
    average_score: float
    highest_score: float
    technical_average: float
    communication_average: float
    recent_interviews: list[dict[str, Any]]
    weakest_topics: list[dict[str, Any]]
    performance_over_time: list[dict[str, Any]]
    filler_word_statistics: dict[str, Any]


class PerformanceTrendResponse(BaseModel):
    category_breakdown: list[dict[str, Any]]
    difficulty_breakdown: list[dict[str, Any]]
    domain_breakdown: list[dict[str, Any]]
    score_trend: list[dict[str, Any]]
