import pytest

from app.llm.base import LLMOutputError
from app.llm.fake import FakeProvider
from app.schemas import QuestionGrade


async def test_valid_output_parsed_on_first_attempt():
    provider = FakeProvider(lambda *_: {"score": 2, "feedback": "ok", "confidence": 0.8})
    gen = await provider.generate("sys", "user", QuestionGrade)
    assert gen.value.score == 2
    assert gen.attempts == 1


async def test_retries_with_validation_error_fed_back():
    responses = iter(["not json", '```json\n{"score": 1, "feedback": "ok", "confidence": 0.7}\n```'])
    provider = FakeProvider(lambda *_: next(responses), max_retries=2)
    gen = await provider.generate("sys", "user", QuestionGrade)
    assert gen.attempts == 2
    assert "did not match the required JSON schema" in provider.calls[1][1]


async def test_gives_up_after_max_retries():
    provider = FakeProvider(lambda *_: {"score": -5, "feedback": "x", "confidence": 2}, max_retries=1)
    with pytest.raises(LLMOutputError):
        await provider.generate("sys", "user", QuestionGrade)
    assert len(provider.calls) == 2
