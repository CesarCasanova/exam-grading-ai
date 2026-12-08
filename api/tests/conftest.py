from __future__ import annotations

import io

import pytest
from docx import Document

from app.config import Settings
from app.grading import prompts
from app.llm.fake import FakeProvider

SOLUTION_STRUCTURE = {
    "questions": [
        {
            "question_number": 1,
            "question_type": "true_false",
            "question_text": "La fotosíntesis ocurre en las mitocondrias.",
            "points": 2,
            "answer": "F",
        },
        {
            "question_number": 2,
            "question_type": "short_answer",
            "question_text": "¿Qué gas liberan las plantas en la fotosíntesis?",
            "points": 4,
            "answer": "Oxígeno",
        },
        {
            "question_number": 3,
            "question_type": "short_answer",
            "question_text": "Explica la función de la clorofila.",
            "points": 4,
            "answer": "Absorbe la luz para la fotosíntesis",
        },
    ],
    "total_points": 99,  # deliberately wrong: the grader must recompute it
}


def scripted_handler(answers: dict[int, str], grades: dict[int, dict] | None = None):
    """Route fake LLM responses by which prompt is being used."""
    grades = grades or {}

    def handler(system: str, user: str, schema: dict):
        if system == prompts.STRUCTURE_SYSTEM:
            return SOLUTION_STRUCTURE
        if system == prompts.ANSWERS_SYSTEM:
            return {"answers": [{"question_number": n, "answer": a} for n, a in answers.items()]}
        if system == prompts.GRADE_SYSTEM:
            number = int(user.split("Pregunta ", 1)[1].split(" ", 1)[0])
            return grades.get(number, {"score": 3, "feedback": "Bien.", "confidence": 0.9})
        if system == prompts.FEEDBACK_SYSTEM:
            return {"feedback": "Buen trabajo general."}
        raise AssertionError("unexpected prompt")

    return handler


@pytest.fixture
def settings() -> Settings:
    return Settings(llm_provider="fake", cors_origins=["http://localhost:3000"], max_upload_mb=1)


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider(scripted_handler({1: "Falso", 2: "Oxígeno", 3: "Capta la luz solar"}))


def make_docx(text: str) -> bytes:
    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
