
from io import BytesIO

from pypdf import PdfReader
from docx import Document
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl
from docx.text.paragraph import Paragraph
from docx.table import Table


class DocumentExtractor:

    @staticmethod
    def extract_text(
        file_content: bytes,
        file_type: str,
        filename: str,
    ) -> str:

        if not file_content:
            raise ValueError("The uploaded file is empty.")

        file_extension = filename.lower().split(".")[-1]

        # PDF Extraction
        if file_extension == "pdf" or file_type == "application/pdf":
            return DocumentExtractor._extract_from_pdf(file_content)

        # DOCX Extraction
        if (
            file_extension == "docx"
            or file_type
            == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ):
            return DocumentExtractor._extract_from_docx(file_content)

        # TXT Extraction
        if file_extension == "txt" or file_type.startswith("text/"):
            return DocumentExtractor._extract_from_txt(file_content)

        raise ValueError(f"Unsupported file type: {file_type}")

    @staticmethod
    def _extract_from_pdf(file_content: bytes) -> str:

        pdf_reader = PdfReader(BytesIO(file_content))

        extracted_pages = []

        for page_number, page in enumerate(pdf_reader.pages, start=1):

            # Try layout-aware extraction first
            try:
                page_text = page.extract_text(
                    extraction_mode="layout"
                )
            except TypeError:
                # Fallback for older pypdf versions
                page_text = page.extract_text()

            if page_text and page_text.strip():
                extracted_pages.append(page_text.strip())

        # Preserve page separation
        return "\n\n".join(extracted_pages)

    @staticmethod
    def _extract_from_docx(file_content: bytes) -> str:

        doc = Document(BytesIO(file_content))

        extracted_blocks = []

        # Iterate through paragraphs and tables in original document order
        for block in doc.element.body.iterchildren():

            # Paragraph
            if isinstance(block, CT_P):

                paragraph = Paragraph(block, doc)

                if paragraph.text.strip():
                    extracted_blocks.append(paragraph.text.strip())

            # Table
            elif isinstance(block, CT_Tbl):

                table = Table(block, doc)

                table_rows = []

                for row in table.rows:

                    row_text = " | ".join(
                        cell.text.strip()
                        for cell in row.cells
                    )

                    if row_text.strip():
                        table_rows.append(row_text)

                if table_rows:
                    extracted_blocks.append(
                        "\n".join(table_rows)
                    )

        return "\n\n".join(extracted_blocks)

    @staticmethod
    def _extract_from_txt(file_content: bytes) -> str:

        return file_content.decode(
            "utf-8",
            errors="replace"
        )
