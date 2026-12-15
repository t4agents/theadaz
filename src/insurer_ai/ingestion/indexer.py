"""Writes embedded chunks to Azure AI Search. Re-ingesting a document replaces its old chunks."""

from collections.abc import Sequence

from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import SearchIndex

from insurer_ai.ingestion.models import EmbeddedChunk
from insurer_ai.retrieval.index_schema import Fields


class SearchIndexer:
    def __init__(
        self,
        index_client: SearchIndexClient,
        search_client: SearchClient,
        index_definition: SearchIndex,
        batch_size: int = 100,
    ) -> None:
        self._index_client = index_client
        self._search_client = search_client
        self._index_definition = index_definition
        self._batch_size = batch_size

    def ensure_index(self) -> None:
        self._index_client.create_or_update_index(self._index_definition)

    def replace_document_chunks(self, doc_id: str, items: Sequence[EmbeddedChunk]) -> None:
        self._delete_existing(doc_id)
        records = [self._to_record(item) for item in items]
        for start in range(0, len(records), self._batch_size):
            self._search_client.upload_documents(documents=records[start : start + self._batch_size])

    def _delete_existing(self, doc_id: str) -> None:
        # doc_id is validated by SourceDocument, so it is safe inside the filter expression.
        stale = self._search_client.search(
            search_text="*", filter=f"{Fields.DOC_ID} eq '{doc_id}'", select=[Fields.ID], top=1000
        )
        ids = [{Fields.ID: row[Fields.ID]} for row in stale]
        if ids:
            self._search_client.delete_documents(documents=ids)

    @staticmethod
    def _to_record(item: EmbeddedChunk) -> dict:
        chunk = item.chunk
        return {
            Fields.ID: chunk.chunk_id,
            Fields.DOC_ID: chunk.doc_id,
            Fields.TITLE: chunk.title,
            Fields.CONTENT: chunk.content,
            Fields.SOURCE_URL: chunk.source_url,
            Fields.CHUNK_INDEX: chunk.chunk_index,
            Fields.ALLOWED_GROUPS: list(chunk.allowed_groups),
            Fields.VECTOR: list(item.vector),
        }
