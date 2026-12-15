import io
import tempfile
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class TranscriptionResult:
    raw_transcript: str
    timestamps: list[dict[str, Any]] = field(default_factory=list)
    duration_seconds: float | None = None
    language: str = "en"
    engine: str = "faster-whisper"


class WhisperTranscriber:
    """Wrapper around Faster-Whisper with lazy model loading and safe local fallback."""

    def __init__(self) -> None:
        self._model = None

    def _load_model(self):
        if self._model is not None:
            return self._model
        settings = get_settings()
        if not settings.enable_heavy_ml_models:
            return None
        try:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                settings.whisper_model_size,
                device=settings.whisper_device,
                compute_type=settings.whisper_compute_type,
            )
            return self._model
        except Exception as exc:
            logger.warning("Faster-Whisper model unavailable (%s); using fallback adapter.", exc)
            return None

    @staticmethod
    def _estimate_wav_duration(audio_bytes: bytes) -> float | None:
        if not audio_bytes.startswith(b"RIFF"):
            return None
        try:
            with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                if rate > 0:
                    return round(frames / float(rate), 2)
        except Exception:
            return None
        return None

    def transcribe_bytes(self, audio_bytes: bytes, file_suffix: str = ".webm") -> TranscriptionResult:
        """Transcribe audio bytes into text with segment-level timestamps."""
        if not audio_bytes:
            raise ValueError("Cannot transcribe empty audio payload.")

        model = self._load_model()
        if model is not None:
            with tempfile.NamedTemporaryFile(suffix=file_suffix, delete=True) as tmp:
                tmp.write(audio_bytes)
                tmp.flush()
                segments, info = model.transcribe(tmp.name, vad_filter=True)
                seg_list: list[dict[str, Any]] = []
                parts: list[str] = []
                for seg in segments:
                    text = seg.text.strip()
                    if text:
                        parts.append(text)
                        seg_list.append(
                            {
                                "start": round(float(seg.start), 2),
                                "end": round(float(seg.end), 2),
                                "text": text,
                            }
                        )
                return TranscriptionResult(
                    raw_transcript=" ".join(parts).strip(),
                    timestamps=seg_list,
                    duration_seconds=round(float(getattr(info, "duration", 0.0)), 2) or None,
                    language=getattr(info, "language", "en"),
                    engine="faster-whisper",
                )

        # Fallback when ENABLE_HEAVY_ML_MODELS=false or faster-whisper weights are not installed locally
        duration = self._estimate_wav_duration(audio_bytes)
        if duration is None:
            # Rough estimate for compressed audio in local dev fallback
            duration = round(max(1.0, len(audio_bytes) / 16000.0), 2)

        logger.info(
            "Using local transcription fallback (ENABLE_HEAVY_ML_MODELS=false). Audio size=%d bytes.",
            len(audio_bytes),
        )
        fallback_text = (
            "[Local Fallback Transcript] Audio recording received successfully. "
            "Enable ENABLE_HEAVY_ML_MODELS=true with Faster-Whisper installed for full acoustic speech-to-text."
        )
        return TranscriptionResult(
            raw_transcript=fallback_text,
            timestamps=[{"start": 0.0, "end": duration, "text": fallback_text}],
            duration_seconds=duration,
            language="en",
            engine="local-fallback",
        )

    def transcribe_file(self, path: Path) -> TranscriptionResult:
        return self.transcribe_bytes(path.read_bytes(), file_suffix=path.suffix or ".webm")


transcriber = WhisperTranscriber()
