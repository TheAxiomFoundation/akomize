"""Neutral document model used before Akoma Ntoso serialization."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, TypeAlias


@dataclass(slots=True)
class DocumentMeta:
    """High-level metadata required for Akoma Ntoso serialization."""

    title: str
    country: str = "us"
    locality: str | None = None
    document_type: str = "doc"
    subtype: str | None = None
    language: str = "eng"
    work_date: str | None = None
    expression_date: str | None = None
    manifestation_date: str | None = None
    number: str | None = None
    source_href: str | None = None
    source_title: str | None = None
    authority: str = "https://example.org"


@dataclass(slots=True)
class Paragraph:
    """Plain block text."""

    text: str
    eid: str | None = None


@dataclass(slots=True)
class TableCell:
    """A simple table cell."""

    text: str
    header: bool = False


@dataclass(slots=True)
class TableRow:
    """A table row."""

    cells: list[TableCell]


@dataclass(slots=True)
class Table:
    """A simple rectangular table."""

    rows: list[TableRow]
    eid: str | None = None
    heading: str | None = None


Block: TypeAlias = Paragraph | Table


@dataclass(slots=True)
class Section:
    """Hierarchical section node."""

    kind: str = "section"
    eid: str | None = None
    num: str | None = None
    heading: str | None = None
    blocks: list[Block] = field(default_factory=list)
    children: list[Section] = field(default_factory=list)
    page_start: int | None = None
    page_end: int | None = None
    effective_date: str | None = None
    source_kind: Literal["bookmark", "heading", "manual", "table", "unknown"] = (
        "unknown"
    )


@dataclass(slots=True)
class Document:
    """Top-level normalized document."""

    meta: DocumentMeta
    preface: list[Paragraph] = field(default_factory=list)
    body: list[Section] = field(default_factory=list)
