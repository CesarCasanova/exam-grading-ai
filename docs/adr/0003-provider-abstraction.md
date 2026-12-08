# ADR 0003: A thin provider abstraction instead of a framework

- Status: accepted
- Date: 2026-11

## Context
We need to switch between providers (the Claude API and Bedrock today) and compare models on the same exams. Options: LangChain /
LiteLLM, or a small interface of our own.

## Decision
A ~60-line `LLMProvider` base class with one method to implement (`_complete`) and shared
validation, retries and usage accounting. A `FakeProvider` implements the same interface for tests.

## Consequences
- The pipeline depends on one method; adding a provider (OpenAI, Azure, vLLM) is one file.
- Tests run offline and deterministically in CI.
- We give up framework features we do not need here (chains, memory, agents). If the app grows into
  tool use or RAG, revisit (see the Strands-based secure-sdlc project for that case).
