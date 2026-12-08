# ADR 0002: Schema-constrained output, validation retries, and rules before LLMs

- Status: accepted
- Date: 2026-11

## Context
v1 asked the model for JSON in the prompt and called `json.loads` on the raw text. Any extra prose,
markdown fence or missing field crashed the request, and a crashed grade was silently stored as 0.

## Decision
1. Every LLM call declares a Pydantic output model. Providers request schema-constrained decoding
   (Ollama `format=<json schema>`, Bedrock Converse forced tool use with the schema as input).
2. The response is validated; on failure the validation error is sent back to the model, up to
   `LLM_MAX_RETRIES`. After that the question is marked `graded_by="none"` and sent to review,
   never silently zeroed.
3. True/false questions and empty answers are graded deterministically, without an LLM call.
4. Totals are recomputed from per-question points; the model's arithmetic is never trusted.

## Consequences
- No parsing code for free text; contract changes are type-checked.
- Fewer LLM calls (cheaper, faster) and a smaller injection surface.
- Retries add latency on weak models; `Usage.llm_calls` makes that visible per result.
