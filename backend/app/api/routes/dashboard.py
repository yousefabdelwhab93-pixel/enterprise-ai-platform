from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_db,
    get_current_user,
    has_permission,
)
from backend.app.core.permissions import Permission
from backend.app.models.document import Document
from backend.app.models.document_chunk import DocumentChunk
from backend.app.models.user import User
from backend.app.schemas.dashboard import DashboardSummary


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tenant_id = current_user.tenant_id

    result = DashboardSummary()

    # Document statistics
    if has_permission(current_user.role, Permission.DOCUMENTS_READ):

        conditions = [
            Document.tenant_id == tenant_id,
            Document.is_active.is_(True),
        ]

        result.total_documents = db.scalar(
            select(func.count(Document.id)).where(*conditions)
        ) or 0

        status_counts = db.execute(
            select(Document.status, func.count(Document.id))
            .where(*conditions)
            .group_by(Document.status)
        ).all()

        counts = {status: count for status, count in status_counts}

        result.processed_documents = counts.get("processed", 0)
        result.processing_documents = counts.get("processing", 0)
        result.uploaded_documents = counts.get("uploaded", 0)
        result.failed_documents = counts.get("failed", 0)

        result.total_chunks = db.scalar(
            select(func.count(DocumentChunk.id)).where(
                DocumentChunk.tenant_id == tenant_id
            )
        ) or 0

    # User statistics
    if has_permission(current_user.role, Permission.USERS_READ):
        result.active_users = db.scalar(
            select(func.count(User.id)).where(
                User.tenant_id == tenant_id,
                User.is_active.is_(True),
            )
        ) or 0

    return result