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


def test_sections_from_outline_applies_latest_effective_date_from_editors_notes():
    outline = [
        OutlineItem(
            title="3.606 Colorado Works Certification and Benefit Calculation",
            page=1,
            children=[OutlineItem(title="3.606.1 Basic Cash Assistance", page=1)],
        ),
        OutlineItem(title="Editor's Notes", page=2),
    ]

    sections = sections_from_outline(
        outline,
        page_text_by_page=[
            "\n".join(
                [
                    "3.606.1 Basic Cash Assistance",
                    (
                        "F. Determining Eligibility for Basic Cash Assistance "
                        "Grant Based on the Need Standard:"
                    ),
                    "G. Pregnancy Allowance",
                ]
            ),
            "\n".join(
                [
                    "Editor's Notes",
                    "Rule 3.606.1 F emer. rule eff. 06/03/2022.",
                    "Rule 3.606.1 F eff. 08/30/2022.",
                    "Rule 3.606.1 F eff. 07/01/2024.",
                ]
            ),
        ],
    )

    child_f = next(
        child for child in sections[0].children[0].children if child.num == "F"
    )
    assert child_f.effective_date == "2024-07-01"
