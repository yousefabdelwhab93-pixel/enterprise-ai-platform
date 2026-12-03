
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

    assert sentences[0] == "2. Product Direction and Architecture The platform supports retrieval."
    assert sentences[1] == "3. Work Completed The backend is implemented."

    print("Numbered Headings Test Passed")


def test_empty_text():
    assert SentenceSplitter.split_sentences("") == []
    print("Empty Text Test Passed")


if __name__ == "__main__":
    test_numbered_headings()
    test_empty_text()
