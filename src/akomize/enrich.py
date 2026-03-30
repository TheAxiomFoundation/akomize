"""Post-processing passes for normalized sections."""

from __future__ import annotations

import re

from akomize.model import Paragraph, Section

EDITOR_NOTES_HEADINGS = {"editor's notes", "editor’s notes", "editors notes"}
EFFECTIVE_NOTE_PATTERN = re.compile(
    r"(?P<label>Rule|Rules)\s+"
    r"(?P<refs>.+?)\s+"
    r"(?:(?:emer\.\s+)?rule(?:s)?\s+)?"
    r"eff\.\s+"
    r"(?P<date>\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)


def _normalize_tokens(text: str) -> list[str]:
    tokens = [token for token in re.split(r"[.\s]+", text.strip()) if token]
    return [token.upper() if token.isalpha() else token for token in tokens]


def _normalize_rule_ref(text: str) -> str:
    return ".".join(_normalize_tokens(text)).lower()


def _section_ref_map(sections: list[Section]) -> dict[str, Section]:
    mapping: dict[str, Section] = {}

    def visit(section: Section, prefix: list[str]) -> None:
        tokens = prefix
        if section.num:
            section_tokens = _normalize_tokens(section.num)
            if "." in section.num and any(char.isdigit() for char in section.num):
                tokens = section_tokens
            else:
                tokens = [*prefix, *section_tokens]
            mapping[".".join(tokens).lower()] = section
        for child in section.children:
            visit(child, tokens)

    for section in sections:
        visit(section, [])
    return mapping


def _is_editors_notes(section: Section) -> bool:
    normalized = (section.heading or "").strip().lower()
    return normalized in EDITOR_NOTES_HEADINGS


def _iter_note_paragraphs(section: Section) -> list[str]:
    paragraphs: list[str] = []
    for block in section.blocks:
        if isinstance(block, Paragraph) and block.text.strip():
            paragraphs.append(block.text.strip())
    for child in section.children:
        paragraphs.extend(_iter_note_paragraphs(child))
    return paragraphs


def _split_rule_refs(text: str) -> list[str]:
    normalized = re.sub(r"\s+(?:and|&)\s+", ",", text.strip(), flags=re.IGNORECASE)
    return [part.strip() for part in normalized.split(",") if part.strip()]


def _to_iso_date(value: str) -> str:
    month, day, year = value.split("/")
    return f"{year}-{month.zfill(2)}-{day.zfill(2)}"


def annotate_sections_from_editor_notes(sections: list[Section]) -> list[Section]:
    """Attach editor-note effective dates to matching sections when possible."""
    note_sections = [section for section in sections if _is_editors_notes(section)]
    if not note_sections:
        return sections

    section_map = _section_ref_map(sections)
    for note_section in note_sections:
        for paragraph in _iter_note_paragraphs(note_section):
            for match in EFFECTIVE_NOTE_PATTERN.finditer(paragraph):
                effective_date = _to_iso_date(match.group("date"))
                for rule_ref in _split_rule_refs(match.group("refs")):
                    section = section_map.get(_normalize_rule_ref(rule_ref))
                    if section is None:
                        continue
                    if (
                        section.effective_date is None
                        or effective_date > section.effective_date
                    ):
                        section.effective_date = effective_date
    return sections
