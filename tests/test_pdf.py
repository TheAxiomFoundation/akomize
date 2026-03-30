from akomize.model import Table
from akomize.pdf import should_keep_table, table_from_raw_rows


def test_table_from_raw_rows_drops_empty_columns_and_normalizes_cells():
    table = table_from_raw_rows(
        [
            ["", "Header A", None, "Header B"],
            [None, "x", None, "1"],
            [None, "y", None, "2"],
        ]
    )

    assert isinstance(table, Table)
    assert [[cell.text for cell in row.cells] for row in table.rows] == [
        ["Header A", "Header B"],
        ["x", "1"],
        ["y", "2"],
    ]
    assert [cell.header for cell in table.rows[0].cells] == [True, True]


def test_table_from_raw_rows_returns_none_for_empty_tables():
    assert table_from_raw_rows([["", None], ["", ""]]) is None


def test_should_keep_table_rejects_sparse_single_column_noise():
    table = table_from_raw_rows([["Only one thing"], ["Another line"]])

    assert table is not None
    assert should_keep_table(table) is False


def test_should_keep_table_accepts_real_two_column_table():
    table = table_from_raw_rows(
        [
            ["Header A", "Header B"],
            ["x", "1"],
        ]
    )

    assert table is not None
    assert should_keep_table(table) is True
