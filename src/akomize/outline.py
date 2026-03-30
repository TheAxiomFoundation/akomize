"""Generic helpers for turning PDF outlines into document sections."""

from __future__ import annotations

import re
from collections.abc import Callable

from akomize.model import Paragraph, Section, Table
from akomize.pdf import OutlineItem, PositionedTable

type HeadingParser = Callable[[str], tuple[str | None, str | None]]


def slugify(value: str) -> str:
    """Produce a conservative XML eId fragment."""
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def parse_raw_heading(title: str) -> tuple[str | None, str | None]:
    """Keep the full bookmark title as the section heading."""
    cleaned = title.strip()
    return None, cleaned or None


def _build_heading_anchors(
    item: OutlineItem,
    heading_parser: HeadingParser,
) -> list[str]:
    number, heading = heading_parser(item.title)
    anchors = [item.title.strip()]
    if number and heading:
        anchors.append(f"{number} {heading}")

    seen: set[str] = set()
    unique: list[str] = []
    for anchor in anchors:
        if anchor and anchor not in seen:
            seen.add(anchor)
            unique.append(anchor)
    return unique


def _trim_after_anchor(text: str, anchors: list[str]) -> str:
    matches = [
        (text.find(anchor), anchor) for anchor in anchors if text.find(anchor) != -1
    ]
    if not matches:
        return text
    index, anchor = min(matches, key=lambda item: item[0])
    return text[index + len(anchor) :].lstrip()


def _trim_before_anchor(text: str, anchors: list[str]) -> tuple[str, bool]:
    matches = [
        (text.find(anchor), anchor) for anchor in anchors if text.find(anchor) != -1
    ]
    if not matches:
        return text, False
    index, _anchor = min(matches, key=lambda item: item[0])
    return text[:index].rstrip(), True


def _trim_first_page_text(
    text: str,
    item: OutlineItem,
    heading_parser: HeadingParser,
) -> str:
    return _trim_after_anchor(text, _build_heading_anchors(item, heading_parser))


def _earliest_boundary_item(
    primary: OutlineItem | None,
    secondary: OutlineItem | None,
) -> OutlineItem | None:
    if primary is None:
        return secondary
    if secondary is None:
        return primary
    if primary.page is None:
        return secondary
    if secondary.page is None:
        return primary
    return primary if primary.page <= secondary.page else secondary


def _outline_item_to_section(
    item: OutlineItem,
    heading_parser: HeadingParser,
    source_kind: str,
    inherited_end_page: int | None,
    inherited_boundary_item: OutlineItem | None,
    page_text_by_page: list[str] | None,
    page_tables_by_page: list[list[PositionedTable | Table]] | None,
    page_heading_tops_by_page: list[dict[str, float]] | None,
) -> Section:
    number, heading = heading_parser(item.title)
    eid_source = number or heading or item.title
    boundary_item = _earliest_boundary_item(
        item.children[0] if item.children else None,
        inherited_boundary_item,
    )
    direct_end_page = (
        boundary_item.page
        if boundary_item is not None and boundary_item.page is not None
        else inherited_end_page
    )

    section = Section(
        kind="section",
        eid=f"sec_{slugify(eid_source)}",
        num=number,
        heading=heading,
        page_start=item.page,
        page_end=None,
        source_kind=source_kind,
    )

    section_text_parts: list[str] = []
    start_top: float | None = None
    boundary_top: float | None = None
    if (
        page_heading_tops_by_page
        and section.page_start is not None
        and 1 <= section.page_start <= len(page_heading_tops_by_page)
    ):
        start_top = page_heading_tops_by_page[section.page_start - 1].get(item.title)
        if (
            boundary_item is not None
            and boundary_item.page == section.page_start
            and section.page_start <= len(page_heading_tops_by_page)
        ):
            boundary_top = page_heading_tops_by_page[section.page_start - 1].get(
                boundary_item.title
            )

    if (
        page_text_by_page
        and section.page_start is not None
        and direct_end_page is not None
        and direct_end_page >= section.page_start
    ):
        last_included_page: int | None = None
        for page_number in range(section.page_start, direct_end_page + 1):
            if 1 <= page_number <= len(page_text_by_page):
                text = page_text_by_page[page_number - 1].strip()
                if page_number == section.page_start:
                    text = _trim_first_page_text(text, item, heading_parser).strip()
                if boundary_item and boundary_item.page == page_number:
                    text, found_boundary = _trim_before_anchor(
                        text,
                        _build_heading_anchors(boundary_item, heading_parser),
                    )
                    if page_number != section.page_start and not found_boundary:
                        continue
                if text:
                    section.blocks.append(Paragraph(text=text))
                    section_text_parts.append(text)
                    last_included_page = page_number
                if page_tables_by_page and page_number <= len(page_tables_by_page):
                    for positioned_table in page_tables_by_page[page_number - 1]:
                        if isinstance(positioned_table, Table):
                            table = positioned_table
                            table_top = None
                        else:
                            table = positioned_table.table
                            table_top = positioned_table.top
                        if (
                            page_number == section.page_start
                            and start_top is not None
                            and table_top is not None
                            and table_top < start_top
                        ):
                            continue
                        if (
                            page_number == section.page_start
                            and boundary_top is not None
                            and table_top is not None
                            and table_top >= boundary_top
                        ):
                            continue
                        table_text = " ".join(
                            cell.text.strip()
                            for row in table.rows
                            for cell in row.cells
                            if cell.text.strip()
                        )
                        joined_text = " ".join(section_text_parts)
                        if table_text and table_text in joined_text:
                            continue
                        section.blocks.append(table)
                        last_included_page = page_number
        section.page_end = last_included_page

    children: list[Section] = []
    for index, child in enumerate(item.children):
        child_end_page = inherited_end_page
        next_sibling: OutlineItem | None = None
        for sibling in item.children[index + 1 :]:
            if sibling.page is not None:
                next_sibling = sibling
                child_end_page = sibling.page
                break
        child_boundary_item = _earliest_boundary_item(
            next_sibling,
            inherited_boundary_item,
        )
        children.append(
            _outline_item_to_section(
                child,
                heading_parser,
                source_kind,
                child_end_page,
                child_boundary_item,
                page_text_by_page,
                page_tables_by_page,
                page_heading_tops_by_page,
            )
        )
    section.children = children
    return section


def outline_to_sections(
    items: list[OutlineItem],
    heading_parser: HeadingParser = parse_raw_heading,
    source_kind: str = "bookmark",
    page_text_by_page: list[str] | None = None,
    page_tables_by_page: list[list[PositionedTable | Table]] | None = None,
    page_heading_tops_by_page: list[dict[str, float]] | None = None,
) -> list[Section]:
    """Convert PDF outline items into document sections."""
    document_end_page = len(page_text_by_page) if page_text_by_page else None
    sections: list[Section] = []
    for index, item in enumerate(items):
        item_end_page = document_end_page
        next_sibling: OutlineItem | None = None
        for sibling in items[index + 1 :]:
            if sibling.page is not None:
                next_sibling = sibling
                item_end_page = sibling.page
                break
        sections.append(
            _outline_item_to_section(
                item,
                heading_parser,
                source_kind,
                item_end_page,
                next_sibling,
                page_text_by_page,
                page_tables_by_page,
                page_heading_tops_by_page,
            )
        )
    return sections
