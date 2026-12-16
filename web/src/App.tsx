import { AuthenticatedTemplate, UnauthenticatedTemplate, useMsal } from "@azure/msal-react";

import { buildLoginRequest } from "./auth/msalConfig";
import { useAccessToken } from "./auth/useAccessToken";
import { useUserRoles } from "./auth/useUserRoles";
import { useChat } from "./chat/useChat";
import { ChatWindow } from "./components/ChatWindow";
import { Header } from "./components/Header";
import { SignInPrompt } from "./components/SignInPrompt";
import type { AppEnv } from "./config/env";

function SignedInApp({ env }: { env: AppEnv }) {
  const { instance, accounts } = useMsal();
  const getToken = useAccessToken(env);
  const roles = useUserRoles(getToken);
  const { messages, pending, send, clear } = useChat(env.apiBaseUrl, getToken);
  

  const account = accounts[0];
  return (
    <div className="app">
      <Header
        name={account?.name ?? account?.username ?? "Signed in"}
        roles={roles}
        onSignOut={() => void instance.logoutRedirect({ account })}
      />
      <ChatWindow
        messages={messages}
        pending={pending}
        onSend={(text) => void send(text)}
        onClear={clear}
      />
    </div>
  );
}

export function App({ env }: { env: AppEnv }) {
  const { instance } = useMsal();
  return (
    <>
      <AuthenticatedTemplate>
        <SignedInApp env={env} />
      </AuthenticatedTemplate>
      <UnauthenticatedTemplate>
        <SignInPrompt onSignIn={() => void instance.loginRedirect(buildLoginRequest(env))} />
      </UnauthenticatedTemplate>
    </>
  );
}
