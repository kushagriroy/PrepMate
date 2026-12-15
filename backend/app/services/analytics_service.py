from collections import Counter, defaultdict
from typing import Any

from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.interview import Interview
from app.models.question import Question
from app.models.report import Report
from app.schemas.evaluation import DashboardAnalyticsResponse, PerformanceTrendResponse


def get_dashboard_analytics(db: Session, user_id: str) -> DashboardAnalyticsResponse:
    """Compute real user-scoped analytics from PostgreSQL interview, evaluation, and report records."""
    completed_interviews = (
        db.query(Interview)
        .filter(Interview.user_id == user_id, Interview.status == "completed")
        .order_by(Interview.created_at.asc())
        .all()
    )
    all_recent = (
        db.query(Interview)
        .filter(Interview.user_id == user_id)
        .order_by(Interview.created_at.desc())
        .limit(6)
        .all()
    )

    reports_by_interview = {
        r.interview_id: r
        for r in db.query(Report)
        .join(Interview, Report.interview_id == Interview.id)
        .filter(Interview.user_id == user_id)
        .all()
    }

    overall_scores: list[float] = []
    tech_scores: list[float] = []
    comm_scores: list[float] = []
    performance_over_time: list[dict[str, Any]] = []

    for iv in completed_interviews:
        rep = reports_by_interview.get(iv.id)
        if rep is None:
            continue
        overall_scores.append(rep.overall_score)
        scores_map = (rep.report_data or {}).get("scores", {})
        tech_scores.append(float(scores_map.get("technical", 0.0)))
        comm_scores.append(float(scores_map.get("communication", 0.0)))
        performance_over_time.append(
            {
                "interview_id": iv.id,
                "date": (iv.completed_at or iv.created_at).strftime("%Y-%m-%d"),
                "domain": iv.domain,
                "category": iv.interview_type,
                "overall_score": rep.overall_score,
                "technical_score": float(scores_map.get("technical", 0.0)),
                "communication_score": float(scores_map.get("communication", 0.0)),
            }
        )

    # Topic weaknesses and filler word statistics across user's answers
    answer_rows = (
        db.query(Question, Answer, Evaluation)
        .join(Interview, Question.interview_id == Interview.id)
        .join(Answer, Answer.question_id == Question.id)
        .outerjoin(Evaluation, Evaluation.answer_id == Answer.id)
        .filter(Interview.user_id == user_id)
        .all()
    )

    topic_scores: dict[str, list[float]] = defaultdict(list)
    total_fillers = 0
    total_words = 0
    filler_breakdown: Counter[str] = Counter()

    for q, ans, ev in answer_rows:
        if ev is not None:
            topic_scores[q.topic].append(ev.overall_score)
        metrics = ans.speech_metrics or {}
        total_fillers += int(metrics.get("filler_word_count", 0))
        total_words += int(metrics.get("word_count", 0))
        for k, v in (metrics.get("filler_breakdown") or {}).items():
            filler_breakdown[k] += int(v)

    weakest_topics = sorted(
        [
            {
                "topic": topic,
                "average_score": round(sum(vals) / len(vals), 2),
                "attempts": len(vals),
            }
            for topic, vals in topic_scores.items()
            if vals
        ],
        key=lambda x: x["average_score"],
    )[:5]

    recent_list = []
    for iv in all_recent:
        rep = reports_by_interview.get(iv.id)
        recent_list.append(
            {
                "id": iv.id,
                "interview_type": iv.interview_type,
                "difficulty": iv.difficulty,
                "domain": iv.domain,
                "status": iv.status,
                "is_demo": iv.is_demo,
                "created_at": iv.created_at.isoformat(),
                "overall_score": rep.overall_score if rep else None,
            }
        )

    def _avg(vals: list[float]) -> float:
        return round(sum(vals) / len(vals), 2) if vals else 0.0

    filler_rate = round((total_fillers / max(1, total_words)) * 100.0, 2) if total_words else 0.0

    return DashboardAnalyticsResponse(
        total_interviews_completed=len(completed_interviews),
        average_score=_avg(overall_scores),
        highest_score=round(max(overall_scores), 2) if overall_scores else 0.0,
        technical_average=_avg(tech_scores),
        communication_average=_avg(comm_scores),
        recent_interviews=recent_list,
        weakest_topics=weakest_topics,
        performance_over_time=performance_over_time,
        filler_word_statistics={
            "total_fillers": total_fillers,
            "total_words": total_words,
            "filler_rate_percent": filler_rate,
            "top_fillers": [{"word": w, "count": c} for w, c in filler_breakdown.most_common(6)],
        },
    )


def get_performance_analytics(db: Session, user_id: str) -> PerformanceTrendResponse:
    """Compute category, difficulty, and domain score breakdowns for analytics page."""
    rows = (
        db.query(Interview, Report)
        .join(Report, Report.interview_id == Interview.id)
        .filter(Interview.user_id == user_id, Interview.status == "completed")
        .order_by(Interview.created_at.asc())
        .all()
    )

    by_category: dict[str, list[float]] = defaultdict(list)
    by_difficulty: dict[str, list[float]] = defaultdict(list)
    by_domain: dict[str, list[float]] = defaultdict(list)
    trend: list[dict[str, Any]] = []

    for iv, rep in rows:
        by_category[iv.interview_type].append(rep.overall_score)
        by_difficulty[iv.difficulty].append(rep.overall_score)
        by_domain[iv.domain].append(rep.overall_score)
        scores = (rep.report_data or {}).get("scores", {})
        trend.append(
            {
                "interview_id": iv.id,
                "date": (iv.completed_at or iv.created_at).strftime("%Y-%m-%d"),
                "domain": iv.domain,
                "overall_score": rep.overall_score,
                "technical": float(scores.get("technical", 0.0)),
                "communication": float(scores.get("communication", 0.0)),
                "relevance": float(scores.get("relevance", 0.0)),
                "structure": float(scores.get("structure", 0.0)),
            }
        )

    def _agg(group: dict[str, list[float]], key_name: str) -> list[dict[str, Any]]:
        return [
            {
                key_name: k,
                "average_score": round(sum(v) / len(v), 2),
                "count": len(v),
            }
            for k, v in group.items()
        ]

    return PerformanceTrendResponse(
        category_breakdown=_agg(by_category, "category"),
        difficulty_breakdown=_agg(by_difficulty, "difficulty"),
        domain_breakdown=_agg(by_domain, "domain"),
        score_trend=trend,
    )
