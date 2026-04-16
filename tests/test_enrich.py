"""Tests for :mod:`akomize.enrich`."""

from __future__ import annotations

from akomize.enrich import _to_iso_date, annotate_sections_from_editor_notes
from akomize.model import Paragraph, Section


def test_to_iso_date_valid_slash_date():
    assert _to_iso_date("07/15/2024") == "2024-07-15"


def test_to_iso_date_single_digit_slash_date():
    assert _to_iso_date("7/5/2024") == "2024-07-05"


def test_to_iso_date_iso_passthrough():
    assert _to_iso_date("2024-07-15") == "2024-07-15"


def test_to_iso_date_strips_whitespace():
    assert _to_iso_date("  07/15/2024  ") == "2024-07-15"


def test_to_iso_date_malformed_returns_none():
    assert _to_iso_date("not-a-date") is None


def test_to_iso_date_out_of_range_returns_none():
    # strptime rejects month=13 with ValueError.
    assert _to_iso_date("13/40/2024") is None


def test_to_iso_date_empty_returns_none():
    assert _to_iso_date("") is None
    assert _to_iso_date("   ") is None


def test_to_iso_date_none_returns_none():
    assert _to_iso_date(None) is None


def test_to_iso_date_non_slash_non_iso_returns_none():
    assert _to_iso_date("July 15, 2024") is None
    assert _to_iso_date("2024/07/15") is None


def test_annotate_sections_from_editor_notes_skips_bad_date():
    """A malformed date in an editor note shouldn't crash enrichment."""
    # Build a rule section we could attach a date to.
    rule_section = Section(
        kind="section",
        eid="sec_3_606_1",
        num="3.606.1",
        heading="Basic Cash Assistance",
    )
    # Build an editor-notes section whose paragraph matches the regex but with
    # a syntactically malformed (yet regex-matching) date.
    #
    # The EFFECTIVE_NOTE_PATTERN requires \d{2}/\d{2}/\d{4}, so a regex-matching
    # but semantically invalid date is "13/40/2024".
    notes_section = Section(
        kind="section",
        eid="sec_editors_notes",
        heading="Editor's Notes",
        blocks=[Paragraph(text="Rule 3.606.1 eff. 13/40/2024")],
    )

    result = annotate_sections_from_editor_notes([rule_section, notes_section])

    # Bad date does not crash and does not populate effective_date.
    assert result[0].effective_date is None


def test_annotate_sections_from_editor_notes_mutates_in_place():
    """The function mutates Section objects in place (documented behavior)."""
    rule_section = Section(
        kind="section",
        eid="sec_3_606_1",
        num="3.606.1",
        heading="Basic Cash Assistance",
    )
    notes_section = Section(
        kind="section",
        eid="sec_editors_notes",
        heading="Editor's Notes",
        blocks=[Paragraph(text="Rule 3.606.1 eff. 07/15/2024")],
    )
    sections = [rule_section, notes_section]

    result = annotate_sections_from_editor_notes(sections)

    # Same list, same objects - mutation is in place.
    assert result is sections
    assert result[0] is rule_section
    assert rule_section.effective_date == "2024-07-15"
