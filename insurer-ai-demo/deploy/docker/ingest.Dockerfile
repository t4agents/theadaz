# Build context: repository root.  az acr build -f deploy/docker/ingest.Dockerfile .
# Runs once per execution as a Container Apps Job, then exits.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install .
COPY scripts ./scripts
COPY data ./data

RUN useradd --create-home --uid 10001 app
USER app

CMD ["python", "scripts/ingest.py"]
