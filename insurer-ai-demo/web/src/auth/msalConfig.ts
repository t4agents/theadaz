import type { Configuration, RedirectRequest } from "@azure/msal-browser";

import type { AppEnv } from "../config/env";

export function buildMsalConfig(env: AppEnv): Configuration {
  return {
    auth: {
      clientId: env.spaClientId,
      authority: `https://login.microsoftonline.com/${env.tenantId}`,
      redirectUri: window.location.origin,
    },
    // sessionStorage: the token cache is dropped when the tab closes.
    cache: { cacheLocation: "sessionStorage" },
  };
}

export function buildLoginRequest(env: AppEnv): RedirectRequest {
  return { scopes: [env.apiScope] };
}
