from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.evaluation import DashboardAnalyticsResponse, PerformanceTrendResponse
from app.services.analytics_service import get_dashboard_analytics, get_performance_analytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardAnalyticsResponse)
def dashboard_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardAnalyticsResponse:
    return get_dashboard_analytics(db, current_user.id)


@router.get("/performance", response_model=PerformanceTrendResponse)
def performance_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PerformanceTrendResponse:
    return get_performance_analytics(db, current_user.id)
