export interface AppEnv {
  tenantId: string;
  spaClientId: string;
  apiScope: string;
  apiBaseUrl: string;
}

function required(name: string): string {
  const value = import.meta.env[name] as string | undefined;
  if (!value) {
    throw new Error(
      `Missing build-time setting ${name}. Configure it in the frontend deployment workflow.`,
    );
  }
  return value;
}

export function loadEnv(): AppEnv {
  const apiBaseUrl = required("VITE_API_BASE_URL");
  const parsedApiUrl = new URL(apiBaseUrl);
  if (
    parsedApiUrl.protocol !== "https:" ||
    ["localhost", "127.0.0.1", "::1"].includes(parsedApiUrl.hostname)
  ) {
    throw new Error("VITE_API_BASE_URL must be the hosted HTTPS BFF URL.");
  }

  return {
    tenantId: required("VITE_ENTRA_TENANT_ID"),
    spaClientId: required("VITE_ENTRA_SPA_CLIENT_ID"),
    apiScope: required("VITE_API_SCOPE"),
    apiBaseUrl: apiBaseUrl.replace(/\/+$/, ""),
  };
}
