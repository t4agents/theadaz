import { PublicClientApplication } from "@azure/msal-browser";
import { MsalProvider } from "@azure/msal-react";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { buildMsalConfig } from "./auth/msalConfig";
import { loadEnv } from "./config/env";
import "./styles.css";


async function bootstrap(): Promise<void> {
  const root = createRoot(document.getElementById("root")!);
  try {
    const env = loadEnv();
    const msal = new PublicClientApplication(buildMsalConfig(env));
    await msal.initialize();
    root.render(
      <StrictMode>
        <MsalProvider instance={msal}>
          <App env={env} />
        </MsalProvider>
      </StrictMode>,
    );
  } catch (error) {
    root.render(
      <main className="signin">
        <h1>Configuration error</h1>
        <p>{error instanceof Error ? error.message : String(error)}</p>
      </main>,
    );
  }
}

void bootstrap();
