"""Grading pipeline: extract structure -> locate answers -> grade each question -> feedback.

Design notes (see docs/adr):
- True/false questions are graded by rule: cheaper, exact, and immune to injection.
- Each open question is graded in an isolated LLM call, so an injected answer
  can only affect its own question.
- The LLM proposes; deterministic guardrails decide what needs human review.
"""

from __future__ import annotations

import asyncio
import logging

from ..llm import LLMOutputError, LLMProvider
from ..schemas import (
    ExtractedAnswers,
    ExtractedExam,
    ExtractedQuestion,
    GeneralFeedback,
    QuestionFeedback,
    QuestionGrade,
    StudentExamResult,
    Usage,
)
from . import prompts
from .security import assess_injection, parse_true_false, spotlight

logger = logging.getLogger(__name__)

LOW_CONFIDENCE = 0.5


class ExamGrader:
    def __init__(
        self,
        provider: LLMProvider,
        injection_review_threshold: float = 0.5,
        question_concurrency: int = 4,
    ) -> None:
        self.provider = provider
        self.injection_review_threshold = injection_review_threshold
        self._question_sem = asyncio.Semaphore(question_concurrency)

    # ---------- extraction ----------

    async def extract_structure(self, solution_text: str, usage: Usage | None = None) -> ExtractedExam:
        gen = await self.provider.generate(
            prompts.STRUCTURE_SYSTEM,
            prompts.STRUCTURE_USER.format(solution=spotlight(solution_text, "solution")),
            ExtractedExam,
        )
        if usage:
            usage.add(gen)
        exam = gen.value
        # Trust the per-question points over the model's arithmetic.
        exam.total_points = round(sum(q.points for q in exam.questions), 4)
        return exam

    async def extract_answers(
        self, exam: ExtractedExam, student_text: str, usage: Usage | None = None
    ) -> dict[int, str]:
        question_list = "\n".join(f"{q.question_number}. {q.question_text}" for q in exam.questions)
        gen = await self.provider.generate(
            prompts.ANSWERS_SYSTEM,
            prompts.ANSWERS_USER.format(questions=question_list, student_exam=spotlight(student_text, "student_exam")),
            ExtractedAnswers,
        )
        if usage:
            usage.add(gen)
        return {a.question_number: a.answer for a in gen.value.answers}

    # ---------- grading ----------

    async def grade_question(
        self, question: ExtractedQuestion, student_answer: str, usage: Usage | None = None
    ) -> QuestionFeedback:
        base = {
            "question_number": question.question_number,
            "question_type": question.question_type,
            "question_text": question.question_text,
            "student_answer": student_answer,
            "max_score": question.points,
        }

        if not student_answer.strip():
            return QuestionFeedback(
                **base,
                score=0.0,
                feedback="Pregunta sin responder.",
                graded_by="rule",
                key_points_missed=[question.answer] if question.question_type != "true_false" else [],
            )

        if question.question_type == "true_false":
            return self._grade_true_false(question, student_answer, base)

        injection = assess_injection(student_answer)
        async with self._question_sem:
            try:
                gen = await self.provider.generate(
                    prompts.GRADE_SYSTEM,
                    prompts.GRADE_USER.format(
                        number=question.question_number,
                        max_points=question.points,
                        question=question.question_text,
                        expected=question.answer,
                        student_answer=spotlight(student_answer, "student_answer"),
                    ),
                    QuestionGrade,
                )
            except LLMOutputError as exc:
                logger.error("grade_failed", extra={"question": question.question_number})
                return QuestionFeedback(
                    **base,
                    score=0.0,
                    confidence=0.0,
                    graded_by="none",
                    feedback="No se pudo calificar automáticamente.",
                    review_reasons=[f"llm_output_error: {exc.__class__.__name__}"],
                )
        if usage:
            usage.add(gen)
        grade = gen.value

        reasons: list[str] = []
        score = grade.score
        if score > question.points:
            reasons.append(f"score_clamped: model gave {score} > max {question.points}")
            score = question.points
        if grade.confidence < LOW_CONFIDENCE:
            reasons.append(f"low_confidence: {grade.confidence:.2f}")
        if injection.score >= self.injection_review_threshold:
            reasons.append(f"possible_prompt_injection: {','.join(injection.signals)}")

        return QuestionFeedback(
            **base,
            score=round(score, 2),
            feedback=grade.feedback,
            key_points_covered=grade.key_points_covered,
            key_points_missed=grade.key_points_missed,
            confidence=grade.confidence,
            graded_by="llm",
            review_reasons=reasons,
        )

    @staticmethod
    def _grade_true_false(question: ExtractedQuestion, answer: str, base: dict) -> QuestionFeedback:
        expected = parse_true_false(question.answer)
        given = parse_true_false(answer)
        if expected is None or given is None:
            return QuestionFeedback(
                **base,
                score=0.0,
                confidence=0.0,
                graded_by="rule",
                feedback="Respuesta no interpretable como Verdadero/Falso.",
                review_reasons=["unparseable_true_false"],
            )
        correct = expected == given
        return QuestionFeedback(
            **base,
            score=question.points if correct else 0.0,
            feedback="Correcto." if correct else f"Incorrecto. La respuesta era {question.answer}.",
            graded_by="rule",
        )

    async def grade_submission(self, exam: ExtractedExam, student_name: str, student_text: str) -> StudentExamResult:
        usage = Usage()
        answers = await self.extract_answers(exam, student_text, usage)
        questions = await asyncio.gather(
            *(self.grade_question(q, answers.get(q.question_number, ""), usage) for q in exam.questions)
        )

        total = round(sum(q.score for q in questions), 2)
        max_points = round(sum(q.points for q in exam.questions), 4)
        percentage = round(total / max_points * 100, 1) if max_points else 0.0
        reasons = [f"q{q.question_number}: {r}" for q in questions for r in q.review_reasons]

        summary = "\n".join(f"- P{q.question_number}: {q.score}/{q.max_score}. {q.feedback}" for q in questions)
        try:
            gen = await self.provider.generate(
                prompts.FEEDBACK_SYSTEM,
                prompts.FEEDBACK_USER.format(percentage=percentage, summary=summary),
                GeneralFeedback,
            )
            usage.add(gen)
            general = gen.value.feedback
        except LLMOutputError:
            general = "Revisa la retroalimentación por pregunta."

        return StudentExamResult(
            student_name=student_name,
            total_score=total,
            max_score=max_points,
            percentage=percentage,
            general_feedback=general,
            questions_feedback=list(questions),
            needs_review=bool(reasons),
            review_reasons=reasons,
            usage=usage,
        )
