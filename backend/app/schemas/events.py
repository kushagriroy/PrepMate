from datetime import datetime, timezone
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field

EventType = Literal[
    "InterviewStarted",
    "AudioUploaded",
    "TranscriptGenerated",
    "InterviewSubmitted",
    "ReportGenerated",
]


class DomainEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: EventType
    interview_id: str
    user_id: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    payload: dict[str, Any] = Field(default_factory=dict)
