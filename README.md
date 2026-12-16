# Insurer AI demo

Permission-aware RAG + multi-agent assistant on Azure OpenAI and Azure AI Search, with an MCP server,
guardrails, and an automated evaluation/regression suite.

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
```

## Run

```bash
python scripts/chat.py demo-user                 # CLI as a public user
python scripts/chat.py demo-user underwriters    # CLI as an underwriter (sees internal docs)
uvicorn insurer_ai.api.app:create_app --factory --reload   # REST API (see AUTH_MODE in .env)
python -m insurer_ai.mcp_server                  # MCP server (stdio; MCP_TRANSPORT=streamable-http for HTTP)
pytest -q                                        # unit tests, no Azure needed
python scripts/run_eval.py                       # eval suite against live Azure, exits 1 below thresholds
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

## Foundry hosted agent

The agent layer can run as a Microsoft Foundry hosted agent (Agent Framework, Responses protocol).

| Piece | Path |
| --- | --- |
| Agent graph (orchestrator + policy and claims specialists) | `src/insurer_ai/foundry/agents.py` |
| Identity, input and output guardrails as agent middleware | `src/insurer_ai/foundry/middleware.py` |
| Signed user entitlements (BFF signs, agent verifies) | `src/insurer_ai/foundry/entitlements.py` |
| API-side gateway (`AGENT_BACKEND=foundry`) | `src/insurer_ai/foundry/gateway.py` |
| Container image and version registration | `deploy/docker/agent.Dockerfile`, `scripts/deploy_agent.py` |
| Step-by-step deployment | `docs/deploy-foundry-agent.md` |

Install with `uv sync --extra dev --extra agent`. `AGENT_BACKEND=local` keeps the in-process
orchestrator; `scripts/chat.py` and `scripts/run_eval.py` honour the same switch.
