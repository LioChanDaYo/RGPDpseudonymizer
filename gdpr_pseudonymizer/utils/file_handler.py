"""File handling utilities with cross-platform path support.

This module provides safe file I/O operations using pathlib
for cross-platform compatibility. Supports .txt, .md, .pdf, .docx, .xlsx, and .csv formats.
"""

from __future__ import annotations

import contextlib
import csv
import io
import os
from pathlib import Path
from typing import NoReturn

from gdpr_pseudonymizer.exceptions import FileProcessingError
from gdpr_pseudonymizer.utils.logger import get_logger
from gdpr_pseudonymizer.utils.text_form import composed

logger = get_logger(__name__)

# Optional dependency flags
try:
    import pdfplumber

    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    import docx  # python-docx

    HAS_PYTHON_DOCX = True
except ImportError:
    HAS_PYTHON_DOCX = False

try:
    import openpyxl  # type: ignore[import-untyped]

    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

# Minimum characters per page to consider a PDF as having text content
_SCANNED_PDF_CHARS_PER_PAGE = 50


def read_file(file_path: str) -> str:
    """Read file contents, auto-detecting format from extension.

    Supports .txt, .md (plaintext), .pdf (via pdfplumber), and .docx (via python-docx).

    Story 10.20: every reader returns its text in composed form (Unicode
    NFC), so an accent stored as a separate mark reads like the usual
    accented letter.

    Args:
        file_path: Path to file (absolute or relative)

    Returns:
        File contents as string, composed

    Raises:
        FileProcessingError: If file not found, cannot be read, or
            required optional dependency is missing
    """
    path = Path(file_path)

    if not path.exists():
        raise FileProcessingError(f"File not found: {file_path}")

    if not path.is_file():
        raise FileProcessingError(f"Path is not a file: {file_path}")

    ext = path.suffix.lower()

    if ext == ".pdf":
        return read_pdf(file_path)

    if ext == ".docx":
        return read_docx(file_path)

    if ext == ".xlsx":
        return read_excel(file_path)

    if ext == ".csv":
        return read_csv(file_path)

    # Default: plaintext (.txt, .md, or any other text file)
    try:
        with open(path, encoding="utf-8") as f:
            return composed(f.read())
    except PermissionError as e:
        raise FileProcessingError(f"Permission denied: {file_path}") from e
    except OSError as e:
        raise FileProcessingError(f"Cannot read file {file_path}: {e}") from e


def read_pdf(file_path: str) -> str:
    """Extract text content from a PDF file.

    Args:
        file_path: Path to PDF file

    Returns:
        Extracted text with pages joined by double newlines

    Raises:
        FileProcessingError: If pdfplumber not installed, file corrupt,
            or file is password-protected
    """
    if not HAS_PDFPLUMBER:
        raise FileProcessingError(
            "PDF support requires 'pdfplumber'. "
            "Install with: pip install gdpr-pseudonymizer[pdf]"
        )

    path = Path(file_path)

    try:
        pages_text: list[str] = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)

            page_count = len(pdf.pages)

        extracted = "\n\n".join(pages_text)

        # Detect scanned/image-based PDFs
        if (
            page_count > 0
            and len(extracted.strip()) < _SCANNED_PDF_CHARS_PER_PAGE * page_count
        ):
            logger.warning(
                "scanned_pdf_detected",
                file=file_path,
                page_count=page_count,
                extracted_chars=len(extracted.strip()),
                message=(
                    "This PDF appears to be scanned/image-based. "
                    "Text extraction may be incomplete."
                ),
            )

        # Story 10.20: pdfplumber returns an accent drawn apart from its
        # letter as a character of its own, and its unicode_norm normalizes
        # each character alone, so the extracted text is composed here
        return composed(extracted)

    except Exception as e:
        error_msg = str(e).lower()
        if "password" in error_msg or "encrypted" in error_msg:
            raise FileProcessingError(
                f"PDF is password-protected: {file_path}. "
                "Please provide an unprotected PDF."
            ) from e
        raise FileProcessingError(f"Cannot read PDF file {file_path}: {e}") from e


