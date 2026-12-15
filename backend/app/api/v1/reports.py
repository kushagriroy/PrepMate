from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.interviews import _get_owned_interview
from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.ml.reporting.pdf_generator import generate_report_pdf_bytes
from app.models.report import Report
from app.models.user import User
from app.schemas.evaluation import ReportResponse

router = APIRouter(prefix="/interviews", tags=["Reports"])


@router.get("/{interview_id}/report", response_model=ReportResponse)
def get_interview_report(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportResponse:
    interview = _get_owned_interview(db, interview_id, current_user)
    report = db.query(Report).filter(Report.interview_id == interview.id).first()
    if not report:
        raise NotFoundError("Report has not been generated yet.")
    return ReportResponse.model_validate(report)


@router.get("/{interview_id}/report/pdf")
def download_interview_report_pdf(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    interview = _get_owned_interview(db, interview_id, current_user)
    report = db.query(Report).filter(Report.interview_id == interview.id).first()
    if not report:
        raise NotFoundError("Report has not been generated yet.")

    pdf_bytes = generate_report_pdf_bytes(report.report_data)
    filename = f"interview-report-{interview.id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
