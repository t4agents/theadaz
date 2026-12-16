"""load -> chunk -> embed -> index."""

from insurer_ai.embeddings import Embedder
from insurer_ai.ingestion.chunker import MarkdownChunker
from insurer_ai.ingestion.models import EmbeddedChunk, IngestionReport
from insurer_ai.ingestion.ports import ChunkIndexer, DocumentLoader


class IngestionPipeline:
    def __init__(
        self,
        loader: DocumentLoader,
        chunker: MarkdownChunker,
        embedder: Embedder,
        indexer: ChunkIndexer,
    ) -> None:
        self._loader = loader
        self._chunker = chunker
        self._embedder = embedder
        self._indexer = indexer

    def run(self) -> IngestionReport:
        self._indexer.ensure_index()
        documents = 0
        total_chunks = 0
        for doc in self._loader.load():
            chunks = self._chunker.chunk(doc)
            vectors = self._embedder.embed([c.content for c in chunks])
            items = [EmbeddedChunk(chunk=c, vector=v) for c, v in zip(chunks, vectors, strict=True)]
            self._indexer.replace_document_chunks(doc.doc_id, items)
            documents += 1
            total_chunks += len(items)
        return IngestionReport(documents=documents, chunks=total_chunks)
