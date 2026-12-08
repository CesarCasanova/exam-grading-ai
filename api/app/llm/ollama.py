"""Ollama provider: local inference, student data never leaves the host."""

from __future__ import annotations

import httpx

from .base import LLMError, LLMProvider, RawCompletion


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, model: str, base_url: str, timeout_s: float = 180.0, **kwargs) -> None:
        super().__init__(model, **kwargs)
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    async def _complete(self, system: str, user: str, json_schema: dict) -> RawCompletion:
        payload = {
            "model": self.model,
            "stream": False,
            # Ollama >= 0.5 constrains decoding to this JSON schema.
            "format": json_schema,
            "options": {"temperature": self.temperature},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_s) as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc

        body = response.json()
        return RawCompletion(
            text=body.get("message", {}).get("content", ""),
            input_tokens=body.get("prompt_eval_count", 0),
            output_tokens=body.get("eval_count", 0),
        )

    async def health(self) -> str:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
        except httpx.HTTPError as exc:
            return f"unreachable: {exc.__class__.__name__}"
        models = [m.get("name", "") for m in response.json().get("models", [])]
        if not any(m.split(":")[0] == self.model.split(":")[0] for m in models):
            return f"connected, model '{self.model}' not pulled"
        return "ok"
