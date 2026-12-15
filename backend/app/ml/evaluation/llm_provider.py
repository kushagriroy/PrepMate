import json
from typing import Any, Optional, Protocol

import httpx
from pydantic import ValidationError

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.evaluation import LLMEvaluationStructuredOutput

logger = get_logger(__name__)


class LLMProvider(Protocol):
    def evaluate_answer(
        self,
        question_text: str,
        answer_text: str,
        interview_type: str,
        domain: str,
        expected_concepts: list[str],
    ) -> Optional[LLMEvaluationStructuredOutput]:
        ...


class OpenAICompatibleLLMProvider:
    """OpenAI-compatible REST client returning Pydantic-validated structured JSON."""

    def __init__(self, api_key: str, model: str, base_url: str, timeout: int = 30) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def evaluate_answer(
        self,
        question_text: str,
        answer_text: str,
        interview_type: str,
        domain: str,
        expected_concepts: list[str],
    ) -> Optional[LLMEvaluationStructuredOutput]:
        system_prompt = (
            "You are a senior technical and behavioral interview evaluator. "
            "Respond strictly with valid JSON matching keys: "
            "technical_score (0-100), communication_score (0-100), relevance_score (0-100), "
            "structure_score (0-100), behavioral_score (0-100), feedback (string), "
            "strengths (list of strings), weaknesses (list of strings), "
            "missing_concepts (list of strings), suggested_answer (string). "
            "Do NOT infer personality, emotion, honesty, or confidence from voice; assess only observable answer content."
        )
        user_prompt = json.dumps(
            {
                "interview_type": interview_type,
                "domain": domain,
                "question": question_text,
                "expected_concepts": expected_concepts,
                "candidate_answer": answer_text,
            }
        )
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json={
                        "model": self.model,
                        "response_format": {"type": "json_object"},
                        "temperature": 0.2,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                return LLMEvaluationStructuredOutput.model_validate(parsed)
        except (httpx.HTTPError, KeyError, json.JSONDecodeError, ValidationError) as exc:
            logger.warning("LLM provider call failed or returned invalid schema: %s", exc)
            return None


class GeminiLLMProvider:
    """Google Gemini REST API client returning Pydantic-validated structured JSON."""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash", timeout: int = 30) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def evaluate_answer(
        self,
        question_text: str,
        answer_text: str,
        interview_type: str,
        domain: str,
        expected_concepts: list[str],
    ) -> Optional[LLMEvaluationStructuredOutput]:
        prompt = (
            "Evaluate this mock interview answer and return ONLY JSON with keys: "
            "technical_score, communication_score, relevance_score, structure_score, "
            "behavioral_score, feedback, strengths, weaknesses, missing_concepts, suggested_answer.\n"
            f"Type: {interview_type}\nDomain: {domain}\n"
            f"Question: {question_text}\nExpected concepts: {expected_concepts}\n"
            f"Answer: {answer_text}"
        )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
                    },
                )
                response.raise_for_status()
                text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
                return LLMEvaluationStructuredOutput.model_validate(json.loads(text))
        except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError, ValidationError) as exc:
            logger.warning("Gemini LLM evaluation failed: %s", exc)
            return None


def get_llm_provider() -> Optional[LLMProvider]:
    """Return configured LLM provider or None when running in local rule-based fallback mode."""
    settings = get_settings()
    provider = settings.llm_provider.lower().strip()
    if provider == "rule_based" or not settings.llm_api_key:
        return None
    if provider == "gemini":
        return GeminiLLMProvider(
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )
    if provider == "openai":
        return OpenAICompatibleLLMProvider(
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout_seconds,
        )
    return None
