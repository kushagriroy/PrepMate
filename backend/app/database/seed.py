from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.interview import Interview
from app.models.question import Question
from app.models.report import Report
from app.models.user import User


def seed_demo_data(db: Session) -> dict[str, str]:
    """Seed a clearly marked demo candidate user and one completed sample interview."""
    demo_email = "demo.candidate@interviewcopilot.dev"
    existing = db.query(User).filter(User.email == demo_email).first()
    if existing:
        return {"demo_user_id": existing.id, "status": "already_seeded"}

    now = datetime.now(timezone.utc)
    demo_user = User(
        name="Alex Rivera (Demo)",
        email=demo_email,
        password_hash=hash_password("DemoPass123!"),
        role="candidate",
        is_active=True,
    )
    db.add(demo_user)
    db.flush()

    interview = Interview(
        user_id=demo_user.id,
        interview_type="technical",
        difficulty="intermediate",
        domain="Backend Development",
        num_questions=2,
        status="completed",
        is_demo=True,
        started_at=now - timedelta(minutes=22),
        completed_at=now - timedelta(minutes=5),
    )
    db.add(interview)
    db.flush()

    q1 = Question(
        interview_id=interview.id,
        question_text="How do idempotency keys and message acknowledgements prevent duplicate processing in event-driven systems?",
        expected_concepts=["idempotency key", "unique constraint", "at-least-once delivery", "acknowledgement", "deduplication"],
        topic="Distributed Systems",
        category="technical",
        difficulty="intermediate",
        sequence_number=1,
        is_followup=False,
    )
    q2 = Question(
        interview_id=interview.id,
        question_text="Explain connection pooling and indexing strategies for scaling a PostgreSQL backend.",
        expected_concepts=["connection pool", "b-tree index", "composite index", "query plan", "explain analyze"],
        topic="Databases",
        category="technical",
        difficulty="intermediate",
        sequence_number=2,
        is_followup=False,
    )
    db.add_all([q1, q2])
    db.flush()

    a1_text = (
        "In at-least-once delivery systems like Kafka or Redis Streams, consumers can receive duplicate events. "
        "We store a unique idempotency key per event_id and job_type in PostgreSQL with a unique constraint, "
        "perform deduplication before executing side effects, and only send XACK acknowledgement after database commit."
    )
    a2_text = (
        "Connection pooling reuses open TCP and database sessions to avoid handshake overhead. "
        "For PostgreSQL queries, we use B-tree indexes and composite indexes aligned with WHERE clauses, "
        "and verify selectivity using EXPLAIN ANALYZE."
    )

    a1 = Answer(
        interview_id=interview.id,
        question_id=q1.id,
        answer_text=a1_text,
        raw_transcript=a1_text,
        cleaned_transcript=a1_text,
        speech_metrics={"word_count": 42, "sentence_count": 2, "filler_word_count": 0, "filler_ratio": 0.0},
        nlp_features={"matched_concepts": ["idempotency key", "unique constraint", "at-least-once delivery", "acknowledgement", "deduplication"]},
        transcript_status="completed",
    )
    a2 = Answer(
        interview_id=interview.id,
        question_id=q2.id,
        answer_text=a2_text,
        raw_transcript=a2_text,
        cleaned_transcript=a2_text,
        speech_metrics={"word_count": 32, "sentence_count": 2, "filler_word_count": 0, "filler_ratio": 0.0},
        nlp_features={"matched_concepts": ["connection pool", "b-tree index", "composite index", "explain analyze"]},
        transcript_status="completed",
    )
    db.add_all([a1, a2])
    db.flush()

    e1 = Evaluation(
        answer_id=a1.id,
        technical_score=88.0,
        communication_score=84.0,
        relevance_score=90.0,
        structure_score=82.0,
        behavioral_score=0.0,
        overall_score=86.5,
        feedback="[Demo Seed] Clear explanation of at-least-once semantics, unique constraints, and post-commit acknowledgements.",
        strengths=["Covered deduplication and unique constraints", "Connected acknowledgement timing to transaction commit"],
        weaknesses=["Could mention dead-letter queue escalation on poison messages"],
        missing_concepts=[],
        suggested_answer="Mention combining unique database constraints with consumer-group XACK after transaction commit and dead-letter routing after max retries.",
        scoring_mode="seeded_demo",
    )
    e2 = Evaluation(
        answer_id=a2.id,
        technical_score=82.0,
        communication_score=80.0,
        relevance_score=85.0,
        structure_score=78.0,
        behavioral_score=0.0,
        overall_score=81.5,
        feedback="[Demo Seed] Solid grounding in pooling and B-tree indexing; expand on query plan diagnostics.",
        strengths=["Explained connection reuse and composite index ordering"],
        weaknesses=["Discuss index bloat and PgBouncer transaction pooling trade-offs"],
        missing_concepts=["query plan"],
        suggested_answer="Detail PgBouncer transaction pooling, composite index column order, and inspecting sequential vs index scans in EXPLAIN ANALYZE.",
        scoring_mode="seeded_demo",
    )
    db.add_all([e1, e2])

    report = Report(
        interview_id=interview.id,
        overall_score=84.0,
        report_data={
            "is_demo": True,
            "candidate": {"name": demo_user.name, "email": demo_user.email},
            "interview_category": "technical",
            "domain": "Backend Development",
            "difficulty": "intermediate",
            "duration_minutes": 17.0,
            "overall_score": 84.0,
            "scores": {
                "technical": 85.0,
                "communication": 82.0,
                "relevance": 87.5,
                "structure": 80.0,
                "behavioral": 0.0,
            },
            "filler_word_stats": {"total_fillers": 0, "total_words": 74, "filler_rate_percent": 0.0, "breakdown": {}},
            "question_evaluations": [
                {
                    "sequence_number": 1,
                    "topic": "Distributed Systems",
                    "question_text": q1.question_text,
                    "answer_text": a1_text,
                    "overall_score": 86.5,
                    "technical_score": 88.0,
                    "communication_score": 84.0,
                    "relevance_score": 90.0,
                    "structure_score": 82.0,
                    "strengths": e1.strengths,
                    "weaknesses": e1.weaknesses,
                    "feedback": e1.feedback,
                    "suggested_answer": e1.suggested_answer,
                },
                {
                    "sequence_number": 2,
                    "topic": "Databases",
                    "question_text": q2.question_text,
                    "answer_text": a2_text,
                    "overall_score": 81.5,
                    "technical_score": 82.0,
                    "communication_score": 80.0,
                    "relevance_score": 85.0,
                    "structure_score": 78.0,
                    "strengths": e2.strengths,
                    "weaknesses": e2.weaknesses,
                    "feedback": e2.feedback,
                    "suggested_answer": e2.suggested_answer,
                },
            ],
            "strong_answers": [{"sequence_number": 1, "score": 86.5, "topic": "Distributed Systems"}],
            "weak_answers": [],
            "recommended_topics": ["Query Plan Optimization", "Dead-Letter Queue Patterns"],
            "improvement_plan": [
                "Practice reading PostgreSQL EXPLAIN (ANALYZE, BUFFERS) output for slow queries.",
                "Review failure recovery patterns including exponential backoff and DLQ replay.",
            ],
        },
    )
    db.add(report)
    db.commit()
    return {"demo_user_id": demo_user.id, "demo_interview_id": interview.id, "status": "seeded"}
