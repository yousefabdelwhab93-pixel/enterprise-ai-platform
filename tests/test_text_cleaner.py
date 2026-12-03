
from backend.app.services.document_processing.cleaner import TextCleaner


def test_text_cleaner():
    raw_text = """
        Enterprise     AI Platform


        RAG    Pipeline.

        Semantic   Chunking
    """

    cleaned_text = TextCleaner.clean_text(raw_text)

    assert "Enterprise AI Platform" in cleaned_text
    assert "RAG Pipeline." in cleaned_text
    assert "Semantic Chunking" in cleaned_text

    assert "\x00" not in cleaned_text
    assert "\n\n\n" not in cleaned_text

    print("Text Cleaning Test Passed")
    print(cleaned_text)


if __name__ == "__main__":
    test_text_cleaner()
