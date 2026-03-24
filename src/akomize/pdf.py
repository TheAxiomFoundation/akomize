"""PDF helpers for extracting structural cues."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class OutlineItem:
    """Bookmark tree item extracted from a PDF."""

    title: str
    page: int | None = None
    children: list["OutlineItem"] = field(default_factory=list)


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
            page = None

        current_parent = OutlineItem(title=title.strip(), page=page)
        result.append(current_parent)

    return result


def extract_outline(pdf_path: str | Path) -> list[OutlineItem]:
    """Extract the bookmark tree from a PDF."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError(
            "pypdf is required for PDF outline extraction"
        ) from exc

    reader = PdfReader(str(pdf_path))
    try:
        outline = reader.outline
    except Exception:
        return []

    if not isinstance(outline, list):
        return []

    return _walk_outline(reader, outline)
