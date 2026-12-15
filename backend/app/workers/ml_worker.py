from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.database.session import SessionLocal
from app.events.kafka_bus import event_bus
from app.ml.evaluation.hybrid_evaluator import evaluate_answer_pipeline
from app.ml.preprocessing.nlp_analyzer import semantic_analyzer
from app.ml.preprocessing.text_cleaner import clean_transcript
from app.ml.reporting.pdf_generator import generate_report_pdf_bytes
from app.ml.reporting.report_builder import build_interview_report
from app.ml.transcription.whisper_transcriber import transcriber
from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.interview import Interview
from app.models.processing_job import ProcessingJob
from app.models.question import Question
from app.schemas.events import DomainEvent
from app.services.storage import get_storage_backend
from app.workers.redis_streams import redis_stream_queue

logger = get_logger(__name__)


def create_or_get_job(
    db: Session,
    interview_id: str,
    event_id: str,
    job_type: str,
) -> tuple[ProcessingJob, bool]:
    """
    Idempotently create a ProcessingJob for (event_id, job_type).
    Returns (job, is_new).
    """
    existing = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.event_id == event_id, ProcessingJob.job_type == job_type)
        .first()
    )
    if existing:
        return existing, False

    job = ProcessingJob(
        interview_id=interview_id,
        event_id=event_id,
        job_type=job_type,
        status="queued",
        retry_count=0,
    )
    db.add(job)
    try:
        db.commit()
        db.refresh(job)
        return job, True
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(ProcessingJob)
            .filter(ProcessingJob.event_id == event_id, ProcessingJob.job_type == job_type)
            .first()
        )
        assert existing is not None
        return existing, False


def dispatch_domain_event_to_jobs(event: DomainEvent, db: Session | None = None) -> list[str]:
    """
    Translate a Kafka DomainEvent into Redis Streams background jobs.
    Returns list of created/associated ProcessingJob IDs.
    """
    owns_session = db is None
    session = db or SessionLocal()
    job_ids: list[str] = []
    try:
        if event.event_type == "AudioUploaded":
            job, is_new = create_or_get_job(session, event.interview_id, event.event_id, "audio_transcription")
            job_ids.append(job.id)
            if is_new or job.status == "queued":
                redis_stream_queue.enqueue_job(
                    {
                        "job_id": job.id,
                        "job_type": "audio_transcription",
                        "interview_id": event.interview_id,
                        "event_id": event.event_id,
                        "payload": event.payload,
                    }
                )
        elif event.event_type == "TranscriptGenerated":
            job, is_new = create_or_get_job(session, event.interview_id, event.event_id, "ai_evaluation")
            job_ids.append(job.id)
            if is_new or job.status == "queued":
                redis_stream_queue.enqueue_job(
                    {
                        "job_id": job.id,
                        "job_type": "ai_evaluation",
                        "interview_id": event.interview_id,
                        "event_id": event.event_id,
                        "payload": event.payload,
                    }
                )
        elif event.event_type == "InterviewSubmitted":
            job, is_new = create_or_get_job(session, event.interview_id, event.event_id, "report_generation")
            job_ids.append(job.id)
            if is_new or job.status == "queued":
                redis_stream_queue.enqueue_job(
                    {
                        "job_id": job.id,
                        "job_type": "report_generation",
                        "interview_id": event.interview_id,
                        "event_id": event.event_id,
                        "payload": event.payload,
                    }
                )
        return job_ids
    finally:
        if owns_session:
            session.close()


