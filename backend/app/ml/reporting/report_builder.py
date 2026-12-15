from collections import Counter
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.interview import Interview
from app.models.question import Question
from app.models.report import Report
from app.models.user import User


def build_interview_report(db: Session, interview: Interview) -> Report:
    """Aggregate all question evaluations and speech metrics into a structured Report."""
    user = db.query(User).filter(User.id == interview.user_id).first()
    questions = (
        db.query(Question)
        .filter(Question.interview_id == interview.id)
        .order_by(Question.sequence_number.asc())
        .all()
    )

    q_evals: list[dict[str, Any]] = []
    tech_scores: list[float] = []
    comm_scores: list[float] = []
    rel_scores: list[float] = []
    struct_scores: list[float] = []
    beh_scores: list[float] = []
    overall_scores: list[float] = []

    total_fillers = 0
    total_words = 0
    filler_counter: Counter[str] = Counter()
    weak_topic_counts: Counter[str] = Counter()
    missing_concept_counts: Counter[str] = Counter()

    for q in questions:
        ans = (
            db.query(Answer)
            .filter(Answer.interview_id == interview.id, Answer.question_id == q.id)
            .order_by(Answer.created_at.desc())
            .first()
        )
        ev = db.query(Evaluation).filter(Evaluation.answer_id == ans.id).first() if ans else None

        metrics = (ans.speech_metrics or {}) if ans else {}
        total_fillers += int(metrics.get("filler_word_count", 0))
        total_words += int(metrics.get("word_count", 0))
        for word, count in (metrics.get("filler_breakdown") or {}).items():
            filler_counter[word] += int(count)

        if ev:
            tech_scores.append(ev.technical_score)
            comm_scores.append(ev.communication_score)
            rel_scores.append(ev.relevance_score)
            struct_scores.append(ev.structure_score)
            beh_scores.append(ev.behavioral_score)
            overall_scores.append(ev.overall_score)
            if ev.overall_score < 70.0:
                weak_topic_counts[q.topic] += 1
            for mc in ev.missing_concepts or []:
                missing_concept_counts[mc] += 1

        q_evals.append(
            {
                "question_id": q.id,
                "sequence_number": q.sequence_number,
                "topic": q.topic,
                "difficulty": q.difficulty,
                "question_text": q.question_text,
                "answer_text": (ans.cleaned_transcript or ans.answer_text or "") if ans else "",
                "overall_score": ev.overall_score if ev else 0.0,
                "technical_score": ev.technical_score if ev else 0.0,
                "communication_score": ev.communication_score if ev else 0.0,
                "relevance_score": ev.relevance_score if ev else 0.0,
                "structure_score": ev.structure_score if ev else 0.0,
                "behavioral_score": ev.behavioral_score if ev else 0.0,
                "strengths": ev.strengths if ev else [],
                "weaknesses": ev.weaknesses if ev else ["Question was not answered."],
                "missing_concepts": ev.missing_concepts if ev else q.expected_concepts,
                "feedback": ev.feedback if ev else "No answer submitted.",
                "suggested_answer": ev.suggested_answer if ev else "",
                "speech_metrics": metrics,
            }
        )

    def _avg(values: list[float]) -> float:
        return round(sum(values) / len(values), 2) if values else 0.0

    overall_score = _avg(overall_scores)
    duration_minutes = 0.0
    if interview.started_at and interview.completed_at:
        start = interview.started_at
        end = interview.completed_at
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        duration_minutes = round(max(0.0, (end - start).total_seconds() / 60.0), 1)

    strong_answers = [
        {"sequence_number": item["sequence_number"], "topic": item["topic"], "score": item["overall_score"]}
        for item in q_evals
        if item["overall_score"] >= 75.0
    ]
    weak_answers = [
        {"sequence_number": item["sequence_number"], "topic": item["topic"], "score": item["overall_score"]}
        for item in q_evals
        if item["overall_score"] < 65.0
    ]

    recommended_topics = [topic for topic, _ in weak_topic_counts.most_common(5)]
    if not recommended_topics:
        recommended_topics = [f"Advanced {interview.domain} System Design", "Concise Structured Explanations"]

    top_missing = [c for c, _ in missing_concept_counts.most_common(5)]
    improvement_plan = [
        f"Review core concepts in {interview.domain}: {', '.join(top_missing)}."
        if top_missing
        else f"Deepen trade-off analysis across {interview.domain} scenarios.",
        (
            f"Reduce verbal filler frequency (currently {total_fillers} fillers in {total_words} words) "
            "by pausing briefly between ideas."
            if total_fillers > 2
            else "Maintain concise pacing and clear multi-sentence answer structure."
        ),
        "Use concrete metrics and STAR (Situation, Task, Action, Result) structure for experience questions.",
    ]

    filler_rate_percent = round((total_fillers / max(1, total_words)) * 100.0, 2) if total_words else 0.0

    report_payload: dict[str, Any] = {
        "is_demo": interview.is_demo,
        "candidate": {
            "id": user.id if user else interview.user_id,
            "name": user.name if user else "Candidate",
            "email": user.email if user else "",
        },
        "interview_date": (interview.started_at or interview.created_at).isoformat(),
        "duration_minutes": duration_minutes,
        "interview_category": interview.interview_type,
        "domain": interview.domain,
        "difficulty": interview.difficulty,
        "overall_score": overall_score,
        "scores": {
            "technical": _avg(tech_scores),
            "communication": _avg(comm_scores),
            "relevance": _avg(rel_scores),
            "structure": _avg(struct_scores),
            "behavioral": _avg(beh_scores),
        },
        "filler_word_stats": {
            "total_fillers": total_fillers,
            "total_words": total_words,
            "filler_rate_percent": filler_rate_percent,
            "breakdown": dict(filler_counter),
        },
        "question_evaluations": q_evals,
        "strong_answers": strong_answers,
        "weak_answers": weak_answers,
        "recommended_topics": recommended_topics,
        "improvement_plan": improvement_plan,
    }

    existing_report = db.query(Report).filter(Report.interview_id == interview.id).first()
    if existing_report:
        existing_report.overall_score = overall_score
        existing_report.report_data = report_payload
        existing_report.generated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(existing_report)
        return existing_report

    report = Report(
        interview_id=interview.id,
        overall_score=overall_score,
        report_data=report_payload,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
