"""Colorado compatibility wrappers over the generic outline pipeline."""

from __future__ import annotations

from akomize.enrich import annotate_sections_from_editor_notes
from akomize.model import Section, Table
from akomize.outline import outline_to_sections
from akomize.pdf import OutlineItem, PositionedTable
from akomize.profiles.generic import parse_numbered_heading


def parse_colorado_heading(title: str) -> tuple[str | None, str | None]:
    """Parse headings like '3.606.1 Basic Cash Assistance'."""
    return parse_numbered_heading(title)


def sections_from_outline(
    items: list[OutlineItem],
    page_text_by_page: list[str] | None = None,
    page_tables_by_page: list[list[PositionedTable | Table]] | None = None,
    page_heading_tops_by_page: list[dict[str, float]] | None = None,
) -> list[Section]:
    """Convert PDF outline items into document sections."""
    sections = outline_to_sections(
        items,
        heading_parser=parse_colorado_heading,
        page_text_by_page=page_text_by_page,
        page_tables_by_page=page_tables_by_page,
        page_heading_tops_by_page=page_heading_tops_by_page,
    )
    return annotate_sections_from_editor_notes(sections)
