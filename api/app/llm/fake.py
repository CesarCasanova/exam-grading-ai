"""Deterministic provider for tests, CI and offline demos (no model needed)."""

from __future__ import annotations

import json
from collections.abc import Callable

from .base import LLMProvider, RawCompletion

Handler = Callable[[str, str, dict], dict | str]


class FakeProvider(LLMProvider):
    name = "fake"

    def __init__(self, handler: Handler, model: str = "fake-1", **kwargs) -> None:
        super().__init__(model, **kwargs)
        self.handler = handler
        self.calls: list[tuple[str, str]] = []

    async def _complete(self, system: str, user: str, json_schema: dict) -> RawCompletion:
        self.calls.append((system, user))
        result = self.handler(system, user, json_schema)
        text = result if isinstance(result, str) else json.dumps(result)
        return RawCompletion(text=text, input_tokens=len(user) // 4, output_tokens=len(text) // 4)

    async def health(self) -> str:
        return "ok"
