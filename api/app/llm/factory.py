from __future__ import annotations

from ..config import Settings
from .base import LLMProvider


def build_provider(settings: Settings, model: str | None = None) -> LLMProvider:
    """Build the configured provider. `model` overrides LLM_MODEL (used by evals)."""
    common = {
        "temperature": settings.llm_temperature,
        "max_retries": settings.llm_max_retries,
    }
    model = model or settings.llm_model
    match settings.llm_provider:
        case "ollama":
            from .ollama import OllamaProvider

            return OllamaProvider(model, settings.ollama_url, settings.llm_timeout_s, **common)
        case "bedrock":
            from .bedrock import BedrockProvider

            return BedrockProvider(model, settings.aws_region, **common)
        case "anthropic":
            from .claude import AnthropicProvider

            return AnthropicProvider(model, settings.llm_timeout_s, **common)
        case other:
            raise ValueError(
                f"Unknown LLM_PROVIDER '{other}'. Use 'ollama', 'bedrock' or 'anthropic' "
                "(FakeProvider is injected directly in tests)."
            )


def build_anthropic_provider(settings: Settings, api_key: str, model: str) -> LLMProvider:
    """Claude API provider with a key given at runtime (from the UI), not from the environment."""
    from .claude import AnthropicProvider

    return AnthropicProvider(
        model,
        settings.llm_timeout_s,
        api_key=api_key,
        temperature=settings.llm_temperature,
        max_retries=settings.llm_max_retries,
    )
