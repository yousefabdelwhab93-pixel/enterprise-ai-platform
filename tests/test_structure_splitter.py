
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


def test_empty_text():

    sections = StructureAwareSplitter.split_into_sections("")

    assert sections == []


def test_document_without_headings():

    text = "This is a normal document without headings."

    sections = StructureAwareSplitter.split_into_sections(text)

    assert len(sections) == 1
    assert sections[0].title == "Introduction"
    assert sections[0].content == text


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


def test_arabic_numbered_sections():

    text = """
1. إدارة المستخدمين

إنشاء الحسابات وتسجيل الدخول.

1.1 إنشاء حساب

إدخال بيانات المستخدم.

1.2 إدارة الصلاحيات

تحديد صلاحيات المستخدمين.

2. إدارة المستندات

رفع الملفات ومعالجتها.
"""

    sections = StructureAwareSplitter.split_into_sections(text)

    assert len(sections) == 4

    assert sections[0].title == "إدارة المستخدمين"
    assert sections[0].section_number == "1"

    assert sections[1].title == "إنشاء حساب"
    assert sections[1].parent_number == "1"
    assert sections[1].level == 2

    assert sections[2].parent_number == "1"

    assert sections[3].title == "إدارة المستندات"
    assert sections[3].section_number == "2"


if __name__ == "__main__":

    test_numbered_sections()
    test_milestone_headings()
    test_markdown_headings()
    test_empty_text()
    test_document_without_headings()
    test_parent_child_hierarchy()
    test_repeated_continued_heading()
    test_arabic_numbered_sections()

    print("\nAll Structure Splitter Tests Passed")
