from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "PrepMate"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    secret_key: str = "dev-secret-key-change-in-production-min-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # Database
    database_url: str = "sqlite:///./interview_copilot.db"
    sql_echo: bool = False

    # Redis & Redis Streams
    redis_url: str = "redis://localhost:6379/0"
    redis_enabled: bool = False
    redis_job_stream: str = "interview:jobs"
    redis_dlq_stream: str = "interview:jobs:dlq"
    redis_consumer_group: str = "ml-workers"
    worker_max_retries: int = 3
    worker_retry_backoff_seconds: int = 2

    # Apache Kafka
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_enabled: bool = False
    kafka_consumer_group: str = "interview-copilot-dispatcher"
    kafka_topic_prefix: str = "interview"

    # Storage (local or azure)
    storage_backend: str = "local"
    local_storage_path: str = "./storage"
    max_audio_size_mb: int = 25
    allowed_audio_extensions: str = ".wav,.mp3,.webm,.ogg,.m4a"
    azure_storage_connection_string: str = ""
    azure_storage_container_audio: str = "interview-audio"
    azure_storage_container_reports: str = "interview-reports"

    # LLM & ML
    llm_provider: str = "rule_based"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_timeout_seconds: int = 30

    whisper_model_size: str = "base"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    embedding_model_name: str = "all-MiniLM-L6-v2"
    enable_heavy_ml_models: bool = False

    # Evaluation Weights
    weight_technical: float = 0.40
    weight_communication: float = 0.25
    weight_relevance: float = 0.20
    weight_structure: float = 0.15

    # Rate Limiting
    rate_limit_auth_requests: int = 20
    rate_limit_auth_window_seconds: int = 60
    rate_limit_upload_requests: int = 30
    rate_limit_upload_window_seconds: int = 60

    # Observability
    applicationinsights_connection_string: str = ""
    log_level: str = "INFO"

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize legacy postgresql:// URLs to use psycopg v3 driver when unspecified."""
        if isinstance(value, str) and value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_audio_ext_set(self) -> set[str]:
        return {ext.strip().lower() for ext in self.allowed_audio_extensions.split(",") if ext.strip()}

    @property
    def max_audio_size_bytes(self) -> int:
        return self.max_audio_size_mb * 1024 * 1024

    @property
    def storage_root(self) -> Path:
        path = Path(self.local_storage_path)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def scoring_weights(self) -> dict[str, float]:
        total = (
            self.weight_technical
            + self.weight_communication
            + self.weight_relevance
            + self.weight_structure
        )
        if total <= 0:
            return {
                "technical": 0.40,
                "communication": 0.25,
                "relevance": 0.20,
                "structure": 0.15,
            }
        return {
            "technical": self.weight_technical / total,
            "communication": self.weight_communication / total,
            "relevance": self.weight_relevance / total,
            "structure": self.weight_structure / total,
        }


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
