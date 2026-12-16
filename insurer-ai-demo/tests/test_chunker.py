import pytest

from insurer_ai.ingestion.chunker import MarkdownChunker
from insurer_ai.ingestion.models import SourceDocument


def make_doc(content: str) -> SourceDocument:
    return SourceDocument(
        doc_id="doc1",
        title="Doc One",
        content=content,
        source_url="https://example.test/doc1",
        allowed_groups=("public",),
    )


def test_each_heading_becomes_its_own_chunk_with_context_prefix():
    doc = make_doc("# Doc One\n\n## Alpha\n\nAlpha text.\n\n## Beta\n\nBeta text.")
    chunks = MarkdownChunker(max_chars=500, overlap_chars=50).chunk(doc)

    assert [c.chunk_id for c in chunks] == ["doc1-0", "doc1-1"]
    assert chunks[0].content.startswith("Doc One > Alpha")
    assert "Beta text." in chunks[1].content
    assert chunks[0].allowed_groups == ("public",)


def test_long_paragraph_is_split_with_overlap_and_terminates():
    words = " ".join(f"word{i}" for i in range(400))
    chunks = MarkdownChunker(max_chars=300, overlap_chars=60).chunk(make_doc(f"## S\n\n{words}"))

    assert len(chunks) > 3
    assert all(len(c.content) <= 330 for c in chunks)
    # Adjacent chunks share text because of the overlap.
    first_tail = chunks[0].content.split()[-3:]
    assert any(token in chunks[1].content for token in first_tail)


def test_empty_sections_are_skipped():
    chunks = MarkdownChunker().chunk(make_doc("## Empty\n\n## Full\n\nContent."))
    assert len(chunks) == 1


def test_overlap_must_be_smaller_than_max():
    with pytest.raises(ValueError):
        MarkdownChunker(max_chars=100, overlap_chars=100)


def test_document_without_groups_is_rejected():
    with pytest.raises(ValueError):
        SourceDocument("d", "t", "c", "u", allowed_groups=())


def test_document_with_unsafe_group_is_rejected():
    with pytest.raises(ValueError):
        SourceDocument("d", "t", "c", "u", allowed_groups=("a'b",))
