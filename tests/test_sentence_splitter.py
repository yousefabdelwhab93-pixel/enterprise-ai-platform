
from backend.app.services.document_processing.sentence_splitter import (
    SentenceSplitter,
)


def test_numbered_headings():

    text = (
        "2. Product Direction and Architecture "
        "The platform supports retrieval. "
        "3. Work Completed "
        "The backend is implemented."
    )

    sentences = SentenceSplitter.split_sentences(text)

    assert sentences[0] == (
        "2. Product Direction and Architecture "
        "The platform supports retrieval."
    )

    assert sentences[1] == (
        "3. Work Completed The backend is implemented."
    )


def test_empty_text():

    assert SentenceSplitter.split_sentences("") == []


def test_arabic_sentence_splitting():

    text = (
        "إدارة المستخدمين مهمة. "
        "النظام يدعم البحث الدلالي؟ "
        "يتم تخزين البيانات بأمان؛ "
        "والنتائج تظهر للمستخدم!"
    )

    sentences = SentenceSplitter.split_sentences(text)

    assert len(sentences) == 4
    assert sentences[0] == "إدارة المستخدمين مهمة."
    assert sentences[1] == "النظام يدعم البحث الدلالي؟"
    assert sentences[2] == "يتم تخزين البيانات بأمان؛"
    assert sentences[3] == "والنتائج تظهر للمستخدم!"


if __name__ == "__main__":

    test_numbered_headings()
    test_empty_text()
    test_arabic_sentence_splitting()

    print("\nAll Sentence Splitter Tests Passed")
