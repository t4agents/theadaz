"""Hybrid (keyword + vector) retrieval with security trimming applied before ranking."""

from azure.search.documents import SearchClient
from azure.search.documents.models import VectorFilterMode, VectorizedQuery

from insurer_ai.embeddings import Embedder
from insurer_ai.identity import UserContext
from insurer_ai.retrieval.acl import build_acl_filter
from insurer_ai.retrieval.index_schema import SEMANTIC_CONFIG, Fields
from insurer_ai.retrieval.models import RetrievedChunk

_SELECT = [Fields.ID, Fields.DOC_ID, Fields.TITLE, Fields.CONTENT, Fields.SOURCE_URL]


class HybridRetriever:
    def __init__(
        self,
        client: SearchClient,
        embedder: Embedder,
        default_top_k: int = 5,
        use_semantic: bool = False,
    ) -> None:
        self._client = client
        self._embedder = embedder
        self._default_top_k = default_top_k
        self._use_semantic = use_semantic

    def search(self, query: str, user: UserContext, top_k: int | None = None) -> list[RetrievedChunk]:
        k = top_k or self._default_top_k
        vector = self._embedder.embed([query])[0]
        extra: dict = {}
        if self._use_semantic:
            extra = {"query_type": "semantic", "semantic_configuration_name": SEMANTIC_CONFIG}

        results = self._client.search(
            search_text=query,
            vector_queries=[
                VectorizedQuery(vector=vector, k_nearest_neighbors=k * 3, fields=Fields.VECTOR)
            ],
            vector_filter_mode=VectorFilterMode.PRE_FILTER,
            filter=build_acl_filter(user),
            select=_SELECT,
            top=k,
            **extra,
        )
        return [self._to_chunk(row) for row in results]

    @staticmethod
    def _to_chunk(row: dict) -> RetrievedChunk:
        score = row.get("@search.reranker_score") or row.get("@search.score") or 0.0
        return RetrievedChunk(
            chunk_id=row[Fields.ID],
            doc_id=row[Fields.DOC_ID],
            title=row[Fields.TITLE],
            content=row[Fields.CONTENT],
            source_url=row[Fields.SOURCE_URL],
            score=float(score),
        )
