
from dataclasses import dataclass
from math import sqrt
from types import SimpleNamespace

from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.services.document_processing.sentence_splitter import (
    SentenceSplitter,
)


@dataclass
class SemanticChunk:
    content: str
    chunk_index: int
    section_title: str
    section_number: str | None
    parent_title: str | None
    parent_number: str | None
    level: int
    char_count: int


class SemanticChunker:

    def __init__(
        self,
        embedding_client: JinaEmbeddingClient,
        similarity_threshold: float = 0.30,
        max_chunk_size: int = 1200,
        min_chunk_size: int = 300,
        merge_similarity_threshold: float = 0.20,
    ):

        if max_chunk_size <= 0:
            raise ValueError("max_chunk_size must be positive.")

        if min_chunk_size < 0 or min_chunk_size > max_chunk_size:
            raise ValueError(
                "min_chunk_size must be between 0 and max_chunk_size."
            )

        self.embedding_client = embedding_client
        self.similarity_threshold = similarity_threshold
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size
        self.merge_similarity_threshold = merge_similarity_threshold

    # --------------------------------------------------
    # 1. Cosine Similarity
    # --------------------------------------------------

    @staticmethod
    def _cosine_similarity(vector_a, vector_b):

        if len(vector_a) != len(vector_b):
            raise ValueError("Embedding dimensions do not match.")

        dot_product = sum(
            a * b for a, b in zip(vector_a, vector_b)
        )

        norm_a = sqrt(sum(a * a for a in vector_a))
        norm_b = sqrt(sum(b * b for b in vector_b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)

    # --------------------------------------------------
    # 2. Split Oversized Sentences
    # --------------------------------------------------

    def _split_long_sentence(self, sentence: str) -> list[str]:
        """
        Split oversized sentences into smaller pieces.
        Prefer word boundaries to avoid cutting words.
        """

        sentence = sentence.strip()

        if not sentence:
            return []

        if len(sentence) <= self.max_chunk_size:
            return [sentence]

        parts = []

        while len(sentence) > self.max_chunk_size:

            split_position = sentence.rfind(
                " ",
                0,
                self.max_chunk_size + 1,
            )

            # Handle a single token longer than max_chunk_size.
            if split_position <= 0:
                split_position = self.max_chunk_size

            part = sentence[:split_position].strip()

            if part:
                parts.append(part)

            sentence = sentence[split_position:].strip()

        if sentence:
            parts.append(sentence)

        return parts

    def _prepare_sentences(self, text: str) -> list[str]:
        """
        Split normal sentences first, then split oversized sentences.
        """

        original_sentences = SentenceSplitter.split_sentences(text)

        sentences = []

        for sentence in original_sentences:
            sentences.extend(
                self._split_long_sentence(sentence)
            )

        return sentences

    # --------------------------------------------------
    # 3. Merge Small Chunks
    # --------------------------------------------------

    def _merge_small_chunks(
        self,
        chunks: list[str],
        boundary_similarities: list[float],
    ) -> list[str]:

        chunks = chunks.copy()
        similarities = boundary_similarities.copy()

        if len(similarities) != max(0, len(chunks) - 1):
            raise ValueError(
                "Boundary similarity count is invalid."
            )

        index = 0

        while index < len(chunks):

            if len(chunks[index]) >= self.min_chunk_size:
                index += 1
                continue

            candidates = []

            # Check previous chunk.
            if index > 0:

                combined_size = (
                    len(chunks[index - 1])
                    + 1
                    + len(chunks[index])
                )

                score = similarities[index - 1]

                if (
                    score >= self.merge_similarity_threshold
                    and combined_size <= self.max_chunk_size
                ):
                    candidates.append(("left", score))

            # Check next chunk.
            if index < len(chunks) - 1:

                combined_size = (
                    len(chunks[index])
                    + 1
                    + len(chunks[index + 1])
                )

                score = similarities[index]

                if (
                    score >= self.merge_similarity_threshold
                    and combined_size <= self.max_chunk_size
                ):
                    candidates.append(("right", score))

            if not candidates:
                index += 1
                continue

            direction, _ = max(
                candidates,
                key=lambda candidate: candidate[1],
            )

            if direction == "left":

                chunks[index - 1] += " " + chunks[index]

                del chunks[index]
                del similarities[index - 1]

                index = max(0, index - 1)

            else:

                chunks[index] += " " + chunks[index + 1]

                del chunks[index + 1]
                del similarities[index]

        return chunks

    # --------------------------------------------------
    # 4. Build Semantic Chunks
    # --------------------------------------------------

    def _build_chunks(
        self,
        sentences: list[str],
        embeddings: list[list[float]],
    ) -> list[str]:

        if not sentences:
            return []

        if len(sentences) != len(embeddings):
            raise ValueError(
                "Embedding count does not match sentence count."
            )

        chunks = []
        boundary_similarities = []

        current_chunk = [sentences[0]]

        for index in range(1, len(sentences)):

            current_text = " ".join(current_chunk)

            proposed_size = (
                len(current_text)
                + 1
                + len(sentences[index])
            )

            similarity = self._cosine_similarity(
                embeddings[index - 1],
                embeddings[index],
            )

            semantic_boundary = (
                similarity < self.similarity_threshold
            )

            size_boundary = (
                proposed_size > self.max_chunk_size
            )

            if semantic_boundary or size_boundary:

                chunks.append(current_text)

                boundary_similarities.append(similarity)

                current_chunk = [sentences[index]]

            else:
                current_chunk.append(sentences[index])

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return self._merge_small_chunks(
            chunks,
            boundary_similarities,
        )

    # --------------------------------------------------
    # 5. Process One Document Section
    # --------------------------------------------------

    def chunk_section(
        self,
        section,
    ) -> list[SemanticChunk]:

        text = section.content

        if not text or not text.strip():
            return []

        # Split sentences and handle oversized sentences.
        sentences = self._prepare_sentences(text)

        if not sentences:
            return []

        # Safety check before embedding.
        if any(
            len(sentence) > self.max_chunk_size
            for sentence in sentences
        ):
            raise ValueError(
                "Sentence splitting failed: "
                "a sentence still exceeds max_chunk_size."
            )

        # A single sentence does not need similarity comparison.
        if len(sentences) == 1:

            raw_chunks = [sentences[0]]

        else:

            embeddings = (
                self.embedding_client.embed_texts_for_similarity(
                    sentences
                )
            )

            if len(embeddings) != len(sentences):
                raise ValueError(
                    "Embedding count does not match sentence count."
                )

            if not embeddings:
                return []

            dimensions = len(embeddings[0])

            if dimensions == 0 or any(
                len(vector) != dimensions
                for vector in embeddings
            ):
                raise ValueError(
                    "Embedding dimensions are inconsistent or empty."
                )

            raw_chunks = self._build_chunks(
                sentences,
                embeddings,
            )

        # Final safety check.
        if any(
            len(chunk) > self.max_chunk_size
            for chunk in raw_chunks
        ):
            raise ValueError(
                "Generated chunk exceeds max_chunk_size."
            )

        # Attach section metadata to every generated chunk.
        return [
            SemanticChunk(
                content=chunk,
                chunk_index=index,
                section_title=section.title,
                section_number=section.section_number,
                parent_title=section.parent_title,
                parent_number=section.parent_number,
                level=section.level,
                char_count=len(chunk),
            )
            for index, chunk in enumerate(raw_chunks)
        ]

    # --------------------------------------------------
    # 6. Backward Compatibility
    # --------------------------------------------------

    def chunk_text(
        self,
        text: str,
    ) -> list[str]:

        if not text or not text.strip():
            return []

        section = SimpleNamespace(
            content=text,
            title="",
            section_number=None,
            parent_title=None,
            parent_number=None,
            level=1,
        )

        chunks = self.chunk_section(section)

        return [
            chunk.content
            for chunk in chunks
        ]
