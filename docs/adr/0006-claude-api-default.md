# ADR 0006: Claude API as the default provider; Ollama removed

- Status: accepted (supersedes [ADR 0001](0001-local-llm-default.md))
- Date: 2026-12

## Context
ADR 0001 made a local Ollama model the default so that student data never left the school's
machine. In practice no Ollama server was available: `docker-compose.yml` never started one, so the
default configuration could not grade at all. Grading quality on a 7–8B model on CPU was also the
weakest of the three providers, and keeping a provider nobody runs meant untested code.

## Decision
- Remove the Ollama provider (`OllamaProvider`, `OLLAMA_URL`, the compose volume).
- The Claude API (`LLM_PROVIDER=anthropic`, model `claude-opus-5-5`) is the default. The key comes
  from `ANTHROPIC_API_KEY`, or is pasted in the UI at runtime (kept in memory only).
- Amazon Bedrock stays as the option for institutions that already have an AWS agreement and want
  the data processed in their own AWS account and region.

## Consequences
- **Student answers now leave the host by default**: they are sent to Anthropic (or AWS with
  Bedrock). Before using it with real students, the school needs a legal basis and, where required,
  a data-processing agreement (e.g. Peru's Ley 29733 restricts cross-border transfer of personal
  data). The UI warns before a runtime key is used.
- Grading has an API cost per answer; token usage is recorded on every result.
- The stack works out of the box once a key is provided: no model server to install.
- A local model can come back later as a new provider behind the same interface (ADR 0003) if a
  school needs fully on-premises processing.
