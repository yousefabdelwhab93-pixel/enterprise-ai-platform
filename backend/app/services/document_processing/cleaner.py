
import re
import unicodedata


class TextCleaner:

    @staticmethod
    def clean_text(text: str) -> str:
        if not text:
            return ""

        # 1. Normalize Unicode characters
        text = unicodedata.normalize("NFKC", text)

        # 2. Replace PDF DEL artifacts with bullet markers
        text = text.replace("\x7f", "• ")

        # 3. Remove null bytes
        text = text.replace("\x00", "")

        # 4. Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # 5. Remove unwanted control characters
        text = "".join(
            char for char in text
            if char in "\n\t" or unicodedata.category(char) != "Cc"
        )

        # 6. Normalize spaces and tabs
        text = re.sub(r"[ \t]+", " ", text)

        # 7. Clean each line
        lines = [line.strip() for line in text.split("\n")]
        text = "\n".join(lines)

        # 8. Avoid excessive empty lines
        text = re.sub(r"\n{3,}", "\n\n", text)

        return text.strip()
