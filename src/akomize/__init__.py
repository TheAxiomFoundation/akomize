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
from akomize.outline import outline_to_sections, parse_raw_heading
from akomize.pdf import OutlineItem, extract_outline
from akomize.profiles import (
    detect_outline_profile,
    list_profiles,
    parse_numbered_heading,
    select_profile,
)

__all__ = [
    "Document",
    "DocumentMeta",
    "OutlineItem",
    "Paragraph",
    "Section",
    "Table",
    "TableCell",
    "TableRow",
    "detect_outline_profile",
    "extract_outline",
    "list_profiles",
    "outline_to_sections",
    "parse_numbered_heading",
    "parse_raw_heading",
    "select_profile",
    "to_akn_xml",
]

__version__ = "0.2.0"
