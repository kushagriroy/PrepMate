import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

JSONVariant = JSON().with_variant(JSONB(), "postgresql")


class Answer(Base):
    __tablename__ = "answers"
    __table_args__ = (
        Index("ix_answers_interview_question", "interview_id", "question_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    interview_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interviews.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("questions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    answer_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cleaned_transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    transcript_timestamps: Mapped[Optional[list]] = mapped_column(JSONVariant, nullable=True)
    speech_metrics: Mapped[Optional[dict]] = mapped_column(JSONVariant, nullable=True)
    nlp_features: Mapped[Optional[dict]] = mapped_column(JSONVariant, nullable=True)
    audio_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    audio_duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    transcript_status: Mapped[str] = mapped_column(
        String(32), default="completed", nullable=False
    )  # pending, uploaded, transcribing, preprocessing, completed, failed
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    interview = relationship("Interview", back_populates="answers")
    question = relationship("Question", back_populates="answers")
    evaluation = relationship("Evaluation", back_populates="answer", uselist=False, cascade="all, delete-orphan")
