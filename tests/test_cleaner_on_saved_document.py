
from sqlalchemy import select

from backend.app.core.database import SessionLocal
from backend.app.models.document import Document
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

        if document is None or not document.extracted_text:
            print("Document or extracted text not found.")
            return

        original_text = document.extracted_text
        cleaned_text = TextCleaner.clean_text(original_text)

        print("Original characters:", len(original_text))
        print("Cleaned characters:", len(cleaned_text))

        print("DEL characters before:", original_text.count("\x7f"))
        print("DEL characters after:", cleaned_text.count("\x7f"))

        print("\nCleaned text preview:\n")
        print(cleaned_text[:1500])

    finally:
        db.close()


if __name__ == "__main__":
    main()
