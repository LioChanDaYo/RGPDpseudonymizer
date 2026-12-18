"""Spreadsheet users are warned, and a damaged ``.csv`` is refused (Story 22.1).

A ``.csv`` whose guessed separator is not a comma, a semicolon, a tab or a
vertical bar, and which would be read as more than one column, is refused by
both CSV readers with the core message, before the review and before
anything is saved. ``gdpr-pseudo process`` and ``batch`` print the
spreadsheet warning once when they process a ``.xlsx`` or a ``.csv``.
Before the fix such a file was cut into the wrong cells, reviewed, saved and
written, and no warning was printed.

Written by the BMAD dev agent (Claude), before the fix. Five classes:
- ``TestReaders``: each shape of the Test Plan through ``read_csv_structured``
  and ``file_handler.read_csv`` (refused: the core message; accepted: the
  rows written), and the sanitiser on the refusal;
- ``TestProcess``: a real ``gdpr-pseudo process`` on each refused shape
  (Story 21.1's harness);
- ``TestBatch``: ``gdpr-pseudo batch`` with ``--workers 1`` and
  ``--workers 2`` (in this process) on a folder holding two refused files;
- ``TestWarning``: where the warning prints, once, and never for another
  format;
- ``TestControls``: accepted spreadsheets processed as today.

No product text: the warning's English is ``process.SPREADSHEET_WARNING``
and the core message's end ``file_handler.CSV_COLUMNS_REFUSED``, both read
with ``getattr(..., None)``. Preconditions call ``pytest.fail("PRE: ...")``,
never ``assert``; each shape's PRE checks the separator ``csv.Sniffer``
guesses for it (Test Plan, the shapes). The detector is a stand-in that
finds the invented names (full names, « NOM Prénom », hyphenated first
names, first names alone). Invented names only (Story 10.3a's rule). No
child process, no Qt, no spaCy model.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import random
import re
import secrets
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import PropertyMock, patch

import openpyxl
import pytest
import readchar
from rich.console import Console, ConsoleDimensions
from rich.prompt import Confirm, Prompt
from typer.testing import CliRunner

from gdpr_pseudonymizer.cli.commands import batch as batch_module
from gdpr_pseudonymizer.cli.commands import process as process_module
from gdpr_pseudonymizer.cli.main import app
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.data.database import open_database
from gdpr_pseudonymizer.data.models import Operation
from gdpr_pseudonymizer.data.repositories.audit_repository import AuditRepository
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.utils import file_handler
from gdpr_pseudonymizer.utils.tabular_reader import read_csv_structured
from gdpr_pseudonymizer.validation.workflow import ADD_MISSED_NAME_QUESTION

PASSPHRASE = "Fenadic_Charaquet_221!"
ENV = {"GDPR_PSEUDO_PASSPHRASE": PASSPHRASE}
PERSON = "PERSON"
SPACY = "spacy"
MODEL_NAME = "spacy"
# The stand-in detector has no spaCy model: _get_model_version gives this
MODEL_VERSION = "fr_core_news_lg-unknown"
THEME = "neutral"
SEED = 221

# KL-014's invented names (blind-checked, Dev Notes "Test strings")
FULL = (
    "Fenadic Charaquet",
    "Lorourine Laviville",
    "Jovomone Pelateau",
    "Jovourine Varnemont",
)
FIRST = ("Fenadic", "Lorourine", "Jovomone", "Jovourine", "Vorirand")
UP = ("CHARAQUET Fenadic", "LAVIVILLE Lorourine", "PELATEAU Jovomone")
EMAIL = (
    "fenadic.charaquet@exemple.fr",
    "lorourine.laviville@exemple.fr",
    "jovomone.pelateau@exemple.fr",
)
HYPH = (
    "Fenadic-Vorirand Charaquet",
    "Lorourine-Jovourine Laviville",
    "Jovomone-Fenadic Pelateau",
)
NOTE = ("contrat", "avenant", "signé")
# Invented first names each ending in its only « n » (Codex review 1): the
# guess is « n », so each name loses its last letter
N_NAMES = ("Lorourin", "Jovomon", "Charaquin")
FOUND = sorted(set(FULL) | set(UP) | set(HYPH) | set(FIRST), key=len, reverse=True)
FOUND_RE = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, FOUND)) + r")(?!\w)")

LETTRE = "Le rapport de Jovourine Varnemont est arrive hier."
NOTE_MD = "Le rapport de Lorourine Laviville est arrive hier."
LETTRE_NAME = "Jovourine Varnemont"
NOTE_NAME = "Lorourine Laviville"

ENTER = "\r"
SPACE = " "
QUIT = "q"
# More than any review here needs; past it the review is left (« q »), so a
# runaway review ends in a failed comparison, never in another exception
MAX_KEYS = 300
REVIEW = "Press Enter to begin validation review"
_WIDE = ConsoleDimensions(400, 100)
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_DB_FILES = re.compile(r"mappings\.db(-wal|-shm|-journal)?$")
_FOUND_LINE = re.compile(r"Found \d+ file\(s\) to process")
_MODE_LINE = ("Sequential mode", "Parallel mode")


# ---------------------------------------------------------------------------
# The shapes (Test Plan, the shapes; ``\r\n`` line ends unless written)
# ---------------------------------------------------------------------------


def _lines_of(cells: Sequence[str], end: str = "\r\n") -> str:
    return end.join(cells) + end


def _table(rows: Sequence[Sequence[str]], delimiter: str, end: str = "\r\n") -> str:
    out = io.StringIO()
    writer = csv.writer(out, delimiter=delimiter, lineterminator=end)
    for row in rows:
        writer.writerow(row)
    return out.getvalue()


TWO = [[FULL[i], NOTE[i]] for i in range(3)]
HEADER = ["Nom", "Note"]


def _long_first() -> list[str]:
    """First names, each with a trailing space, past the 8,192 characters
    the separator is guessed on."""
    lines: list[str] = []
    while len("\r\n".join(lines)) <= 8400:
        lines.append(f"{FIRST[len(lines) % len(FIRST)]} ")
    return lines


LONG_FIRST = _long_first()


@dataclasses.dataclass(frozen=True)
class Shape:
    text: str
    # csv.Sniffer's guess; None when it gives up (the readers then use ",")
    sniffed: str | None
    # accepted shapes: the rows the readers give (None: refused)
    rows: tuple[tuple[str, ...], ...] | None = None
    # another guess some Pythons make, with the same outcome (Python
    # 3.11.18, 3.12.16, 3.13.18 and later read a CRLF sample as LF)
    also: tuple[str | None, ...] = ()


def _accepted(
    text: str,
    sniffed: str | None,
    rows: Sequence[Sequence[str]],
    also: tuple[str | None, ...] = (),
) -> Shape:
    return Shape(text, sniffed, tuple(tuple(row) for row in rows), also)


# Python 3.11.18, 3.12.16, 3.13.18 and later read a CRLF sample as LF before
# guessing (CPython gh-103925): a short one-column list with a header then
# gets no guess (a comma) where earlier Pythons guess "\r"; both read it as
# one column (orchestrator, 2026-12-17: no line-end normalisation)
NEW_SNIFFER: tuple[str | None, ...] = (None,)


DECCOMMA = [[FULL[i], f"{100 + i},50"] for i in range(3)]
QUOTED = [["CHARAQUET, Fenadic", "contrat"], ["LAVIVILLE, Lorourine", "avenant"]]
TIME_DATE = [[FULL[i], f"{8 + i}:30", f"2026/03/0{1 + i}"] for i in range(3)]
EMPTY_FIRST = [["", FULL[i]] for i in range(3)]
SPACES = [[FULL[i], "en attente"] for i in range(3)]

REFUSED: dict[str, Shape] = {
    "r_hdr2words_full": Shape(_lines_of(["Nom complet", *FULL[:3]]), " "),
    "r_nohdr_full_crlf": Shape(_lines_of(FULL[:3]), " "),
    "r_nohdr_full_lf": Shape(_lines_of(FULL[:3], "\n"), " "),
    "r_nohdr_full_1row": Shape(_lines_of(FULL[:1]), " "),
    "r_nohdr_full_2rows": Shape(_lines_of(FULL[:2]), " "),
    "r_nohdr_nomprenom": Shape(_lines_of(UP), " "),
    "r_nohdr_first_3rows": Shape(_lines_of(FIRST[:3]), "n"),
    "r_nohdr_first_5rows": Shape(_lines_of(FIRST), "n"),
    "r_nohdr_first_lf": Shape(_lines_of(FIRST, "\n"), "n"),
    "r_nohdr_first_1row": Shape(_lines_of(FIRST[:1]), "n"),
    "r_hdr_first_3rows": Shape(_lines_of(["Prénom", *FIRST[:3]]), "n"),
    "r_nohdr_email": Shape(_lines_of(EMAIL), "."),
    "r_hdr_email": Shape(_lines_of(["Courriel", *EMAIL]), "u"),
    "r_nohdr_hyphen": Shape(_lines_of(HYPH), " "),
    "r_bom_nohdr_full": Shape("\ufeff" + _lines_of(FULL[:3]), " "),
    "r_times": Shape(_lines_of(["08:30", "09:30", "10:30"]), ":"),
    "r_one_word": Shape("contrat", "t"),
    "r_colon_2col": Shape(_table([HEADER, *TWO], ":"), ":"),
    "r_space_2col_quoted": Shape(_table(TWO, " "), " "),
    "r_hdr_full_lf_22": Shape(
        _lines_of(["Nom", *(FULL[i % 4] for i in range(22))], "\n"), " "
    ),
    # The orchestrator, 2026-12-18 (Codex review 1): a list cut at « n »
    # (every name loses its last letter), with and without a header
    "r_first_n_nohdr": Shape(_lines_of(N_NAMES), "n"),
    "r_first_n_hdr": Shape(_lines_of(["Prénom", *N_NAMES]), "n"),
    # Each line ends with a space: read today as one column and a blank one
    # (Known limitation 6; was the accepted a_hdr_first_trail)
    "r_hdr_first_trail": Shape(
        _lines_of([f"{word} " for word in ("Prénom", *FIRST[:3])]), " "
    ),
    # Over 8,192 characters of first names with a trailing space, then a
    # full name cut in two (Codex review 1: the rows are read in full)
    "r_long_trail": Shape(_lines_of([*LONG_FIRST, "Jovomone Pelateau "]), " "),
    # Codex review 2: 500 quoted full names (one field each with the guessed
    # space), LF, then an unquoted full name past 8,192 characters: only that
    # row splits, so the whole file must be read to refuse it
    "r_late_split": Shape(
        "".join(f'"{FULL[i % 3]}"\n' for i in range(500)) + "Jovourine Varnemont\n",
        " ",
    ),
    # QA's re-check (TEST-221-02, its mutant NR2): four full names, LF, and a
    # blank last line; every row but the last splits, so the first split
    # must decide, not the last row
    "r_nohdr_full_blank_last": Shape(_lines_of(FULL, "\n") + "\n", " "),
}

ACCEPTED: dict[str, Shape] = {
    "a_hdr_full_lf": _accepted(
        _lines_of(["Nom", *FULL[:3]], "\n"), None, [["Nom"], *([n] for n in FULL[:3])]
    ),
    "a_hdr_full_crlf": _accepted(
        _lines_of(["Nom", *FULL[:3]]),
        "\r",
        [["Nom"], *([n] for n in FULL[:3])],
        NEW_SNIFFER,
    ),
    "a_hdr_full_4rows": _accepted(
        _lines_of(["Nom", *FULL]),
        "\r",
        [["Nom"], *([n] for n in FULL)],
        NEW_SNIFFER,
    ),
    "a_hdr_nomprenom": _accepted(
        _lines_of(["Nom", *UP]),
        "\r",
        [["Nom"], *([n] for n in UP)],
        NEW_SNIFFER,
    ),
    "a_comma_hdr": _accepted(_table([HEADER, *TWO], ","), ",", [HEADER, *TWO]),
    "a_comma_nohdr": _accepted(_table(TWO, ","), ",", TWO),
    "a_semi_hdr": _accepted(_table([HEADER, *TWO], ";"), ";", [HEADER, *TWO]),
    "a_semi_nohdr": _accepted(_table(TWO, ";"), ";", TWO),
    "a_tab_hdr": _accepted(_table([HEADER, *TWO], "\t"), "\t", [HEADER, *TWO]),
    "a_pipe_hdr": _accepted(_table([HEADER, *TWO], "|"), "|", [HEADER, *TWO]),
    "a_semi_deccomma_hdr": _accepted(
        _table([["Nom", "Montant"], *DECCOMMA], ";"),
        ";",
        [["Nom", "Montant"], *DECCOMMA],
    ),
    # Known limitation 5: today's misread, written out
    "a_semi_deccomma_nohdr": _accepted(
        _table(DECCOMMA, ";"),
        ",",
        [[f"{FULL[i]};{100 + i}", "50"] for i in range(3)],
    ),
    "a_comma_quoted_comma": _accepted(
        _table([HEADER, *QUOTED], ","), ",", [HEADER, *QUOTED]
    ),
    "a_comma_time_date": _accepted(
        _table([["Nom", "Heure", "Date"], *TIME_DATE], ","),
        ",",
        [["Nom", "Heure", "Date"], *TIME_DATE],
    ),
    "a_comma_emptyfirst": _accepted(
        _table([["Id", "Nom"], *EMPTY_FIRST], ","), ",", [["Id", "Nom"], *EMPTY_FIRST]
    ),
    "a_semi_spaces": _accepted(_table(SPACES, ";"), ";", SPACES),
    "a_empty": _accepted("", None, []),
}


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


def _sniffed(text: str) -> str | None:
    try:
        return csv.Sniffer().sniff(text[:8192]).delimiter
    except csv.Error:
        return None


def _shape(name: str) -> Shape:
    shape = REFUSED.get(name) or ACCEPTED[name]
    got = _sniffed(shape.text)
    guesses = (shape.sniffed, *shape.also)
    _pre(
        got in guesses,
        f"csv.Sniffer guesses one of {guesses!r} for {name} (got {got!r})",
    )
    return shape


def _write_shape(folder: Path, name: str, stem: str | None = None) -> Path:
    """The shape's bytes (UTF-8) as ``<stem or name>.csv`` in ``folder``."""
    shape = _shape(name)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem or name}.csv"
    path.write_bytes(shape.text.encode("utf-8"))
    return path