def read_docx(file_path: str) -> str:
    """Extract text content from a DOCX file.

    Extracts text from paragraphs, headers, footers, and tables (best-effort).

    Args:
        file_path: Path to DOCX file

    Returns:
        Extracted text with sections joined by newlines

    Raises:
        FileProcessingError: If python-docx not installed or file corrupt
    """
    if not HAS_PYTHON_DOCX:
        raise FileProcessingError(
            "DOCX support requires 'python-docx'. "
            "Install with: pip install gdpr-pseudonymizer[docx]"
        )

    path = Path(file_path)

    try:
        document = docx.Document(str(path))
        text_parts: list[str] = []

        # Extract header text (best-effort)
        for section in document.sections:
            header = section.header
            if header and not header.is_linked_to_previous:
                for paragraph in header.paragraphs:
                    if paragraph.text.strip():
                        text_parts.append(paragraph.text)

        # Extract body paragraphs
        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)

        # Extract table text (best-effort: row-by-row, cell text joined)
        for table in document.tables:
            for row in table.rows:
                row_text = "\t".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                )
                if row_text:
                    text_parts.append(row_text)

        # Extract footer text (best-effort)
        for section in document.sections:
            footer = section.footer
            if footer and not footer.is_linked_to_previous:
                for paragraph in footer.paragraphs:
                    if paragraph.text.strip():
                        text_parts.append(paragraph.text)

        return composed("\n".join(text_parts))

    except Exception as e:
        raise FileProcessingError(f"Cannot read DOCX file {file_path}: {e}") from e


def read_excel(file_path: str) -> str:
    """Extract text content from an Excel (.xlsx) file.

    Args:
        file_path: Path to Excel file

    Returns:
        Extracted text with cells tab-separated, rows newline-separated,
        sheets double-newline-separated

    Raises:
        FileProcessingError: If openpyxl not installed, file corrupt,
            password-protected, or binary .xls format
    """
    if not HAS_OPENPYXL:
        raise FileProcessingError(
            "Excel support requires 'openpyxl'. "
            "Install with: pip install gdpr-pseudonymizer[excel]"
        )

    path = Path(file_path)

    # Check for unsupported binary .xls format
    if path.suffix.lower() == ".xls":
        raise FileProcessingError(
            "Binary .xls format is not supported. Please convert to .xlsx."
        )

    try:
        wb = openpyxl.load_workbook(str(path), data_only=True)
    except Exception as e:
        error_msg = str(e).lower()
        if "password" in error_msg or "encrypted" in error_msg:
            raise FileProcessingError(
                f"Excel file is password-protected: {file_path}. "
                "Please provide an unprotected file."
            ) from e
        if "invalid" in error_msg or "not a zip" in error_msg or "corrupt" in error_msg:
            raise FileProcessingError(
                f"Cannot read Excel file {file_path}: "
                "File appears to be corrupt or not a valid .xlsx file. "
                "Binary .xls format is not supported. Please convert to .xlsx."
            ) from e
        raise FileProcessingError(f"Cannot read Excel file {file_path}: {e}") from e

    try:
        # Count non-empty cells for large-file warning
        non_empty_count = 0
        sheets_text: list[str] = []

        for sheet in wb.worksheets:
            rows_text: list[str] = []
            for row in sheet.iter_rows():
                cells: list[str] = []
                for cell in row:
                    if cell.value is not None:
                        cells.append(str(cell.value))
                        non_empty_count += 1
                if cells:
                    rows_text.append("\t".join(cells))
            if rows_text:
                sheets_text.append("\n".join(rows_text))

        if non_empty_count > 100_000:
            logger.warning(
                "large_excel_file",
                file=file_path,
                non_empty_cells=non_empty_count,
                message=(
                    "This Excel file contains more than 100,000 non-empty cells. "
                    "Processing may consume significant memory."
                ),
            )

        return composed("\n\n".join(sheets_text))
    finally:
        wb.close()


# Story 22.1: the spreadsheet inputs, withdrawn in version 3.0
SPREADSHEET_SUFFIXES = (".xlsx", ".csv")
# Story 22.1: the separators a .csv is read with whatever it holds
CSV_SEPARATORS = (",", ";", "\t", "|")
# Story 22.1: the end of the refusal's message (« Cannot read {path}: … »)
CSV_COLUMNS_REFUSED = (
    "the app cannot tell its columns apart and would cut names across cells, "
    "so the file is not processed."
)


def _csv_accepts(delimiter: str) -> bool:
    """This Python's ``csv`` reads with ``delimiter`` and the default quote
    character (Python 3.13 refuses a delimiter equal to the quote
    character)."""
    try:
        csv.reader(io.StringIO(""), delimiter=delimiter)
    except (csv.Error, TypeError, ValueError):
        return False
    return True


