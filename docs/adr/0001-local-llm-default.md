# ADR 0001: Local LLM (Ollama) as the default provider

- Status: superseded by [ADR 0006](0006-claude-api-default.md): the Ollama provider was removed
- Date: 2026-11

## Context
Exams contain names and answers of students, often minors. Schools rarely have a data-processing
agreement with an LLM vendor, and Peru's personal data law (Ley 29733) and similar regulations
restrict cross-border transfer of personal data.

## Decision
Default to Ollama running on the school's own machine. Offer Amazon Bedrock as an opt-in provider
for institutions that already have an AWS agreement and want higher grading quality.

## Consequences
- No data leaves the host by default; no API costs.
- Quality depends on the local model and hardware; a 7–8B model on CPU is slow (minutes per class).
  Mitigated with async jobs (ADR 0004) and bounded concurrency.
- Model choice should be checked against exams a teacher has graded before relying on it; the
  repository does not ship an evaluation set yet (see the README roadmap).