def _workbook(path: Path) -> Path:
    """A three-row workbook: « Nom », « Note », three full names."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    _pre(sheet is not None, "a workbook with a sheet")
    for row in [HEADER, *TWO]:
        sheet.append(row)
    workbook.save(path)
    return path


def _core(path: Path) -> str:
    """The refusal's message for ``path`` (Dev Notes, the core message)."""
    return f"Cannot read {path}: {getattr(file_handler, 'CSV_COLUMNS_REFUSED', None)}"


def _warning() -> str | None:
    return getattr(process_module, "SPREADSHEET_WARNING", None)


# ---------------------------------------------------------------------------
# Harness (Story 21.1's, tests/unit/test_check_output_first.py:164-620)
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No user or project settings file is read or written."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "gdpr_pseudonymizer.gui.config._config_path",
        lambda: tmp_path / ".gdpr-pseudo.yaml",
    )


def _new_db(folder: Path) -> Path:
    """A new database in ``folder``, made by the real ``init`` command."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "mappings.db"
    result = CliRunner().invoke(
        app, ["init", "--db", str(path)], env=ENV, catch_exceptions=False
    )
    _pre(result.exit_code == 0 and path.is_file(), "init made the database")
    return path


@pytest.fixture
def db(tmp_path: Path) -> Path:
    return _new_db(tmp_path / "base")


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """The folder of the documents and outputs (its listing is compared)."""
    folder = tmp_path / "work"
    folder.mkdir()
    return folder


class FakeDetector:
    """Finds the invented names (full names, « NOM Prénom », hyphenated
    first names, first names alone) as PERSON, in the order of the text."""

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        return [
            DetectedEntity(
                text=found.group(0),
                entity_type=PERSON,
                start_pos=found.start(),
                end_pos=found.end(),
                confidence=0.9,
                source=SPACY,
            )
            for found in FOUND_RE.finditer(text)
        ]


def _detector(stack: ExitStack) -> None:
    """The stand-in detector (on the class, so every processor of the run
    gets it) and the seeded draws."""
    detector = FakeDetector()
    stack.enter_context(
        patch.object(DocumentProcessor, "_get_detector", new=lambda self: detector)
    )
    stack.enter_context(
        patch.object(
            DocumentProcessor,
            "_detect_and_filter_entities",
            new=lambda self, text, entity_type_filter=None: (
                self._get_detector().detect_entities(text)
            ),
        )
    )
    stack.enter_context(patch.object(secrets, "choice", new=random.Random(SEED).choice))


class Keys:
    """``readchar.readkey``: the keys given, then Space; every key counted;
    « q » past MAX_KEYS."""

    def __init__(self, keys: Sequence[str] = ()) -> None:
        self.keys = list(keys)
        self.read = 0

    def __call__(self) -> str:
        self.read += 1
        if self.read > MAX_KEYS:
            return QUIT
        return self.keys.pop(0) if self.keys else SPACE


class Answers:
    """``Confirm.ask``: no to Story 10.18's question, yes otherwise."""

    def __call__(self, prompt: Any, *args: Any, **kwargs: Any) -> bool:
        return str(prompt) != ADD_MISSED_NAME_QUESTION


