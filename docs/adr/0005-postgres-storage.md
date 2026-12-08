# ADR 0005: Postgres for exams and grading results

- Status: accepted
- Date: 2026-12

## Context
The in-memory repository (ADR 0004) lost every exam and grade on restart, and there was no way to
look at a past grading run. Teachers need the results after the browser tab is closed.

## Decision
- `PostgresRepository` (asyncpg, no ORM) implements the existing `Repository` protocol; it is used
  when `DATABASE_URL` is set, otherwise the in-memory repository stays (tests, quick runs).
- Tables: `exams` (solution structure as JSONB), `grading_jobs` (status, progress, errors) and
  `student_results`: one row per student with score, percentage, review flag and LLM provider/model
  as columns for direct SQL, plus the full result (per-question feedback) as JSONB.
- Deleting an exam is a soft delete (`deleted_at`): past results stay readable.
- `save_job` runs after each graded student; it upserts the job and rewrites its results in one
  transaction, serialized per process so concurrent finishes never store an older state.
- Startup creates the schema (`IF NOT EXISTS`) and marks jobs left `pending`/`running` by a restart
  as `failed`, since grading runs inside the API process.
- `GET /v2/jobs` lists past runs; the UI can reopen any of them.

## Consequences
- Single API instance assumed: the startup cleanup and the in-process save lock would be wrong with
  several instances. Moving to queue workers (ADR 0004 production path) needs a job lease instead.
- No migration tool yet: adding or changing columns needs Alembic (or similar) first.
- The database now holds students' personal data at rest: not exposed on a host port; backups and
  retention are the operator's responsibility.
