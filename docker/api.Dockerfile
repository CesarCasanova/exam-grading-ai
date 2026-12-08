FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY api/requirements*.txt ./
# The anthropic SDK is always installed: the UI can switch to the Claude API at runtime
# with a user-supplied key. boto3 is only installed for LLM_PROVIDER=bedrock.
ARG LLM_PROVIDER=anthropic
RUN pip install --no-cache-dir -r requirements-anthropic.txt \
    && if [ -f "requirements-$LLM_PROVIDER.txt" ]; then pip install --no-cache-dir -r "requirements-$LLM_PROVIDER.txt"; fi

COPY api/app ./app

# Run as non-root
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
