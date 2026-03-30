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


def test_to_akn_xml_serializes_sections_and_table():
    document = Document(
        meta=DocumentMeta(
            title="Colorado Works Program",
            country="us",
            locality="co",
            document_type="doc",
            subtype="regulation",
            work_date="2024-07-02",
            source_href="https://example.org/colorado.pdf",
        ),
        body=[
            Section(
                eid="sec_3_606_1",
                num="3.606.1",
                heading="Basic Cash Assistance",
                blocks=[
                    Paragraph(
                        text="The basic cash assistance grant shall be determined."
                    ),
                    Table(
                        heading="Colorado Works Standards of Assistance Chart",
                        rows=[
                            TableRow(
                                cells=[
                                    TableCell(text="Children", header=True),
                                    TableCell(text="Need Standard", header=True),
                                ]
                            ),
                            TableRow(
                                cells=[
                                    TableCell(text="2"),
                                    TableCell(text="421"),
                                ]
                            ),
                        ],
                    ),
                ],
            )
        ],
    )

    xml = to_akn_xml(document)

    assert "<akomaNtoso" in xml
    assert '<doc name="doc">' in xml
    assert "Colorado Works Program" in xml
    assert "3.606.1" in xml
    assert "Basic Cash Assistance" in xml
    assert "Colorado Works Standards of Assistance Chart" in xml
    assert "<table" in xml
    assert "Need Standard" in xml


def test_to_akn_xml_serializes_section_effective_date_as_editorial_remark():
    document = Document(
        meta=DocumentMeta(title="Colorado Works Program"),
        body=[
            Section(
                eid="sec_3_606_1_f",
                num="F",
                heading="Determining Eligibility for Basic Cash Assistance",
                effective_date="2024-07-01",
                blocks=[Paragraph(text="Grant standard text.")],
            )
        ],
    )

    xml = to_akn_xml(document)

    assert 'status="editorial"' in xml
    assert "Effective date: 2024-07-01" in xml
