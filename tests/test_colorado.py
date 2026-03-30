from akomize.pdf import OutlineItem
from akomize.profiles.colorado import parse_colorado_heading, sections_from_outline


def test_parse_colorado_heading_splits_number_and_title():
    number, heading = parse_colorado_heading(
        "3.606.1 Basic Cash Assistance [Rev. eff. 3/1/2022]"
    )

    assert number == "3.606.1"
    assert heading == "Basic Cash Assistance"


def test_sections_from_outline_preserves_hierarchy():
    outline = [
        OutlineItem(
            title="3.606 Colorado Works Certification and Benefit Calculation",
            page=51,
            children=[
                OutlineItem(title="3.606.1 Basic Cash Assistance", page=51),
                OutlineItem(title="3.606.2 Earned Income Disregards", page=53),
            ],
        )
    ]

    sections = sections_from_outline(outline)

    assert len(sections) == 1
    assert sections[0].num == "3.606"
    assert sections[0].heading == "Colorado Works Certification and Benefit Calculation"
    assert len(sections[0].children) == 2
    assert sections[0].children[0].num == "3.606.1"
    assert sections[0].children[0].page_start == 51
    assert sections[0].blocks == []
