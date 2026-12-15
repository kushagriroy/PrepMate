from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.interviews import _get_owned_interview
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.rate_limit import limit_upload_requests
from app.database.session import get_db
from app.events.kafka_bus import event_bus
from app.models.answer import Answer
from app.models.processing_job import ProcessingJob
from app.models.question import Question
from app.models.user import User
from app.schemas.events import DomainEvent
from app.schemas.interview import (
    AnswerResponse,
    AudioUploadResponse,
    QuestionResponse,
    TextAnswerCreate,
)
from app.services.adaptive_engine import generate_adaptive_followup
from app.services.storage import store_audio_file
from app.workers.ml_worker import drain_in_memory_jobs

router = APIRouter(prefix="/interviews", tags=["Questions & Answers"])


@router.get("/{interview_id}/questions", response_model=list[QuestionResponse])
def list_questions(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[QuestionResponse]:
    interview = _get_owned_interview(db, interview_id, current_user)
    questions = (
        db.query(Question)
        .filter(Question.interview_id == interview.id)
        .order_by(Question.sequence_number.asc())
        .all()
    )
    return [QuestionResponse.model_validate(q) for q in questions]


@router.get("/{interview_id}/answers", response_model=list[AnswerResponse])
def list_answers(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AnswerResponse]:
    interview = _get_owned_interview(db, interview_id, current_user)
    answers = (
        db.query(Answer)
        .filter(Answer.interview_id == interview.id)
        .order_by(Answer.created_at.asc())
        .all()
    )
    return [AnswerResponse.model_validate(a) for a in answers]


@router.post("/{interview_id}/answers", response_model=AnswerResponse, status_code=status.HTTP_202_ACCEPTED)
def submit_text_answer(
    interview_id: str,
    payload: TextAnswerCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnswerResponse:
    interview = _get_owned_interview(db, interview_id, current_user)
    question = (
        db.query(Question)
        .filter(Question.id == payload.question_id, Question.interview_id == interview.id)
        .first()
    )
    if not question:
        raise NotFoundError("Question not found in this interview.")

    answer = (
        db.query(Answer)
        .filter(Answer.interview_id == interview.id, Answer.question_id == question.id)
        .first()
    )
    if answer is None:
        answer = Answer(
            interview_id=interview.id,
            question_id=question.id,
        )
        db.add(answer)

    answer.answer_text = payload.answer_text
    answer.raw_transcript = payload.answer_text
    answer.transcript_status = "preprocessing"
    if interview.status == "created":
        interview.status = "in_progress"
    db.commit()
    db.refresh(answer)

    event_bus.publish(
        DomainEvent(
            event_type="TranscriptGenerated",
            interview_id=interview.id,
            user_id=current_user.id,
            payload={"answer_id": answer.id, "question_id": question.id},
        )
    )

    if not get_settings().redis_enabled:
        background_tasks.add_task(drain_in_memory_jobs)

    return AnswerResponse.model_validate(answer)


@router.post("/{interview_id}/audio", response_model=AudioUploadResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_audio_answer(
    interview_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    question_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AudioUploadResponse:
    limit_upload_requests(request, user_id=current_user.id)
    interview = _get_owned_interview(db, interview_id, current_user)
    question = (
        db.query(Question)
        .filter(Question.id == question_id, Question.interview_id == interview.id)
        .first()
    )
    if not question:
        raise NotFoundError("Question not found in this interview.")

    recording_id, audio_url, size_bytes = await store_audio_file(interview.id, question.id, file)

    answer = (
        db.query(Answer)
        .filter(Answer.interview_id == interview.id, Answer.question_id == question.id)
        .first()
    )
    if answer is None:
        answer = Answer(interview_id=interview.id, question_id=question.id)
        db.add(answer)

    answer.audio_url = audio_url
    answer.transcript_status = "uploaded"
    if interview.status == "created":
        interview.status = "in_progress"
    db.commit()
    db.refresh(answer)

    event = DomainEvent(
        event_type="AudioUploaded",
        interview_id=interview.id,
        user_id=current_user.id,
        payload={
            "answer_id": answer.id,
            "question_id": question.id,
            "recording_id": recording_id,
            "audio_url": audio_url,
            "size_bytes": size_bytes,
        },
    )
    event_bus.publish(event)

    job = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.event_id == event.event_id)
        .order_by(ProcessingJob.created_at.desc())
        .first()
    )

    if not get_settings().redis_enabled:
        background_tasks.add_task(drain_in_memory_jobs)

    return AudioUploadResponse(
        answer_id=answer.id,
        interview_id=interview.id,
        question_id=question.id,
        recording_id=recording_id,
        audio_url=audio_url,
        transcript_status=answer.transcript_status,
        job_id=job.id if job else "",
        event_id=event.event_id,
        message="Audio uploaded successfully. Transcription and evaluation queued.",
    )


@router.post("/{interview_id}/next-question", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
def generate_next_adaptive_question(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> QuestionResponse:
    interview = _get_owned_interview(db, interview_id, current_user)
    # Process any pending local evaluation jobs before adapting difficulty
    if not get_settings().redis_enabled:
        drain_in_memory_jobs(db=db)
    followup = generate_adaptive_followup(db, interview)
    return QuestionResponse.model_validate(followup)
