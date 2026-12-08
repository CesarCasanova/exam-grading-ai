"""Anthropic (Claude API) provider using the official SDK and structured outputs.

`output_config.format` constrains decoding to the JSON schema, so the first text
block is valid JSON. Constraints the API does not enforce (min/max, lengths) are
stripped from the schema sent to the API and still checked by Pydantic in
`LLMProvider.generate`.
"""

from __future__ import annotations

import copy

from .base import LLMError, LLMProvider, RawCompletion

# Models that accept the server-side refusal fallback (beta). Other models get plain requests.
_FALLBACK_MODELS = {"claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5"}
_FALLBACK_BETA = "server-side-fallback-2026-07-01"

# Keywords structured outputs does not support; Pydantic validates them afterwards.
_UNSUPPORTED_KEYWORDS = {
    "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf",
    "minLength", "maxLength", "minItems", "maxItems", "uniqueItems", "default",
}  # fmt: skip


def to_structured_output_schema(schema: dict) -> dict:
    """Adapt a Pydantic JSON schema to what Claude structured outputs accepts."""

    def walk(node):
        if isinstance(node, dict):
            for key in _UNSUPPORTED_KEYWORDS & node.keys():
                del node[key]
            if node.get("type") == "object" and "properties" in node:
                node["additionalProperties"] = False
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    result = copy.deepcopy(schema)
    walk(result)
    return result


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, model: str, timeout_s: float = 180.0, client=None, api_key: str | None = None, **kwargs) -> None:
        super().__init__(model, **kwargs)
        if client is None:
            try:
                import anthropic
            except ImportError as exc:  # pragma: no cover - optional dependency
                raise LLMError("Install the anthropic package to use the Anthropic provider") from exc
            # `api_key` comes from the UI (runtime switch); when None the SDK reads the
            # environment (ANTHROPIC_API_KEY or an `ant auth login` profile).
            # Retries are handled by the SDK for 429/5xx; schema retries by LLMProvider.
            client = anthropic.AsyncAnthropic(api_key=api_key, timeout=timeout_s)
        self._client = client

    async def verify(self) -> None:
        """Check the credentials with a free call (lists one model, spends no tokens)."""
        import anthropic

        try:
            await self._client.models.list(limit=1)
        except anthropic.AuthenticationError as exc:
            raise LLMError("La API key de Anthropic no es válida") from exc
        except anthropic.PermissionDeniedError as exc:
            raise LLMError("La API key no tiene permisos para usar la API") from exc
        except anthropic.APIStatusError as exc:
            raise LLMError(f"Anthropic respondió con error ({exc.status_code}): {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError(f"No se pudo conectar con Anthropic: {exc}") from exc

    async def _complete(self, system: str, user: str, json_schema: dict) -> RawCompletion:
        import anthropic

        # No temperature: current Claude models reject sampling parameters.
        request = {
            "model": self.model,
            "max_tokens": 16000,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_config": {"format": {"type": "json_schema", "schema": to_structured_output_schema(json_schema)}},
        }
        try:
            if self.model in _FALLBACK_MODELS:
                # If a safety classifier declines, the API re-runs the request on a fallback model.
                response = await self._client.beta.messages.create(
                    **request, betas=[_FALLBACK_BETA], fallbacks="default"
                )
            else:
                response = await self._client.messages.create(**request)
        except anthropic.AuthenticationError as exc:
            raise LLMError("Anthropic authentication failed: set ANTHROPIC_API_KEY") from exc
        except anthropic.APIStatusError as exc:
            raise LLMError(f"Anthropic request failed ({exc.status_code}): {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError(f"Anthropic connection failed: {exc}") from exc

        if response.stop_reason == "refusal":
            category = getattr(response.stop_details, "category", None)
            raise LLMError(f"Claude declined the request (category: {category})")

        # Returned even when truncated (max_tokens): LLMProvider retries invalid JSON.
        text = "".join(block.text for block in response.content if block.type == "text")
        return RawCompletion(text, response.usage.input_tokens, response.usage.output_tokens)

    async def health(self) -> str:
        # The SDK only fails on the first request when no key is set: report it so the UI asks
        # for one. (An `ant auth login` profile is not visible here; the Docker image has none.)
        if getattr(self._client, "api_key", "") is None and getattr(self._client, "auth_token", "") is None:
            return "missing_key"
        return "configured"
