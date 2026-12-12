
import re


class SentenceSplitter:

    @staticmethod
    def split_sentences(text: str) -> list[str]:

        if not text or not text.strip():
            return []

        sentences = re.split(
            r'(?<!\d[.!?؟؛])(?<=[.!?؟؛])\s+',
            text.strip()
        )

        return [
            sentence.strip()
            for sentence in sentences
            if sentence.strip()
        ]
