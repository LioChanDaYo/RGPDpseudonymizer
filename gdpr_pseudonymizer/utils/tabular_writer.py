"""Structured writers for tabular file formats (Excel, CSV, text).

Writes a TabularDocument back to disk in the specified format,
preserving cell structure from the original file.
"""

from __future__ import annotations

import csv
from pathlib import Path

from gdpr_pseudonymizer.exceptions import FileProcessingError
from gdpr_pseudonymizer.utils.file_handler import (
    HAS_OPENPYXL,
    check_writable,
    get_file_extension,
)
from gdpr_pseudonymizer.utils.tabular_reader import TabularDocument
from gdpr_pseudonymizer.utils.text_form import composed


def _require_openpyxl() -> None:
    """Raise write_excel's message when openpyxl is not installed (Story
    21.1: the same words for the check before the review)."""
    if not HAS_OPENPYXL:
        raise FileProcessingError(
            "Excel output requires 'openpyxl'. "
            "Install with: pip install gdpr-pseudonymizer[excel]"
        )


def write_excel(tabular_doc: TabularDocument, output_path: str) -> None:
    """Write a TabularDocument to an Excel (.xlsx) file.

    Creates a new workbook with sheets matching the original structure.
    Formulas are not preserved — output contains static values only.

    Args:
        tabular_doc: Document with cell data to write
        output_path: Path to write the .xlsx file

    Raises:
        FileProcessingError: If openpyxl not installed or write fails
    """
    _require_openpyxl()

    import openpyxl  # type: ignore[import-untyped]

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        wb = openpyxl.Workbook()
        try:
            # Remove default sheet — we'll create our own
            if wb.worksheets:
                wb.remove(wb.worksheets[0])

            # Create sheets
            sheets_created: dict[str, openpyxl.worksheet.worksheet.Worksheet] = {}
            for sheet_name in tabular_doc.sheet_names:
                ws = wb.create_sheet(title=sheet_name)
                sheets_created[sheet_name] = ws

            # If no sheet names (shouldn't happen), create a default
            if not sheets_created:
                ws = wb.create_sheet(title="Sheet1")
                sheets_created["Sheet1"] = ws

            # Write cell values
            for cell in tabular_doc.cells:
                ws = sheets_created.get(cell.sheet_name)
                if ws is None:
                    ws = wb.create_sheet(title=cell.sheet_name)
                    sheets_created[cell.sheet_name] = ws
                # Story 10.20 (v1.7, Codex P2; AC5): each cell written composed
                ws.cell(row=cell.row, column=cell.column, value=composed(cell.value))

            wb.save(str(path))
        finally:
            wb.close()
    except FileProcessingError:
        raise
    except OSError as e:
        raise FileProcessingError(f"Cannot write Excel file {output_path}: {e}") from e
    except Exception as e:
        # Story 21.1: openpyxl's own text can quote a cell's value or a sheet
        # name, so only the error's type name is given
        raise FileProcessingError(
            f"Cannot write Excel file {output_path}: {type(e).__name__}"
        ) from e


def check_tabular_output(output_path: str) -> None:
    """Check, before the review, that the tabular writer can write output_path.

    Story 21.1: ``check_writable`` as the writer that
    ``DocumentProcessor._apply_tabular_replacements`` picks for this output
    fails: ``write_excel`` for ``.xlsx`` (openpyxl first, then its folders,
    then « Cannot write Excel file »), ``write_csv`` or
    ``write_tabular_as_text`` otherwise. Their folders are made before their
    ``try``, so a folder error goes out bare, as theirs does.
    """
    if get_file_extension(output_path) == ".xlsx":
        _require_openpyxl()
        check_writable(output_path, excel=True, folder_error_bare=True)
    else:
        check_writable(output_path, folder_error_bare=True)


def write_csv(tabular_doc: TabularDocument, output_path: str) -> None:
    """Write a TabularDocument to a CSV file.

    Uses comma as delimiter. Multi-sheet documents are flattened
    (all sheets concatenated with an empty row between them).

    Args:
        tabular_doc: Document with cell data to write
        output_path: Path to write the .csv file

    Raises:
        FileProcessingError: If write fails
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        # Build grid from cells
        rows_by_sheet: dict[str, dict[int, dict[int, str]]] = {}
        for cell in tabular_doc.cells:
            if cell.sheet_name not in rows_by_sheet:
                rows_by_sheet[cell.sheet_name] = {}
            sheet_rows = rows_by_sheet[cell.sheet_name]
            if cell.row not in sheet_rows:
                sheet_rows[cell.row] = {}
            sheet_rows[cell.row][cell.column] = composed(cell.value)

        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for sheet_idx, sheet_name in enumerate(tabular_doc.sheet_names):
                if sheet_idx > 0:
                    writer.writerow([])  # separator between sheets
                sheet_rows = rows_by_sheet.get(sheet_name, {})
                if not sheet_rows:
                    continue
                max_row = max(sheet_rows.keys())
                max_col = max(
                    (max(cols.keys()) for cols in sheet_rows.values()), default=0
                )
                for row_num in range(1, max_row + 1):
                    row_data: list[str] = []
                    for col_num in range(1, max_col + 1):
                        row_data.append(sheet_rows.get(row_num, {}).get(col_num, ""))
                    writer.writerow(row_data)
    except PermissionError as e:
        raise FileProcessingError(f"Permission denied: {output_path}") from e
    except OSError as e:
        raise FileProcessingError(f"Cannot write file {output_path}: {e}") from e


def write_tabular_as_text(tabular_doc: TabularDocument, output_path: str) -> None:
    """Write a TabularDocument as flattened plain text.

    Tab-separated cells within rows, newlines between rows,
    double-newlines between sheets.

    Args:
        tabular_doc: Document with cell data to write
        output_path: Path to write the .txt file

    Raises:
        FileProcessingError: If write fails
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Build grid from cells
    rows_by_sheet: dict[str, dict[int, dict[int, str]]] = {}
    for cell in tabular_doc.cells:
        if cell.sheet_name not in rows_by_sheet:
            rows_by_sheet[cell.sheet_name] = {}
        sheet_rows = rows_by_sheet[cell.sheet_name]
        if cell.row not in sheet_rows:
            sheet_rows[cell.row] = {}
        sheet_rows[cell.row][cell.column] = composed(cell.value)

    sheets_text: list[str] = []
    for sheet_name in tabular_doc.sheet_names:
        sheet_rows = rows_by_sheet.get(sheet_name, {})
        if not sheet_rows:
            continue
        max_row = max(sheet_rows.keys())
        max_col = max((max(cols.keys()) for cols in sheet_rows.values()), default=0)
        rows_text: list[str] = []
        for row_num in range(1, max_row + 1):
            cells: list[str] = []
            for col_num in range(1, max_col + 1):
                cells.append(sheet_rows.get(row_num, {}).get(col_num, ""))
            row_str = "\t".join(cells)
            if row_str.strip():
                rows_text.append(row_str)
        if rows_text:
            sheets_text.append("\n".join(rows_text))

    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(sheets_text))
    except PermissionError as e:
        raise FileProcessingError(f"Permission denied: {output_path}") from e
    except OSError as e:
        raise FileProcessingError(f"Cannot write file {output_path}: {e}") from e
