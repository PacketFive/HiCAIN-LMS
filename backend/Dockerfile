FROM python:3.12-slim AS builder
WORKDIR /build
ENV POETRY_VERSION=2.2.1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=1 \
    PIP_NO_CACHE_DIR=1
RUN pip install "poetry==$POETRY_VERSION" poetry-plugin-export
COPY pyproject.toml poetry.lock* ./
RUN poetry install --only main --no-root

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl libpango-1.0-0 libpangocairo-1.0-0 libcairo2 && rm -rf /var/lib/apt/lists/*
RUN groupadd -r lms && useradd -r -g lms -u 1000 lms
WORKDIR /app
COPY --from=builder /build/.venv /app/.venv
COPY . .
ENV PATH="/app/.venv/bin:$PATH"
RUN mkdir -p /uploads && chown lms:lms /uploads
USER lms
EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -f http://localhost:8001/health || exit 1
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
