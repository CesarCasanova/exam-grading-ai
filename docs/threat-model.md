# Threat model

Scope: the grading API, the LLM pipeline and the teacher UI. Method: STRIDE on the data flow, plus
the OWASP Top 10 for LLM Applications (2025) for the model-specific risks.

## Data flow and trust boundaries

```mermaid
flowchart LR
    S[Student<br/>untrusted author] -. writes .-> F[Exam file]
    Tch[Teacher] -->|uploads| F
    F -->|TB1: upload| API[API]
    API -->|TB2: prompt| LLM[LLM]
    LLM -->|TB3: output| API
    API --> UI[Teacher UI / PDF]
```

The key insight: the **teacher uploads the file but the student authored it**. Content crossing TB1
is untrusted even though the uploader is trusted.

## Threats

| # | Threat | OWASP LLM | Mitigation | Residual risk |
|---|---|---|---|---|
| T1 | Student embeds instructions to inflate the grade | LLM01 Prompt injection | Nonce spotlighting, data-not-instructions system rule, per-question isolation, heuristic detector → human review. | Novel phrasings can evade the detector; isolation and review limit impact to one question. |
| T2 | Student forges the delimiter or a JSON result | LLM01 | Delimiters carry a random nonce; `<` `>` neutralised; output only accepted via schema. | Low |
| T3 | Hidden payload with zero-width / bidi characters | LLM01 | NFKC normalisation, invisible characters stripped and flagged. | Low |
| T4 | Model returns out-of-range or malformed grades | LLM05 Improper output handling | Pydantic validation, retries, clamping to max, `graded_by="none"` + review on failure. | Low |
| T5 | Over-reliance: teacher accepts wrong grades | LLM09 Misinformation | Confidence per question, `needs_review` with reasons, feedback shows covered/missed points. | Medium: depends on teacher behaviour. |
| T6 | Student personal data sent to a third party | LLM02 Sensitive information disclosure | Only the text extracted from the exams is sent (it can include the student's name), never the files; files are never written to disk. Bedrock keeps processing in the school's AWS account. | **Medium**: answers go to Anthropic (or AWS) by default (ADR 0006); needs a legal basis / DPA before use with real students. |
| T7 | Malicious file (polyglot, zip bomb) | – (Tampering) | Extension + magic-byte checks, size limit, encrypted PDFs rejected, in-memory parsing. | Medium: parser CVEs; keep pypdf/python-docx patched (Dependabot). |
| T8 | Resource exhaustion (huge batches, long prompts) | LLM10 Unbounded consumption | Files-per-batch and MB limits, bounded concurrency, timeouts. | Medium: no auth/rate limit yet. |
| T9 | Cross-site requests from other origins | – (Spoofing) | CORS allow-list, no credentials. | **No authentication yet**: deploy only on a trusted network until auth is added. |
| T10 | Prompt/model changes silently degrade grading | – | Versioned prompts (`PROMPT_VERSION`, reported by `/health`). | Medium: no automated quality gate yet; check a sample of grades after changing the prompt or model. |

## Known gaps (tracked)
- Authentication and per-teacher authorisation (planned: OIDC via Cognito or Keycloak).
- Rate limiting per client.
- Audit log of grade overrides made during human review.
