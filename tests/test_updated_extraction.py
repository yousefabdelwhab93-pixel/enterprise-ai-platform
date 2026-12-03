
from io import BytesIO

from sqlalchemy import select
from pypdf import PdfReader

from backend.app.core.database import SessionLocal
from backend.app.models.document import Document
from backend.app.integrations.storage.s3 import storage_client
from backend.app.services.document_processing.cleaner import TextCleaner


DOCUMENT_ID = "aa1a7a5c-775e-44f5-a5f9-5494c8714697"


def main():
    db = SessionLocal()

    try:
        document = db.scalar(
            select(Document).where(
                Document.id == DOCUMENT_ID
            )
        )

        if document is None:
            print("Document not found.")
            return

        file_content = storage_client.download_file(
            object_key=document.storage_path
        )

        pdf_reader = PdfReader(BytesIO(file_content))

        print("Total PDF pages:", len(pdf_reader.pages))

        for page_number in [3, 4]:

            if page_number > len(pdf_reader.pages):
                continue

            page = pdf_reader.pages[page_number - 1]

            page_text = page.extract_text(
                extraction_mode="layout"
            )

            cleaned_text = TextCleaner.clean_text(
                page_text or ""
            )

            print("\n" + "=" * 60)
            print(f"PAGE {page_number}")
            print("=" * 60)
            print(cleaned_text)

    finally:
        db.close()


if __name__ == "__main__":
    main()
