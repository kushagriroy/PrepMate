from datetime import datetime, timezone
import math
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.database.session import get_db
from app.events.kafka_bus import event_bus
from app.models.interview import Interview
from app.models.question import Question
from app.models.report import Report
from app.models.user import User
from app.schemas.events import DomainEvent
from app.schemas.interview import (
    ALLOWED_DOMAINS,
    InterviewCreate,
    InterviewListItem,
    InterviewResponse,
    PaginatedInterviewsResponse,
)
from app.services.question_bank import generate_initial_questions
from app.workers.ml_worker import drain_in_memory_jobs

router = APIRouter(prefix="/interviews", tags=["Interviews"])


def _get_owned_interview(db: Session, interview_id: str, user: User) -> Interview:
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise NotFoundError("Interview not found.")
    if interview.user_id != user.id and user.role != "admin":
        raise ForbiddenError("You can only access your own interviews.")
    return interview


@router.post("", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
def create_interview(
    payload: InterviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InterviewResponse:
    if payload.domain not in ALLOWED_DOMAINS:
        raise BadRequestError(f"Unsupported domain '{payload.domain}'. Allowed: {ALLOWED_DOMAINS}")

    interview = Interview(
        user_id=current_user.id,
        interview_type=payload.interview_type.value,
        difficulty=payload.difficulty.value,
        domain=payload.domain,
        num_questions=payload.num_questions,
        status="created",
        is_demo=False,
    )
    db.add(interview)
    db.flush()

    generated = generate_initial_questions(
        interview_type=payload.interview_type.value,
        difficulty=payload.difficulty.value,
        domain=payload.domain,
        num_questions=payload.num_questions,
    )
    for idx, q_data in enumerate(generated, start=1):
        db.add(
            Question(
                interview_id=interview.id,
                question_text=q_data["question_text"],
                expected_concepts=q_data["expected_concepts"],
                topic=q_data["topic"],
                category=q_data["category"],
                difficulty=q_data["difficulty"],
                sequence_number=idx,
                is_followup=False,
            )
        )
    interview.num_questions = len(generated)
    db.commit()
    db.refresh(interview)
    return InterviewResponse.model_validate(interview)


@router.get("", response_model=PaginatedInterviewsResponse)
def list_interviews(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    category: Optional[str] = Query(default=None),
    interview_status: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PaginatedInterviewsResponse:
    query = db.query(Interview).filter(Interview.user_id == current_user.id)
    if category:
        query = query.filter(Interview.interview_type == category.lower())
    if interview_status:
        query = query.filter(Interview.status == interview_status.lower())
    if date_from:
        query = query.filter(Interview.created_at >= date_from)
    if date_to:
        query = query.filter(Interview.created_at <= date_to)

    total = query.count()
    items = (
        query.order_by(Interview.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    report_scores = {
        r.interview_id: r.overall_score
        for r in db.query(Report).filter(Report.interview_id.in_([i.id for i in items])).all()
    } if items else {}

    serialized = [
        InterviewListItem(
            id=item.id,
            interview_type=item.interview_type,
            difficulty=item.difficulty,
            domain=item.domain,
            num_questions=item.num_questions,
            status=item.status,
            is_demo=item.is_demo,
            started_at=item.started_at,
            completed_at=item.completed_at,
            created_at=item.created_at,
            overall_score=report_scores.get(item.id),
        )
        for item in items
    ]
    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedInterviewsResponse(
        items=serialized,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{interview_id}", response_model=InterviewResponse)
def get_interview(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InterviewResponse:
    interview = _get_owned_interview(db, interview_id, current_user)
    rep = db.query(Report).filter(Report.interview_id == interview.id).first()
    resp = InterviewResponse.model_validate(interview)
    resp.overall_score = rep.overall_score if rep else None
    return resp


@router.post("/{interview_id}/start", response_model=InterviewResponse)
def start_interview(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InterviewResponse:
    interview = _get_owned_interview(db, interview_id, current_user)
    if interview.status == "completed":
        raise BadRequestError("Completed interview cannot be restarted.")
    if not interview.started_at:
        interview.started_at = datetime.now(timezone.utc)
    interview.status = "in_progress"
    db.commit()
    db.refresh(interview)

    event_bus.publish(
        DomainEvent(
            event_type="InterviewStarted",
            interview_id=interview.id,
            user_id=current_user.id,
            payload={"domain": interview.domain, "difficulty": interview.difficulty},
        ),
        dispatch_local=False,
    )
    return InterviewResponse.model_validate(interview)


@router.post("/{interview_id}/submit", status_code=status.HTTP_202_ACCEPTED)
def submit_interview(
    interview_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    interview = _get_owned_interview(db, interview_id, current_user)
    interview.status = "submitted"
    if not interview.completed_at:
        interview.completed_at = datetime.now(timezone.utc)
    db.commit()

    event = DomainEvent(
        event_type="InterviewSubmitted",
        interview_id=interview.id,
        user_id=current_user.id,
        payload={"domain": interview.domain, "interview_type": interview.interview_type},
    )
    event_bus.publish(event)

    settings = get_settings()
    if not settings.redis_enabled:
        background_tasks.add_task(drain_in_memory_jobs)

    return {
        "interview_id": interview.id,
        "status": "submitted",
        "event_id": event.event_id,
        "message": "Interview submitted for asynchronous evaluation and report generation.",
    }


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interview(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    interview = _get_owned_interview(db, interview_id, current_user)
    db.delete(interview)
    db.commit()
