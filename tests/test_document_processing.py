from uuid import UUID

from backend.app.core.database import SessionLocal
from backend.app.services.document_processing.processor import (
    DocumentProcessingService,
)


DOCUMENT_ID = UUID("aa1a7a5c-775e-44f5-a5f9-5494c8714697")
TENANT_ID = UUID("77a3143a-2b56-4f88-ab53-be7d467e3333")


def test_process_document():

    db = SessionLocal()

    try:
        document = DocumentProcessingService.process_document(
            db=db,
            document_id=DOCUMENT_ID,
            tenant_id=TENANT_ID,
        )

        assert document is not None
        assert document.status == "processed"
        assert document.extracted_text is not None
        assert len(document.extracted_text.strip()) > 0

        print("Document Processing Test Passed")
        print("Status:", document.status)
        print("Extracted Characters:", len(document.extracted_text))

    finally:
        db.close()


if __name__ == "__main__":
    test_process_document()