def _no_typing(prompt: Any, *args: Any, **kwargs: Any) -> str:
    raise RuntimeError(f"no typed text expected: {prompt!r}")


class _InProcessPool:
    """``multiprocessing.Pool`` run in this process, so that the stand-in
    detector reaches the workers (Story 21.1's)."""

    def __init__(self, processes: int | None = None) -> None:
        self.processes = processes

    def __enter__(self) -> _InProcessPool:
        return self

    def __exit__(self, *exc: Any) -> None:
        return None

    def imap_unordered(self, func: Any, items: Any) -> Any:
        return map(func, items)


@dataclasses.dataclass
class Run:
    shown: str
    exit_code: int
    keys: int


def _cli(
    argv: Sequence[str],
    caplog: pytest.LogCaptureFixture,
    *,
    workers_2: bool = False,
) -> Run:
    """One real command: Space at every key, yes to every question but Story
    10.18's, a 400-column console for every console (the command's and
    ``formatters.console``, which prints the warning), seeded draws."""
    pressed = Keys()
    caplog.clear()
    with ExitStack() as stack:
        _detector(stack)
        stack.enter_context(patch.object(readchar, "readkey", new=pressed))
        stack.enter_context(patch.object(Prompt, "ask", new=_no_typing))
        stack.enter_context(patch.object(Confirm, "ask", new=Answers()))
        if workers_2:
            stack.enter_context(patch.object(batch_module, "cpu_count", new=lambda: 4))
            stack.enter_context(patch.object(batch_module, "Pool", new=_InProcessPool))
        size = stack.enter_context(
            patch.object(Console, "size", new_callable=PropertyMock)
        )
        size.return_value = _WIDE
        result = CliRunner().invoke(app, list(argv), env=ENV, catch_exceptions=False)
    return Run(_ANSI.sub("", result.output), result.exit_code, pressed.read)


