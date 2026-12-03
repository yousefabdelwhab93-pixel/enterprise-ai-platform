from io import BytesIO

from docx import Document
from reportlab.pdfgen import canvas

from backend.app.services.document_processing.extractor import DocumentExtractor


def test_txt_extraction():
    content = b"Hello Enterprise AI Platform"

    extracted_text = DocumentExtractor.extract_text(
        file_content=content,
        file_type="text/plain",
        filename="test.txt",
    )

    assert extracted_text == "Hello Enterprise AI Platform"
    print("TXT Test Passed")


def test_docx_extraction():
    doc = Document()

    doc.add_paragraph("Enterprise AI Knowledge Platform")

    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Name"
    table.rows[0].cells[1].text = "Yousef"

    file_buffer = BytesIO()
    doc.save(file_buffer)

    file_content = file_buffer.getvalue()

    extracted_text = DocumentExtractor.extract_text(
        file_content=file_content,
        file_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
        filename="test.docx",
    )

    assert "Enterprise AI Knowledge Platform" in extracted_text
    assert "Name | Yousef" in extracted_text

    print("DOCX Test Passed")


def test_pdf_extraction():
    # Create PDF in memory
    pdf_buffer = BytesIO()

    pdf = canvas.Canvas(pdf_buffer)
    pdf.drawString(100, 750, "Enterprise AI Knowledge Platform")
    pdf.drawString(100, 720, "PDF Text Extraction Test")
    pdf.save()

    file_content = pdf_buffer.getvalue()

    # Extract text
    extracted_text = DocumentExtractor.extract_text(
        file_content=file_content,
        file_type="application/pdf",
        filename="test.pdf",
    )

    assert "Enterprise AI Knowledge Platform" in extracted_text
    assert "PDF Text Extraction Test" in extracted_text

    print("PDF Test Passed")


def test_unsupported_file():
    try:
        DocumentExtractor.extract_text(
            file_content=b"test",
            file_type="application/json",
            filename="test.json",
        )

    except ValueError:
        print("Unsupported File Test Passed")

    else:
        raise AssertionError("Expected ValueError")


if __name__ == "__main__":
    test_txt_extraction()
    test_docx_extraction()
    test_pdf_extraction()
    test_unsupported_file()