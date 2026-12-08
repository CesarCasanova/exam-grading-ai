"""HTTP API. Built with an app factory so tests can inject a fake LLM provider."""

from __future__ import annotations

import logging
import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from . import documents
from .config import Settings, get_settings
from .grading.grader import ExamGrader
from .grading.prompts import PROMPT_VERSION
from .jobs import JobRunner
from .llm import LLMError, LLMProvider, build_provider
from .llm.factory import build_anthropic_provider
from .logging_config import configure_logging
from .reports.pdf import PDFReportGenerator
from .schemas import (
    AnthropicConfig,
    ExamOverview,
    ExamResults,
    ExamSummary,
    GradingJob,
    JobSummary,
    LLMInfo,
    StudentExamResult,
)
from .storage.repository import InMemoryRepository, Repository, build_exam_results

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    provider: LLMProvider | None = None,
    repo: Repository | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging()
    provider = provider or build_provider(settings)
    if repo is None:
        if settings.database_url:
            from .storage.postgres import PostgresRepository

            repo = PostgresRepository(settings.database_url)
        else:
            repo = InMemoryRepository()
    grader = ExamGrader(provider, settings.injection_review_threshold)
    runner = JobRunner(grader, repo, settings.grading_concurrency)
    pdf = PDFReportGenerator()
    max_bytes = settings.max_upload_mb * 1024 * 1024

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        await repo.open()
        try:
            yield
            await runner.wait_all()
        finally:
            await repo.close()

    app = FastAPI(
        title="AI Exam Grading API",
        version="2.0.0",
        description="Grades PDF/DOCX exams against a reference solution with a local or cloud LLM.",
        lifespan=lifespan,
    )
    app.state.runner = runner
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def request_log(request: Request, call_next):
        request_id = request.headers.get("x-request-id", uuid.uuid4().hex[:12])
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        logger.info(
            "http_request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            },
        )
        return response

    async def read_upload(file: UploadFile) -> tuple[str, str]:
        name = file.filename or "upload"
        data = await file.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"{name} exceeds {settings.max_upload_mb} MB")
        try:
            return name, documents.extract_text(name, data)
        except documents.DocumentError as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc

    # ---------- routes ----------

    async def llm_info() -> LLMInfo:
        current = grader.provider
        return LLMInfo(
            provider=current.name,
            model=current.model,
            status=await current.health(),
            override=current is not provider,
        )

    @app.get("/health")
    async def health():
        return {"status": "ok", "llm": await llm_info(), "prompt_version": PROMPT_VERSION}

    @app.put("/v2/llm/anthropic", response_model=LLMInfo)
    async def use_anthropic(config: AnthropicConfig):
        """Grade with the Claude API using a key entered in the UI.

        The key is checked with a free call, kept in memory only (lost on restart) and never
        returned or logged. DELETE goes back to the provider configured by environment.
        """
        api_key = config.api_key.get_secret_value().strip()
        if not api_key:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "API key vacía")
        try:
            candidate = build_anthropic_provider(settings, api_key, config.model)
            await candidate.verify()
        except LLMError as exc:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
        grader.provider = candidate
        logger.info("llm_provider_switched to anthropic/%s", candidate.model)
        return await llm_info()

    @app.delete("/v2/llm/anthropic", response_model=LLMInfo)
    async def reset_llm():
        """Forget the runtime key and go back to the provider configured by environment."""
        grader.provider = provider
        logger.info("llm_provider_reset to %s", provider.name)
        return await llm_info()

    @app.post("/v2/exams", response_model=ExamSummary, status_code=status.HTTP_201_CREATED)
    async def create_exam(file: UploadFile = File(...)):
        """Upload the reference solution; returns an exam_id used to grade submissions."""
        name, text = await read_upload(file)
        try:
            structure = await grader.extract_structure(text)
        except LLMError as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"LLM error: {exc}") from exc
        exam = await repo.save_exam(name, structure)
        return _summary(exam)

    @app.get("/v2/exams", response_model=list[ExamOverview])
    async def list_exams(limit: int = Query(20, ge=1, le=100)):
        """Stored solutions, most recently used first, to grade more students without re-uploading."""
        return await repo.list_exams(limit)

    @app.get("/v2/exams/{exam_id}", response_model=ExamSummary)
    async def get_exam(exam_id: str):
        exam = await repo.get_exam(exam_id)
        if not exam:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Exam not found")
        return _summary(exam)

    @app.get("/v2/exams/{exam_id}/results", response_model=ExamResults)
    async def exam_results(exam_id: str, all: bool = False):  # noqa: A002 - query parameter name
        """Every student graded with this solution, across all grading runs, sorted by name.

        By default a student graded more than once (same file name) shows only the latest grade;
        `all=true` returns every grading.
        """
        found = await repo.exam_results(exam_id)
        if found is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Exam not found")
        return build_exam_results(found.exam_id, found.filename, found.students, latest_only=not all)

    @app.delete("/v2/exams/{exam_id}", status_code=status.HTTP_204_NO_CONTENT)
    async def delete_exam(exam_id: str):
        if not await repo.delete_exam(exam_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Exam not found")

    @app.post("/v2/exams/{exam_id}/gradings", response_model=GradingJob, status_code=status.HTTP_202_ACCEPTED)
    async def grade(exam_id: str, files: list[UploadFile] = File(...)):
        """Start an async grading job. Poll GET /v2/jobs/{job_id}."""
        exam = await repo.get_exam(exam_id)
        if not exam:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Exam not found")
        if len(files) > settings.max_files_per_batch:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Max {settings.max_files_per_batch} files per batch"
            )
        submissions = [await read_upload(f) for f in files]
        return await runner.submit(exam, submissions)

    @app.get("/v2/jobs", response_model=list[JobSummary])
    async def list_jobs(limit: int = Query(20, ge=1, le=100)):
        """Past grading runs, newest first, with average score and review count."""
        return await repo.list_jobs(limit)

    @app.get("/v2/jobs/{job_id}", response_model=GradingJob)
    async def get_job(job_id: str):
        job = await repo.get_job(job_id)
        if not job:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Job not found")
        return job

    @app.post("/v2/reports")
    async def report(result: StudentExamResult):
        """Render one student's result as PDF."""
        buffer = pdf.generate_report(result.model_dump())
        stem = re.sub(r"\.(pdf|docx)$", "", result.student_name, flags=re.IGNORECASE)
        safe = "".join(c for c in stem if c.isalnum() or c in " -_").strip() or "estudiante"
        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="reporte_{safe}.pdf"'},
        )

    return app


def _summary(exam) -> ExamSummary:
    return ExamSummary(
        exam_id=exam.exam_id,
        filename=exam.filename,
        questions_detected=len(exam.structure.questions),
        total_points=exam.structure.total_points,
        questions=[q.question_text for q in exam.structure.questions],
        created_at=exam.created_at,
    )
