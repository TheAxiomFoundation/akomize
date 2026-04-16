"""PDF helpers for extracting structural cues."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from akomize.model import Table, TableCell, TableRow

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class OutlineItem:
    """Bookmark tree item extracted from a PDF."""

    title: str
    page: int | None = None
    children: list["OutlineItem"] = field(default_factory=list)


@dataclass(slots=True)
class PositionedTable:
    """A normalized table with its vertical position on the page."""

    table: Table
    top: float
    bottom: float


def _walk_outline(reader: object, items: list[object]) -> list[OutlineItem]:
    result: list[OutlineItem] = []
    current_parent: OutlineItem | None = None

    for item in items:
        if isinstance(item, list):
            if current_parent is not None:
                current_parent.children.extend(_walk_outline(reader, item))
            continue

        title = getattr(item, "title", None)
        if not title:
            continue

        page = None
        try:
            page = reader.get_destination_page_number(item) + 1
        except Exception:
            logger.warning(
                "Failed to resolve destination page for outline item %r",
                title,
                exc_info=True,
            )
            page = None

        current_parent = OutlineItem(title=title.strip(), page=page)
        result.append(current_parent)

    return result


def extract_outline(pdf_path: str | Path) -> list[OutlineItem]:
    """Extract the bookmark tree from a PDF."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required for PDF outline extraction") from exc

    reader = PdfReader(str(pdf_path))
    try:
        outline = reader.outline
    except Exception:
        logger.warning("Failed to read outline from %s", pdf_path, exc_info=True)
        return []

    if not isinstance(outline, list):
        return []

    return _walk_outline(reader, outline)


def extract_page_text(pdf_path: str | Path) -> list[str]:
    """Extract plain text from each PDF page."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required for PDF text extraction") from exc

    reader = PdfReader(str(pdf_path))
    pages: list[str] = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return pages


def table_from_raw_rows(raw_rows: list[list[str | None]]) -> Table | None:
    """Convert raw table rows into a normalized Table object."""
    if not raw_rows:
        return None

    width = max((len(row) for row in raw_rows), default=0)
    normalized_rows = [
        [(cell or "").strip() for cell in row] + [""] * (width - len(row))
        for row in raw_rows
    ]

    keep_columns = [
        index for index in range(width) if any(row[index] for row in normalized_rows)
    ]
    if not keep_columns:
        return None

    rows: list[TableRow] = []
    for row_index, row in enumerate(normalized_rows):
        cells = [row[index] for index in keep_columns]
        if not any(cells):
            continue
        rows.append(
            TableRow(
                cells=[TableCell(text=cell, header=row_index == 0) for cell in cells]
            )
        )

    if not rows:
        return None
    return Table(rows=rows)


def should_keep_table(table: Table) -> bool:
    """Filter obvious table noise from layout extraction."""
    if len(table.rows) < 2:
        return False

    column_count = max((len(row.cells) for row in table.rows), default=0)
    if column_count < 2:
        return False

    nonempty_cells = sum(
        1 for row in table.rows for cell in row.cells if cell.text.strip()
    )
    return nonempty_cells >= 4


def extract_page_heading_tops(
    pdf_path: str | Path,
    outline_items: list[OutlineItem],
    heading_parser,
) -> list[dict[str, float]]:
    """Find approximate heading top positions for outline items on each page."""
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError(
            "pdfplumber is required for PDF heading position extraction"
        ) from exc

    def flatten(items: list[OutlineItem]) -> list[OutlineItem]:
        result: list[OutlineItem] = []
        for item in items:
            result.append(item)
            result.extend(flatten(item.children))
        return result

    def build_anchors(item: OutlineItem) -> list[list[str]]:
        number, heading = heading_parser(item.title)
        phrases = [item.title.strip()]
        if number and heading:
            phrases.append(f"{number} {heading}")
        anchors: list[list[str]] = []
        seen: set[tuple[str, ...]] = set()
        for phrase in phrases:
            tokens = tuple(token.lower() for token in phrase.split() if token)
            if tokens and tokens not in seen:
                seen.add(tokens)
                anchors.append(list(tokens))
        return anchors

    def find_anchor_top(words: list[dict], anchor_tokens: list[str]) -> float | None:
        if not anchor_tokens:
            return None
        lowered = [str(word["text"]).lower() for word in words]
        for start in range(0, len(lowered) - len(anchor_tokens) + 1):
            if lowered[start : start + len(anchor_tokens)] == anchor_tokens:
                return min(
                    float(words[index]["top"])
                    for index in range(start, start + len(anchor_tokens))
                )
        return None

    with pdfplumber.open(str(pdf_path)) as pdf:
        heading_tops_by_page: list[dict[str, float]] = [dict() for _ in pdf.pages]
        for item in flatten(outline_items):
            if item.page is None or item.page < 1 or item.page > len(pdf.pages):
                continue
            words = pdf.pages[item.page - 1].extract_words()
            for anchor_tokens in build_anchors(item):
                top = find_anchor_top(words, anchor_tokens)
                if top is not None:
                    heading_tops_by_page[item.page - 1][item.title] = top
                    break
    return heading_tops_by_page


def extract_page_tables(pdf_path: str | Path) -> list[list[PositionedTable]]:
    """Extract normalized tables from each PDF page using pdfplumber."""
    try:
        import pdfplumber
    except ImportError as exc:
        raise RuntimeError("pdfplumber is required for PDF table extraction") from exc

    pages: list[list[PositionedTable]] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            tables: list[PositionedTable] = []
            for found_table in page.find_tables():
                table = table_from_raw_rows(found_table.extract())
                if table is not None and should_keep_table(table):
                    top = float(found_table.bbox[1])
                    bottom = float(found_table.bbox[3])
                    tables.append(PositionedTable(table=table, top=top, bottom=bottom))
            pages.append(tables)
    return pages
