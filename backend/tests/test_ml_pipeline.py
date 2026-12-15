import io
import wave

from fastapi import UploadFile

from app.core.exceptions import BadRequestError
from app.ml.evaluation.hybrid_evaluator import evaluate_answer_pipeline
from app.ml.preprocessing.text_cleaner import clean_transcript
from app.ml.reporting.pdf_generator import generate_report_pdf_bytes
from app.services.storage import validate_audio_upload


def _make_valid_wav_bytes(duration_frames: int = 800) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * duration_frames)
    return buf.getvalue()


def test_transcript_cleaning_preserves_content_and_counts_fillers():
    raw = "  Um,   you know,   PostgreSQL uses B-tree indexes   basically   to speed up lookups.  PostgreSQL uses B-tree indexes basically to speed up lookups. "
    res = clean_transcript(raw, duration_seconds=12.0)

    assert not res.is_empty
    assert res.raw_transcript == raw
    assert "PostgreSQL" in res.cleaned_transcript
    assert res.filler_word_count >= 3
    assert "um" in res.filler_breakdown
    assert "you know" in res.filler_breakdown
    assert res.word_count > 10
    assert res.words_per_minute is not None

    empty = clean_transcript("   \n\t  ")
    assert empty.is_empty
    assert empty.word_count == 0


def test_hybrid_evaluation_technical_and_behavioral():
    tech_res = evaluate_answer_pipeline(
        question_text="Explain Python's GIL and when to use multiprocessing vs asyncio.",
        raw_answer_text=(
            "The GIL allows only one thread to execute Python bytecode at a time, therefore "
            "CPU-bound tasks benefit from multiprocessing to use multiple cores, whereas IO-bound "
            "workloads scale efficiently with asyncio and an event loop."
        ),
        interview_type="technical",
        domain="Python",
        expected_concepts=["gil", "cpu-bound", "io-bound", "multiprocessing", "asyncio", "event loop"],
    )
    ev = tech_res["evaluation"]
    assert ev["scoring_mode"] == "rule_based"
    assert ev["technical_score"] > 60
    assert ev["overall_score"] > 60
    assert len(ev["strengths"]) >= 1

    # Behavioral STAR evaluation
    beh_res = evaluate_answer_pipeline(
        question_text="Tell me about a production bug you debugged.",
        raw_answer_text=(
            "In a previous production incident, our task was to stop Redis memory spikes. "
            "I implemented consumer acknowledgements and bounded streams, and as a result "
            "latency dropped by 45%."
        ),
        interview_type="behavioral",
        domain="Backend Development",
        expected_concepts=["situation", "task", "action", "result"],
    )
    assert beh_res["evaluation"]["behavioral_score"] >= 70


def test_audio_validation_rejects_invalid_and_accepts_wav():
    wav_bytes = _make_valid_wav_bytes()
    assert validate_audio_upload("answer.wav", "audio/wav", wav_bytes) == ".wav"

    # Bad extension
    try:
        validate_audio_upload("malware.exe", "application/octet-stream", wav_bytes)
        assert False, "Expected BadRequestError for unsupported extension"
    except BadRequestError:
        pass

    # Corrupt header
    try:
        validate_audio_upload("fake.wav", "audio/wav", b"NOT_A_WAV_FILE")
        assert False, "Expected BadRequestError for invalid header"
    except BadRequestError:
        pass

    # Empty payload
    try:
        validate_audio_upload("empty.wav", "audio/wav", b"")
        assert False, "Expected BadRequestError for empty payload"
    except BadRequestError:
        pass


def test_pdf_generation_produces_valid_pdf():
    sample_report = {
        "candidate": {"name": "Test Candidate", "email": "test@example.com"},
        "interview_category": "technical",
        "domain": "Backend Development",
        "difficulty": "intermediate",
        "interview_date": "2026-12-15T10:00:00Z",
        "duration_minutes": 12.5,
        "overall_score": 82.0,
        "scores": {"technical": 85.0, "communication": 80.0, "relevance": 84.0, "structure": 78.0, "behavioral": 0.0},
        "filler_word_stats": {"total_words": 100, "total_fillers": 2, "filler_rate_percent": 2.0},
        "question_evaluations": [
            {
                "sequence_number": 1,
                "topic": "Kafka",
                "overall_score": 82.0,
                "question_text": "Explain Kafka consumer groups.",
                "feedback": "Good explanation.",
                "suggested_answer": "Include partition rebalancing details.",
            }
        ],
        "recommended_topics": ["Partition Rebalancing"],
        "improvement_plan": ["Review consumer group rebalancing protocols."],
    }
    pdf = generate_report_pdf_bytes(sample_report)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1000


def test_llm_provider_fallback_and_structured_validation(monkeypatch):
    class BrokenLLM:
        def evaluate_answer(self, **_kwargs):
            return None

    import app.ml.evaluation.hybrid_evaluator as he

    monkeypatch.setattr(he, "get_llm_provider", lambda: BrokenLLM())
    res = evaluate_answer_pipeline(
        question_text="What is ACID in databases?",
        raw_answer_text=(
            "ACID stands for Atomicity, Consistency, Isolation, and Durability. "
            "Atomicity ensures a transaction commits all writes or rolls back completely, "
            "because partial updates would violate data integrity. Isolation controls concurrent "
            "reads and writes, for example using MVCC snapshots, while Durability ensures committed "
            "transactions survive crashes via write-ahead logging."
        ),
        interview_type="technical",
        domain="SQL",
        expected_concepts=["atomicity", "consistency", "isolation", "durability"],
    )
    assert res["evaluation"]["scoring_mode"] == "rule_based"
    assert res["evaluation"]["technical_score"] > 60


def test_hybrid_llm_blending_with_structured_output(monkeypatch):
    from app.schemas.evaluation import LLMEvaluationStructuredOutput

    class MockLLM:
        def evaluate_answer(self, **_kwargs):
            return LLMEvaluationStructuredOutput(
                technical_score=90.0,
                communication_score=88.0,
                relevance_score=92.0,
                structure_score=86.0,
                behavioral_score=0.0,
                feedback="Strong structured technical explanation.",
                strengths=["Accurate ACID breakdown"],
                weaknesses=["Could mention MVCC isolation anomalies"],
                missing_concepts=[],
                suggested_answer="Include MVCC and Serializable snapshot details.",
            )

    import app.ml.evaluation.hybrid_evaluator as he

    monkeypatch.setattr(he, "get_llm_provider", lambda: MockLLM())
    res = evaluate_answer_pipeline(
        question_text="What is ACID in databases?",
        raw_answer_text="ACID stands for Atomicity, Consistency, Isolation, and Durability because transactions must remain reliable.",
        interview_type="technical",
        domain="SQL",
        expected_concepts=["atomicity", "consistency", "isolation", "durability"],
    )
    assert res["evaluation"]["scoring_mode"] == "hybrid_llm"
    assert 60.0 <= res["evaluation"]["overall_score"] <= 95.0

