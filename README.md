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

## Cloud deployment

The frontend is published to Azure Static Web Apps. The frontend BFF is an independent service
deployed as source to Azure App Service from GitHub Actions; see
[BFF deployment](docs/bff-github-deploy.md) for the required GitHub variables and Azure OIDC setup.
The BFF currently returns an authenticated hard-coded response so the frontend-to-BFF path can be
validated before the separately deployed agent is integrated.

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
| BFF Entra ID token validation | `services/bff/main.py` |
| Frontend (React, MSAL) | `web/` |
| Frontend BFF (standalone service) | `services/bff/` |
| Mock claims system (separate service) | `services/claims_mock/` |
| Agent container image | `deploy/docker/agent.Dockerfile` |
| BFF deployment guide | `docs/bff-github-deploy.md` |
| Evaluation (checks, judge, runner) | `src/insurer_ai/evaluation/` |
| Wiring of concrete classes | `src/insurer_ai/bootstrap.py` |
| Eval dataset and thresholds | `evals/` |
| BFF deployment workflow | `.github/workflows/deploy-bff.yml` |

## Foundry hosted agent

The agent layer can run as a Microsoft Foundry hosted agent (Agent Framework, Responses protocol).

| Piece | Path |
| --- | --- |
| Agent graph (orchestrator + policy and claims specialists) | `src/insurer_ai/foundry/agents.py` |
| Identity, input and output guardrails as agent middleware | `src/insurer_ai/foundry/middleware.py` |
| Agent entitlement signing and verification (BFF integration pending) | `src/insurer_ai/foundry/entitlements.py` |
| Container image and version registration | `deploy/docker/agent.Dockerfile`, `scripts/deploy_agent.py` |
| Step-by-step deployment | `docs/deploy-foundry-agent.md` |

The BFF deployment is independent. Replacing its temporary chat response with the agent connection
is deferred to the next phase.
