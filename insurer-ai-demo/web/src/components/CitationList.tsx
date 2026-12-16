import type { Citation } from "../api/types";

export function CitationList({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) return null;
  return (
    <div className="citations">
      <span className="citations-label">Sources</span>
      {citations.map((c) => (
        <a
          key={c.chunk_id}
          className="chip"
          href={c.source_url}
          target="_blank"
          rel="noopener noreferrer"
          title={c.chunk_id}
        >
          {c.title} · {c.chunk_id}
        </a>
      ))}
    </div>
  );
}
