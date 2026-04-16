from akomize.outline import outline_to_sections
from akomize.pdf import OutlineItem, PositionedTable, table_from_raw_rows
from akomize.profiles.generic import parse_numbered_heading


def test_outline_to_sections_populates_blocks_from_page_ranges():
    outline = [
        OutlineItem(
            title="Section 1. Parent",
            page=1,
            children=[
                OutlineItem(title="1.1 Child A", page=2),
                OutlineItem(title="1.2 Child B", page=3),
            ],
        )
    ]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "Parent intro",
            "Child A text",
            "Child B text",
        ],
    )

    assert sections[0].page_start == 1
    assert sections[0].page_end == 1
    assert [block.text for block in sections[0].blocks] == ["Parent intro"]

    assert sections[0].children[0].page_start == 2
    assert sections[0].children[0].page_end == 2
    assert [block.text for block in sections[0].children[0].blocks] == ["Child A text"]

    assert sections[0].children[1].page_start == 3
    assert sections[0].children[1].page_end == 3
    assert [block.text for block in sections[0].children[1].blocks] == ["Child B text"]


def test_outline_to_sections_extends_last_sibling_to_document_end():
    outline = [
        OutlineItem(title="1.0 First", page=1),
        OutlineItem(title="2.0 Second", page=3),
    ]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "First page one",
            "First page two",
            "Second page one",
            "Second page two",
        ],
    )

    assert sections[0].page_end == 2
    assert [block.text for block in sections[0].blocks] == [
        "First page one",
        "First page two",
    ]

    assert sections[1].page_end == 4
    assert [block.text for block in sections[1].blocks] == [
        "Second page one",
        "Second page two",
    ]


def test_outline_to_sections_trims_prior_text_before_current_heading():
    outline = [OutlineItem(title="3.606.1 Basic Cash Assistance", page=1)]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "3.605.5 Child Support Income",
                    "Prior section text",
                    "3.606.1 Basic Cash Assistance",
                    "Current section text",
                    "Current section line two",
                ]
            )
        ],
    )

    assert [block.text for block in sections[0].blocks] == [
        "Current section text\nCurrent section line two"
    ]


def test_outline_to_sections_splits_same_page_siblings():
    outline = [
        OutlineItem(title="1.0 First", page=1),
        OutlineItem(title="2.0 Second", page=1),
    ]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "1.0 First",
                    "First body line",
                    "2.0 Second",
                    "Second body line",
                ]
            )
        ],
    )

    assert sections[0].page_end == 1
    assert [block.text for block in sections[0].blocks] == ["First body line"]
    assert sections[1].page_end == 1
    assert [block.text for block in sections[1].blocks] == ["Second body line"]


def test_outline_to_sections_splits_same_page_parent_and_child():
    outline = [
        OutlineItem(
            title="Section 1. Parent",
            page=1,
            children=[OutlineItem(title="1.1 Child", page=1)],
        )
    ]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "Section 1. Parent",
                    "Parent intro",
                    "1.1 Child",
                    "Child body",
                ]
            )
        ],
    )

    assert sections[0].page_end == 1
    assert [block.text for block in sections[0].blocks] == ["Parent intro"]
    assert sections[0].children[0].page_end == 1
    assert [block.text for block in sections[0].children[0].blocks] == ["Child body"]


def test_outline_to_sections_attaches_page_tables():
    outline = [OutlineItem(title="1.0 First", page=1)]
    table = table_from_raw_rows(
        [
            ["Header A", "Header B"],
            ["x", "1"],
        ]
    )

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=["1.0 First\nFirst page one"],
        page_tables_by_page=[[table]],
    )

    assert [type(block).__name__ for block in sections[0].blocks] == [
        "Paragraph",
        "Table",
    ]
    assert sections[0].blocks[1].rows[1].cells[0].text == "x"


def test_outline_to_sections_drops_table_when_page_text_already_contains_it():
    outline = [OutlineItem(title="1.0 First", page=1)]
    table = table_from_raw_rows(
        [
            ["Header A", "Header B"],
            ["x", "1"],
        ]
    )

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=["1.0 First\nHeader A Header B x 1"],
        page_tables_by_page=[[table]],
    )

    assert [type(block).__name__ for block in sections[0].blocks] == ["Paragraph"]


def test_outline_to_sections_filters_same_page_tables_by_heading_tops():
    outline = [
        OutlineItem(title="1.0 First", page=1),
        OutlineItem(title="2.0 Second", page=1),
    ]
    first_table = table_from_raw_rows([["A", "B"], ["1", "2"]])
    second_table = table_from_raw_rows([["C", "D"], ["3", "4"]])

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=["1.0 First\n2.0 Second"],
        page_tables_by_page=[
            [
                PositionedTable(table=first_table, top=40, bottom=90),
                PositionedTable(table=second_table, top=140, bottom=190),
            ]
        ],
        page_heading_tops_by_page=[
            {
                "1.0 First": 10,
                "2.0 Second": 100,
            }
        ],
    )

    assert [type(block).__name__ for block in sections[0].blocks] == ["Table"]
    assert sections[0].blocks[0].rows[0].cells[0].text == "A"
    assert [type(block).__name__ for block in sections[1].blocks] == ["Table"]
    assert sections[1].blocks[0].rows[0].cells[0].text == "C"


