from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.repositories.document_repository import DocumentRepository


class ContextBuilder:

    def __init__(self, db: Session):
        self.db = db
        self.document_repository = DocumentRepository()

    def build(self, retrieval_results: list[dict], tenant_id: UUID) -> dict:
        context_parts = []
        sources = []

        documents_cache = {}

        for index, result in enumerate(retrieval_results, start=1):
            chunk = result["chunk"]

            document_id = chunk.document_id

            if document_id not in documents_cache:
                documents_cache[document_id] = (
                    self.document_repository.get_by_id(
                        db=self.db,
                        document_id=document_id,
                        tenant_id=tenant_id,
                    )
                )

            document = documents_cache[document_id]

            if document is None:
                continue

            source = {
                "source_id": index,
                "document_id": str(document.id),
                "filename": document.filename,
                "chunk_id": str(chunk.id),
                "chunk_index": chunk.chunk_index,
                "section_title": chunk.section_title,
                "section_number": chunk.section_number,
                "score": result.get("rerank_score", result.get("score")),
            }

            sources.append(source)

            context_parts.append(
                f"""
[SOURCE {index}]
Filename: {document.filename}
Section: {chunk.section_title or "N/A"}
Content:
{chunk.content}
"""
            )

        return {
            "context": "\n\n".join(context_parts),
            "sources": sources,
        }