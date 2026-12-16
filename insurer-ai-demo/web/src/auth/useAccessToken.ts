import { InteractionRequiredAuthError } from "@azure/msal-browser";
import { useMsal } from "@azure/msal-react";
import { useCallback } from "react";

import type { AppEnv } from "../config/env";

/** Returns a function that yields a valid API access token, re-authenticating when needed. */
export function useAccessToken(env: AppEnv): () => Promise<string> {
  const { instance, accounts } = useMsal();

  return useCallback(async () => {
    const account = accounts[0];
    if (!account) throw new Error("Not signed in");
    const request = { scopes: [env.apiScope], account };
    try {
      const result = await instance.acquireTokenSilent(request);
      return result.accessToken;
    } catch (error) {
      if (error instanceof InteractionRequiredAuthError) {
        await instance.acquireTokenRedirect(request); // navigates away
      }
      throw error;
    }
  }, [instance, accounts, env.apiScope]);
}
