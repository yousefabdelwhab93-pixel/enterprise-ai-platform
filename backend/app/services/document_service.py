from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from backend.app.models.document import Document
from backend.app.repositories.document_repository import DocumentRepository
from backend.app.schemas.document import DocumentCreate, DocumentUpdate
from backend.app.integrations.storage.s3 import storage_client


class DocumentService:

    # =========================
    # CREATE DOCUMENT
    # =========================

    @staticmethod
    def create_document(
        db: Session,
        document_data: DocumentCreate,
        tenant_id: UUID,
        uploaded_by: UUID,
        storage_path: str,
    ) -> Document:

        document = Document(
            tenant_id=tenant_id,
            uploaded_by=uploaded_by,
            filename=document_data.filename,
            file_type=document_data.file_type,
            file_size=document_data.file_size,
            storage_path=storage_path,
        )

        return DocumentRepository.create(db, document)

    # =========================
    # UPLOAD DOCUMENT
    # =========================

    @staticmethod
    def upload_document(
        db: Session,
        filename: str,
        file_type: str,
        file_size: int,
        file_content: bytes,
        tenant_id: UUID,
        uploaded_by: UUID,
    ) -> Document:

        # Generate a unique document ID
        document_id = uuid4()

        # Generate a tenant-specific storage key
        storage_path = (
            f"tenants/{tenant_id}/documents/"
            f"{document_id}/{filename}"
        )

        # Upload file to object storage
        storage_client.upload_file(
            file_obj=file_content,
            object_key=storage_path,
            content_type=file_type,
        )

        try:
            # Create document metadata
            document = Document(
                id=document_id,
                tenant_id=tenant_id,
                uploaded_by=uploaded_by,
                filename=filename,
                file_type=file_type,
                file_size=file_size,
                storage_path=storage_path,
            )

            # Save metadata to database
            return DocumentRepository.create(db, document)

        except Exception:

            # Compensating action:
            # Delete uploaded file if database operation fails
            try:
                storage_client.delete_file(storage_path)
            except Exception:
                pass

            raise

    # =========================
    # GET DOCUMENT
    # =========================

    @staticmethod
    def get_document(
        db: Session,
        document_id: UUID,
        tenant_id: UUID,
    ) -> Document | None:

        return DocumentRepository.get_by_id(
            db=db,
            document_id=document_id,
            tenant_id=tenant_id,
        )

    # =========================
    # DOWNLOAD DOCUMENT
    # =========================

    @staticmethod
    def download_document(
        db: Session,
        document_id: UUID,
        tenant_id: UUID,
    ):

        # Get document metadata
        document = DocumentRepository.get_by_id(
            db=db,
            document_id=document_id,
            tenant_id=tenant_id,
        )

        # Document not found or belongs to another tenant
        if document is None:
            return None

        # Download file from object storage
        file_content = storage_client.download_file(
            object_key=document.storage_path,
        )

        return document, file_content

    # =========================
    # GET ALL DOCUMENTS
    # =========================

    @staticmethod
    def get_all_documents(
        db: Session,
        tenant_id: UUID,
    ) -> list[Document]:

        return DocumentRepository.get_all(
            db=db,
            tenant_id=tenant_id,
        )

    # =========================
    # UPDATE DOCUMENT
    # =========================

    @staticmethod
    def update_document(
        db: Session,
        document_id: UUID,
        tenant_id: UUID,
        document_data: DocumentUpdate,
    ) -> Document | None:

        document = DocumentRepository.get_by_id(
            db=db,
            document_id=document_id,
            tenant_id=tenant_id,
        )

        if document is None:
            return None

        update_data = document_data.model_dump(
            exclude_unset=True
        )

        for field, value in update_data.items():
            setattr(document, field, value)

        return DocumentRepository.update(db, document)

    # =========================
    # DELETE DOCUMENT
    # =========================

    @staticmethod
    def delete_document(
        db: Session,
        document_id: UUID,
        tenant_id: UUID,
    ) -> bool:

        # 1. Get document metadata
        document = DocumentRepository.get_by_id(
            db=db,
            document_id=document_id,
            tenant_id=tenant_id,
        )

        # 2. Document not found or belongs to another tenant
        if document is None:
            return False

        # Save storage information before deleting database record
        storage_path = document.storage_path
        filename = document.filename
        file_type = document.file_type

        # 3. Download a backup of the file
        file_content = storage_client.download_file(
            object_key=storage_path,
        )

        # 4. Delete the physical file from object storage
        storage_client.delete_file(
            object_key=storage_path,
        )

        try:

            # 5. Delete document metadata from database
            DocumentRepository.delete(db, document)

        except Exception:

            # Compensating action:
            # Restore file if database deletion fails
            try:
                storage_client.upload_file(
                    file_obj=file_content,
                    object_key=storage_path,
                    content_type=file_type,
                )
            except Exception:
                pass

            raise

        # 6. Both storage and database deletion succeeded
        return True