def _handle_audio_transcription(db: Session, payload: dict[str, Any]) -> None:
    answer_id = payload["answer_id"]
    answer = db.query(Answer).filter(Answer.id == answer_id).first()
    if not answer:
        raise ValueError(f"Answer {answer_id} not found for audio transcription.")
    if not answer.audio_url:
        raise ValueError(f"Answer {answer_id} has no audio_url.")

    answer.transcript_status = "transcribing"
    db.commit()

    storage = get_storage_backend()
    audio_bytes = storage.read_bytes(answer.audio_url, container_kind="audio")
    suffix = Path(answer.audio_url).suffix or ".webm"
    result = transcriber.transcribe_bytes(audio_bytes, file_suffix=suffix)

    answer.raw_transcript = result.raw_transcript
    answer.answer_text = result.raw_transcript
    answer.transcript_timestamps = result.timestamps
    answer.audio_duration_seconds = result.duration_seconds
    answer.transcript_status = "preprocessing"
    db.commit()

    # Chain TranscriptGenerated event -> preprocessing & AI evaluation
    interview = db.query(Interview).filter(Interview.id == answer.interview_id).first()
    tx_event = DomainEvent(
        event_type="TranscriptGenerated",
        interview_id=answer.interview_id,
        user_id=interview.user_id if interview else "",
        payload={"answer_id": answer.id, "question_id": answer.question_id},
    )
    event_bus.publish(tx_event)


def _handle_preprocessing_and_evaluation(db: Session, payload: dict[str, Any]) -> None:
    answer_id = payload["answer_id"]
    answer = db.query(Answer).filter(Answer.id == answer_id).first()
    if not answer:
        raise ValueError(f"Answer {answer_id} not found for evaluation.")
    question = db.query(Question).filter(Question.id == answer.question_id).first()
    interview = db.query(Interview).filter(Interview.id == answer.interview_id).first()
    if not question or not interview:
        raise ValueError(f"Question or Interview missing for answer {answer_id}.")

    raw_text = answer.raw_transcript or answer.answer_text or ""
    answer.transcript_status = "evaluating"
    db.commit()

    result = evaluate_answer_pipeline(
        question_text=question.question_text,
        raw_answer_text=raw_text,
        interview_type=interview.interview_type,
        domain=interview.domain,
        expected_concepts=list(question.expected_concepts or []),
        duration_seconds=answer.audio_duration_seconds,
    )

    answer.cleaned_transcript = result["cleaned_transcript"]
    answer.speech_metrics = result["speech_metrics"]
    answer.nlp_features = result["nlp_features"]
    answer.transcript_status = "completed"

    ev_data = result["evaluation"]
    existing_eval = db.query(Evaluation).filter(Evaluation.answer_id == answer.id).first()
    if existing_eval:
        for key, value in ev_data.items():
            setattr(existing_eval, key, value)
    else:
        db.add(Evaluation(answer_id=answer.id, **ev_data))
    db.commit()


def _handle_report_generation(db: Session, interview_id: str) -> None:
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if not interview:
        raise ValueError(f"Interview {interview_id} not found for report generation.")

    interview.status = "processing"
    db.commit()

    # Ensure every answer in this interview has been preprocessed and evaluated
    answers = db.query(Answer).filter(Answer.interview_id == interview_id).all()
    for ans in answers:
        ev = db.query(Evaluation).filter(Evaluation.answer_id == ans.id).first()
        if ev is None:
            if ans.audio_url and not (ans.raw_transcript or ans.answer_text):
                _handle_audio_transcription(db, {"answer_id": ans.id})
            _handle_preprocessing_and_evaluation(db, {"answer_id": ans.id})

    report = build_interview_report(db, interview)

    # Render and optionally store PDF artifact
    pdf_bytes = generate_report_pdf_bytes(report.report_data)
    storage = get_storage_backend()
    pdf_url = storage.save_bytes(
        key=f"{interview.id}/report-{report.id}.pdf",
        data=pdf_bytes,
        content_type="application/pdf",
        container_kind="reports",
    )
    report.pdf_url = pdf_url
    interview.status = "completed"
    if not interview.completed_at:
        interview.completed_at = datetime.now(timezone.utc)
    db.commit()

    event_bus.publish(
        DomainEvent(
            event_type="ReportGenerated",
            interview_id=interview.id,
            user_id=interview.user_id,
            payload={"report_id": report.id, "overall_score": report.overall_score, "pdf_url": pdf_url},
        ),
        dispatch_local=False,
    )


