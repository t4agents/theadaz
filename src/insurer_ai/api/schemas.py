from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class CitationOut(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    source_url: str


class ChatResponse(BaseModel):
    answer: str
    route: str | None
    blocked: bool
    citations: list[CitationOut]
    trace: list[str]
