"""Persistence boundary. Nothing else in the app touches storage directly.

- `InMemoryRepository`: tests and quick local runs (state is lost on restart).
- `PostgresRepository` (storage/postgres.py): used when DATABASE_URL is set.
See docs/adr/0004-async-jobs-and-state.md and docs/adr/0005-postgres-storage.md.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol

from ..schemas import ExamOverview, ExamResults, ExtractedExam, GradedStudent, GradingJob, JobStatus, JobSummary

INTERRUPTED = "Interrumpido: la API se reinició antes de terminar"


@dataclass
class Exam:
    exam_id: str
    filename: str
    structure: ExtractedExam
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class Repository(Protocol):
    async def open(self) -> None: ...
    async def close(self) -> None: ...
    async def save_exam(self, filename: str, structure: ExtractedExam) -> Exam: ...
    async def get_exam(self, exam_id: str) -> Exam | None: ...
    async def delete_exam(self, exam_id: str) -> bool: ...
    async def list_exams(self, limit: int = 20) -> list[ExamOverview]: ...
    async def exam_results(self, exam_id: str) -> ExamResults | None: ...
    async def save_job(self, job: GradingJob) -> None: ...
    async def get_job(self, job_id: str) -> GradingJob | None: ...
    async def list_jobs(self, limit: int = 20) -> list[JobSummary]: ...


def summarize(job: GradingJob, exam_filename: str) -> JobSummary:
    results = job.results
    return JobSummary(
        job_id=job.job_id,
        exam_id=job.exam_id,
        exam_filename=exam_filename,
        status=job.status,
        total=job.total,
        done=job.done,
        students=len(results),
        average_percentage=round(sum(r.percentage for r in results) / len(results), 2) if results else None,
        needs_review=sum(r.needs_review for r in results),
        errors=len(job.errors),
        created_at=job.created_at,
        finished_at=job.finished_at,
    )


def build_exam_results(
    exam_id: str, filename: str, graded: list[GradedStudent], latest_only: bool = True
) -> ExamResults:
    """Order students by name; with latest_only keep each student's most recent grading.

    Students are matched by file name, the only identity the app has: re-uploading the same file
    later (e.g. a corrected scan) replaces the earlier grade in this view; both stay stored.
    """
    graded = sorted(graded, key=lambda g: g.graded_at, reverse=True)
    if latest_only:
        latest: dict[str, GradedStudent] = {}
        for g in graded:
            latest.setdefault(g.student_name, g)
        kept = list(latest.values())
    else:
        kept = graded
    kept.sort(key=lambda g: (g.student_name.lower(), -g.graded_at.timestamp()))
    return ExamResults(exam_id=exam_id, filename=filename, students=kept, superseded=len(graded) - len(kept))


class InMemoryRepository:
    def __init__(self) -> None:
        self._exams: dict[str, Exam] = {}
        self._filenames: dict[str, str] = {}  # kept after delete so history still shows the exam
        self._jobs: dict[str, GradingJob] = {}
        self._lock = asyncio.Lock()

    async def open(self) -> None:
        pass

    async def close(self) -> None:
        pass

    async def save_exam(self, filename: str, structure: ExtractedExam) -> Exam:
        exam = Exam(exam_id=uuid.uuid4().hex, filename=filename, structure=structure)
        async with self._lock:
            self._exams[exam.exam_id] = exam
            self._filenames[exam.exam_id] = filename
        return exam

    async def get_exam(self, exam_id: str) -> Exam | None:
        return self._exams.get(exam_id)

    async def delete_exam(self, exam_id: str) -> bool:
        async with self._lock:
            return self._exams.pop(exam_id, None) is not None

    async def list_exams(self, limit: int = 20) -> list[ExamOverview]:
        overviews = []
        for exam in self._exams.values():
            jobs = [j for j in self._jobs.values() if j.exam_id == exam.exam_id]
            overviews.append(
                ExamOverview(
                    exam_id=exam.exam_id,
                    filename=exam.filename,
                    questions_detected=len(exam.structure.questions),
                    total_points=exam.structure.total_points,
                    created_at=exam.created_at,
                    students_graded=len({r.student_name for j in jobs for r in j.results}),
                    last_graded_at=max((j.created_at for j in jobs), default=None),
                )
            )
        # Most recently used first: the exam a teacher is working through stays on top.
        overviews.sort(key=lambda o: o.last_graded_at or o.created_at, reverse=True)
        return overviews[:limit]

    async def exam_results(self, exam_id: str) -> ExamResults | None:
        if exam_id not in self._filenames:
            return None
        graded = [
            GradedStudent(**r.model_dump(), job_id=j.job_id, graded_at=j.created_at)
            for j in self._jobs.values()
            if j.exam_id == exam_id
            for r in j.results
        ]
        return build_exam_results(exam_id, self._filenames[exam_id], graded, latest_only=False)

    async def save_job(self, job: GradingJob) -> None:
        async with self._lock:
            # Store a copy, like a database would: later mutations need another save_job.
            self._jobs[job.job_id] = job.model_copy(deep=True)

    async def get_job(self, job_id: str) -> GradingJob | None:
        job = self._jobs.get(job_id)
        return job.model_copy(deep=True) if job else None

    async def list_jobs(self, limit: int = 20) -> list[JobSummary]:
        jobs = sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)[:limit]
        return [summarize(j, self._filenames.get(j.exam_id, "")) for j in jobs]


__all__ = ["INTERRUPTED", "Exam", "InMemoryRepository", "JobStatus", "Repository", "summarize"]
