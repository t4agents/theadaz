# Frontend BFF: GitHub push-to-deploy

The BFF is an independent FastAPI codebase in `services/bff`; it does not import or package
`src/insurer_ai`. GitHub Actions tests the BFF and deploys its source to an existing Linux Azure App
Service running the managed Python runtime. Azure's Oryx build installs the BFF's
`requirements.txt`; no Docker image or container registry is used for the BFF.

The BFF validates Entra access tokens issued for the API, allows browser requests only from the
configured Static Web App origin(s), and exposes `/healthz` and `/chat`. Authenticated `/chat`
requests return a fixed mock answer while the frontend-to-BFF path is validated. The agent will be
connected in the next phase.

## Azure prerequisites

Create a Linux Azure App Service using the Python 3.12 runtime. Set its startup command to
`python -m uvicorn main:create_app --factory --host 0.0.0.0 --port 8000`. The workflow enables
Oryx source builds and also supplies the startup command during deployment.

Configure a GitHub OIDC federated credential for the repository's `main` branch and grant its
identity the **Website Contributor** role on the App Service.

## GitHub repository variables

Add these under **Settings → Secrets and variables → Actions → Variables**:

| Variable | Value |
|---|---|
| `AZURE_CLIENT_ID` | Client ID for the GitHub OIDC deployment identity |
| `AZURE_TENANT_ID` | Azure tenant ID |
| `AZURE_SUBSCRIPTION_ID` | Subscription containing the deployment resources |
| `AZURE_RESOURCE_GROUP` | Resource group containing the App Service |
| `AZURE_BFF_APP_SERVICE_NAME` | Existing BFF App Service name |
| `ENTRA_TENANT_ID` | Tenant ID for the frontend users |
| `ENTRA_API_CLIENT_ID` | Client ID of the API app registration that exposes `access_as_user` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated HTTPS frontend origins, without trailing slashes |
| `VITE_API_BASE_URL` | HTTPS URL of the BFF App Service, without a trailing slash |

`VITE_API_BASE_URL` is used by the Static Web Apps workflow when building the frontend. The BFF
workflow runs independently and does not redeploy the frontend.

After creating the App Service and setting the variables, push a change to `services/bff/` or run
**Deploy BFF to Azure App Service** manually from the Actions tab. Confirm the deployment at
`https://<BFF-host>/healthz`, then sign in through the Static Web App and send a chat message to
confirm the mock response. The BFF remains authenticated; the mock does not bypass Entra validation.
