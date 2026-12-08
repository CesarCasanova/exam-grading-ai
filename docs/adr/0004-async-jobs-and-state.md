# ADR 0004: Asynchronous grading jobs and explicit state

- Status: accepted; state now in Postgres when DATABASE_URL is set ([ADR 0005](0005-postgres-storage.md))
- Date: 2026-11

## Context
v1 graded all exams inside one HTTP request (720 s timeout per LLM call) and kept the solution in a
process-global variable: two teachers using the app at once would overwrite each other's solution.

## Decision
- A solution upload creates an `exam_id`; grading requests reference it. No global state.
- `POST /v2/exams/{id}/gradings` returns `202` with a `job_id`; a background runner grades with
  bounded concurrency and the UI polls `GET /v2/jobs/{id}`.
- All state goes through a `Repository` protocol (in-memory today).

## Production path
| Concern | Local (today) | AWS |
|---|---|---|
| Jobs | asyncio tasks | SQS queue + ECS/Fargate or Lambda workers |
| State | in-memory repository | DynamoDB (jobs) + RDS Postgres (exams, results) |
| Files | in memory only | S3 with SSE-KMS and 30-day lifecycle |
| Model | Ollama container | Bedrock, or Ollama/vLLM on GPU instances |

## Consequences
- In-memory state is lost on restart and does not scale horizontally: acceptable for a single
  school machine, documented as a limitation.