def test_outline_to_sections_filters_same_page_parent_child_tables_by_heading_tops():
    outline = [
        OutlineItem(
            title="Section 1. Parent",
            page=1,
            children=[OutlineItem(title="1.1 Child", page=1)],
        )
    ]
    parent_table = table_from_raw_rows([["P", "Q"], ["5", "6"]])
    child_table = table_from_raw_rows([["R", "S"], ["7", "8"]])

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=["Section 1. Parent\n1.1 Child"],
        page_tables_by_page=[
            [
                PositionedTable(table=parent_table, top=30, bottom=80),
                PositionedTable(table=child_table, top=130, bottom=180),
            ]
        ],
        page_heading_tops_by_page=[
            {
                "Section 1. Parent": 10,
                "1.1 Child": 100,
            }
        ],
    )

    assert [type(block).__name__ for block in sections[0].blocks] == ["Table"]
    assert sections[0].blocks[0].rows[0].cells[0].text == "P"
    assert [type(block).__name__ for block in sections[0].children[0].blocks] == [
        "Table"
    ]
    assert sections[0].children[0].blocks[0].rows[0].cells[0].text == "R"


def test_outline_to_sections_splits_lettered_manual_subsections_into_children():
    outline = [OutlineItem(title="3.606.1 Basic Cash Assistance", page=1)]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "3.606.1 Basic Cash Assistance",
                    "A. Payment of Basic Cash Assistance Grants",
                    "B. Unreimbursed Public Assistance",
                    "C. Recipient's Right to Decide",
                ]
            )
        ],
    )

    assert sections[0].blocks == []
    assert [child.num for child in sections[0].children] == ["A", "B", "C"]
    assert [child.blocks[0].text for child in sections[0].children] == [
        "Payment of Basic Cash Assistance Grants",
        "Unreimbursed Public Assistance",
        "Recipient's Right to Decide",
    ]


def test_outline_to_sections_same_page_siblings_distinct_numbers_shared_word():
    """Two sibling sections on one page sharing a heading word but distinct numbers.

    The full bookmark title (``"1.0 Duplicate"`` vs ``"2.0 Duplicate"``)
    differs, so the current first-occurrence anchor match correctly picks out
    each section's body.
    """
    outline = [
        OutlineItem(title="1.0 Duplicate", page=1),
        OutlineItem(title="2.0 Duplicate", page=1),
    ]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "1.0 Duplicate",
                    "First body",
                    "2.0 Duplicate",
                    "Second body",
                ]
            )
        ],
    )

    assert [block.text for block in sections[0].blocks] == ["First body"]
    assert [block.text for block in sections[1].blocks] == ["Second body"]


def test_outline_to_sections_same_page_siblings_with_identical_titles_is_ambiguous():
    """Two sections on one page with *identical* bookmark titles.

    This documents a known limitation of the naive ``str.find``-based anchor
    matching in ``_build_heading_anchors`` / ``_trim_after_anchor`` /
    ``_trim_before_anchor``: because the titles are identical, both sections
    resolve to the *first* textual occurrence of the anchor. The first section
    gets the right body, but the second section's "trim before anchor" step
    matches the first occurrence (already consumed) and so the second section
    ends up containing duplicated content.

    NOTE: This test locks in the current (buggy) behavior rather than the
    desired behavior. Fixing this requires design review — see PR description.
    """
    outline = [
        OutlineItem(title="1.0 Same Heading", page=1),
        OutlineItem(title="1.0 Same Heading", page=1),
    ]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "1.0 Same Heading",
                    "First body",
                    "1.0 Same Heading",
                    "Second body",
                ]
            )
        ],
    )

    assert [block.text for block in sections[0].blocks] == ["First body"]
    # Currently the second section re-captures the first occurrence. This is
    # undesirable but is the current behavior; fixing it is tracked as a
    # separate design task.
    assert sections[1].blocks[0].text == "First body\n1.0 Same Heading\nSecond body"


def test_outline_to_sections_anchor_matches_body_text_before_real_heading():
    """Anchor-trim matches an earlier textual occurrence of the heading.

    When the heading text happens to appear inside prose above the true
    heading (e.g. a cross-reference like ``See Section 2.0 Eligibility
    below``), the naive ``str.find`` logic in ``_trim_first_page_text`` /
    ``_trim_after_anchor`` matches the body-text occurrence and retains the
    real heading line inside the section body.

    NOTE: This test locks in the current (buggy) behavior rather than the
    desired behavior. Fixing it requires design review - see PR description.
    """
    outline = [OutlineItem(title="2.0 Eligibility", page=1)]

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "See Section 2.0 Eligibility below for details.",
                    "2.0 Eligibility",
                    "Actual body starts here.",
                ]
            )
        ],
    )

    # Current behavior: trims at the first occurrence (inside the prose),
    # leaving the real heading and body both in the content.
    assert sections[0].blocks[0].text == (
        "below for details.\n2.0 Eligibility\nActual body starts here."
    )


def test_outline_to_sections_keeps_following_table_with_table_introducing_subsection():
    outline = [OutlineItem(title="3.606.1 Basic Cash Assistance", page=1)]
    table = table_from_raw_rows(
        [
            ["Children", "Grant"],
            ["1", "165"],
        ]
    )

    sections = outline_to_sections(
        outline,
        heading_parser=parse_numbered_heading,
        page_text_by_page=[
            "\n".join(
                [
                    "3.606.1 Basic Cash Assistance",
                    (
                        "F. Determining Eligibility for Basic Cash Assistance Grant "
                        "Based on the Need Standard:"
                    ),
                    "G. Pregnancy Allowance",
                ]
            )
        ],
        page_tables_by_page=[[table]],
    )

    assert [child.num for child in sections[0].children] == ["F", "G"]
    assert [type(block).__name__ for block in sections[0].children[0].blocks] == [
        "Paragraph",
        "Table",
    ]
    assert sections[0].children[0].blocks[1].rows[1].cells[1].text == "165"
    assert [type(block).__name__ for block in sections[0].children[1].blocks] == [
        "Paragraph"
    ]
