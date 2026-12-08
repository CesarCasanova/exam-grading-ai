"""Provider-agnostic LLM interface with schema-validated structured output.

Every call returns a Pydantic model (never raw text) plus usage metadata, so the
grading code never parses free-form LLM output and cost/latency can be tracked
per request.
"""

from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    """The provider failed (network, auth, throttling...)."""


class LLMOutputError(LLMError):
    """The provider answered, but never with output that matches the schema."""


@dataclass(frozen=True)
class RawCompletion:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class Generation(Generic[T]):
    value: T
    provider: str
    model: str
    latency_ms: float
    input_tokens: int
    output_tokens: int
    attempts: int


class LLMProvider(ABC):
    """Subclasses implement `_complete`; validation and retries live here."""

    name: str = "abstract"

    def __init__(self, model: str, temperature: float = 0.0, max_retries: int = 2) -> None:
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries

    @abstractmethod
    async def _complete(self, system: str, user: str, json_schema: dict) -> RawCompletion:
        """Return the model's JSON answer as text. Must request schema-constrained output."""

    async def generate(self, system: str, user: str, output_model: type[T]) -> Generation[T]:
        schema = output_model.model_json_schema()
        prompt = user
        in_tokens = out_tokens = 0
        started = time.perf_counter()
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 2):
            raw = await self._complete(system, prompt, schema)
            in_tokens += raw.input_tokens
            out_tokens += raw.output_tokens
            try:
                value = output_model.model_validate_json(_strip_fences(raw.text))
            except (ValidationError, json.JSONDecodeError) as exc:
                last_error = exc
                logger.warning(
                    "llm_invalid_output",
                    extra={"provider": self.name, "model": self.model, "attempt": attempt},
                )
                # Feed the validation error back so the model can self-correct.
                prompt = (
                    f"{user}\n\nYour previous answer did not match the required JSON schema. "
                    f"Error: {str(exc)[:500]}\nReturn ONLY valid JSON that matches the schema."
                )
                continue
            return Generation(
                value=value,
                provider=self.name,
                model=self.model,
                latency_ms=(time.perf_counter() - started) * 1000,
                input_tokens=in_tokens,
                output_tokens=out_tokens,
                attempts=attempt,
            )

        raise LLMOutputError(
            f"{self.name}/{self.model} returned invalid output after " f"{self.max_retries + 1} attempts: {last_error}"
        )

    async def health(self) -> str:
        return "unknown"


def _strip_fences(text: str) -> str:
    """Some models wrap JSON in ``` fences even in JSON mode."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        text = text.rsplit("```", 1)[0]
    return text.strip()
