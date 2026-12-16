# Foundry hosted agent image. Build from the repo root:
#   az acr build -r $ACR -t insurer-agent:1 -f deploy/docker/agent.Dockerfile .
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONNOUSERSITE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
# The agent runtime libraries are pre-releases, hence --pre.
RUN pip install --pre ".[agent]" && useradd --create-home --uid 10001 agent
USER 10001

# Hosted agents are probed and invoked on 8088 (Responses protocol).
EXPOSE 8088
CMD ["python", "-m", "insurer_ai.foundry"]