def csv_delimiter(file_path: str, content: str) -> str:
    """Guess a .csv file's separator, as both CSV readers do.

    ``csv.Sniffer`` on the first 8 KB, a comma when it gives up, or when it
    guesses the quote character or a separator this Python's ``csv``
    refuses (Python 3.13 guesses « " » for a « quote all » export and then
    cannot read it). Story 22.1:
    a separator other than a comma, a semicolon, a tab or a vertical bar
    (a space, a letter, a dot) cuts a list of names into the wrong cells, so
    such a file is refused. Each cut drops that character (« Jovomon » read
    with « n » is « Jovomo »), so the file is refused when any of its rows,
    read in full, splits into more than one field, blank fields included.
    A carriage return is the exception: it always ends a row, and splits
    only a quoted field from a blank one (a « quote all » export), so with
    it the file is refused when it would be read as more than one column
    (the highest column holding a non-blank cell, as
    ``read_csv_structured`` counts them).

    Raises:
        FileProcessingError: the file would be cut into the wrong cells
    """
    try:
        delimiter = csv.Sniffer().sniff(content[:8192]).delimiter
    except csv.Error:
        delimiter = ","
    if delimiter == '"' or not _csv_accepts(delimiter):
        delimiter = ","
    if delimiter not in CSV_SEPARATORS:
        cut = False
        for row in csv.reader(io.StringIO(content), delimiter=delimiter):
            if delimiter == "\r":
                cut = any(value.strip() for value in row[1:])
            else:
                cut = len(row) > 1
            if cut:
                break
        if cut:
            raise FileProcessingError(f"Cannot read {file_path}: {CSV_COLUMNS_REFUSED}")
    return delimiter


def read_csv(file_path: str) -> str:
    """Extract text content from a CSV file.

    Auto-detects encoding (UTF-8, then Latin-1 fallback) and delimiter.

    Args:
        file_path: Path to CSV file

    Returns:
        Extracted text with cells tab-separated, rows newline-separated

    Raises:
        FileProcessingError: If file cannot be read
    """
    path = Path(file_path)

    # Auto-detect encoding: try UTF-8 first, fall back to latin-1
    content: str | None = None
    try:
        raw_bytes = path.read_bytes()
    except PermissionError as e:
        raise FileProcessingError(f"Permission denied: {file_path}") from e
    except OSError as e:
        raise FileProcessingError(f"Cannot read file {file_path}: {e}") from e

    try:
        content = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        content = raw_bytes.decode("latin-1")

    if not content.strip():
        return ""

    # Auto-detect delimiter using csv.Sniffer on first 8KB (Story 22.1: a
    # file it would cut wrongly is refused)
    delimiter = csv_delimiter(file_path, content)

    reader = csv.reader(io.StringIO(content), delimiter=delimiter)
    rows_text: list[str] = []
    for row in reader:
        if any(cell.strip() for cell in row):
            rows_text.append("\t".join(row))

    return composed("\n".join(rows_text))


def write_file(file_path: str, content: str) -> None:
    """Write text content to file.

    Story 10.20 (v1.7, the Codex review's P2; AC5): the text is written in
    composed form (Unicode NFC), so a pseudonym an earlier version saved with
    separate accent marks is written as the usual letters too.

    Args:
        file_path: Path to file (absolute or relative)
        content: Text content to write

    Raises:
        FileProcessingError: If file cannot be written
    """
    path = Path(file_path)

    try:
        # Create parent directories if they don't exist
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as f:
            f.write(composed(content))
    except PermissionError as e:
        raise FileProcessingError(f"Permission denied: {file_path}") from e
    except OSError as e:
        raise FileProcessingError(f"Cannot write file {file_path}: {e}") from e


