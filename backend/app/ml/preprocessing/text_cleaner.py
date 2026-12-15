import re
from collections import Counter
from dataclasses import dataclass

FILLER_PHRASES = [
    "you know",
    "sort of",
    "kind of",
    "i mean",
    "like",
    "basically",
    "actually",
    "literally",
    "um",
    "uh",
    "er",
    "ah",
]


@dataclass
class CleanedTranscriptResult:
    raw_transcript: str
    cleaned_transcript: str
    is_empty: bool
    word_count: int
    sentence_count: int
    character_count: int
    filler_word_count: int
    filler_breakdown: dict[str, int]
    filler_ratio: float
    repeated_phrases: list[dict[str, int | str]]
    words_per_minute: float | None


def split_sentences(text: str) -> list[str]:
    """Segment normalized text into sentences."""
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def detect_filler_words(text: str) -> tuple[int, dict[str, int]]:
    """Count occurrences of common verbal filler words/phrases."""
    lowered = text.lower()
    breakdown: dict[str, int] = {}
    total = 0
    for phrase in FILLER_PHRASES:
        pattern = r"\b" + re.escape(phrase) + r"\b"
        matches = re.findall(pattern, lowered)
        if matches:
            count = len(matches)
            breakdown[phrase] = count
            total += count
    return total, breakdown


def detect_repeated_phrases(tokens: list[str], min_count: int = 2) -> list[dict[str, int | str]]:
    """Detect repeated 2-gram and 3-gram phrases that indicate verbal repetition."""
    if len(tokens) < 4:
        return []
    ngram_counts: Counter[str] = Counter()
    for n in (2, 3):
        for i in range(len(tokens) - n + 1):
            gram = " ".join(tokens[i : i + n])
            ngram_counts[gram] += 1
    repeated = [
        {"phrase": phrase, "count": count}
        for phrase, count in ngram_counts.most_common(10)
        if count >= min_count
    ]
    return repeated


def clean_transcript(raw_text: str | None, duration_seconds: float | None = None) -> CleanedTranscriptResult:
    """
    Clean raw transcript while preserving meaningful technical content
    and computing observable speech/text metrics.
    """
    raw = raw_text or ""
    # Normalize unicode whitespace and collapse multiple spaces/newlines
    normalized = re.sub(r"\s+", " ", raw).strip()

    # Deduplicate consecutive identical short clauses (e.g. accidental duplicate chunks)
    sentences = split_sentences(normalized)
    deduped_sentences: list[str] = []
    for sent in sentences:
        if not deduped_sentences or sent.lower() != deduped_sentences[-1].lower():
            deduped_sentences.append(sent)
    cleaned = " ".join(deduped_sentences).strip()

    # Remove standalone repeated immediate tokens like "the the"
    cleaned = re.sub(r"\b(\w+)\s+\1\b", r"\1", cleaned, flags=re.IGNORECASE)

    if not cleaned:
        return CleanedTranscriptResult(
            raw_transcript=raw,
            cleaned_transcript="",
            is_empty=True,
            word_count=0,
            sentence_count=0,
            character_count=0,
            filler_word_count=0,
            filler_breakdown={},
            filler_ratio=0.0,
            repeated_phrases=[],
            words_per_minute=None,
        )

    words = re.findall(r"[A-Za-z0-9_+#.-]+", cleaned)
    word_count = len(words)
    final_sentences = split_sentences(cleaned)
    sentence_count = max(1, len(final_sentences)) if cleaned else 0
    filler_count, filler_breakdown = detect_filler_words(cleaned)
    filler_ratio = round(filler_count / max(1, word_count), 4)
    repeated = detect_repeated_phrases([w.lower() for w in words])

    wpm: float | None = None
    if duration_seconds and duration_seconds > 0 and word_count > 0:
        wpm = round((word_count / duration_seconds) * 60.0, 1)

    return CleanedTranscriptResult(
        raw_transcript=raw,
        cleaned_transcript=cleaned,
        is_empty=False,
        word_count=word_count,
        sentence_count=sentence_count,
        character_count=len(cleaned),
        filler_word_count=filler_count,
        filler_breakdown=filler_breakdown,
        filler_ratio=filler_ratio,
        repeated_phrases=repeated,
        words_per_minute=wpm,
    )
