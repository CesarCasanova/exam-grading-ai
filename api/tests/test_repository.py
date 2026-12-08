"""Repository contract: the same tests run against the in-memory and the Postgres repository.

Postgres tests need a disposable database: TEST_DATABASE_URL=postgresql://... (tables are dropped).
Without it they are skipped.
"""

from __future__ import annotations

import asyncio
import os

import pytest

from app.schemas import ExtractedExam, GradingJob, JobStatus, QuestionFeedback, StudentExamResult, Usage
from app.storage.repository import INTERRUPTED, InMemoryRepository

from .conftest import SOLUTION_STRUCTURE

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


async def _fresh_postgres():
    import asyncpg

    from app.storage.postgres import PostgresRepository

    conn = await asyncpg.connect(TEST_DATABASE_URL)
    await conn.execute("DROP TABLE IF EXISTS student_results, grading_jobs, exams")
    await conn.close()
    repo = PostgresRepository(TEST_DATABASE_URL)
    await repo.open()
    return repo


@pytest.fixture(params=["memory", "postgres"])
async def repo(request):
    if request.param == "memory":
        yield InMemoryRepository()
        return
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL not set")
    repo = await _fresh_postgres()
    yield repo
    await repo.close()


def structure() -> ExtractedExam:
    return ExtractedExam.model_validate(SOLUTION_STRUCTURE)


def result(name: str, pct: float, review: bool = False) -> StudentExamResult:
    return StudentExamResult(
        student_name=name,
        total_score=pct / 10,
        max_score=10,
        percentage=pct,
        general_feedback="ok",
        questions_feedback=[
            QuestionFeedback(
                question_number=1,
                question_text="¿Qué gas liberan las plantas?",
                student_answer="Oxígeno",
                score=pct / 10,
                max_score=10,
                feedback="Correcto",
                key_points_covered=["oxígeno"],
                confidence=0.9,
            )
        ],
        needs_review=review,
        review_reasons=["baja confianza"] if review else [],
        usage=Usage(provider="anthropic", model="claude-opus-5-5", input_tokens=10, output_tokens=5),
    )


async def test_exam_roundtrip_and_soft_delete(repo):
    exam = await repo.save_exam("solucion.pdf", structure())
    loaded = await repo.get_exam(exam.exam_id)
    assert loaded.filename == "solucion.pdf"
    assert loaded.structure == exam.structure

    assert await repo.delete_exam(exam.exam_id) is True
    assert await repo.get_exam(exam.exam_id) is None
    assert await repo.delete_exam(exam.exam_id) is False


async def test_job_progress_results_and_history(repo):
    exam = await repo.save_exam("solucion.pdf", structure())
    job = GradingJob(job_id="job-1", exam_id=exam.exam_id, total=2)
    await repo.save_job(job)

    job.status = JobStatus.running
    job.results.append(result("ana.pdf", 80))
    job.done = 1
    await repo.save_job(job)
    assert (await repo.get_job("job-1")).done == 1

    job.results.append(result("luis.pdf", 40, review=True))
    job.done = 2
    job.status = JobStatus.completed
    await repo.save_job(job)

    stored = await repo.get_job("job-1")
    assert stored.status == JobStatus.completed
    assert [r.student_name for r in stored.results] == ["ana.pdf", "luis.pdf"]
    assert stored.results[1].questions_feedback[0].key_points_covered == ["oxígeno"]
    assert stored.results[0].usage.model == "claude-opus-5-5"

    # History survives deleting the exam.
    await repo.delete_exam(exam.exam_id)
    [summary] = await repo.list_jobs()
    assert summary.exam_filename == "solucion.pdf"
    assert (summary.students, summary.average_percentage, summary.needs_review) == (2, 60.0, 1)
    assert await repo.get_job("missing") is None


async def test_concurrent_saves_keep_latest_state(repo):
    exam = await repo.save_exam("solucion.pdf", structure())
    job = GradingJob(job_id="job-c", exam_id=exam.exam_id, total=5)
    await repo.save_job(job)

    async def finish(i: int):
        job.results.append(result(f"s{i}.pdf", 50 + i))
        job.done += 1
        await repo.save_job(job)

    await asyncio.gather(*(finish(i) for i in range(5)))
    stored = await repo.get_job("job-c")
    assert stored.done == 5
    assert len(stored.results) == 5


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set")
async def test_postgres_marks_interrupted_jobs_failed_on_startup():
    from app.storage.postgres import PostgresRepository

    repo = await _fresh_postgres()
    exam = await repo.save_exam("solucion.pdf", structure())
    await repo.save_job(GradingJob(job_id="job-x", exam_id=exam.exam_id, total=3, status=JobStatus.running))
    await repo.close()

    restarted = PostgresRepository(TEST_DATABASE_URL)
    await restarted.open()
    job = await restarted.get_job("job-x")
    await restarted.close()
    assert job.status == JobStatus.failed
    assert job.errors == [INTERRUPTED]
    assert job.finished_at is not None


async def test_list_exams_most_recently_used_first(repo):
    old = await repo.save_exam("parcial1.pdf", structure())
    new = await repo.save_exam("parcial2.pdf", structure())
    gone = await repo.save_exam("borrado.pdf", structure())
    await repo.delete_exam(gone.exam_id)

    # Grading the older exam again moves it to the top.
    job = GradingJob(job_id="job-old", exam_id=old.exam_id, total=2, done=2, status=JobStatus.completed)
    job.results += [result("ana.pdf", 80), result("luis.pdf", 60)]
    await repo.save_job(job)

    exams = await repo.list_exams()
    assert [e.filename for e in exams] == ["parcial1.pdf", "parcial2.pdf"]
    assert exams[0].students_graded == 2 and exams[0].last_graded_at is not None
    assert exams[0].questions_detected == 3
    assert exams[1].exam_id == new.exam_id
    assert (exams[1].students_graded, exams[1].last_graded_at) == (0, None)


async def test_exam_results_across_runs(repo):
    from datetime import UTC, datetime, timedelta

    from app.storage.repository import build_exam_results

    exam = await repo.save_exam("parcial.pdf", structure())
    other = await repo.save_exam("otro.pdf", structure())
    first = datetime(2026, 12, 1, tzinfo=UTC)

    batch1 = GradingJob(job_id="b1", exam_id=exam.exam_id, total=2, created_at=first)
    batch1.results += [result("Luis.pdf", 40), result("ana.pdf", 70)]
    batch2 = GradingJob(job_id="b2", exam_id=exam.exam_id, total=2, created_at=first + timedelta(days=1))
    batch2.results += [result("Luis.pdf", 90), result("marta.pdf", 55)]  # Luis graded again
    unrelated = GradingJob(job_id="b3", exam_id=other.exam_id, total=1)
    unrelated.results.append(result("pedro.pdf", 10))
    for job in (batch1, batch2, unrelated):
        await repo.save_job(job)
    await repo.delete_exam(exam.exam_id)  # results stay readable after deleting the solution

    found = await repo.exam_results(exam.exam_id)
    assert found.filename == "parcial.pdf"
    assert len(found.students) == 4

    latest = build_exam_results(found.exam_id, found.filename, found.students)
    assert [(s.student_name, s.percentage, s.job_id) for s in latest.students] == [
        ("ana.pdf", 70, "b1"),
        ("Luis.pdf", 90, "b2"),
        ("marta.pdf", 55, "b2"),
    ]
    assert latest.superseded == 1
    assert latest.students[0].questions_feedback[0].feedback == "Correcto"

    assert await repo.exam_results("missing") is None
