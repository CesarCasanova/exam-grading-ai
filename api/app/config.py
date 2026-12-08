"""Runtime configuration, read once from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

# Model used when LLM_MODEL is not set, per provider.
DEFAULT_MODELS = {"ollama": "llama3.1", "anthropic": "claude-opus-5-5"}


def _csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    # LLM provider: "ollama" (default, data never leaves the host), "bedrock", "anthropic"
    # (Claude API, needs ANTHROPIC_API_KEY) or "fake" (tests/demos)
    llm_provider: str = "ollama"
    llm_model: str = "llama3.1"
    llm_temperature: float = 0.0
    llm_max_retries: int = 2
    llm_timeout_s: float = 180.0

    ollama_url: str = "http://localhost:11434"
    # Empty = in-memory storage (tests, quick local runs). e.g. postgresql://user:pass@host:5432/db
    database_url: str = ""
    aws_region: str = "us-east-1"

    # Security / limits
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:3000"])
    max_upload_mb: int = 10
    max_files_per_batch: int = 50
    grading_concurrency: int = 2
    # Answers whose injection risk is >= this threshold are flagged for human review.
    injection_review_threshold: float = 0.5

    @classmethod
    def from_env(cls) -> Settings:
        env = os.environ
        provider = env.get("LLM_PROVIDER", cls.llm_provider).strip().lower()
        return cls(
            llm_provider=provider,
            llm_model=env.get("LLM_MODEL") or DEFAULT_MODELS.get(provider, cls.llm_model),
            llm_temperature=float(env.get("LLM_TEMPERATURE", cls.llm_temperature)),
            llm_max_retries=int(env.get("LLM_MAX_RETRIES", cls.llm_max_retries)),
            llm_timeout_s=float(env.get("LLM_TIMEOUT_S", cls.llm_timeout_s)),
            ollama_url=env.get("OLLAMA_URL", cls.ollama_url),
            database_url=env.get("DATABASE_URL", cls.database_url),
            aws_region=env.get("AWS_REGION", cls.aws_region),
            cors_origins=_csv(env.get("CORS_ORIGINS", "http://localhost:3000")),
            max_upload_mb=int(env.get("MAX_UPLOAD_MB", cls.max_upload_mb)),
            max_files_per_batch=int(env.get("MAX_FILES_PER_BATCH", cls.max_files_per_batch)),
            grading_concurrency=int(env.get("GRADING_CONCURRENCY", cls.grading_concurrency)),
            injection_review_threshold=float(env.get("INJECTION_REVIEW_THRESHOLD", cls.injection_review_threshold)),
        )


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()
