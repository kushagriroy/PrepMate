from typing import Any

from app.core.config import get_settings
from app.ml.evaluation.llm_provider import get_llm_provider
from app.ml.evaluation.rule_evaluator import evaluate_rule_based
from app.ml.preprocessing.nlp_analyzer import semantic_analyzer
from app.ml.preprocessing.text_cleaner import clean_transcript


def compute_weighted_overall_score(
    interview_type: str,
    technical_score: float,
    communication_score: float,
    relevance_score: float,
    structure_score: float,
    behavioral_score: float,
) -> float:
    """Compute transparent, configurable weighted overall score out of 100."""
    settings = get_settings()
    if interview_type in ("hr", "behavioral"):
        # Adapted rubric for HR & Behavioral interviews emphasizing STAR & communication
        overall = (
            behavioral_score * 0.35
            + communication_score * 0.30
            + relevance_score * 0.20
            + structure_score * 0.15
        )
        return round(max(0.0, min(100.0, overall)), 2)

    weights = settings.scoring_weights
    overall = (
        technical_score * weights["technical"]
        + communication_score * weights["communication"]
        + relevance_score * weights["relevance"]
        + structure_score * weights["structure"]
    )
    return round(max(0.0, min(100.0, overall)), 2)


def evaluate_answer_pipeline(
    question_text: str,
    raw_answer_text: str,
    interview_type: str,
    domain: str,
    expected_concepts: list[str],
    duration_seconds: float | None = None,
) -> dict[str, Any]:
    """
    Execute preprocessing, NLP analysis, rule-based scoring, and optional
    LLM contextual evaluation blended transparently.
    """
    cleaned = clean_transcript(raw_answer_text, duration_seconds=duration_seconds)
    nlp_features = semantic_analyzer.analyze_answer(
        question_text=question_text,
        cleaned_answer=cleaned.cleaned_transcript,
        expected_concepts=expected_concepts,
    )
    speech_metrics = {
        "word_count": cleaned.word_count,
        "sentence_count": cleaned.sentence_count,
        "character_count": cleaned.character_count,
        "filler_word_count": cleaned.filler_word_count,
        "filler_breakdown": cleaned.filler_breakdown,
        "filler_ratio": cleaned.filler_ratio,
        "repeated_phrases": cleaned.repeated_phrases,
        "words_per_minute": cleaned.words_per_minute,
    }

    rule_result = evaluate_rule_based(
        question_text=question_text,
        interview_type=interview_type,
        expected_concepts=expected_concepts,
        cleaned=cleaned,
        nlp_features=nlp_features,
    )

    llm_provider = get_llm_provider()
    scoring_mode = "rule_based"
    final_scores = {
        "technical_score": rule_result["technical_score"],
        "communication_score": rule_result["communication_score"],
        "relevance_score": rule_result["relevance_score"],
        "structure_score": rule_result["structure_score"],
        "behavioral_score": rule_result["behavioral_score"],
    }
    feedback = rule_result["feedback"]
    strengths = rule_result["strengths"]
    weaknesses = rule_result["weaknesses"]
    missing_concepts = rule_result["missing_concepts"]
    suggested_answer = rule_result["suggested_answer"]

    if llm_provider is not None and not cleaned.is_empty:
        llm_out = llm_provider.evaluate_answer(
            question_text=question_text,
            answer_text=cleaned.cleaned_transcript,
            interview_type=interview_type,
            domain=domain,
            expected_concepts=expected_concepts,
        )
        if llm_out is not None:
            scoring_mode = "hybrid_llm"
            # Blend 50% rule-based/semantic + 50% LLM so scores are never purely LLM-fabricated
            final_scores["technical_score"] = round(0.5 * rule_result["technical_score"] + 0.5 * llm_out.technical_score, 2)
            final_scores["communication_score"] = round(0.5 * rule_result["communication_score"] + 0.5 * llm_out.communication_score, 2)
            final_scores["relevance_score"] = round(0.5 * rule_result["relevance_score"] + 0.5 * llm_out.relevance_score, 2)
            final_scores["structure_score"] = round(0.5 * rule_result["structure_score"] + 0.5 * llm_out.structure_score, 2)
            final_scores["behavioral_score"] = round(0.5 * rule_result["behavioral_score"] + 0.5 * llm_out.behavioral_score, 2)
            feedback = llm_out.feedback
            strengths = llm_out.strengths or strengths
            weaknesses = llm_out.weaknesses or weaknesses
            missing_concepts = llm_out.missing_concepts or missing_concepts
            suggested_answer = llm_out.suggested_answer or suggested_answer

    overall_score = compute_weighted_overall_score(
        interview_type=interview_type,
        technical_score=final_scores["technical_score"],
        communication_score=final_scores["communication_score"],
        relevance_score=final_scores["relevance_score"],
        structure_score=final_scores["structure_score"],
        behavioral_score=final_scores["behavioral_score"],
    )

    return {
        "cleaned_transcript": cleaned.cleaned_transcript,
        "speech_metrics": speech_metrics,
        "nlp_features": nlp_features,
        "evaluation": {
            **final_scores,
            "overall_score": overall_score,
            "feedback": feedback,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "missing_concepts": missing_concepts,
            "suggested_answer": suggested_answer,
            "scoring_mode": scoring_mode,
        },
    }
