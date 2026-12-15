import { FormEvent, useEffect, useRef, useState } from "react";

import { SAMPLE_PROMPTS } from "../chat/samplePrompts";
import type { ChatMessage } from "../chat/types";
import { MessageBubble } from "./MessageBubble";

interface Props {
  messages: ChatMessage[];
  pending: boolean;
  onSend: (text: string) => void;
  onClear: () => void;
}

export function ChatWindow({ messages, pending, onSend, onClear }: Props) {
  const [draft, setDraft] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, pending]);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!draft.trim()) return;
    onSend(draft);
    setDraft("");
  }

  return (
    <main className="chat">
      <div className="messages">
        {messages.length === 0 && (
          <div className="empty">
            <p>Ask about policies, claims processes, or the status of one of your claims.</p>
            <div className="samples">
              {SAMPLE_PROMPTS.map((prompt) => (
                <button key={prompt} className="chip button" onClick={() => onSend(prompt)}>
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}
        {pending && <div className="bubble assistant typing">Thinking…</div>}
        <div ref={bottomRef} />
      </div>
      <form className="composer" onSubmit={submit}>
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Type your question"
          maxLength={4000}
          aria-label="Message"
        />
        <button type="submit" disabled={pending || !draft.trim()}>
          Send
        </button>
        <button type="button" className="secondary" onClick={onClear} disabled={messages.length === 0}>
          Clear
        </button>
      </form>
    </main>
  );
}
