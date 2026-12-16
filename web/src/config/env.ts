export interface AppEnv {
  tenantId: string;
  spaClientId: string;
  apiScope: string;
  apiBaseUrl: string;
}


export function loadEnv(): AppEnv {
  return {
    tenantId: "4abfb7d7-6759-4d7f-83b0-45fdce30cdd6",
    spaClientId: "138be063-c648-4710-a118-39f15022868b",
    apiScope: "api://be02a642-eca6-408f-a208-5f7db763d0ed/access_as_user",
    apiBaseUrl: "http://localhost:8000",
  };
}
