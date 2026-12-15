from typing import Any

from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.evaluation import Evaluation
from app.models.interview import Interview
from app.models.question import Question
from app.services.question_bank import BEHAVIORAL_BANK, TECHNICAL_BANK


DIFFICULTY_LADDER = ["beginner", "intermediate", "advanced"]


def _adjust_difficulty(current: str, avg_score: float | None) -> str:
    idx = DIFFICULTY_LADDER.index(current) if current in DIFFICULTY_LADDER else 1
    if avg_score is None:
        return DIFFICULTY_LADDER[idx]
    if avg_score >= 82.0 and idx < len(DIFFICULTY_LADDER) - 1:
        return DIFFICULTY_LADDER[idx + 1]
    if avg_score < 55.0 and idx > 0:
        return DIFFICULTY_LADDER[idx - 1]
    return DIFFICULTY_LADDER[idx]


def generate_adaptive_followup(db: Session, interview: Interview) -> Question:
    """
    Analyze prior answers/evaluations in the interview session to generate
    a non-repeating, difficulty-adjusted follow-up question targeting weak areas.
    """
    existing_questions = (
        db.query(Question)
        .filter(Question.interview_id == interview.id)
        .order_by(Question.sequence_number.asc())
        .all()
    )
    asked_texts = {q.question_text.strip().lower() for q in existing_questions}
    next_seq = (existing_questions[-1].sequence_number + 1) if existing_questions else 1

    # Gather evaluations and missed concepts from this interview
    rows = (
        db.query(Question, Answer, Evaluation)
        .join(Answer, Answer.question_id == Question.id)
        .outerjoin(Evaluation, Evaluation.answer_id == Answer.id)
        .filter(Question.interview_id == interview.id)
        .all()
    )

    scores: list[float] = []
    weak_topics: list[tuple[float, str, list[str]]] = []
    for q, _ans, ev in rows:
        if ev is not None:
            scores.append(ev.overall_score)
            if ev.overall_score < 75.0 or ev.missing_concepts:
                weak_topics.append((ev.overall_score, q.topic, list(ev.missing_concepts or [])))

    avg_score = (sum(scores) / len(scores)) if scores else None
    target_difficulty = _adjust_difficulty(interview.difficulty, avg_score)

    # First try finding an unasked question in the selected domain at target difficulty
    domain_bank = TECHNICAL_BANK.get(interview.domain, {})
    candidate_pool: list[dict[str, Any]] = []
    if interview.interview_type in ("technical", "mixed"):
        for diff in [target_difficulty] + [d for d in DIFFICULTY_LADDER if d != target_difficulty]:
            for item in domain_bank.get(diff, []):
                candidate_pool.append({**item, "category": "technical", "difficulty": diff})

    if interview.interview_type in ("hr", "behavioral", "mixed"):
        for cat in ("behavioral", "hr"):
            for item in BEHAVIORAL_BANK[cat]:
                candidate_pool.append({**item, "category": cat, "difficulty": target_difficulty})

    # Prioritize weak topics if there's an unasked question in the pool matching a weak topic
    weak_topics.sort(key=lambda item: item[0])
    weak_topic_names = {t[1].lower() for t in weak_topics}

    chosen: dict[str, Any] | None = None
    for item in candidate_pool:
        if item["question_text"].strip().lower() not in asked_texts and item["topic"].lower() in weak_topic_names:
            chosen = item
            break

    if chosen is None and weak_topics:
        # Synthesize a targeted follow-up question probing the weakest missed concepts
        _lowest_score, weak_topic, missing = weak_topics[0]
        focus_concepts = missing[:3] if missing else [weak_topic]
        concepts_phrase = ", ".join(focus_concepts)
        if interview.interview_type in ("hr", "behavioral"):
            q_text = (
                f"Follow-up on {weak_topic}: Could you walk through a concrete example highlighting "
                f"the specific actions you took and measurable results achieved regarding {concepts_phrase}?"
            )
            category = interview.interview_type
        else:
            q_text = (
                f"Follow-up in {interview.domain} ({weak_topic}): Earlier you touched on {weak_topic}. "
                f"Can you explain in depth how {concepts_phrase} work together and the trade-offs involved?"
            )
            category = "technical"

        if q_text.strip().lower() not in asked_texts:
            chosen = {
                "question_text": q_text,
                "expected_concepts": focus_concepts if missing else [weak_topic.lower(), "trade-offs", "implementation"],
                "topic": weak_topic,
                "category": category,
                "difficulty": target_difficulty,
            }

    if chosen is None:
        for item in candidate_pool:
            if item["question_text"].strip().lower() not in asked_texts:
                chosen = item
                break

    if chosen is None:
        chosen = {
            "question_text": (
                f"Adaptive deep-dive ({interview.domain}, {target_difficulty}): "
                f"How would you test, monitor, and scale a production {interview.domain} component?"
            ),
            "expected_concepts": ["testing", "monitoring", "scalability", "latency", "reliability"],
            "topic": f"{interview.domain} Architecture",
            "category": "technical" if interview.interview_type != "hr" else "hr",
            "difficulty": target_difficulty,
        }

    followup = Question(
        interview_id=interview.id,
        question_text=chosen["question_text"],
        expected_concepts=chosen["expected_concepts"],
        topic=chosen["topic"],
        category=chosen["category"],
        difficulty=chosen["difficulty"],
        sequence_number=next_seq,
        is_followup=True,
    )
    db.add(followup)
    interview.num_questions = next_seq
    db.commit()
    db.refresh(followup)
    return followup
