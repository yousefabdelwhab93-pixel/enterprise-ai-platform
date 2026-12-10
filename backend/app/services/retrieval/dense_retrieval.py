
import uuid

from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.integrations.embeddings.jina import JinaEmbeddingClient
from backend.app.integrations.vector_db.milvus import MilvusDBClient
from backend.app.repositories.document_chunk_repository import (
    DocumentChunkRepository,
)


class DenseRetrievalService:
    """
    Retrieve relevant document chunks using Jina embeddings
    and Milvus vector similarity search.
    """

    def __init__(
        self,
        db: Session,
        embedding_client: JinaEmbeddingClient,
        milvus_client: MilvusDBClient,
        collection_name: str | None = None,
        index_type: str = "HNSW",
        embedding_dimension: int = 1024,
        metric_type: str = "COSINE",
    ):
        self.chunk_repository = DocumentChunkRepository(db)

        self.embedding_client = embedding_client
        self.milvus_client = milvus_client

        self.collection_name = (
            collection_name or settings.MILVUS_COLLECTION_NAME
        )

        self.index_type = index_type
        self.embedding_dimension = embedding_dimension
        self.metric_type = metric_type

    def search(
        self,
        query: str,
        tenant_id: uuid.UUID,
        limit: int = 5,
    ) -> list[dict]:
        """
        Search for relevant chunks belonging to one tenant.

        Returns ranked chunks with their Milvus distance scores.
        """

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query must be a non-empty string.")

        if limit <= 0:
            raise ValueError("Limit must be positive.")

        if not isinstance(tenant_id, uuid.UUID):
            raise ValueError("tenant_id must be a UUID.")

        # 1. Convert the user's query into an embedding.
        query_embedding = self.embedding_client.embed_query(
            query.strip()
        )

        # 2. Search Milvus with mandatory tenant filtering.
        search_results = self.milvus_client.search_chunks(
            collection_name=self.collection_name,
            query_embedding=query_embedding,
            tenant_id=str(tenant_id),
            index_type=self.index_type,
            limit=limit,
            embedding_dimension=self.embedding_dimension,
            metric_type=self.metric_type,
        )

        if not search_results:
            return []

        # 3. Extract chunk IDs and preserve Milvus ranking.
        ranked_results = []

        for hit in search_results:
            entity = hit.get("entity") or {}

            chunk_id = hit.get("id") or entity.get("chunk_id")

            if not chunk_id:
                continue

            ranked_results.append(
                {
                    "chunk_id": uuid.UUID(str(chunk_id)),
                    "distance": float(hit["distance"]),
                }
            )

        if not ranked_results:
            return []

        # 4. Fetch the actual chunk content from PostgreSQL.
        chunk_ids = [
            result["chunk_id"]
            for result in ranked_results
        ]

        chunks = self.chunk_repository.get_by_ids(
            chunk_ids=chunk_ids,
            tenant_id=tenant_id,
        )

        # 5. Restore the original Milvus ranking.
        chunks_by_id = {
            chunk.id: chunk
            for chunk in chunks
        }

        final_results = []

        for rank, result in enumerate(ranked_results, start=1):
            chunk = chunks_by_id.get(result["chunk_id"])

            # Ignore IDs that do not exist in PostgreSQL.
            if chunk is None:
                continue

            final_results.append(
                {
                    "chunk": chunk,
                    "distance": result["distance"],
                    "rank": rank,
                }
            )

        return final_results
