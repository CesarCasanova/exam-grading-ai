"""Domain and API models.

Two families:
- `Extracted*` / `*Grade`: what the LLM must return (validated by JSON schema).
- Everything else: what the API returns. Field names of `QuestionFeedback` and
  `StudentExamResult` are kept from v1 so the frontend and PDF report keep working.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, SecretStr

# ---------- LLM output contracts ----------


class ExtractedQuestion(BaseModel):
    question_number: int = Field(ge=1)
    question_type: Literal["true_false", "short_answer", "case_study"]
    question_text: str
    points: float = Field(ge=0)
    answer: str = Field(description="Expected answer. For true_false use exactly 'V' or 'F'.")


class ExtractedExam(BaseModel):
    questions: list[ExtractedQuestion] = Field(min_length=1)
    total_points: float = Field(gt=0)


class ExtractedAnswer(BaseModel):
    question_number: int = Field(ge=1)
    answer: str = Field(description="Student answer copied verbatim; empty string if missing.")


class ExtractedAnswers(BaseModel):
    answers: list[ExtractedAnswer]


class QuestionGrade(BaseModel):
    score: float = Field(ge=0)
    feedback: str
    key_points_covered: list[str] = Field(default_factory=list)
    key_points_missed: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1, description="How sure the grader is about the score.")


class GeneralFeedback(BaseModel):
    feedback: str


# ---------- API models ----------


class Usage(BaseModel):
    provider: str = ""
    model: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    llm_calls: int = 0
    latency_ms: float = 0.0

    def add(self, generation) -> None:
        self.provider, self.model = generation.provider, generation.model
        self.input_tokens += generation.input_tokens
        self.output_tokens += generation.output_tokens
        self.llm_calls += generation.attempts
        self.latency_ms += generation.latency_ms


class QuestionFeedback(BaseModel):
    question_number: int
    question_type: str = "short_answer"
    question_text: str
    student_answer: str
    score: float
    max_score: float
    feedback: str
    key_points_covered: list[str] = Field(default_factory=list)
    key_points_missed: list[str] = Field(default_factory=list)
    confidence: float = 1.0
    graded_by: Literal["rule", "llm", "none"] = "llm"
    review_reasons: list[str] = Field(default_factory=list)


class StudentExamResult(BaseModel):
    student_name: str
    total_score: float
    max_score: float
    percentage: float
    general_feedback: str
    questions_feedback: list[QuestionFeedback]
    needs_review: bool = False
    review_reasons: list[str] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)


class ExamSummary(BaseModel):
    exam_id: str
    filename: str
    questions_detected: int
    total_points: float
    questions: list[str]
    created_at: datetime


class ExamOverview(BaseModel):
    """A stored reference solution, for picking it again without re-uploading."""

    exam_id: str
    filename: str
    questions_detected: int
    total_points: float
    created_at: datetime
    students_graded: int
    last_graded_at: datetime | None


class GradedStudent(StudentExamResult):
    """A student's result plus the grading run it came from."""

    job_id: str
    graded_at: datetime


class ExamResults(BaseModel):
    """Every student graded against one solution, across all grading runs."""

    exam_id: str
    filename: str
    students: list[GradedStudent]
    # Older gradings of a student graded again later (hidden unless all=true).
    superseded: int = 0


class JobStatus(StrEnum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class GradingJob(BaseModel):
    job_id: str
    exam_id: str
    status: JobStatus = JobStatus.pending
    total: int
    done: int = 0
    results: list[StudentExamResult] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None

    @property
    def total_students(self) -> int:  # v1 response compatibility
        return len(self.results)


class JobSummary(BaseModel):
    """One past grading run, for the history list (no per-question detail)."""

    job_id: str
    exam_id: str
    exam_filename: str
    status: JobStatus
    total: int
    done: int
    students: int
    average_percentage: float | None
    needs_review: int
    errors: int
    created_at: datetime
    finished_at: datetime | None


# ---------- Runtime LLM settings ----------

# Claude models the UI may pick when switching to the Claude API at runtime.
ClaudeModel = Literal["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"]


class AnthropicConfig(BaseModel):
    api_key: SecretStr
    model: ClaudeModel = "claude-opus-5-5"


class LLMInfo(BaseModel):
    provider: str
    model: str
    status: str
    # True while a key entered in the UI overrides the provider configured by environment.
    override: bool = False
