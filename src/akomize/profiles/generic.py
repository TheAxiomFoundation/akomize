"""Generic outline-heading parsers for legal and regulatory documents."""

from __future__ import annotations

import re

BRACKETED_SUFFIX_RE = re.compile(r"\s+\[[^\]]+\]\s*$")
LABELED_HEADING_RE = re.compile(
    r"^(?P<label>title|chapter|part|article|section|rule|appendix)\s+"
    r"(?P<num>[A-Za-z0-9]+(?:[.\-][A-Za-z0-9]+)*)"
    r"(?:(?:\.\s+|\s*[-:]\s*|\s+)(?P<title>.*))?$",
    re.IGNORECASE,
)
NUMERIC_HEADING_RE = re.compile(
    r"^(?P<num>\d+(?:[.\-]\d+)*(?:\([A-Za-z0-9]+\))?)"
    r"(?:(?:\.\s+|\s*[-:]\s*|\s+)(?P<title>.*))?$"
)


def _clean_heading_title(title: str) -> str:
    return BRACKETED_SUFFIX_RE.sub("", title.strip()).strip()


def parse_numbered_heading(title: str) -> tuple[str | None, str | None]:
    """Parse common legal headings such as '3.606.1 Basic Cash Assistance'."""
    cleaned = _clean_heading_title(title)
    if not cleaned:
        return None, None

    labeled = LABELED_HEADING_RE.match(cleaned)
    if labeled:
        label = labeled.group("label").title()
        number = labeled.group("num")
        heading = (labeled.group("title") or "").strip() or None
        return f"{label} {number}", heading

    numbered = NUMERIC_HEADING_RE.match(cleaned)
    if numbered:
        number = numbered.group("num")
        heading = (numbered.group("title") or "").strip() or None
        return number, heading

    return None, cleaned
