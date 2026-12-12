
import re
from dataclasses import dataclass


@dataclass
class DocumentSection:
    title: str
    section_number: str | None
    content: str
    parent_title: str | None = None
    parent_number: str | None = None
    level: int = 1


class StructureAwareSplitter:

    NUMBERED_HEADING_PATTERN = re.compile(
        r"^(?P<number>\d+(?:\.\d+)*\.?)\s+"
        r"(?P<title>\S[^\n]{0,120})$"
    )

    MARKDOWN_HEADING_PATTERN = re.compile(
        r"^#{1,6}\s+(?P<title>.+?)\s*#*\s*$"
    )

    MILESTONE_HEADING_PATTERN = re.compile(
        r"^(?P<number>M\d+)\s*[—–-]\s*(?P<title>.+)$",
        re.IGNORECASE,
    )

    @classmethod
    def _detect_heading(cls, line: str):

        line = line.strip()

        if not line:
            return None

        # Markdown headings
        match = cls.MARKDOWN_HEADING_PATTERN.match(line)

        if match:
            return {
                "title": match.group("title").strip(),
                "number": None,
                "type": "markdown",
                "level": 1,
            }

        # Milestone headings: M1, M2, etc.
        match = cls.MILESTONE_HEADING_PATTERN.match(line)

        if match:
            return {
                "title": match.group("title").strip(),
                "number": match.group("number").upper(),
                "type": "milestone",
                "level": 2,
            }

        # Numbered headings: 1, 2, 3.1, 3.2, etc.
        # Supports both English and Arabic titles.
        match = cls.NUMBERED_HEADING_PATTERN.match(line)

        if match:

            title = match.group("title").strip()

            # Avoid detecting ordinary sentences as headings.
            if title.endswith((".", "?", "!", "؟", "؛")):
                return None

            number = match.group("number").rstrip(".")
            level = len(number.split("."))

            return {
                "title": title,
                "number": number,
                "type": "numbered",
                "level": level,
            }

        return None

    @staticmethod
    def _normalize_title(title: str) -> str:

        return re.sub(
            r"\s*\(continued\)\s*$",
            "",
            title,
            flags=re.IGNORECASE,
        ).strip()

    @classmethod
    def split_into_sections(
        cls,
        text: str,
    ) -> list[DocumentSection]:

        if not text or not text.strip():
            return []

        sections = []

        current_title = "Introduction"
        current_number = None
        current_content = []

        parent_title = None
        parent_number = None

        def save_current_section():

            content = "\n".join(current_content).strip()

            if not content:
                return

            # A section is a child only if its number
            # differs from the current parent number.
            is_child = (
                parent_number is not None
                and current_number != parent_number
            )

            sections.append(
                DocumentSection(
                    title=current_title,
                    section_number=current_number,
                    content=content,

                    # Parent metadata belongs only to child sections.
                    parent_title=(
                        parent_title if is_child else None
                    ),
                    parent_number=(
                        parent_number if is_child else None
                    ),

                    level=2 if is_child else 1,
                )
            )

        for line in text.splitlines():

            heading = cls._detect_heading(line)

            if heading is None:
                current_content.append(line)
                continue

            heading_type = heading["type"]
            heading_number = heading["number"]
            heading_title = heading["title"]
            heading_level = heading["level"]

            # Ignore repeated parent headings, including
            # headings marked as "(continued)".
            is_repeated_parent = (
                heading_type == "numbered"
                and heading_level == 1
                and parent_number == heading_number
                and cls._normalize_title(parent_title or "")
                == cls._normalize_title(heading_title)
            )

            if is_repeated_parent:
                continue

            # Save content belonging to the previous section.
            save_current_section()
            current_content = []

            if heading_type == "numbered":

                if heading_level == 1:

                    # New top-level section.
                    parent_title = heading_title
                    parent_number = heading_number

                    current_title = heading_title
                    current_number = heading_number

                else:

                    # Subsection belongs to its top-level section.
                    section_parts = heading_number.split(".")
                    expected_parent_number = section_parts[0]

                    if parent_number != expected_parent_number:
                        parent_title = None
                        parent_number = None

                    current_title = heading_title
                    current_number = heading_number

            elif heading_type == "milestone":

                # Milestone belongs to the current top-level section.
                current_title = heading_title
                current_number = heading_number

            else:

                # Markdown heading starts an independent section.
                parent_title = None
                parent_number = None

                current_title = heading_title
                current_number = None

        # Save the final section.
        save_current_section()

        return sections
