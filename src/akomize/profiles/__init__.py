"""Normalization profiles for document structure extraction."""

from __future__ import annotations

from dataclasses import dataclass

from akomize.enrich import annotate_sections_from_editor_notes
from akomize.outline import HeadingParser, outline_to_sections, parse_raw_heading
from akomize.pdf import OutlineItem
from akomize.profiles.colorado import parse_colorado_heading
from akomize.profiles.generic import parse_numbered_heading


@dataclass(frozen=True, slots=True)
class OutlineProfile:
    """Profile metadata for outline-to-section conversion."""

    name: str
    description: str
    heading_parser: HeadingParser


PROFILES: dict[str, OutlineProfile] = {
    "raw": OutlineProfile(
        name="raw",
        description="Preserve bookmark titles verbatim as headings.",
        heading_parser=parse_raw_heading,
    ),
    "numbered": OutlineProfile(
        name="numbered",
        description="Split common numbered headings into num and heading fields.",
        heading_parser=parse_numbered_heading,
    ),
    "colorado": OutlineProfile(
        name="colorado",
        description="Compatibility alias for Colorado-style numbered headings.",
        heading_parser=parse_colorado_heading,
    ),
}


def list_profiles() -> list[OutlineProfile]:
    """Return available outline profiles in CLI-friendly order."""
    return [PROFILES["raw"], PROFILES["numbered"], PROFILES["colorado"]]


def get_profile(name: str) -> OutlineProfile:
    """Return a named profile or raise a clear error."""
    try:
        return PROFILES[name]
    except KeyError as exc:
        available = ", ".join(profile.name for profile in list_profiles())
        raise ValueError(
            f"Unknown profile '{name}'. Expected one of: {available}"
        ) from exc


def _flatten_titles(items: list[OutlineItem]) -> list[str]:
    titles: list[str] = []
    for item in items:
        titles.append(item.title)
        titles.extend(_flatten_titles(item.children))
    return titles


def detect_outline_profile(items: list[OutlineItem]) -> OutlineProfile:
    """Pick a reasonable default profile from bookmark titles."""
    titles = _flatten_titles(items)
    if not titles:
        return PROFILES["raw"]

    parsed = 0
    for title in titles:
        number, _heading = parse_numbered_heading(title)
        if number is not None:
            parsed += 1

    return PROFILES["numbered"] if parsed / len(titles) >= 0.5 else PROFILES["raw"]


def select_profile(items: list[OutlineItem], name: str = "auto") -> OutlineProfile:
    """Resolve a requested profile name, including auto-detection."""
    if name == "auto":
        return detect_outline_profile(items)
    return get_profile(name)


def sections_from_outline(
    items: list[OutlineItem],
    profile: str = "auto",
    page_text_by_page: list[str] | None = None,
    page_tables_by_page: list[list] | None = None,
    page_heading_tops_by_page: list[dict[str, float]] | None = None,
) -> list:
    """Convert outline items using the requested profile."""
    selected = select_profile(items, profile)
    sections = outline_to_sections(
        items,
        heading_parser=selected.heading_parser,
        page_text_by_page=page_text_by_page,
        page_tables_by_page=page_tables_by_page,
        page_heading_tops_by_page=page_heading_tops_by_page,
    )
    return annotate_sections_from_editor_notes(sections)


__all__ = [
    "OutlineProfile",
    "detect_outline_profile",
    "get_profile",
    "list_profiles",
    "parse_colorado_heading",
    "parse_numbered_heading",
    "sections_from_outline",
    "select_profile",
]
