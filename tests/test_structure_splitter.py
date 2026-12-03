
from backend.app.services.document_processing.structure_splitter import (
    StructureAwareSplitter,
)


def test_numbered_sections():

    text = """
1. Executive Summary

This is the executive summary.

2. Product Direction

This describes the product direction.

3. Work Completed

3.1 Development Environment

Python and FastAPI are used.
"""

    sections = StructureAwareSplitter.split_into_sections(text)

    assert len(sections) == 3

    assert sections[0].title == "Executive Summary"
    assert sections[0].section_number == "1"

    assert sections[1].title == "Product Direction"
    assert sections[1].section_number == "2"

    assert sections[2].title == "Development Environment"
    assert sections[2].section_number == "3.1"

    assert sections[2].parent_number == "3"
    assert sections[2].parent_title == "Work Completed"
    assert sections[2].level == 2

    print("Numbered Sections Test Passed")


def test_milestone_headings():

    text = """
M1 — Actual File Upload & Storage

Implement file upload.

M2 — Document Ingestion

Extract and clean text.
"""

    sections = StructureAwareSplitter.split_into_sections(text)

    assert len(sections) == 2

    assert sections[0].section_number == "M1"
    assert sections[0].title == "Actual File Upload & Storage"

    assert sections[1].section_number == "M2"
    assert sections[1].title == "Document Ingestion"

    print("Milestone Headings Test Passed")


def test_markdown_headings():

    text = """
## Architecture

Modular monolith.

### Database

PostgreSQL.
"""

    sections = StructureAwareSplitter.split_into_sections(text)

    assert len(sections) == 2

    assert sections[0].title == "Architecture"
    assert sections[1].title == "Database"

    print("Markdown Headings Test Passed")


def test_empty_text():

    sections = StructureAwareSplitter.split_into_sections("")

    assert sections == []

    print("Empty Text Test Passed")


def test_document_without_headings():

    text = "This is a normal document without headings."

    sections = StructureAwareSplitter.split_into_sections(text)

    assert len(sections) == 1
    assert sections[0].title == "Introduction"
    assert sections[0].content == text

    print("Document Without Headings Test Passed")


def test_parent_child_hierarchy():

    text = """
3. Work Completed

3. Work Completed (continued)

3.1 Development Environment

Python and FastAPI.

3.2 Backend Foundation

PostgreSQL and SQLAlchemy.

7. Recommended Next Milestones

M1 — Actual File Upload & Storage

Implement file upload.

M2 — Document Ingestion

Extract and clean text.
"""

    sections = StructureAwareSplitter.split_into_sections(text)

    development = next(
        section for section in sections
        if section.section_number == "3.1"
    )

    assert development.parent_number == "3"
    assert development.parent_title == "Work Completed"
    assert development.level == 2

    backend = next(
        section for section in sections
        if section.section_number == "3.2"
    )

    assert backend.parent_number == "3"

    upload = next(
        section for section in sections
        if section.section_number == "M1"
    )

    assert upload.parent_number == "7"
    assert upload.parent_title == "Recommended Next Milestones"
    assert upload.level == 2

    ingestion = next(
        section for section in sections
        if section.section_number == "M2"
    )

    assert ingestion.parent_number == "7"
    assert ingestion.parent_title == "Recommended Next Milestones"

    print("Parent-Child Hierarchy Test Passed")


def test_repeated_continued_heading():

    text = """
3. Work Completed

3. Work Completed (continued)

3.1 Development Environment

Python setup.
"""

    sections = StructureAwareSplitter.split_into_sections(text)

    assert len(sections) == 1
    assert sections[0].section_number == "3.1"
    assert sections[0].parent_number == "3"
    assert sections[0].parent_title == "Work Completed"

    print("Repeated Heading Test Passed")


if __name__ == "__main__":

    test_numbered_sections()
    test_milestone_headings()
    test_markdown_headings()
    test_empty_text()
    test_document_without_headings()

    test_parent_child_hierarchy()
    test_repeated_continued_heading()

    print("\nAll Structure Splitter Tests Passed")
