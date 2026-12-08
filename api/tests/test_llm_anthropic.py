"""AnthropicProvider with a stub client: no network, no API key."""

from types import SimpleNamespace

import pytest

from app.config import Settings
from app.llm.base import LLMError
from app.llm.claude import AnthropicProvider, to_structured_output_schema
from app.llm.factory import build_provider
from app.schemas import ExtractedExam, QuestionGrade


class StubMessages:
    def __init__(self, response):
        self.response = response
        self.requests: list[dict] = []

    async def create(self, **request):
        self.requests.append(request)
        return self.response


def stub_client(text='{"score": 2, "feedback": "ok", "confidence": 0.9}', stop_reason="end_turn"):
    response = SimpleNamespace(
        content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=text)],
        stop_reason=stop_reason,
        stop_details=SimpleNamespace(category="cyber") if stop_reason == "refusal" else None,
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )
    messages = StubMessages(response)
    return SimpleNamespace(messages=messages, beta=SimpleNamespace(messages=messages)), messages


async def test_generates_validated_output_with_structured_outputs():
    client, messages = stub_client()
    provider = AnthropicProvider("claude-opus-5-5", client=client)
    gen = await provider.generate("sys", "user", QuestionGrade)

    assert gen.value.score == 2
    assert (gen.provider, gen.input_tokens, gen.output_tokens) == ("anthropic", 100, 20)
    request = messages.requests[0]
    assert request["output_config"]["format"]["type"] == "json_schema"
    assert request["fallbacks"] == "default"
    assert "temperature" not in request


async def test_models_without_fallback_support_use_plain_requests():
    client, messages = stub_client()
    await AnthropicProvider("claude-haiku-5-5", client=client).generate("sys", "user", QuestionGrade)
    assert "fallbacks" not in messages.requests[0]


async def test_refusal_raises():
    client, _ = stub_client(text="", stop_reason="refusal")
    with pytest.raises(LLMError, match="declined"):
        await AnthropicProvider("claude-opus-5-5", client=client).generate("sys", "user", QuestionGrade)


def test_schema_drops_unsupported_constraints_and_closes_objects():
    schema = to_structured_output_schema(ExtractedExam.model_json_schema())
    question = schema["$defs"]["ExtractedQuestion"]
    assert schema["additionalProperties"] is False and question["additionalProperties"] is False
    assert "minimum" not in question["properties"]["question_number"]
    assert "minItems" not in schema["properties"]["questions"]
    # The original Pydantic schema is untouched (constraints still validated locally).
    assert "minimum" in ExtractedExam.model_json_schema()["$defs"]["ExtractedQuestion"]["properties"]["question_number"]


def test_factory_builds_anthropic_with_default_model(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    provider = build_provider(Settings.from_env())
    assert isinstance(provider, AnthropicProvider)
    assert provider.model == "claude-opus-5-5"


async def test_verify_lists_one_model_without_spending_tokens():
    calls = []

    async def list_models(**params):
        calls.append(params)

    client = SimpleNamespace(models=SimpleNamespace(list=list_models))
    await AnthropicProvider("claude-opus-5-5", client=client).verify()
    assert calls == [{"limit": 1}]


async def test_health_reports_a_missing_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    assert await AnthropicProvider("claude-opus-5-5").health() == "missing_key"
    assert await AnthropicProvider("claude-opus-5-5", api_key="sk-ant-test").health() == "configured"