def _process(db: Path, source: Path, output: Path | None = None) -> list[str]:
    argv = ["process", str(source), "--db", str(db)]
    return argv if output is None else [*argv, "-o", str(output)]


def _batch(db: Path, folder: Path, out_folder: Path, workers: int) -> list[str]:
    return [
        "batch",
        str(folder),
        "--db",
        str(db),
        "-o",
        str(out_folder),
        "--workers",
        str(workers),
    ]


def _lines(shown: str) -> list[str]:
    """Each non-empty line without its border, its « ℹ️ » and runs of
    spaces."""
    lines = []
    for line in shown.splitlines():
        text = line.strip().strip("│").strip()
        text = re.sub(r"^ℹ️\s+", "", text)
        text = re.sub(r"\s{2,}", " ", text)
        if text:
            lines.append(text)
    return lines


def _warning_at(run: Run) -> list[int]:
    """The indexes (in ``_lines``) of the lines that equal « ! » and the
    warning."""
    warning = _warning()
    if warning is None:
        return []
    return [i for i, line in enumerate(_lines(run.shown)) if line == f"! {warning}"]


def _holds_warning(run: Run) -> bool:
    """A line holds the warning's English (none on the base: no warning)."""
    warning = _warning()
    return warning is not None and any(warning in line for line in _lines(run.shown))


def _error_line(run: Run) -> str:
    """The whole « Error: » line, runs of spaces made one."""
    found = [line for line in _lines(run.shown) if line.startswith("Error:")]
    _pre(len(found) == 1, f"one « Error: » line: {run.shown!r}")
    return found[0]


def _batch_errors(run: Run) -> list[str]:
    """The lines under ``batch``'s « Errors: », without their « • »."""
    lines = _lines(run.shown)
    _pre(lines.count("Errors:") == 1, f"one « Errors: »: {run.shown!r}")
    errors = []
    for line in lines[lines.index("Errors:") + 1 :]:
        if not line.startswith("• "):
            break
        errors.append(line[2:])
    return errors


def _operations(db: Path) -> list[Operation]:
    """The PROCESS rows of the audit log, oldest first."""
    with open_database(str(db), PASSPHRASE) as session:
        operations = AuditRepository(session.session).find_operations(
            operation_type="PROCESS"
        )
    return sorted(operations, key=lambda operation: operation.timestamp)


def _fields(operation: Operation) -> dict[str, Any]:
    """Every field of an audit row but its id, time and duration."""
    names = [
        "operation_type",
        "files_processed",
        "user_modifications",
        "model_name",
        "model_version",
        "theme_selected",
        "entity_count",
        "success",
        "error_message",
    ]
    return {name: getattr(operation, name) for name in names}


def _audit(db: Path) -> list[dict[str, Any]]:
    """The audit rows' fields, sorted by their file."""
    return sorted(
        (_fields(op) for op in _operations(db)),
        key=lambda row: row["files_processed"],
    )


def _row(source: Path, count: int, error: str | None) -> dict[str, Any]:
    """A PROCESS row: a failure row (``_handle_processing_error``) when
    ``error`` is given, else a success row."""
    return {
        "operation_type": "PROCESS",
        "files_processed": [str(source)],
        "user_modifications": None,
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "theme_selected": THEME,
        "entity_count": count,
        "success": error is None,
        "error_message": error,
    }