def check_writable(
    file_path: str, *, excel: bool = False, folder_error_bare: bool = False
) -> None:
    """Check, before the review, that the writer can write file_path.

    Story 21.1: makes the writer's own calls, in its order, then undoes what
    they made, so it fails where the writer would fail, with the writer's
    message, and leaves nothing behind:
    - the missing folders: ``path.parent.mkdir(parents=True, exist_ok=True)``,
      removed again, deepest first, whatever happens next;
    - the file: an existing path is opened for appending and closed (nothing
      is written: its bytes and modification time stay); a new one is
      created (mode ``"x"``) and removed.

    The errors are wrapped as the writer wraps them: ``write_file`` (the
    default) wraps a folder error too; the tabular writers make their folders
    before their ``try``, so that error goes out bare (``folder_error_bare``);
    ``write_excel`` gives every file error as « Cannot write Excel file »
    (``excel``).

    Raises:
        FileProcessingError: if the writer could not write file_path
        OSError: a folder error, bare, when ``folder_error_bare``
    """
    path = Path(file_path)
    # The folders this check made, each with its identity (device, inode)
    made: list[tuple[Path, tuple[int, int]]] = []
    try:
        try:
            _make_folders(path.parent, made)
        except OSError as e:
            if folder_error_bare:
                raise
            _raise_write_error(file_path, e, excel)
        try:
            if path.exists():
                # Opened as the writer's "w" opens it, creating included
                # (a protected sticky folder refuses O_CREAT on another
                # user's file), but neither appending nor truncating (an
                # append-only file refuses a write without O_APPEND, as it
                # refuses "w"); the existing file is not changed (Codex
                # amendment reviews 1 and 2)
                os.close(os.open(path, os.O_WRONLY | os.O_CREAT))
            elif path.is_symlink():
                # A link whose target is still to be made (Codex reviews 1
                # and 2): opened as the writer's open(path, "w") opens it,
                # through the link ("x" refuses any link), so it fails where
                # the writer fails; what it made, the target, is removed,
                # never the link
                with open(path, "ab"):
                    pass
                with contextlib.suppress(OSError):
                    Path(os.path.realpath(path)).unlink()
            else:
                with open(path, "xb"):
                    pass
                # A file the check made but may not remove stays, empty;
                # the writer writes over it
                with contextlib.suppress(OSError):
                    path.unlink()
        except OSError as e:
            _raise_write_error(file_path, e, excel)
    finally:
        # Deepest first, and only a folder that is still the one the check
        # made: a text path can name another folder once its parts exist
        for folder, identity in reversed(made):
            with contextlib.suppress(OSError):
                status = os.stat(folder)
                if (status.st_dev, status.st_ino) == identity:
                    folder.rmdir()


# Story 23.2: the SQLite files that hold the mapping database with it (the
# database runs in WAL mode; data/database.py names them for its cleanup)
DATABASE_SIDE_SUFFIXES = ("-wal", "-shm", "-journal")


def check_not_database(file_path: str, db_path: str) -> None:
    """Refuse an output that is the mapping database or one of its SQLite
    side files (Story 23.2).

    Called before ``check_writable``, which accepts the database (it opens
    the existing file and closes it). "The same file": when both paths
    exist, the same file on disk (``os.stat``: links, letter case on
    Windows, ``..``); otherwise, the same folder on disk and the same file
    name as the system opens it (``_opened_name``). A side file is compared
    by its name next to the database (named after the database as the
    system opens it, ``_opened_path``): it exists only while the database is
    open, so at check time it is usually missing.

    Raises:
        FileProcessingError: if file_path is the database or a side file
    """
    if not db_path:
        return
    # The side files SQLite opens are named after the database as the system
    # opens it (on Windows, `mappings.db.` opens `mappings.db` and uses
    # `mappings.db-wal`); the names after the database as given are kept
    # too (Codex review 2)
    bases = dict.fromkeys((db_path, _opened_path(db_path)))
    sides = (base + suffix for base in bases for suffix in DATABASE_SIDE_SUFFIXES)
    for target in (db_path, *sides):
        if _same_file(file_path, target):
            raise FileProcessingError(
                f"Cannot write file {file_path}: it is part of the mapping "
                "database, and writing the document there would destroy it. "
                "Choose another output file."
            )


def _same_file(first: str, second: str) -> bool:
    """True when the two paths name the same file (Story 23.2)."""
    try:
        first_stat, second_stat = os.stat(first), os.stat(second)
    except OSError:
        # One is not there (a side file while the database is closed, a
        # database not made yet): the same folder and the same name, so
        # every spelling Windows opens as that file is caught (QA's
        # REL-232-01: a trailing dot or space, \\?\, \\localhost\C$, ::$DATA),
        # a symbolic link compared by where it leads (Codex review 1)
        first, second = _link_target(first), _link_target(second)
        return _same_folder(first, second) and (
            _opened_name(first) == _opened_name(second)
        )
    # A file system without file numbers gives 0 for every file: compare
    # the paths, never call every file the same
    if first_stat.st_ino and second_stat.st_ino:
        return os.path.samestat(first_stat, second_stat)
    return _resolved(first) == _resolved(second)


# Story 23.2: links followed before giving up (Linux's own limit, ELOOP)
_MAX_LINKS = 40


def _link_target(path: str) -> str:
    """Where ``path`` leads when it is a symbolic link, through a chain of
    links, the last target possibly missing (Story 23.2, Codex review 1); a
    relative target is taken from the link's own folder. ``path`` itself
    when it is no link."""
    for _ in range(_MAX_LINKS):
        if not os.path.islink(path):
            return path
        try:
            target = os.readlink(path)
        except OSError:
            return path
        path = os.path.join(os.path.dirname(path), target)
    return path


