"""Colorado compatibility wrappers over the generic outline pipeline."""

from __future__ import annotations

from akomize.model import Section
from akomize.outline import outline_to_sections
from akomize.pdf import OutlineItem
from akomize.profiles.generic import parse_numbered_heading


def parse_colorado_heading(title: str) -> tuple[str | None, str | None]:
    """Parse headings like '3.606.1 Basic Cash Assistance'."""
    return parse_numbered_heading(title)


def sections_from_outline(items: list[OutlineItem]) -> list[Section]:
    """Convert PDF outline items into document sections."""
    return outline_to_sections(items, heading_parser=parse_colorado_heading)
