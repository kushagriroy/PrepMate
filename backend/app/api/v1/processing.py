from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.interviews import _get_owned_interview
from app.core.exceptions import ForbiddenError, NotFoundError
from app.database.session import get_db
from app.models.answer import Answer
from app.models.interview import Interview
from app.models.processing_job import ProcessingJob
from app.models.question import Question
from app.models.report import Report
from app.models.user import User
from app.schemas.interview import InterviewStatusResponse, ProcessingJobResponse

router = APIRouter(tags=["Processing Status"])


@router.get("/interviews/{interview_id}/status", response_model=InterviewStatusResponse)
def get_interview_processing_status(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InterviewStatusResponse:
    interview = _get_owned_interview(db, interview_id, current_user)
    jobs = (
        db.query(ProcessingJob)
        .filter(ProcessingJob.interview_id == interview.id)
        .order_by(ProcessingJob.created_at.asc())
        .all()
    )
    total_q = db.query(Question).filter(Question.interview_id == interview.id).count()
    answered_q = db.query(Answer).filter(Answer.interview_id == interview.id).count()
    report_exists = db.query(Report).filter(Report.interview_id == interview.id).first() is not None

    stage = interview.status
    progress = 10
    if interview.status == "completed" and report_exists:
        stage = "completed"
        progress = 100
    elif interview.status == "failed" or any(j.status in ("failed", "dead_lettered") for j in jobs):
        stage = "failed"
        progress = 100
    elif jobs:
        latest = jobs[-1]
        stage_map = {
            "audio_transcription": ("transcribing", 35),
            "transcript_preprocessing": ("preprocessing", 55),
            "ai_evaluation": ("evaluating", 75),
            "report_generation": ("generating_report", 90),
        }
        stage, progress = stage_map.get(latest.job_type, (interview.status, 50))
        if latest.status == "completed" and interview.status == "submitted":
            progress = 95

    return InterviewStatusResponse(
        interview_id=interview.id,
        interview_status=interview.status,
        stage=stage,
        progress_percent=progress,
        answered_questions=answered_q,
        total_questions=total_q,
        jobs=[ProcessingJobResponse.model_validate(j) for j in jobs],
        report_ready=report_exists,
    )


@router.get("/jobs/{job_id}", response_model=ProcessingJobResponse)
def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProcessingJobResponse:
    job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
    if not job:
        raise NotFoundError("Processing job not found.")
    interview = db.query(Interview).filter(Interview.id == job.interview_id).first()
    if not interview or (interview.user_id != current_user.id and current_user.role != "admin"):
        raise ForbiddenError("You do not have permission to view this job.")
    return ProcessingJobResponse.model_validate(job)