def _same_folder(first: str, second: str) -> bool:
    """True when the folders of the two paths are the same folder on disk
    (Story 23.2); their resolved paths when one is missing or has no file
    number."""
    first_folder = os.path.dirname(first) or os.curdir
    second_folder = os.path.dirname(second) or os.curdir
    try:
        first_stat = os.stat(first_folder)
        second_stat = os.stat(second_folder)
    except OSError:
        return _resolved(first_folder) == _resolved(second_folder)
    if first_stat.st_ino and second_stat.st_ino:
        return os.path.samestat(first_stat, second_stat)
    return _resolved(first_folder) == _resolved(second_folder)


def _opened_name(path: str) -> str:
    """The file name as the system opens it (Story 23.2): on Windows without
    a stream name (``name::$DATA``) and without the trailing dots and spaces
    Windows drops; its letter case normalised where the system ignores it.
    Elsewhere a dot, a space or a colon is part of the name."""
    name = os.path.basename(path)
    if os.name == "nt":
        name = _windows_name(name)
    return os.path.normcase(name)


def _opened_path(path: str) -> str:
    """``path`` with its file name as the system opens it (Story 23.2, Codex
    review 2): on Windows without a stream name and without the trailing
    dots and spaces Windows drops; elsewhere unchanged."""
    if os.name != "nt":
        return path
    folder, name = os.path.split(path)
    return os.path.join(folder, _windows_name(name)) if name else path


def _windows_name(name: str) -> str:
    """A file name as Windows opens it: cut at its first ``:`` (a stream,
    ``name::$DATA`` or named) and without trailing dots and spaces
    (Story 23.2)."""
    return name.split(":", 1)[0].rstrip(". ")


def _resolved(path: str) -> str:
    """The path made absolute, its links and ``..`` resolved, and its letter
    case normalised where the system ignores it (Windows)."""
    return os.path.normcase(os.path.realpath(path))


def _make_folders(
    folder: Path, made: list[tuple[Path, tuple[int, int]]], parents: bool = True
) -> None:
    """``folder.mkdir(parents=True, exist_ok=True)`` step by step, as pathlib
    makes it, recording each folder made here with its identity (Story 21.1,
    Codex amendment review 1: the check removes only what it made)."""
    try:
        os.mkdir(folder)
    except FileNotFoundError:
        if not parents or folder.parent == folder:
            raise
        _make_folders(folder.parent, made)
        # The folder again, once, its parent made (as pathlib: a folder that
        # still cannot be made raises, Codex amendment review 2)
        _make_folders(folder, made, parents=False)
        return
    except OSError:
        if not folder.is_dir():
            raise
        return
    status = os.stat(folder)
    made.append((folder, (status.st_dev, status.st_ino)))


def _raise_write_error(file_path: str, error: OSError, excel: bool) -> NoReturn:
    """Raise the FileProcessingError the writer raises for this error
    (Story 21.1: ``write_file``'s two messages, or ``write_excel``'s)."""
    if excel:
        raise FileProcessingError(
            f"Cannot write Excel file {file_path}: {error}"
        ) from error
    if isinstance(error, PermissionError):
        raise FileProcessingError(f"Permission denied: {file_path}") from error
    raise FileProcessingError(f"Cannot write file {file_path}: {error}") from error


def validate_file_path(file_path: str, allowed_extensions: list[str]) -> bool:
    """Validate file path and extension.

    Args:
        file_path: Path to validate
        allowed_extensions: List of allowed file extensions (e.g., ['.txt', '.md'])

    Returns:
        True if path is valid and has allowed extension

    Raises:
        FileProcessingError: If path is invalid or extension not allowed
    """
    path = Path(file_path)

    # Check if path is absolute or can be resolved
    if not path.is_absolute():
        path = path.resolve()

    # Check file extension
    if path.suffix.lower() not in allowed_extensions:
        raise FileProcessingError(
            f"Invalid file extension: {path.suffix}. "
            f"Allowed: {', '.join(allowed_extensions)}"
        )

    return True


def get_file_extension(file_path: str) -> str:
    """Get file extension from path.

    Args:
        file_path: Path to file

    Returns:
        File extension with dot (e.g., '.txt', '.md')
    """
    return Path(file_path).suffix.lower()


def ensure_absolute_path(file_path: str) -> str:
    """Convert relative path to absolute path.

    Args:
        file_path: Path to convert

    Returns:
        Absolute path as string
    """
    path = Path(file_path)
    # resolve() always returns absolute path, even for non-existent files
    return str(path.resolve())
