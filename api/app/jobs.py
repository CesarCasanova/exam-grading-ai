"""Background grading jobs.

The HTTP request returns 202 + job_id immediately; the frontend polls the job.
Grading a class of 40 exams with a local model takes minutes, far beyond any
sane HTTP timeout. Concurrency is bounded so a large batch cannot starve the
model server. For multi-instance deployments replace this with SQS + workers
(docs/adr/0004).
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import UTC, datetime

from .grading.grader import ExamGrader
from .schemas import GradingJob, JobStatus
from .storage.repository import Exam, Repository

logger = logging.getLogger(__name__)


class JobRunner:
    def __init__(self, grader: ExamGrader, repo: Repository, concurrency: int = 2) -> None:
        self.grader = grader
        self.repo = repo
        self._sem = asyncio.Semaphore(concurrency)
        self._tasks: set[asyncio.Task] = set()

    async def submit(self, exam: Exam, submissions: list[tuple[str, str]]) -> GradingJob:
        job = GradingJob(job_id=uuid.uuid4().hex, exam_id=exam.exam_id, total=len(submissions))
        await self.repo.save_job(job)
        task = asyncio.create_task(self._run(job, exam, submissions))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return job

    async def _run(self, job: GradingJob, exam: Exam, submissions: list[tuple[str, str]]) -> None:
        job.status = JobStatus.running
        await self.repo.save_job(job)

        async def grade_one(name: str, text: str) -> None:
            async with self._sem:
                try:
                    result = await self.grader.grade_submission(exam.structure, name, text)
                    job.results.append(result)
                except Exception as exc:  # one bad exam must not kill the batch
                    logger.exception("submission_failed", extra={"job": job.job_id, "student": name})
                    job.errors.append(f"{name}: {exc.__class__.__name__}: {exc}")
                finally:
                    job.done += 1
                    await self.repo.save_job(job)

        await asyncio.gather(*(grade_one(n, t) for n, t in submissions))
        job.results.sort(key=lambda r: r.student_name)
        job.status = JobStatus.completed if job.results or not job.errors else JobStatus.failed
        job.finished_at = datetime.now(UTC)
        await self.repo.save_job(job)
        logger.info(
            "job_finished",
            extra={"job": job.job_id, "status": job.status, "ok": len(job.results), "errors": len(job.errors)},
        )

    async def wait_all(self) -> None:
        """Used by tests and graceful shutdown."""
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
