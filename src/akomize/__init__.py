"""akomize package."""

from akomize.akn import to_akn_xml
from akomize.model import (
    Document,
    DocumentMeta,
    Paragraph,
    Section,
    Table,
    TableCell,
    TableRow,
)
from akomize.pdf import OutlineItem, extract_outline

__all__ = [
    "Document",
    "DocumentMeta",
    "OutlineItem",
    "Paragraph",
    "Section",
    "Table",
    "TableCell",
    "TableRow",
    "extract_outline",
    "to_akn_xml",
]

__version__ = "0.1.0"
