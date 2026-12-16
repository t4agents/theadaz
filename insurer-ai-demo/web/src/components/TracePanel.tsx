export function TracePanel({ route, trace }: { route: string | null; trace: string[] }) {
  if (trace.length === 0 && !route) return null;
  return (
    <details className="trace">
      <summary>How this was answered{route ? ` · route: ${route}` : ""}</summary>
      <ol>
        {trace.map((step, index) => (
          <li key={index}>
            <code>{step}</code>
          </li>
        ))}
      </ol>
    </details>
  );
}