def _mappings(db: Path) -> list[tuple[str, str, str]]:
    """The sorted (full name, type, pseudonym) of every mapping row."""
    with open_database(str(db), PASSPHRASE) as session:
        rows = SQLiteMappingRepository(session).find_all()
        return sorted(
            (row.full_name, row.entity_type, row.pseudonym_full) for row in rows
        )


def _rows_of(db: Path) -> list[tuple[str, str]]:
    return [(name, kind) for name, kind, _ in _mappings(db)]


def _persons(*names: str) -> list[tuple[str, str]]:
    return sorted((name, PERSON) for name in names)


def _replaced(db: Path, text: str) -> str:
    """``text`` with each saved name replaced by its pseudonym (longest
    first)."""
    pairs = sorted(
        ((name, pseudonym) for name, _, pseudonym in _mappings(db)),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )
    for name, pseudonym in pairs:
        text = text.replace(name, pseudonym)
    return text


def _listing(folder: Path) -> list[str]:
    """The sorted relative paths under ``folder`` (a folder ends with « / »),
    the database's files left out."""
    items = []
    for path in sorted(folder.rglob("*")):
        if _DB_FILES.search(path.name):
            continue
        relative = path.relative_to(folder).as_posix()
        items.append(relative + ("/" if path.is_dir() else ""))
    return items


def _csv_cells(path: Path) -> list[list[str]]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.reader(handle))


def _xlsx_cells(path: Path) -> list[list[str]]:
    workbook = openpyxl.load_workbook(path)
    try:
        return [
            [str(cell) for cell in row]
            for sheet in workbook.worksheets
            for row in sheet.iter_rows(values_only=True)
        ]
    finally:
        workbook.close()


# ---------------------------------------------------------------------------
# TestReaders (41 marked, 36 controls)
# ---------------------------------------------------------------------------


def _read(reader: str, path: Path) -> tuple[Any, ...]:
    """A reader's outcome as a value: ``("raised", class, text)`` or
    ``("read", cells, column count)`` / ``("read", text)``."""
    try:
        if reader == "tabular":
            doc = read_csv_structured(str(path))
            cells = [(cell.row, cell.column, cell.value) for cell in doc.cells]
            return ("read", cells, doc.column_count)
        return ("read", file_handler.read_csv(str(path)))
    except Exception as error:  # noqa: BLE001 - the outcome is compared
        return ("raised", type(error).__name__, str(error))


def _expected_read(reader: str, rows: Sequence[Sequence[str]]) -> tuple[Any, ...]:
    """What a reader gives for the rows the test wrote."""
    if reader == "tabular":
        cells = [
            (r, c, value)
            for r, row in enumerate(rows, start=1)
            for c, value in enumerate(row, start=1)
            if value.strip()
        ]
        columns = max((c for _, c, _ in cells), default=0)
        return ("read", cells, columns)
    text = "\n".join("\t".join(row) for row in rows if any(v.strip() for v in row))
    return ("read", text)


READERS = ("tabular", "text")


class TestReaders:
    """Both CSV readers on each shape."""

    @pytest.mark.parametrize("reader", READERS)
    @pytest.mark.parametrize("name", list(REFUSED))
    def test_r_refused(self, work: Path, name: str, reader: str) -> None:
        path = _write_shape(work, name)

        outcome = _read(reader, path)

        assert outcome == ("raised", "FileProcessingError", _core(path))

    @pytest.mark.parametrize("reader", READERS)
    @pytest.mark.parametrize("name", list(ACCEPTED))
    def test_r_accepted(self, work: Path, name: str, reader: str) -> None:
        path = _write_shape(work, name)
        rows = ACCEPTED[name].rows
        _pre(rows is not None, f"{name} has its rows")

        outcome = _read(reader, path)

        assert outcome == _expected_read(reader, rows or ())

    def test_r_sanitize(self, work: Path) -> None:
        path = _write_shape(work, "r_nohdr_full_crlf")
        try:
            read_csv_structured(str(path))
            cleaned = None
        except Exception as error:  # noqa: BLE001 - the refusal is cleaned
            cleaned = DocumentProcessor._sanitize_error_message(error)

        assert cleaned == f"FileProcessingError: {_core(path)}"


# ---------------------------------------------------------------------------
# TestPythonVersions (2 marked, and 2 marked or 2 controls by Python)
# ---------------------------------------------------------------------------

# The PM's 1col_hdr_full_crlf (« Nom » and 220 names, CRLF) with the invented
# names: 40 rows, past the length from which a list with LF line ends is
# guessed as a space. No name holds a comma, a semicolon, a tab or a bar.
LONG_NAMES = [FULL[i % 4] for i in range(40)]
LONG_CRLF = _lines_of(["Nom", *LONG_NAMES])
LONG_LF = _lines_of(["Nom", *LONG_NAMES], "\n")


def _guess(text: str) -> str:
    """The separator this Python's csv.Sniffer gives the readers (a comma
    when it gives up)."""
    found = _sniffed(text)
    return "," if found is None else found


def _columns(text: str, delimiter: str) -> int:
    """The highest column holding a non-blank cell, read with ``delimiter``."""
    return max(
        (
            column
            for row in csv.reader(io.StringIO(text), delimiter=delimiter)
            for column, value in enumerate(row, start=1)
            if value.strip()
        ),
        default=0,
    )


def _splits(text: str) -> bool:
    """This Python's guess cuts ``text`` into more than one column."""
    return _columns(text, _guess(text)) > 1


