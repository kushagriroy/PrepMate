import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

JSONVariant = JSON().with_variant(JSONB(), "postgresql")


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("interview_id", "sequence_number", name="uq_interview_question_seq"),
        Index("ix_questions_interview_seq", "interview_id", "sequence_number"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    interview_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("interviews.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    expected_concepts: Mapped[list] = mapped_column(JSONVariant, default=list, nullable=False)
    topic: Mapped[str] = mapped_column(String(100), default="general", nullable=False)
    category: Mapped[str] = mapped_column(String(32), default="technical", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), nullable=False)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    is_followup: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    interview = relationship("Interview", back_populates="questions")
    answers = relationship("Answer", back_populates="question", cascade="all, delete-orphan")
