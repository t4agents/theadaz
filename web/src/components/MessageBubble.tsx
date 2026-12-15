import type { ChatMessage } from "../chat/types";
import { CitationList } from "./CitationList";
import { TracePanel } from "./TracePanel";

export function MessageBubble({ message }: { message: ChatMessage }) {
  const { response } = message;
  const classes = ["bubble", message.role];
  if (message.isError || response?.blocked) classes.push("warn");

  return (
    <div className={classes.join(" ")}>
      <p className="bubble-text">{message.text}</p>
      {response && (
        <>
          <CitationList citations={response.citations} />
          <TracePanel route={response.route} trace={response.trace} />
        </>
      )}
    </div>
  );
}
