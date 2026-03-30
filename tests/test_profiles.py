from akomize.outline import outline_to_sections, parse_raw_heading
from akomize.pdf import OutlineItem
from akomize.profiles import detect_outline_profile, get_profile
from akomize.profiles.generic import parse_numbered_heading


def test_parse_numbered_heading_splits_number_and_title():
    number, heading = parse_numbered_heading(
        "3.606.1 Basic Cash Assistance [Rev. eff. 3/1/2022]"
    )

    assert number == "3.606.1"
    assert heading == "Basic Cash Assistance"


def test_parse_numbered_heading_supports_labeled_titles():
    number, heading = parse_numbered_heading("Part 3 Income Eligibility")

    assert number == "Part 3"
    assert heading == "Income Eligibility"


def test_parse_numbered_heading_supports_section_prefix_with_dot():
    number, heading = parse_numbered_heading(
        "Section 1. The DC Child Care Subsidy Program"
    )

    assert number == "Section 1"
    assert heading == "The DC Child Care Subsidy Program"


def test_parse_numbered_heading_supports_numeric_prefix_with_dot():
    number, heading = parse_numbered_heading("4. REBATE AMOUNTS")

    assert number == "4"
    assert heading == "REBATE AMOUNTS"


def test_parse_raw_heading_preserves_verbatim_title():
    number, heading = parse_raw_heading("Colorado Works Program Act")

    assert number is None
    assert heading == "Colorado Works Program Act"


def test_detect_outline_profile_prefers_numbered_for_structured_bookmarks():
    outline = [
        OutlineItem(
            title="3.606 Colorado Works Certification and Benefit Calculation",
            page=51,
            children=[OutlineItem(title="3.606.1 Basic Cash Assistance", page=51)],
        )
    ]

    profile = detect_outline_profile(outline)

    assert profile.name == "numbered"


def test_outline_to_sections_uses_raw_profile_without_synthetic_blocks():
    outline = [OutlineItem(title="Colorado Works Program Act", page=44)]

    sections = outline_to_sections(outline, heading_parser=parse_raw_heading)

    assert len(sections) == 1
    assert sections[0].heading == "Colorado Works Program Act"
    assert sections[0].blocks == []
    assert sections[0].page_start == 44


def test_outline_to_sections_parses_dc_manual_root_heading():
    outline = [
        OutlineItem(
            title="Section 1. The DC Child Care Subsidy Program",
            page=1,
            children=[OutlineItem(title="1.1 Introduction", page=2)],
        )
    ]

    sections = outline_to_sections(outline, heading_parser=parse_numbered_heading)

    assert sections[0].num == "Section 1"
    assert sections[0].heading == "The DC Child Care Subsidy Program"
    assert sections[0].children[0].num == "1.1"
    assert sections[0].children[0].heading == "Introduction"


def test_get_profile_rejects_unknown_names():
    try:
        get_profile("missing")
    except ValueError as exc:
        assert "Unknown profile" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
