import re
from typing import Any

from app.ml.preprocessing.text_cleaner import CleanedTranscriptResult

REASONING_MARKERS = (
    "because",
    "therefore",
    "however",
    "whereas",
    "trade-off",
    "tradeoff",
    "for example",
    "for instance",
    "specifically",
    "in contrast",
    "as a result",
    "causes",
    "prevents",
)

STAR_MARKERS = {
    "situation": ("situation", "context", "when i was", "during", "project", "production", "incident", "team"),
    "task": ("task", "goal", "responsible", "needed to", "objective", "challenge", "assigned"),
    "action": ("action", "i implemented", "i designed", "i debugged", "i built", "i refactored", "we migrated", "step"),
    "result": ("result", "outcome", "reduced", "improved", "increased", "saved", "percent", "%", "latency", "impact"),
}


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return round(max(low, min(high, value)), 2)


def evaluate_rule_based(
    question_text: str,
    interview_type: str,
    expected_concepts: list[str],
    cleaned: CleanedTranscriptResult,
    nlp_features: dict[str, Any],
) -> dict[str, Any]:
    """
    Deterministic multi-dimensional answer evaluation combining concept coverage,
    semantic similarity, reasoning depth, STAR structure, and observable speech metrics.
    """
    if cleaned.is_empty or cleaned.word_count < 3:
        return {
            "technical_score": 0.0,
            "communication_score": 5.0,
            "relevance_score": 0.0,
            "structure_score": 5.0,
            "behavioral_score": 0.0,
            "strengths": [],
            "weaknesses": ["Answer was empty or too brief to evaluate meaningfully."],
            "missing_concepts": list(expected_concepts),
            "feedback": "No substantive response was detected. Provide a complete explanation addressing the core concepts.",
            "suggested_answer": (
                f"Address the question directly using concrete concepts such as: "
                f"{', '.join(expected_concepts[:5]) or 'relevant system trade-offs and examples'}."
            ),
        }

    lowered = cleaned.cleaned_transcript.lower()
    coverage = float(nlp_features.get("concept_coverage", 0.0))
    q_sim = float(nlp_features.get("question_similarity", 0.0))
    c_sim = float(nlp_features.get("concept_similarity", 0.0))
    matched = list(nlp_features.get("matched_concepts", []))
    missing = list(nlp_features.get("missing_concepts", []))

    # Depth / reasoning verification (prevents naive keyword-stuffing from getting 100)
    reasoning_hits = sum(1 for m in REASONING_MARKERS if m in lowered)
    depth_bonus = min(15.0, reasoning_hits * 4.5)
    length_factor = min(1.0, cleaned.word_count / 45.0)

    # 1. Technical correctness
    base_tech = (coverage * 58.0 + c_sim * 27.0 + depth_bonus) * (0.55 + 0.45 * length_factor)
    technical_score = _clamp(base_tech)

    # 2. Relevance
    relevance_score = _clamp((q_sim * 55.0 + c_sim * 30.0 + coverage * 25.0) * (0.65 + 0.35 * length_factor))

    # 3. Communication (clarity, conciseness, low filler ratio, low repetition)
    avg_sentence_len = cleaned.word_count / max(1, cleaned.sentence_count)
    sentence_len_score = 90.0 if 8 <= avg_sentence_len <= 26 else max(45.0, 90.0 - abs(avg_sentence_len - 17) * 2.2)
    filler_penalty = min(35.0, cleaned.filler_ratio * 220.0)
    rep_penalty = min(15.0, len(cleaned.repeated_phrases) * 4.0)
    length_comm_score = 88.0 if 25 <= cleaned.word_count <= 280 else (65.0 if cleaned.word_count < 25 else 78.0)
    communication_score = _clamp((sentence_len_score * 0.5 + length_comm_score * 0.5) - filler_penalty - rep_penalty)

    # 4. Structure & STAR check
    star_hits = {
        component: any(marker in lowered for marker in markers)
        for component, markers in STAR_MARKERS.items()
    }
    star_count = sum(1 for hit in star_hits.values() if hit)
    behavioral_score = _clamp(star_count * 22.0 + min(12.0, reasoning_hits * 4.0))

    has_multi_sentence = cleaned.sentence_count >= 2
    structure_base = 42.0 + (20.0 if has_multi_sentence else 0.0) + min(20.0, reasoning_hits * 6.0)
    if interview_type in ("hr", "behavioral"):
        structure_score = _clamp(structure_base * 0.4 + behavioral_score * 0.6)
    else:
        structure_score = _clamp(structure_base + min(18.0, coverage * 18.0))

    # Strengths & weaknesses
    strengths: list[str] = []
    weaknesses: list[str] = []

    if matched:
        strengths.append(f"Covered key concepts: {', '.join(matched[:4])}.")
    if reasoning_hits >= 2:
        strengths.append("Supported points with clear causal reasoning or concrete examples.")
    if cleaned.filler_word_count == 0 and cleaned.word_count >= 20:
        strengths.append("Delivered response cleanly without verbal filler words.")
    if interview_type in ("hr", "behavioral") and star_count >= 3:
        strengths.append("Structured the story using STAR elements (Situation, Task, Action, Result).")

    if missing:
        weaknesses.append(f"Missed expected concepts: {', '.join(missing[:4])}.")
    if cleaned.word_count < 25:
        weaknesses.append("Response is brief; elaborate on implementation details and trade-offs.")
    if cleaned.filler_ratio > 0.04:
        weaknesses.append(
            f"High filler word usage detected ({cleaned.filler_word_count} occurrences across {cleaned.word_count} words)."
        )
    if interview_type in ("hr", "behavioral") and not star_hits["result"]:
        weaknesses.append("Include measurable results or concrete impact to complete the STAR narrative.")

    if not strengths:
        strengths.append("Provided a relevant response attempt aligned with the interview topic.")
    if not weaknesses:
        weaknesses.append("Consider adding edge-case trade-offs or production metrics to push toward a top-tier score.")

    feedback = (
        f"Observable analysis: {cleaned.word_count} words across {cleaned.sentence_count} sentence(s), "
        f"with {len(matched)}/{max(1, len(expected_concepts))} expected concepts addressed "
        f"and {cleaned.filler_word_count} filler words detected."
    )
    suggested_answer = (
        f"A strong response to '{question_text}' should clearly explain {', '.join(expected_concepts[:5])}, "
        f"contrast practical trade-offs, and conclude with a concrete example or measurable outcome."
    )

    return {
        "technical_score": technical_score,
        "communication_score": communication_score,
        "relevance_score": relevance_score,
        "structure_score": structure_score,
        "behavioral_score": behavioral_score,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_concepts": missing,
        "feedback": feedback,
        "suggested_answer": suggested_answer,
    }
