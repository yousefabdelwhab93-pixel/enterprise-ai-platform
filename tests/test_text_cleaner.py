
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


def test_arabic_text_preservation():

    raw_text = """
        إدارة المستخدمين

        الذكاء الاصطناعي والتعلّم
    """

    cleaned_text = TextCleaner.clean_text(raw_text)

    assert "إدارة المستخدمين" in cleaned_text
    assert "الذكاء الاصطناعي" in cleaned_text
    assert "التعلّم" in cleaned_text


def test_arabic_diacritics_preservation():

    raw_text = "العِلْمُ والتَّعَلُّمُ"

    cleaned_text = TextCleaner.clean_text(raw_text)

    assert cleaned_text == raw_text


def test_null_bytes_and_line_endings():

    raw_text = "إدارة\x00 المستخدمين\r\nالذكاء الاصطناعي"

    cleaned_text = TextCleaner.clean_text(raw_text)

    assert "\x00" not in cleaned_text
    assert "\r" not in cleaned_text
    assert "إدارة المستخدمين" in cleaned_text
    assert "الذكاء الاصطناعي" in cleaned_text


if __name__ == "__main__":

    test_text_cleaner()
    test_arabic_text_preservation()
    test_arabic_diacritics_preservation()
    test_null_bytes_and_line_endings()

    print("All Text Cleaner Tests Passed")
