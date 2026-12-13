from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_documents: int | None = None
    processed_documents: int | None = None
    processing_documents: int | None = None
    uploaded_documents: int | None = None
    failed_documents: int | None = None
    total_chunks: int | None = None
    active_users: int | None = None