def process_job_message(
    job_payload: dict[str, Any],
    db: Session | None = None,
    executor_override=None,
) -> str:
    """
    Execute a single queued ML worker job with idempotency, retry tracking, and DLQ routing.
    Returns final job status: 'completed', 'skipped_idempotent', 'retrying', or 'dead_lettered'.
    """
    settings = get_settings()
    owns_session = db is None
    session = db or SessionLocal()
    try:
        job_id = job_payload.get("job_id")
        event_id = job_payload.get("event_id", str(uuid.uuid4()))
        job_type = job_payload["job_type"]
        interview_id = job_payload["interview_id"]
        payload = job_payload.get("payload", {})

        job = session.query(ProcessingJob).filter(ProcessingJob.id == job_id).first() if job_id else None
        if job is None:
            job, _ = create_or_get_job(session, interview_id, event_id, job_type)

        # Idempotency guard: never re-process already completed job for same (event_id, job_type)
        if job.status == "completed":
            return "skipped_idempotent"

        job.status = "processing"
        job.updated_at = datetime.now(timezone.utc)
        session.commit()

        try:
            if executor_override is not None:
                executor_override(session, job_type, interview_id, payload)
            elif job_type == "audio_transcription":
                _handle_audio_transcription(session, payload)
            elif job_type in ("transcript_preprocessing", "ai_evaluation"):
                _handle_preprocessing_and_evaluation(session, payload)
            elif job_type == "report_generation":
                _handle_report_generation(session, interview_id)
            else:
                raise ValueError(f"Unsupported job_type: {job_type}")

            job.status = "completed"
            job.error_message = None
            job.updated_at = datetime.now(timezone.utc)
            session.commit()
            return "completed"
        except Exception as exc:
            session.rollback()
            job = session.query(ProcessingJob).filter(ProcessingJob.id == job.id).first()
            assert job is not None
            job.retry_count += 1
            job.error_message = str(exc)
            job.updated_at = datetime.now(timezone.utc)

            if job.retry_count < settings.worker_max_retries:
                job.status = "retrying"
                session.commit()
                redis_stream_queue.enqueue_job(
                    {
                        "job_id": job.id,
                        "job_type": job.job_type,
                        "interview_id": job.interview_id,
                        "event_id": job.event_id,
                        "payload": payload,
                    }
                )
                return "retrying"

            job.status = "dead_lettered"
            if job.job_type == "report_generation":
                interview = session.query(Interview).filter(Interview.id == interview_id).first()
                if interview:
                    interview.status = "failed"
            elif payload.get("answer_id"):
                ans = session.query(Answer).filter(Answer.id == payload["answer_id"]).first()
                if ans:
                    ans.transcript_status = "failed"
            session.commit()
            redis_stream_queue.send_to_dlq(job_payload, str(exc))
            logger.error("Job %s dead-lettered after %d retries: %s", job.id, job.retry_count, exc)
            return "dead_lettered"
    finally:
        if owns_session:
            session.close()


def drain_in_memory_jobs(db: Session | None = None, max_iterations: int = 50) -> int:
    """Drain queued jobs when running with local in-memory stream fallback (tests / local sync)."""
    processed = 0
    for _ in range(max_iterations):
        batch = redis_stream_queue.consume_batch(consumer_name="local-drain", count=10, block_ms=10)
        if not batch:
            break
        for msg in batch:
            process_job_message(msg.payload, db=db)
            redis_stream_queue.ack_message(msg.message_id)
            processed += 1
    return processed


# Register local fallback handler so events dispatched without Kafka still enqueue Redis jobs
event_bus.register_handler(lambda evt: dispatch_domain_event_to_jobs(evt))
