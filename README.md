# Insurer AI demo

Permission-aware RAG + multi-agent assistant on Microsoft Foundry (Agent Service) and Azure AI Search,
with an MCP server, guardrails, tracing, and an automated evaluation/regression suite.

Two agent backends behind the same orchestrator: `AGENT_BACKEND=foundry` runs the router and specialists
as Foundry agents (function tools execute in this app, with the caller's identity from the request, never
from model arguments); `AGENT_BACKEND=local` is a self-contained tool-calling loop on Azure OpenAI, used by
unit tests and offline work.

## Flow

```
request -> InputGuard -> Router agent -> policy_agent  (search_knowledge_base -> Azure AI Search, ACL-filtered)
                                      -> claims_agent  (get_claim_status -> claims REST API)
                                      -> out_of_scope  (canned reply)
        -> OutputGuard (citations must point at retrieved chunks) -> answer + citations
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env        # fill in endpoints (leave keys empty to use `az login` / managed identity)
python scripts/ingest.py    # create the index and load data/sample_docs
# Foundry backend only: publish the router/policy/claims agents to your Foundry project
python scripts/create_agents.py --dry-run && python scripts/create_agents.py
```

## Run

```bash
python scripts/chat.py demo-user                 # CLI as a public user
python scripts/chat.py demo-user underwriters    # CLI as an underwriter (sees internal docs)
uvicorn insurer_ai.api.app:create_app --factory --reload   # REST API (see AUTH_MODE in .env)
python -m insurer_ai.mcp_server                  # MCP server (stdio; MCP_TRANSPORT=streamable-http for HTTP)
pytest -q                                        # unit tests, no Azure needed
python scripts/run_eval.py                       # eval suite against live Azure, exits 1 below thresholds
#   EVAL_JUDGE=azure_ai_evaluation uses the Azure AI Evaluation SDK (pip install -e ".[evaluation]")
```

Local-only API example (requires `AUTH_MODE=dev`; in `entra` mode the API rejects these headers):

```bash
curl -s localhost:8000/chat -H 'content-type: application/json' \
  -H 'X-User-Id: demo-user' -H 'X-User-Groups: underwriters' \
  -d '{"message": "What surcharge applies for two at-fault claims?"}'
```

Frontend: `cd web && npm install && npm run dev` (see `web/.env.example`).
Azure deployment, step by step: `docs/deploy-azure.md`.

## Where things live

| Concern | Location |
|---|---|
| Settings, Key Vault | `src/insurer_ai/config/` |
| Azure client factories | `src/insurer_ai/clients/azure.py` |
| Ingestion (load, chunk, embed, index) | `src/insurer_ai/ingestion/` |
| Index schema, hybrid search, ACL filter | `src/insurer_ai/retrieval/` |
| Agents, tools, prompts, orchestrator | `src/insurer_ai/agents/` |
| Foundry runner, agent blueprints | `src/insurer_ai/agents/foundry.py`, `foundry_agents.py`, `scripts/create_agents.py` |
| Tracing (Application Insights) | `src/insurer_ai/observability.py` |
| Input/output guardrails | `src/insurer_ai/guardrails/` |
| Claims REST integration | `src/insurer_ai/integrations/claims/` |
| MCP server | `src/insurer_ai/mcp_server/` |
| Entra ID token validation | `src/insurer_ai/auth/` |
| Frontend (React, MSAL) | `web/` |
| Mock claims system (separate service) | `services/claims_mock/` |
| One Dockerfile per service | `deploy/docker/` |
| Azure deployment guide | `docs/deploy-azure.md` |
| Evaluation (checks, judge, runner) | `src/insurer_ai/evaluation/` |
| Wiring of concrete classes | `src/insurer_ai/bootstrap.py` |
| Eval dataset and thresholds | `evals/` |
| CI | `.github/workflows/ci.yml` |
