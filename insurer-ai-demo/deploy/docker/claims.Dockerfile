# Build context: repository root.  az acr build -f deploy/docker/claims.Dockerfile .
# Standalone stand-in for the insurer's claims system: it shares no code with the AI service.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY services/claims_mock/requirements.txt ./
RUN pip install -r requirements.txt
COPY services/claims_mock/main.py ./

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8000
CMD ["uvicorn", "main:create_app_from_env", "--factory", "--host", "0.0.0.0", "--port", "8000"]
