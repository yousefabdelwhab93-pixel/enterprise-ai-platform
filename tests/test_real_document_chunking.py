
from sqlalchemy import select

from backend.app.core.database import SessionLocal
from backend.app.models.document import Document
from backend.app.core.config import settings
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.services.document_processing.cleaner import TextCleaner
from backend.app.services.document_processing.semantic_chunker import SemanticChunker


DOCUMENT_ID = "aa1a7a5c-775e-44f5-a5f9-5494c8714697"


def main():
    db = SessionLocal()

    try:
        document = db.scalar(
            select(Document).where(Document.id == DOCUMENT_ID)
        )

        if document is None or not document.extracted_text:
            print("Document or extracted text not found.")
            return

        cleaned_text = TextCleaner.clean_text(
            document.extracted_text
        )

        jina_client = JinaEmbeddingClient(
            api_key=settings.JINA_API_KEY,
            model=settings.JINA_EMBEDDING_MODEL or "jina-embeddings-v3",
        )

        chunker = SemanticChunker(
            embedding_client=jina_client,
            similarity_threshold=0.30,
            min_chunk_size=300,
            max_chunk_size=1200,
            merge_similarity_threshold=0.20,
        )

        chunks = chunker.chunk_text(cleaned_text)

        print("\nSemantic Chunking Results")
        print("=========================")
        print("Total characters:", len(cleaned_text))
        print("Total chunks:", len(chunks))

        # Display chunk previews
        for index, chunk in enumerate(chunks):
            print(f"\n--- Chunk {index} ---")
            print("Characters:", len(chunk))
            print("Preview:", chunk[:250])

        # Display full content of chunks 6 and 7
        for index in [6, 7]:
            if index < len(chunks):
                print("\n" + "=" * 50)
                print(f"FULL CONTENT - CHUNK {index}")
                print("=" * 50)
                print(chunks[index])

        # Check maximum chunk size
        oversized = [
            index
            for index, chunk in enumerate(chunks)
            if len(chunk) > 1200
        ]

        print("\nChunks exceeding 1200 characters:", oversized)

        # Display chunk size statistics
        if chunks:
            chunk_sizes = [len(chunk) for chunk in chunks]

            print("\nChunk Size Statistics")
            print("=====================")
            print("Smallest chunk:", min(chunk_sizes))
            print("Largest chunk:", max(chunk_sizes))
            print(
                "Average chunk size:",
                round(sum(chunk_sizes) / len(chunk_sizes), 2),
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()
