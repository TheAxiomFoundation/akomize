"""Akoma Ntoso XML serialization."""

from __future__ import annotations

from xml.etree import ElementTree as ET

from akomize.model import Document, Paragraph, Section, Table, TableCell, TableRow

AKN_NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
ET.register_namespace("", AKN_NS)


def qname(local_name: str) -> str:
    """Return a namespace-qualified tag name."""
    return f"{{{AKN_NS}}}{local_name}"


def _append_text(parent: ET.Element, tag: str, text: str | None) -> ET.Element | None:
    if not text:
        return None
    child = ET.SubElement(parent, qname(tag))
    child.text = text
    return child


def _build_work_uri(document: Document) -> str:
    meta = document.meta
    parts = [meta.authority.rstrip("/"), "akn", meta.country]
    if meta.locality:
        parts.append(meta.locality)
    parts.append(meta.document_type)
    if meta.work_date:
        parts.append(meta.work_date)
    if meta.number:
        parts.append(meta.number)
    else:
        parts.append("nn")
    return "/".join(parts)


def _build_expression_uri(document: Document) -> str:
    work_uri = _build_work_uri(document)
    version = meta_date(document.meta.expression_date or document.meta.work_date)
    return f"{work_uri}/{document.meta.language}@{version}"


def _build_manifestation_uri(document: Document) -> str:
    expression_uri = _build_expression_uri(document)
    return f"{expression_uri}.xml"


def meta_date(value: str | None) -> str:
    """Use a conservative placeholder when date is missing."""
    return value or "0001-01-01"


def _serialize_paragraph(parent: ET.Element, paragraph: Paragraph) -> None:
    attrs = {}
    if paragraph.eid:
        attrs["eId"] = paragraph.eid
    node = ET.SubElement(parent, qname("p"), attrs)
    node.text = paragraph.text


def _serialize_table_cell(parent: ET.Element, cell: TableCell) -> None:
    tag = "th" if cell.header else "td"
    node = ET.SubElement(parent, qname(tag))
    node.text = cell.text


def _serialize_table_row(parent: ET.Element, row: TableRow) -> None:
    node = ET.SubElement(parent, qname("tr"))
    for cell in row.cells:
        _serialize_table_cell(node, cell)


def _serialize_table(parent: ET.Element, table: Table) -> None:
    attrs = {}
    if table.eid:
        attrs["eId"] = table.eid
    node = ET.SubElement(parent, qname("table"), attrs)
    if table.heading:
        _append_text(node, "heading", table.heading)
    for row in table.rows:
        _serialize_table_row(node, row)


def _serialize_block(parent: ET.Element, block: Paragraph | Table) -> None:
    if isinstance(block, Paragraph):
        _serialize_paragraph(parent, block)
    else:
        _serialize_table(parent, block)


def _serialize_section(parent: ET.Element, section: Section) -> None:
    attrs = {"name": section.kind}
    if section.eid:
        attrs["eId"] = section.eid
    node = ET.SubElement(parent, qname("hcontainer"), attrs)
    _append_text(node, "num", section.num)
    _append_text(node, "heading", section.heading)
    if section.effective_date:
        remark = ET.SubElement(node, qname("remark"), {"status": "editorial"})
        remark.text = f"Effective date: {section.effective_date}"

    if section.blocks:
        content = ET.SubElement(node, qname("content"))
        for block in section.blocks:
            _serialize_block(content, block)

    for child in section.children:
        _serialize_section(node, child)


def _serialize_meta(parent: ET.Element, document: Document) -> None:
    meta = ET.SubElement(parent, qname("meta"))
    identification = ET.SubElement(
        meta,
        qname("identification"),
        {"source": "#akomize"},
    )

    work = ET.SubElement(identification, qname("FRBRWork"))
    ET.SubElement(work, qname("FRBRthis"), {"value": _build_work_uri(document)})
    ET.SubElement(work, qname("FRBRuri"), {"value": _build_work_uri(document)})
    ET.SubElement(
        work,
        qname("FRBRdate"),
        {"date": meta_date(document.meta.work_date), "name": "generation"},
    )
    ET.SubElement(work, qname("FRBRauthor"), {"href": "#akomize"})
    ET.SubElement(work, qname("FRBRcountry"), {"value": document.meta.country})
    if document.meta.number:
        ET.SubElement(work, qname("FRBRnumber"), {"value": document.meta.number})
    else:
        ET.SubElement(work, qname("FRBRnumber"), {"value": "nn"})
    if document.meta.subtype:
        ET.SubElement(work, qname("FRBRsubtype"), {"value": document.meta.subtype})

    expression = ET.SubElement(identification, qname("FRBRExpression"))
    ET.SubElement(
        expression,
        qname("FRBRthis"),
        {"value": _build_expression_uri(document)},
    )
    ET.SubElement(
        expression,
        qname("FRBRuri"),
        {"value": _build_expression_uri(document)},
    )
    ET.SubElement(
        expression,
        qname("FRBRdate"),
        {
            "date": meta_date(
                document.meta.expression_date or document.meta.work_date
            ),
            "name": "generation",
        },
    )
    ET.SubElement(expression, qname("FRBRauthor"), {"href": "#akomize"})
    ET.SubElement(
        expression,
        qname("FRBRlanguage"),
        {"language": document.meta.language},
    )

    manifestation = ET.SubElement(identification, qname("FRBRManifestation"))
    ET.SubElement(
        manifestation,
        qname("FRBRthis"),
        {"value": _build_manifestation_uri(document)},
    )
    ET.SubElement(
        manifestation,
        qname("FRBRuri"),
        {"value": _build_manifestation_uri(document)},
    )
    ET.SubElement(
        manifestation,
        qname("FRBRdate"),
        {
            "date": meta_date(
                document.meta.manifestation_date
                or document.meta.expression_date
                or document.meta.work_date
            ),
            "name": "generation",
        },
    )
    ET.SubElement(manifestation, qname("FRBRauthor"), {"href": "#akomize"})
    ET.SubElement(manifestation, qname("FRBRformat"), {"value": "application/xml"})

    if document.meta.source_href:
        references = ET.SubElement(meta, qname("references"), {"source": "#akomize"})
        ET.SubElement(
            references,
            qname("TLCReference"),
            {
                "eId": "src1",
                "href": document.meta.source_href,
                "showAs": document.meta.source_title or document.meta.source_href,
                "name": "source",
            },
        )


def to_akn_xml(document: Document) -> str:
    """Serialize a normalized document into Akoma Ntoso XML."""
    root = ET.Element(qname("akomaNtoso"))
    doc = ET.SubElement(root, qname("doc"), {"name": document.meta.document_type})
    _serialize_meta(doc, document)

    _append_text(doc, "preface", None)
    _append_text(doc, "title", document.meta.title)

    main_body = ET.SubElement(doc, qname("mainBody"))
    for paragraph in document.preface:
        _serialize_paragraph(main_body, paragraph)
    for section in document.body:
        _serialize_section(main_body, section)

    return ET.tostring(root, encoding="unicode")