def _quote_all(rows: Sequence[Sequence[str]]) -> str:
    """A « quote all » export: every field quoted, CRLF line ends."""
    out = io.StringIO()
    writer = csv.writer(out, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    for row in rows:
        writer.writerow(row)
    return out.getvalue()


# « Nom » and three full names, every field quoted, CRLF: guessed "\r" by
# Python 3.11.9 and 3.12.10 (each row read as the name and a blank field),
# '"' by Python 3.11.18, 3.12.16, 3.13.18 and later (one field); read right
# on both (the orchestrator, 2026-12-18: a "\r" guess keeps the column test)
QUOTED_ROWS = [["Nom"], *([name] for name in FULL[:3])]
QUOTED_EXPORT = _quote_all(QUOTED_ROWS)


def _csv_accepts(delimiter: str) -> bool:
    """This Python's csv takes ``delimiter`` with the default quote character
    (Python 3.13 refuses a delimiter equal to the quote character)."""
    try:
        csv.reader(io.StringIO(""), delimiter=delimiter)
    except (csv.Error, TypeError, ValueError):
        return False
    return True


# CI, Python 3.13.18: the quoted export is guessed '"', which that csv
# refuses, so it could not be read at all; marked only there (the
# orchestrator, 2026-12-18: such a guess falls back to the comma)
QUOTE_GUESS_REFUSED = _guess(QUOTED_EXPORT) == '"' and not _csv_accepts('"')
QUOTE_FIRST = pytest.mark.xfail(
    QUOTE_GUESS_REFUSED,
    strict=True,
    raises=AssertionError,
    reason="Story 22.1 tests first: a guess of the quote character is kept",
)
FORCED_FIRST = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 22.1 tests first: a guess of the quote character is kept",
)


class TestPythonVersions:
    """A long one-column list with a header and CRLF line ends: each Python
    refuses it exactly when its own guess would cut the names."""

    @pytest.mark.parametrize("reader", READERS)
    def test_v_long_crlf(self, work: Path, reader: str) -> None:
        _pre(
            _guess(LONG_CRLF) in ("\r", " "),
            f"csv.Sniffer guesses '\\r' or ' ' (got {_guess(LONG_CRLF)!r})",
        )
        path = work / "liste.csv"
        path.write_bytes(LONG_CRLF.encode("utf-8"))
        rows = [["Nom"], *([name] for name in LONG_NAMES)]

        outcome = _read(reader, path)

        # Cut by this Python's guess: refused; one column: read right
        if _splits(LONG_CRLF):
            assert outcome == ("raised", "FileProcessingError", _core(path))
        else:
            assert outcome == _expected_read(reader, rows)

    @QUOTE_FIRST
    @pytest.mark.parametrize("reader", READERS)
    def test_v_quoted_export(self, work: Path, reader: str) -> None:
        _pre(
            _guess(QUOTED_EXPORT) in ("\r", '"'),
            f"csv.Sniffer guesses '\\r' or '\"' (got {_guess(QUOTED_EXPORT)!r})",
        )
        path = work / "liste.csv"
        path.write_bytes(QUOTED_EXPORT.encode("utf-8"))

        outcome = _read(reader, path)

        # Accepted, every name whole (a blank field after a name, read with
        # "\r", is a tab at the end of its line in the text)
        if reader == "tabular":
            assert outcome == _expected_read(reader, QUOTED_ROWS)
        else:
            text = outcome[1] if outcome[0] == "read" else None
            lines = None if text is None else [x.rstrip("\t") for x in text.split("\n")]
            assert lines == [row[0] for row in QUOTED_ROWS]

    @FORCED_FIRST
    @pytest.mark.parametrize("reader", READERS)
    def test_v_forced_quote_guess(self, work: Path, reader: str) -> None:
        # The guess forced to '"' (our own call of csv.Sniffer().sniff
        # patched), as Python 3.13 makes it for a « quote all » export: the
        # helper falls back to the comma and both readers read the names
        path = work / "liste.csv"
        path.write_bytes(QUOTED_EXPORT.encode("utf-8"))
        forced = SimpleNamespace(delimiter='"')
        with patch.object(csv.Sniffer, "sniff", return_value=forced):
            try:
                guess: str | None = file_handler.csv_delimiter(str(path), QUOTED_EXPORT)
            except Exception as error:  # noqa: BLE001 - compared below
                guess = f"{type(error).__name__}: {error}"
            outcome = _read(reader, path)

        assert (guess, outcome) == (",", _expected_read(reader, QUOTED_ROWS))

    @pytest.mark.parametrize("ending", ["lf", "crlf"])
    def test_v_helper(self, work: Path, ending: str) -> None:
        # The shared helper given the same list with LF and with CRLF line
        # ends: its verdict follows the columns this Python's guess reads
        text = LONG_LF if ending == "lf" else LONG_CRLF
        _pre(
            _guess(LONG_LF) == " ", f"csv.Sniffer guesses ' ' (got {_guess(LONG_LF)!r})"
        )
        path = work / "liste.csv"
        helper = getattr(file_handler, "csv_delimiter", None)
        verdict: tuple[Any, ...]
        try:
            if helper is None:
                verdict = ("missing",)
            else:
                verdict = ("separator", helper(str(path), text))
        except Exception as error:  # noqa: BLE001 - the verdict is compared
            verdict = ("raised", type(error).__name__, str(error))

        if _splits(text):
            assert verdict == ("raised", "FileProcessingError", _core(path))
        else:
            assert verdict == ("separator", _guess(text))


# ---------------------------------------------------------------------------
# TestProcess (22 marked)
# ---------------------------------------------------------------------------

PROCESS_CASES = [pytest.param(name, None, id=name) for name in REFUSED] + [
    pytest.param(
        "r_nohdr_full_crlf",
        output,
        id=f"r_nohdr_full_crlf-o-{output}",
    )
    for output in ("out.txt", "out.xlsx")
]


