from pathlib import Path

from insurer_ai.ingestion.chunker import MarkdownChunker
from insurer_ai.ingestion.loaders import MarkdownDirectoryLoader
from insurer_ai.ingestion.pipeline import IngestionPipeline
from tests.fakes import FakeEmbedder, RecordingIndexer

SAMPLE_DOCS = Path(__file__).resolve().parent.parent / "data" / "sample_docs"


def test_sample_docs_load_with_expected_audiences():
    docs = {d.doc_id: d for d in MarkdownDirectoryLoader(SAMPLE_DOCS).load()}

    assert set(docs) == {
        "auto-policy-faq",
        "home-claims-process",
        "underwriting-guidelines-internal",
        "claims-adjuster-playbook",
    }
    assert docs["auto-policy-faq"].allowed_groups == ("public",)
    assert docs["underwriting-guidelines-internal"].allowed_groups == ("underwriters",)


def test_pipeline_chunks_embeds_and_indexes_every_document():
    indexer = RecordingIndexer()
    pipeline = IngestionPipeline(
        loader=MarkdownDirectoryLoader(SAMPLE_DOCS),
        chunker=MarkdownChunker(),
        embedder=FakeEmbedder(),
        indexer=indexer,
    )

    report = pipeline.run()

    assert indexer.ensured
    assert report.documents == 4
    assert report.chunks == sum(len(v) for v in indexer.replaced.values())
    internal = indexer.replaced["underwriting-guidelines-internal"]
    assert all(item.chunk.allowed_groups == ("underwriters",) for item in internal)
    assert all(len(item.vector) == 2 for item in internal)
