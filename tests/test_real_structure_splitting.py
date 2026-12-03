
from sqlalchemy import select

from backend.app.core.database import SessionLocal
from backend.app.models.document import Document
from backend.app.integrations.storage.s3 import storage_client

from backend.app.services.document_processing.extractor import DocumentExtractor
from backend.app.services.document_processing.cleaner import TextCleaner
from backend.app.services.document_processing.structure_splitter import (
    StructureAwareSplitter,
)


DOCUMENT_ID = "aa1a7a5c-775e-44f5-a5f9-5494c8714697"


def print_heading_diagnostic(cleaned_text: str):
    """Print lines that may contain important document headings."""

    keywords = [
        "work completed",
        "recommended next milestones",
        "current position",
        "executive summary",
        "git and github",
        "m1",
        "m2",
    ]

    print("\nHEADING DETECTION DIAGNOSTIC")
    print("=" * 60)

    for line_number, line in enumerate(
        cleaned_text.splitlines(),
        start=1,
    ):
        if any(
            keyword in line.lower()
            for keyword in keywords
        ):
            print(f"Line {line_number}: {line!r}")



def print_sections(sections):

    print("\nREAL DOCUMENT STRUCTURE ANALYSIS")
    print("=" * 60)

    print("Detected sections:", len(sections))

    for index, section in enumerate(sections):

        print("\n" + "-" * 60)
        print(f"SECTION {index}")

        print("Number:", section.section_number)
        print("Title:", section.title)

        print("Parent Number:", section.parent_number)
        print("Parent Title:", section.parent_title)

        print("Level:", section.level)
        print("Characters:", len(section.content))

        print("\nContent preview:")
        print(section.content[:300])



def main():

    db = SessionLocal()

    try:
        # 1. Retrieve document metadata
        document = db.scalar(
            select(Document).where(
                Document.id == DOCUMENT_ID
            )
        )

        if document is None:
            print("Document not found.")
            return

        print("\nDocument:", document.filename)

        # 2. Download original file from Silo
        file_content = storage_client.download_file(
            object_key=document.storage_path
        )

        # 3. Extract text
        extracted_text = DocumentExtractor.extract_text(
            file_content=file_content,
            file_type=document.file_type,
            filename=document.filename,
        )

        # 4. Clean extracted text
        cleaned_text = TextCleaner.clean_text(
            extracted_text
        )

        print("\nEXTRACTION INFORMATION")
        print("=" * 60)
        print("Extracted characters:", len(extracted_text))
        print("Cleaned characters:", len(cleaned_text))

        # 5. Diagnose important headings before splitting
        print_heading_diagnostic(cleaned_text)

        # 6. Detect document sections
        sections = StructureAwareSplitter.split_into_sections(
            cleaned_text
        )

        # 7. Display detected sections
        print_sections(sections)

        print("\n" + "=" * 60)
        print("STRUCTURE ANALYSIS COMPLETED")

    except Exception as error:
        print("\nStructure analysis failed:")
        print(type(error).__name__, str(error))
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
