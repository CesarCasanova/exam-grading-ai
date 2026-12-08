"""PostgreSQL repository (asyncpg).

Tables:
- exams: reference solution and its extracted structure. Deleting an exam only sets
  `deleted_at`, so past grading results stay readable.
- grading_jobs: one row per grading run (status, progress, errors).
- student_results: one row per graded student. Score, percentage, review flag and model are
  columns so they can be queried directly; the full result (per-question feedback) is JSONB.

The schema is created on startup (CREATE ... IF NOT EXISTS). Fine for one API instance; use a
migration tool (Alembic, sqitch) before running several instances or changing columns.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from datetime import UTC, datetime

import asyncpg

from ..schemas import (
    ExamOverview,
    ExamResults,
    ExtractedExam,
    GradedStudent,
    GradingJob,
    JobStatus,
    JobSummary,
    StudentExamResult,
)
from .repository import INTERRUPTED, Exam, build_exam_results

SCHEMA = """
CREATE TABLE IF NOT EXISTS exams (
    exam_id         TEXT PRIMARY KEY,
    filename        TEXT NOT NULL,
    structure       JSONB NOT NULL,
    questions_count INTEGER NOT NULL,
    total_points    DOUBLE PRECISION NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL,
    deleted_at      TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS grading_jobs (
    job_id      TEXT PRIMARY KEY,
    exam_id     TEXT NOT NULL REFERENCES exams (exam_id),
    status      TEXT NOT NULL,
    total       INTEGER NOT NULL,
    done        INTEGER NOT NULL,
    errors      JSONB NOT NULL DEFAULT '[]',
    created_at  TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS grading_jobs_created_idx ON grading_jobs (created_at DESC);
CREATE INDEX IF NOT EXISTS grading_jobs_exam_idx ON grading_jobs (exam_id);

CREATE TABLE IF NOT EXISTS student_results (
    job_id       TEXT NOT NULL REFERENCES grading_jobs (job_id) ON DELETE CASCADE,
    position     INTEGER NOT NULL,
    student_name TEXT NOT NULL,
    total_score  DOUBLE PRECISION NOT NULL,
    max_score    DOUBLE PRECISION NOT NULL,
    percentage   DOUBLE PRECISION NOT NULL,
    needs_review BOOLEAN NOT NULL,
    llm_provider TEXT NOT NULL,
    llm_model    TEXT NOT NULL,
    result       JSONB NOT NULL,
    PRIMARY KEY (job_id, position)
);
CREATE INDEX IF NOT EXISTS student_results_student_idx ON student_results (student_name);
"""


async def _init_connection(conn: asyncpg.Connection) -> None:
    await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")


class PostgresRepository:
    def __init__(self, dsn: str, min_size: int = 1, max_size: int = 5) -> None:
        self._dsn = dsn
        self._min_size, self._max_size = min_size, max_size
        self._pool: asyncpg.Pool | None = None
        # Students of one job finish concurrently and each triggers save_job with the same (mutating)
        # job object. Serializing the writes means each one stores the latest state, never an older one.
        self._save_lock = asyncio.Lock()

    @property
    def pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise RuntimeError("PostgresRepository.open() was not called")
        return self._pool

    async def open(self) -> None:
        self._pool = await asyncpg.create_pool(
            self._dsn, min_size=self._min_size, max_size=self._max_size, init=_init_connection
        )
        async with self.pool.acquire() as conn:
            await conn.execute(SCHEMA)
            # Grading runs inside this process: a job still pending/running at startup was cut
            # short by a restart and will never finish. Single-instance assumption (ADR 0005).
            await conn.execute(
                """
                UPDATE grading_jobs
                SET status = $1, finished_at = now(), errors = errors || to_jsonb($2::text)
                WHERE status IN ('pending', 'running')
                """,
                JobStatus.failed.value,
                INTERRUPTED,
            )

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    # ---------- exams ----------

    async def save_exam(self, filename: str, structure: ExtractedExam) -> Exam:
        exam = Exam(exam_id=uuid.uuid4().hex, filename=filename, structure=structure)
        await self.pool.execute(
            """
            INSERT INTO exams (exam_id, filename, structure, questions_count, total_points, created_at)
            VALUES ($1, $2, $3, $4, $5, $6)
            """,
            exam.exam_id,
            filename,
            structure.model_dump(mode="json"),
            len(structure.questions),
            structure.total_points,
            exam.created_at,
        )
        return exam

    async def get_exam(self, exam_id: str) -> Exam | None:
        row = await self.pool.fetchrow(
            "SELECT exam_id, filename, structure, created_at FROM exams WHERE exam_id = $1 AND deleted_at IS NULL",
            exam_id,
        )
        if row is None:
            return None
        return Exam(
            exam_id=row["exam_id"],
            filename=row["filename"],
            structure=ExtractedExam.model_validate(row["structure"]),
            created_at=row["created_at"],
        )

    async def delete_exam(self, exam_id: str) -> bool:
        status = await self.pool.execute(
            "UPDATE exams SET deleted_at = $2 WHERE exam_id = $1 AND deleted_at IS NULL",
            exam_id,
            datetime.now(UTC),
        )
        return status.endswith(" 1")

    async def list_exams(self, limit: int = 20) -> list[ExamOverview]:
        rows = await self.pool.fetch(
            """
            SELECT e.exam_id, e.filename, e.questions_count AS questions_detected, e.total_points,
                   e.created_at, count(DISTINCT r.student_name) AS students_graded, max(j.created_at) AS last_graded_at
            FROM exams e
            LEFT JOIN grading_jobs j ON j.exam_id = e.exam_id
            LEFT JOIN student_results r ON r.job_id = j.job_id
            WHERE e.deleted_at IS NULL
            GROUP BY e.exam_id
            ORDER BY coalesce(max(j.created_at), e.created_at) DESC
            LIMIT $1
            """,
            limit,
        )
        return [ExamOverview.model_validate(dict(row)) for row in rows]

    async def exam_results(self, exam_id: str) -> ExamResults | None:
        """All students graded with this exam (deleted exams included: results stay readable)."""
        async with self.pool.acquire() as conn:
            filename = await conn.fetchval("SELECT filename FROM exams WHERE exam_id = $1", exam_id)
            if filename is None:
                return None
            rows = await conn.fetch(
                """
                SELECT r.result, r.job_id, j.created_at AS graded_at
                FROM student_results r JOIN grading_jobs j USING (job_id)
                WHERE j.exam_id = $1
                """,
                exam_id,
            )
        graded = [GradedStudent(**row["result"], job_id=row["job_id"], graded_at=row["graded_at"]) for row in rows]
        return build_exam_results(exam_id, filename, graded, latest_only=False)

    # ---------- jobs ----------

    async def save_job(self, job: GradingJob) -> None:
        # Called after every graded student: upsert the job and rewrite its results in one
        # transaction (a batch is at most MAX_FILES_PER_BATCH rows).
        async with self._save_lock, self.pool.acquire() as conn, conn.transaction():
            await conn.execute(
                """
                INSERT INTO grading_jobs (job_id, exam_id, status, total, done, errors, created_at, finished_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (job_id) DO UPDATE SET
                    status = EXCLUDED.status, total = EXCLUDED.total, done = EXCLUDED.done,
                    errors = EXCLUDED.errors, finished_at = EXCLUDED.finished_at
                """,
                job.job_id,
                job.exam_id,
                job.status.value,
                job.total,
                job.done,
                job.errors,
                job.created_at,
                job.finished_at,
            )
            await conn.execute("DELETE FROM student_results WHERE job_id = $1", job.job_id)
            if job.results:
                await conn.executemany(
                    """
                    INSERT INTO student_results (job_id, position, student_name, total_score, max_score,
                        percentage, needs_review, llm_provider, llm_model, result)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    """,
                    [
                        (
                            job.job_id,
                            position,
                            r.student_name,
                            r.total_score,
                            r.max_score,
                            r.percentage,
                            r.needs_review,
                            r.usage.provider,
                            r.usage.model,
                            r.model_dump(mode="json"),
                        )
                        for position, r in enumerate(job.results)
                    ],
                )

    async def get_job(self, job_id: str) -> GradingJob | None:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT * FROM grading_jobs WHERE job_id = $1", job_id)
            if row is None:
                return None
            results = await conn.fetch("SELECT result FROM student_results WHERE job_id = $1 ORDER BY position", job_id)
        return GradingJob(
            job_id=row["job_id"],
            exam_id=row["exam_id"],
            status=JobStatus(row["status"]),
            total=row["total"],
            done=row["done"],
            results=[StudentExamResult.model_validate(r["result"]) for r in results],
            errors=row["errors"],
            created_at=row["created_at"],
            finished_at=row["finished_at"],
        )

    async def list_jobs(self, limit: int = 20) -> list[JobSummary]:
        rows = await self.pool.fetch(
            """
            SELECT j.job_id, j.exam_id, e.filename AS exam_filename, j.status, j.total, j.done,
                   count(r.position) AS students,
                   round(avg(r.percentage)::numeric, 2)::float AS average_percentage,
                   count(*) FILTER (WHERE r.needs_review) AS needs_review,
                   jsonb_array_length(j.errors) AS errors,
                   j.created_at, j.finished_at
            FROM grading_jobs j
            JOIN exams e ON e.exam_id = j.exam_id
            LEFT JOIN student_results r ON r.job_id = j.job_id
            GROUP BY j.job_id, e.filename
            ORDER BY j.created_at DESC
            LIMIT $1
            """,
            limit,
        )
        return [JobSummary.model_validate(dict(row)) for row in rows]