class TestProcess:
    """``gdpr-pseudo process`` on a refused shape: refused before the
    review, nothing saved or written, one failure row."""

    @pytest.mark.parametrize(("name", "output_name"), PROCESS_CASES)
    def test_p_refused(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        name: str,
        output_name: str | None,
    ) -> None:
        source = _write_shape(work, name)
        output = work / output_name if output_name is not None else None
        listing_before = _listing(work)

        run = _cli(_process(db, source, output), caplog)
        message = f"FileProcessingError: {_core(source)}"
        rows = _mappings(db)
        audit = _audit(db)
        listing_after = _listing(work)

        # 1. No review (today: the review)
        assert (run.keys, REVIEW in run.shown) == (0, False)
        # 2. Nothing saved
        assert rows == []
        # 3. The refusal on the screen
        assert run.exit_code == 1
        assert _error_line(run) == f"Error: {message}"
        # 4. One failure row, the message whole
        assert audit == [_row(source, 0, message)]
        # 5. No output, the folder as before
        assert listing_after == listing_before
        # 6. The warning once, before « ✗ Processing Failed »
        failed = _lines(run.shown).index("✗ Processing Failed")
        assert [at < failed for at in _warning_at(run)] == [True]


# ---------------------------------------------------------------------------
# TestBatch (2 marked)
# ---------------------------------------------------------------------------


def _lot(work: Path) -> tuple[Path, Path]:
    """lot/: two refused shapes, a_comma_hdr.csv, lettre.txt; sortie/."""
    folder = work / "lot"
    for name in ("r_nohdr_full_crlf", "r_nohdr_email", "a_comma_hdr"):
        _write_shape(folder, name)
    (folder / "lettre.txt").write_text(LETTRE, encoding="utf-8")
    out_folder = work / "sortie"
    out_folder.mkdir()
    return folder, out_folder


