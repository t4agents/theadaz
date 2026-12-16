export interface Citation {
  chunk_id: string;
  doc_id: string;
  title: string;
  source_url: string;
}

export interface ChatResponse {
  answer: string;
  route: string | null;
  blocked: boolean;
  citations: Citation[];
  trace: string[];
}
