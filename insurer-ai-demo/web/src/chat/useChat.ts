import { useCallback, useState } from "react";

import { ApiError, postChat } from "../api/chatClient";
import type { ChatMessage } from "./types";

function describeError(error: unknown): string {
  if (error instanceof ApiError && error.status === 401) {
    return "Your session has expired. Please sign out and sign in again.";
  }
  if (error instanceof ApiError) {
    return `The assistant is unavailable right now (${error.status}).`;
  }
  return "Something went wrong while contacting the assistant.";
}

export function useChat(apiBaseUrl: string, getToken: () => Promise<string>) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pending, setPending] = useState(false);

  const send = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || pending) return;

      setMessages((prev) => [...prev, { id: crypto.randomUUID(), role: "user", text: trimmed }]);
      setPending(true);
      try {
        const token = await getToken();
        const response = await postChat(apiBaseUrl, token, trimmed);
        setMessages((prev) => [
          ...prev,
          { id: crypto.randomUUID(), role: "assistant", text: response.answer, response },
        ]);
      } catch (error) {
        setMessages((prev) => [
          ...prev,
          { id: crypto.randomUUID(), role: "assistant", text: describeError(error), isError: true },
        ]);
      } finally {
        setPending(false);
      }
    },
    [apiBaseUrl, getToken, pending],
  );

  const clear = useCallback(() => setMessages([]), []);

  return { messages, pending, send, clear };
}
