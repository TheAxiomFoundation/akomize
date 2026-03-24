"""Helpers for bookmarked Colorado regulation PDFs."""

from __future__ import annotations

import re

from akomize.model import Paragraph, Section
from akomize.pdf import OutlineItem

HEADING_RE = re.compile(
    r"^(?P<num>\d+(?:\.\d+)*)(?:\s+(?P<title>.*?))?(?:\s+\[.*\])?$"
)


def slugify(value: str) -> str:
    """Produce a conservative XML eId fragment."""
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def parse_colorado_heading(title: str) -> tuple[str | None, str | None]:
    """Parse headings like '3.606.1 Basic Cash Assistance'."""
    match = HEADING_RE.match(title.strip())
    if not match:
        return None, title.strip() or None
    number = match.group("num")
    heading = (match.group("title") or "").strip() or None
    return number, heading


def _outline_item_to_section(item: OutlineItem) -> Section:
    number, heading = parse_colorado_heading(item.title)
    eid_source = number or item.title
    section = Section(
        kind="section",
        eid=f"sec_{slugify(eid_source)}",
        num=number,
        heading=heading or item.title,
        page_start=item.page,
        source_kind="bookmark",
    )
    if item.page is not None:
        section.blocks.append(Paragraph(text=f"Source begins on PDF page {item.page}."))
    section.children = [_outline_item_to_section(child) for child in item.children]
    return section


def sections_from_outline(items: list[OutlineItem]) -> list[Section]:
    """Convert PDF outline items into document sections."""
    return [_outline_item_to_section(item) for item in items]
