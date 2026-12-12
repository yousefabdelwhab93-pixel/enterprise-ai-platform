
from types import SimpleNamespace

from backend.app.services.document_processing.semantic_chunker import (
    SemanticChunker,
)


class FakeEmbeddingClient:
    """Returns fixed embeddings without calling the Jina API."""

    def embed_texts_for_similarity(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        vectors = [
            [1.0, 0.0],
            [0.99, 0.01],
            [0.0, 1.0],
        ]

        return vectors[:len(texts)]


def create_chunker(**kwargs):
    return SemanticChunker(
        embedding_client=FakeEmbeddingClient(),
        **kwargs,
    )


def test_semantic_boundary():

    text = (
        "A" * 350 + ". "
        + "B" * 350 + ". "
        + "C" * 350 + "."
    )

    chunker = create_chunker(
        similarity_threshold=0.70,
        max_chunk_size=2000,
    )

    chunks = chunker.chunk_text(text)

    assert len(chunks) == 2
    assert "A" * 100 in chunks[0]
    assert "B" * 100 in chunks[0]
    assert "C" * 100 in chunks[1]


def test_empty_text():

    chunker = create_chunker()

    assert chunker.chunk_text("") == []
    assert chunker.chunk_text("   ") == []


def test_small_chunk_merging():

    chunker = create_chunker(
        min_chunk_size=300,
        max_chunk_size=1200,
        merge_similarity_threshold=0.20,
    )

    chunks = [
        "A" * 400,
        "B" * 100,
        "C" * 400,
    ]

    boundary_similarities = [0.25, 0.10]

    merged = chunker._merge_small_chunks(
        chunks,
        boundary_similarities,
    )

    assert len(merged) == 2
    assert len(merged[0]) == 501
    assert merged[0].startswith("A")
    assert merged[0].endswith("B")


def test_section_metadata():

    section = SimpleNamespace(
        content=(
            "Alpha topic sentence. "
            "Related alpha sentence. "
            "Different beta sentence."
        ),
        title="Authentication and Security",
        section_number="3.5",
        parent_title="Work Completed",
        parent_number="3",
        level=2,
    )

    chunker = create_chunker(
        similarity_threshold=0.70,
        max_chunk_size=1200,
    )

    chunks = chunker.chunk_section(section)

    assert len(chunks) == 2

    for chunk in chunks:
        assert chunk.section_title == "Authentication and Security"
        assert chunk.section_number == "3.5"
        assert chunk.parent_title == "Work Completed"
        assert chunk.parent_number == "3"
        assert chunk.level == 2
        assert chunk.char_count == len(chunk.content)

    assert chunks[0].chunk_index == 0
    assert chunks[1].chunk_index == 1


def test_top_level_section_metadata():

    section = SimpleNamespace(
        content="This is a top-level section.",
        title="Executive Summary",
        section_number="1",
        parent_title=None,
        parent_number=None,
        level=1,
    )

    chunker = create_chunker()

    chunks = chunker.chunk_section(section)

    assert len(chunks) == 1

    chunk = chunks[0]

    assert chunk.section_title == "Executive Summary"
    assert chunk.section_number == "1"
    assert chunk.parent_title is None
    assert chunk.parent_number is None
    assert chunk.level == 1
    assert chunk.chunk_index == 0


def test_backward_compatibility():

    text = (
        "First related sentence. "
        "Second related sentence. "
        "Completely different topic."
    )

    chunker = create_chunker(
        similarity_threshold=0.70,
        max_chunk_size=1200,
    )

    chunks = chunker.chunk_text(text)

    assert isinstance(chunks, list)
    assert all(isinstance(chunk, str) for chunk in chunks)
    assert len(chunks) == 2


def test_arabic_text_chunking():

    text = (
        "إدارة المستخدمين مهمة في النظام. "
        "تسمح الصلاحيات بتحديد أدوار المستخدمين. "
        "تساعد معالجة المستندات على استخراج المعلومات."
    )

    chunker = create_chunker(
        similarity_threshold=0.70,
        max_chunk_size=1200,
    )

    chunks = chunker.chunk_text(text)

    assert len(chunks) == 2

    combined_text = " ".join(chunks)

    assert "إدارة المستخدمين" in combined_text
    assert "تحديد أدوار المستخدمين" in combined_text
    assert "استخراج المعلومات" in combined_text


if __name__ == "__main__":

    test_semantic_boundary()
    test_empty_text()
    test_small_chunk_merging()
    test_section_metadata()
    test_top_level_section_metadata()
    test_backward_compatibility()
    test_arabic_text_chunking()

    print("\nAll Semantic Chunker Tests Passed")
