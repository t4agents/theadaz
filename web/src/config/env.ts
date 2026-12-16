export interface AppEnv {
  tenantId: string;
  spaClientId: string;
  apiScope: string;
  apiBaseUrl: string;
}

function required(name: string): string {
  const value = import.meta.env[name] as string | undefined;
  if (!value) {
    throw new Error(`Missing build-time setting ${name}. See web/.env.example.`);
  }
  return value;
}

export function loadEnv(): AppEnv {
  return {
    tenantId: required("VITE_ENTRA_TENANT_ID"),
    spaClientId: required("VITE_ENTRA_SPA_CLIENT_ID"),
    apiScope: required("VITE_API_SCOPE"),
    apiBaseUrl: required("VITE_API_BASE_URL").replace(/\/+$/, ""),
  };
}
