
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)


class BM25RetrievalService:
    """
    Sparse retrieval service using ParadeDB BM25.
    """

    def __init__(self, db: Session):
        self.db = db
        self.chunk_repository = DocumentChunkRepository(db)

    def search(
        self,
        query: str,
        tenant_id: UUID,
        limit: int = 5,
    ) -> list[dict]:

        # Validate query
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty")

        if limit <= 0:
            raise ValueError("Limit must be greater than zero")

        if not isinstance(tenant_id, UUID):
            raise ValueError("Invalid tenant ID")

        clean_query = query.strip()

        # Execute BM25 search using ParadeDB
        statement = text(
            """
            SELECT
                id,
                pdb.score(id) AS bm25_score

            FROM document_chunks

            WHERE content ||| :query
              AND tenant_id = :tenant_id

            ORDER BY pdb.score(id) DESC

            LIMIT :limit
            """
        )

        rows = self.db.execute(
            statement,
            {
                "query": clean_query,
                "tenant_id": tenant_id,
                "limit": limit,
            },
        ).mappings().all()

        if not rows:
            return []

        # Extract IDs while preserving BM25 ranking
        ranked_ids = [row["id"] for row in rows]

        scores = {
            row["id"]: float(row["bm25_score"])
            for row in rows
        }

        # Fetch actual chunks with tenant isolation
        chunks = self.chunk_repository.get_by_ids(
            chunk_ids=ranked_ids,
            tenant_id=tenant_id,
        )

        # Restore original BM25 ranking
        chunks_by_id = {
            chunk.id: chunk
            for chunk in chunks
        }

        results = []

        for rank, chunk_id in enumerate(ranked_ids, start=1):

            chunk = chunks_by_id.get(chunk_id)

            if chunk is None:
                continue

            results.append(
                {
                    "chunk": chunk,
                    "score": scores[chunk_id],
                    "rank": rank,
                }
            )

        return results