class TestBatch:
    """``gdpr-pseudo batch`` on a folder holding two refused files."""

    def _batch(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, workers: int
    ) -> None:
        folder, out_folder = _lot(work)
        refused = [folder / "r_nohdr_email.csv", folder / "r_nohdr_full_crlf.csv"]

        run = _cli(
            _batch(db, folder, out_folder, workers), caplog, workers_2=workers == 2
        )
        if workers == 2:
            _pre("Using 2 worker processes" in run.shown, "the parallel path ran")
        rows = _rows_of(db)

        # Nothing saved from the refused files (today: their halves of names)
        assert rows == _persons(*FULL[:3], LETTRE_NAME)
        assert run.exit_code == 1
        assert sorted(_batch_errors(run)) == [
            f"{path.name}: FileProcessingError: {_core(path)}" for path in refused
        ]
        assert _listing(out_folder) == [
            "a_comma_hdr_pseudonymized.csv",
            "lettre_pseudonymized.txt",
        ]
        assert _audit(db) == [
            _row(folder / "a_comma_hdr.csv", 3, None),
            _row(folder / "lettre.txt", 1, None),
            *(_row(path, 0, f"FileProcessingError: {_core(path)}") for path in refused),
        ]
        assert len(_warning_at(run)) == 1

    def test_b_workers_1(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._batch(work, db, caplog, 1)

    def test_b_workers_2(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._batch(work, db, caplog, 2)


# ---------------------------------------------------------------------------
# TestWarning (4 marked, 6 controls)
# ---------------------------------------------------------------------------


def _pdf(path: Path, text: str) -> Path:
    """A one-page PDF holding ``text`` (as test_file_handler_formats.py)."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 10, text)
    pdf.output(str(path))
    return path


def _docx(path: Path, text: str) -> Path:
    from docx import Document as DocxDocument

    doc = DocxDocument()
    doc.add_paragraph(text)
    doc.save(str(path))
    return path


def _three_docs(folder: Path) -> Path:
    """lettre.txt, note.md, a_comma_hdr.csv."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lettre.txt").write_text(LETTRE, encoding="utf-8")
    (folder / "note.md").write_text(NOTE_MD, encoding="utf-8")
    _write_shape(folder, "a_comma_hdr")
    return folder


class TestWarning:
    """The warning prints once, before the document (``process``) or before
    the mode line (``batch``), and never for another format."""

    def _once_before_document(
        self, db: Path, source: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        run = _cli(_process(db, source), caplog)
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")
        lines = _lines(run.shown)
        _pre(
            lines.count("Processing document...") == 1, "one « Processing document... »"
        )

        # Once, the line just before « Processing document... »
        assert _warning_at(run) == [lines.index("Processing document...") - 1]

    def test_w_process_csv(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._once_before_document(db, _write_shape(work, "a_comma_hdr"), caplog)

    def test_w_process_xlsx(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._once_before_document(db, _workbook(work / "liste.xlsx"), caplog)

    def _once_before_mode(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        workers: int,
        folder: Path | None = None,
    ) -> None:
        folder = folder if folder is not None else _three_docs(work / "lot")
        count = len(list(folder.iterdir())) if folder.is_dir() else 1
        out_folder = work / "sortie"
        run = _cli(
            _batch(db, folder, out_folder, workers), caplog, workers_2=workers == 2
        )
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")
        lines = _lines(run.shown)
        found = [i for i, line in enumerate(lines) if _FOUND_LINE.fullmatch(line)]
        _pre(len(found) == 1, "one « Found N file(s) »")
        _pre(
            lines[found[0]] == f"Found {count} file(s) to process",
            f"{count} files found",
        )

        # Once, between « Found N file(s) to process » and the mode line
        at = _warning_at(run)
        assert at == [found[0] + 1]
        assert lines[found[0] + 2].startswith(_MODE_LINE)

    def test_w_batch_w1(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._once_before_mode(work, db, caplog, 1)

    def test_w_batch_w2(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._once_before_mode(work, db, caplog, 2)

    # QA follow-up (QA's TEST-221-01): an upper-case extension (QA2) and a
    # spreadsheet that is not the first document of the batch (QA3)

    @pytest.mark.parametrize("name", ["TABLEAU.XLSX", "LISTE.CSV"])
    def test_w_process_upper(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, name: str
    ) -> None:
        source = work / name
        if name.endswith(".XLSX"):
            _workbook(source)
        else:
            source.write_bytes(_shape("a_comma_hdr").text.encode("utf-8"))
        self._once_before_document(db, source, caplog)

    @pytest.mark.parametrize("workers", [1, 2])
    @pytest.mark.parametrize("name", ["LISTE.CSV", "LISTE.CsV"])
    def test_w_batch_upper(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        name: str,
        workers: int,
    ) -> None:
        # Codex review 1: batch given the file itself (in a folder, batch
        # finds files with a case-sensitive pattern on Linux)
        source = work / name
        source.write_bytes(_shape("a_comma_hdr").text.encode("utf-8"))
        self._once_before_mode(work, db, caplog, workers, source)

    def _text_first(self, work: Path) -> Path:
        """contrat.txt, then zz_liste.xlsx (the batch takes them sorted)."""
        folder = work / "lot"
        folder.mkdir()
        (folder / "contrat.txt").write_text(LETTRE, encoding="utf-8")
        _workbook(folder / "zz_liste.xlsx")
        first = sorted(folder.iterdir())[0].name
        _pre(first == "contrat.txt", f"the text document comes first (got {first})")
        return folder

    def test_w_batch_text_first_w1(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._once_before_mode(work, db, caplog, 1, self._text_first(work))

    def test_w_batch_text_first_w2(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._once_before_mode(work, db, caplog, 2, self._text_first(work))

    def _no_warning(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        source: Path,
        written: Path,
    ) -> None:
        run = _cli(_process(db, source), caplog)
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")
        text = file_handler.read_file(str(source))

        assert not _holds_warning(run)
        assert _rows_of(db) == _persons(LETTRE_NAME)
        assert written.read_text(encoding="utf-8") == _replaced(db, text)

    def test_w_txt(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = work / "lettre.txt"
        source.write_text(LETTRE, encoding="utf-8")
        self._no_warning(work, db, caplog, source, work / "lettre_pseudonymized.txt")

    def test_w_md(self, work: Path, db: Path, caplog: pytest.LogCaptureFixture) -> None:
        source = work / "lettre.md"
        source.write_text(LETTRE, encoding="utf-8")
        self._no_warning(work, db, caplog, source, work / "lettre_pseudonymized.md")

    def test_w_pdf(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _pdf(work / "lettre.pdf", LETTRE)
        self._no_warning(work, db, caplog, source, work / "lettre_pseudonymized.txt")

    def test_w_docx(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _docx(work / "lettre.docx", LETTRE)
        self._no_warning(work, db, caplog, source, work / "lettre_pseudonymized.txt")

    def _batch_no_warning(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, workers: int
    ) -> None:
        folder = work / "lot"
        folder.mkdir()
        (folder / "lettre.txt").write_text(LETTRE, encoding="utf-8")
        (folder / "note.md").write_text(NOTE_MD, encoding="utf-8")
        out_folder = work / "sortie"
        run = _cli(
            _batch(db, folder, out_folder, workers), caplog, workers_2=workers == 2
        )
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")

        assert not _holds_warning(run)
        assert _rows_of(db) == _persons(LETTRE_NAME, NOTE_NAME)
        assert _listing(out_folder) == [
            "lettre_pseudonymized.txt",
            "note_pseudonymized.md",
        ]

    def test_w_batch_text_w1(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._batch_no_warning(work, db, caplog, 1)

    def test_w_batch_text_w2(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._batch_no_warning(work, db, caplog, 2)


# ---------------------------------------------------------------------------
# TestControls (5 controls)
# ---------------------------------------------------------------------------


class TestControls:
    """An accepted spreadsheet is processed as today: its names reviewed,
    saved and replaced in the cells written."""

    def _ok(
        self,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        source: Path,
        rows: Sequence[Sequence[str]],
        names: Sequence[str],
        written: Path,
    ) -> None:
        run = _cli(_process(db, source), caplog)
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")
        cells = (
            _xlsx_cells(written) if written.suffix == ".xlsx" else _csv_cells(written)
        )

        assert run.keys == 1 + len(names)
        assert _rows_of(db) == _persons(*names)
        # write_csv writes commas (Known limitation 4)
        assert cells == [[_replaced(db, value) for value in row] for row in rows]
        assert _audit(db) == [_row(source, len(names), None)]

    def _shape_ok(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        name: str,
        names: Sequence[str],
    ) -> None:
        source = _write_shape(work, name)
        rows = ACCEPTED[name].rows
        _pre(rows is not None, f"{name} has its rows")
        self._ok(
            db,
            caplog,
            source,
            rows or (),
            names,
            work / f"{name}_pseudonymized.csv",
        )

    def test_c_comma_hdr(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._shape_ok(work, db, caplog, "a_comma_hdr", FULL[:3])

    def test_c_semi_hdr(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._shape_ok(work, db, caplog, "a_semi_hdr", FULL[:3])

    def test_c_hdr_full_crlf(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._shape_ok(work, db, caplog, "a_hdr_full_crlf", FULL[:3])

    def test_c_semi_deccomma_nohdr(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._shape_ok(work, db, caplog, "a_semi_deccomma_nohdr", FULL[:3])

    def test_c_xlsx(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _workbook(work / "liste.xlsx")
        self._ok(
            db,
            caplog,
            source,
            [HEADER, *TWO],
            FULL[:3],
            work / "liste_pseudonymized.xlsx",
        )
