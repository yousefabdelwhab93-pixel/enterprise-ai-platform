from pathlib import Path
from uuid import UUID
from backend.app.services.document_service import DocumentService
from backend.app.services.document_processing.processor import (
    DocumentProcessingService,
)


from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Response,
)
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_db,
    get_current_user,
    require_permission,
)
from backend.app.core.permissions import Permission
from backend.app.models.user import User
from backend.app.schemas.document import (
    DocumentUpdate,
    DocumentResponse,
)
from backend.app.services.document_service import DocumentService


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


# =========================
# UPLOAD DOCUMENT
# =========================

@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(require_permission(Permission.DOCUMENTS_CREATE))
    ],
)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # Validate filename
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required.",
        )

    # Validate file extension
    allowed_extensions = {".pdf", ".docx", ".txt"}

    file_extension = Path(file.filename).suffix.lower()

    if file_extension not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed types: PDF, DOCX, TXT.",
        )

    # Maximum file size: 10 MB
    MAX_FILE_SIZE = 10 * 1024 * 1024

    file_content = await file.read()

    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds the maximum allowed size of 10 MB.",
        )

    # Extract safe filename
    filename = Path(file.filename).name

    file_size = len(file_content)

    content_type = (
        file.content_type or "application/octet-stream"
    )

    # Upload document through service layer
    document = DocumentService.upload_document(
        db=db,
        filename=filename,
        file_type=content_type,
        file_size=file_size,
        file_content=file_content,
        tenant_id=current_user.tenant_id,
        uploaded_by=current_user.id,
    )

    return document


# =========================
# DOWNLOAD DOCUMENT
# =========================

@router.get(
    "/{document_id}/download",
    dependencies=[
        Depends(require_permission(Permission.DOCUMENTS_READ))
    ],
)
def download_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    # Download document through service layer
    result = DocumentService.download_document(
        db=db,
        document_id=document_id,
        tenant_id=current_user.tenant_id,
    )

    # Document not found
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    document, file_content = result

    # Return file to client
    return Response(
        content=file_content,
        media_type=document.file_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="{document.filename}"'
            ),
        },
    )

# =========================
# PROCESS DOCUMENT
# =========================

@router.post(
    "/{document_id}/process",
    response_model=DocumentResponse,
    dependencies=[
        Depends(require_permission(Permission.DOCUMENTS_UPDATE))
    ],
)
def process_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    try:
        document = DocumentProcessingService.process_document(
            db=db,
            document_id=document_id,
            tenant_id=current_user.tenant_id,
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    return document


# =========================
# GET ALL DOCUMENTS
# =========================

@router.get(
    "/",
    response_model=list[DocumentResponse],
    dependencies=[
        Depends(require_permission(Permission.DOCUMENTS_READ))
    ],
)
def get_all_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return DocumentService.get_all_documents(
        db=db,
        tenant_id=current_user.tenant_id,
    )


# =========================
# GET DOCUMENT BY ID
# =========================

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    dependencies=[
        Depends(require_permission(Permission.DOCUMENTS_READ))
    ],
)
def get_document_by_id(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    document = DocumentService.get_document(
        db=db,
        document_id=document_id,
        tenant_id=current_user.tenant_id,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    return document


# =========================
# UPDATE DOCUMENT
# =========================

@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
    dependencies=[
        Depends(require_permission(Permission.DOCUMENTS_UPDATE))
    ],
)
def update_document(
    document_id: UUID,
    document_data: DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    document = DocumentService.update_document(
        db=db,
        document_id=document_id,
        tenant_id=current_user.tenant_id,
        document_data=document_data,
    )

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    return document


# =========================
# DELETE DOCUMENT
# =========================

@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[
        Depends(require_permission(Permission.DOCUMENTS_DELETE))
    ],
)
def delete_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    deleted = DocumentService.delete_document(
        db=db,
        document_id=document_id,
        tenant_id=current_user.tenant_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    return None