import re
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings
from app.core.logging import get_logger
from app.ml.preprocessing.text_cleaner import split_sentences

logger = get_logger(__name__)

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "if", "in", "into",
    "is", "it", "no", "not", "of", "on", "or", "such", "that", "the", "their", "then",
    "there", "these", "they", "this", "to", "was", "will", "with", "we", "you", "your",
    "i", "my", "our", "from", "can", "could", "would", "should", "have", "has", "had",
}


class SemanticAnalyzer:
    """NLP analyzer extracting tokens, keywords, concept coverage, and semantic similarity."""

    def __init__(self) -> None:
        self._embedder = None

    def _get_embedder(self):
        if self._embedder is not None:
            return self._embedder
        settings = get_settings()
        if not settings.enable_heavy_ml_models:
            return None
        try:
            from sentence_transformers import SentenceTransformer

            self._embedder = SentenceTransformer(settings.embedding_model_name)
            return self._embedder
        except Exception as exc:
            logger.warning("SentenceTransformer unavailable (%s); using TF-IDF similarity fallback.", exc)
            return None

    def compute_similarity(self, text_a: str, text_b: str) -> float:
        """Compute semantic similarity in [0.0, 1.0] between two texts."""
        if not text_a.strip() or not text_b.strip():
            return 0.0

        embedder = self._get_embedder()
        if embedder is not None:
            vecs = embedder.encode([text_a, text_b], normalize_embeddings=True)
            sim = float(np.dot(vecs[0], vecs[1]))
            return round(max(0.0, min(1.0, sim)), 4)

        # Deterministic TF-IDF character + word n-gram cosine similarity fallback
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
        try:
            matrix = vectorizer.fit_transform([text_a, text_b])
            sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
            return round(max(0.0, min(1.0, sim)), 4)
        except ValueError:
            return 0.0

    @staticmethod
    def tokenize(text: str) -> list[str]:
        tokens = re.findall(r"[A-Za-z0-9_+#-]+", text.lower())
        return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]

    def extract_keywords(self, text: str, top_k: int = 8) -> list[str]:
        tokens = self.tokenize(text)
        if not tokens:
            return []
        sentences = split_sentences(text)
        corpus = sentences if len(sentences) > 1 else [text]
        try:
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=30)
            matrix = vec.fit_transform(corpus)
            scores = np.asarray(matrix.mean(axis=0)).ravel()
            terms = vec.get_feature_names_out()
            ranked = sorted(zip(terms, scores), key=lambda x: x[1], reverse=True)
            return [term for term, _score in ranked[:top_k]]
        except ValueError:
            seen: list[str] = []
            for t in tokens:
                if t not in seen:
                    seen.append(t)
                if len(seen) >= top_k:
                    break
            return seen

    def analyze_answer(
        self,
        question_text: str,
        cleaned_answer: str,
        expected_concepts: list[str],
    ) -> dict[str, Any]:
        """Run full NLP analysis comparing answer against question and expected concepts."""
        if not cleaned_answer.strip():
            return {
                "tokens_count": 0,
                "sentences": [],
                "keywords": [],
                "matched_concepts": [],
                "missing_concepts": list(expected_concepts),
                "concept_coverage": 0.0,
                "question_similarity": 0.0,
                "concept_similarity": 0.0,
            }

        lowered = cleaned_answer.lower()
        tokens = self.tokenize(cleaned_answer)
        sentences = split_sentences(cleaned_answer)
        keywords = self.extract_keywords(cleaned_answer)

        matched: list[str] = []
        missing: list[str] = []
        for concept in expected_concepts:
            c_lower = concept.lower()
            # Match exact phrase or strong semantic overlap against individual sentences
            if c_lower in lowered:
                matched.append(concept)
            else:
                best_sent_sim = max(
                    (self.compute_similarity(c_lower, s) for s in sentences),
                    default=0.0,
                )
                if best_sent_sim >= 0.35:
                    matched.append(concept)
                else:
                    missing.append(concept)

        coverage = round(len(matched) / max(1, len(expected_concepts)), 4) if expected_concepts else 0.5
        q_sim = self.compute_similarity(question_text, cleaned_answer)
        concept_text = " ".join(expected_concepts)
        c_sim = self.compute_similarity(concept_text, cleaned_answer) if concept_text else q_sim

        return {
            "tokens_count": len(tokens),
            "sentences": sentences,
            "keywords": keywords,
            "matched_concepts": matched,
            "missing_concepts": missing,
            "concept_coverage": coverage,
            "question_similarity": q_sim,
            "concept_similarity": c_sim,
        }


semantic_analyzer = SemanticAnalyzer()
