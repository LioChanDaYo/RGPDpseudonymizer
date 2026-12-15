"""The output is checked before the review (Story 21.1).

A document whose output file cannot be written stops before its review, with
the message today's writer gives, and saves nothing; the check leaves nothing
behind and changes no existing file. ``write_excel``'s message carries no
document text. Before the fix the review ran, the names were saved, and only
then did the write fail.

Written by the BMAD dev agent (Claude), before the fix. Six classes:
- ``TestProcessCauses``: a real ``gdpr-pseudo process`` (Story 20.4's
  harness) whose ``-o`` cannot be written;
- ``TestTabularCauses``: the same with a ``.csv`` input and each tabular
  writer;
- ``TestBatch``: ``gdpr-pseudo batch`` (``--workers 1`` and ``--workers 2``
  in this process), ``process_document(skip_validation=True)`` and the
  parallel worker function;
- ``TestLeak``: no cell text in ``write_excel``'s message;
- ``TestCheckHelper``: ``file_handler.check_writable`` itself;
- ``TestControls``: what does not change.

The expected message of a cause is today's writer's for the same path (the
oracle, ``_writer_message``), so each system's own words are compared. The
detector is a stand-in that finds the invented names. Preconditions call
``pytest.fail("PRE: ...")``, never ``assert``; a cause this system does not
refuse is a ``pytest.skip`` with its reason. Every assert compares the whole
value, except the leak's « not in » checks, which are the rule itself.
Invented names only (Story 10.3a's rule). No child process, no Qt, no spaCy
model.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import json
import os
import random
import re
import secrets
import stat
import subprocess
import sys
import zipfile
from collections.abc import Callable, Iterator, Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import PropertyMock, patch

import openpyxl
import pytest
import readchar
from rich.console import Console, ConsoleDimensions
from rich.prompt import Confirm, Prompt
from rich.text import Text
from typer.testing import CliRunner

from gdpr_pseudonymizer.cli import formatters as formatters_module
from gdpr_pseudonymizer.cli import main as main_module
from gdpr_pseudonymizer.cli import validators as validators_module
from gdpr_pseudonymizer.cli.commands import batch as batch_module
from gdpr_pseudonymizer.cli.commands import config_show as config_show_module
from gdpr_pseudonymizer.cli.commands import init as init_module
from gdpr_pseudonymizer.cli.commands import process as process_module
from gdpr_pseudonymizer.cli.commands import stats as stats_module
from gdpr_pseudonymizer.cli.config import (
    ConfigValidationError,
    PassphraseInConfigError,
    load_config,
)
from gdpr_pseudonymizer.cli.formatters import ErrorCode
from gdpr_pseudonymizer.cli.main import app
from gdpr_pseudonymizer.core import document_processor as processor_module
from gdpr_pseudonymizer.core.document_processor import (
    DocumentProcessor,
    ProcessingResult,
)
from gdpr_pseudonymizer.data.database import open_database
from gdpr_pseudonymizer.data.models import Operation
from gdpr_pseudonymizer.data.repositories.audit_repository import AuditRepository
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.exceptions import FileProcessingError
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.utils import file_handler, tabular_writer
from gdpr_pseudonymizer.utils.file_handler import get_file_extension, write_file
from gdpr_pseudonymizer.utils.tabular_reader import CellData, TabularDocument
from gdpr_pseudonymizer.validation.workflow import ADD_MISSED_NAME_QUESTION

LINUX_ONLY = pytest.mark.skipif(
    not sys.platform.startswith("linux"),
    reason="the append-only attribute (chattr +a) exists on Linux only",
)
FIRST_CREATE = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 21.1 tests first: an existing output is opened without O_CREAT",
)
FIRST_RECURSE = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 21.1 tests first: a folder that cannot be made recurses",
)
POSIX_LINK = pytest.mark.skipif(
    sys.platform == "win32",
    reason="creating a symbolic link needs admin rights or Developer Mode on Windows",
)
WINDOWS_DRIVE = pytest.mark.skipif(
    sys.platform != "win32", reason="a drive letter exists only on Windows"
)
WINDOWS_CHAR = pytest.mark.skipif(
    sys.platform != "win32",
    reason="? is a valid file-name character on Linux and macOS",
)
WINDOWS_LOCK = pytest.mark.skipif(
    sys.platform != "win32",
    reason="a file held open refuses writing only on Windows",
)
WINDOWS_STREAM = pytest.mark.skipif(
    sys.platform != "win32", reason="a named stream exists only on Windows (NTFS)"
)

PASSPHRASE = "Quentrix_Vornac_211!"
ENV = {"GDPR_PSEUDO_PASSPHRASE": PASSPHRASE}
PERSON = "PERSON"
SPACY = "spacy"
MODEL_NAME = "spacy"
# The stand-in detector has no spaCy model: _get_model_version gives this
MODEL_VERSION = "fr_core_news_lg-unknown"
THEME = "neutral"
SEED = 211

ZQ = "Zorbal Quentrix"
VM = "Vorlan Mestrix"
BO = "Brindel Okaro"
TV = "Tessaly Vornac"
NAMES = (ZQ, VM, BO, TV)

TWO = "Le contrat a été signé par Zorbal Quentrix et Vorlan Mestrix."
B_TEXT = "Le rapport de Tessaly Vornac est arrivé hier."
CSV1 = "Nom,Note\nZorbal Quentrix,a signé le contrat\nVorlan Mestrix,a refusé\n"
CSV2 = CSV1 + "Brindel Okaro,nouveau\n"
LEAK_CELL = "vu par Quillane\x01 hier"
LEAK = f"Nom,Note\nZorbal Quentrix,{LEAK_CELL}\nVorlan Mestrix,a refusé\n"
# The words of the leak's cell, none of which may reach a message
LEAK_WORDS = ("Quillane", "vu par", "hier")
# What an earlier output holds
EARLIER = "contrat\n"

ENTER = "\r"
SPACE = " "
QUIT = "q"
MAX_KEYS = 60
REVIEW = "Press Enter to begin validation review"
_WIDE = ConsoleDimensions(400, 100)
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
RESULT_LINES = ("• Entities detected:", "• New entities:", "• Reused entities:")
_BATCH_LINE = re.compile(r"(Total|New|Reused) entities \d+")
_STATS_LINE = re.compile(r"Entities (\d+)")
_JSON_EVENTS = ("processing_error", "processing_failed")
# The audit fields not compared (they differ on every run)
_NOT_COMPARED = ("id", "timestamp", "processing_time_seconds")
# The database's own files, left out of a folder's listing
_DB_FILES = re.compile(r"mappings\.db(-wal|-shm|-journal)?$")


# ---------------------------------------------------------------------------
# Harness (Story 20.4's, test_count_each_place_written.py:153-300, 438-500)
# ---------------------------------------------------------------------------


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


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


class Undo:
    """What a case changed outside its files (a read-only flag, a refusing
    folder, a file held open), undone at the latest when the case ends,
    before ``tmp_path`` is cleaned."""

    def __init__(self) -> None:
        self._steps: list[Callable[[], None]] = []

    def add(self, step: Callable[[], None]) -> Callable[[], None]:
        """Register ``step``; returns a call that runs it once, now."""
        done = [False]

        def once() -> None:
            if not done[0]:
                done[0] = True
                step()

        self._steps.append(once)
        return once

    def all(self) -> None:
        while self._steps:
            self._steps.pop()()


@pytest.fixture
def undo() -> Iterator[Undo]:
    steps = Undo()
    try:
        yield steps
    finally:
        steps.all()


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
    """Finds every occurrence of each invented name, as a PERSON, in the order
    of the text."""

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        found: list[DetectedEntity] = []
        for name in NAMES:
            start = text.find(name)
            while start != -1:
                found.append(
                    DetectedEntity(
                        text=name,
                        entity_type=PERSON,
                        start_pos=start,
                        end_pos=start + len(name),
                        confidence=0.9,
                        source=SPACY,
                    )
                )
                start = text.find(name, start + 1)
        return sorted(found, key=lambda entity: entity.start_pos)


def _detector(
    stack: ExitStack, fake: FakeDetector | None = None, seed: int = SEED
) -> None:
    """The stand-in detector (on the class, so every processor of the run
    gets it) and the seeded draws."""
    detector = fake if fake is not None else FakeDetector()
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
    stack.enter_context(patch.object(secrets, "choice", new=random.Random(seed).choice))


class Keys:
    """``readchar.readkey``: the keys given, then Space; every key counted.
    ``on_first`` is called at the first key and its value kept (what the
    folder holds while the review waits)."""

    def __init__(
        self, keys: Sequence[str] = (), on_first: Callable[[], Any] | None = None
    ) -> None:
        self.keys = list(keys)
        self.read = 0
        self.on_first = on_first
        self.first: Any = None

    def __call__(self) -> str:
        if self.read == 0 and self.on_first is not None:
            self.first = self.on_first()
        self.read += 1
        if self.read > MAX_KEYS:
            raise RuntimeError("more keys read than a review needs")
        return self.keys.pop(0) if self.keys else SPACE


class Answers:
    """``Confirm.ask``: no to Story 10.18's question, yes otherwise."""

    def __call__(self, prompt: Any, *args: Any, **kwargs: Any) -> bool:
        return str(prompt) != ADD_MISSED_NAME_QUESTION


def _no_typing(prompt: Any, *args: Any, **kwargs: Any) -> str:
    raise RuntimeError(f"no typed text expected: {prompt!r}")


class _InProcessPool:
    """``multiprocessing.Pool`` run in this process, so that the stand-in
    detector reaches the workers (``test_stored_pseudonym_own_word.py``,
    PO v1.4; PO 21.1, 2026-12-13)."""

    def __init__(self, processes: int | None = None) -> None:
        self.processes = processes

    def __enter__(self) -> _InProcessPool:
        return self

    def __exit__(self, *exc: Any) -> None:
        return None

    def imap_unordered(self, func: Any, items: Any) -> Iterator[Any]:
        return map(func, items)


@dataclasses.dataclass
class Run:
    shown: str
    exit_code: int
    keys: int
    json_errors: list[str]
    # what Keys.on_first returned (None if no key was read)
    first: Any = None


def _json_errors(caplog: pytest.LogCaptureFixture) -> list[str]:
    """The ``error`` of each ``processing_error`` and ``processing_failed``
    JSON line of the run, in order. They are read from the log records the
    lines are made of: under pytest the logging stream is not the
    command's screen."""
    errors: list[str] = []
    for record in caplog.records:
        try:
            data = json.loads(record.getMessage())
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("event") in _JSON_EVENTS:
            errors.append(data.get("error"))
    return errors


def _cli(
    argv: Sequence[str],
    caplog: pytest.LogCaptureFixture,
    *,
    keys: Sequence[str] = (),
    on_first: Callable[[], Any] | None = None,
    workers_2: bool = False,
    extra: Sequence[Any] = (),
) -> Run:
    """One real command: Space at every key after those given, yes to every
    question but Story 10.18's, a 400-column console, seeded draws."""
    pressed = Keys(keys, on_first)
    caplog.clear()
    with ExitStack() as stack:
        _detector(stack)
        stack.enter_context(patch.object(readchar, "readkey", new=pressed))
        stack.enter_context(patch.object(Prompt, "ask", new=_no_typing))
        stack.enter_context(patch.object(Confirm, "ask", new=Answers()))
        if workers_2:
            stack.enter_context(patch.object(batch_module, "cpu_count", new=lambda: 4))
            stack.enter_context(patch.object(batch_module, "Pool", new=_InProcessPool))
        for item in extra:
            stack.enter_context(item)
        size = stack.enter_context(
            patch.object(Console, "size", new_callable=PropertyMock)
        )
        size.return_value = _WIDE
        result = CliRunner().invoke(app, list(argv), env=ENV, catch_exceptions=False)
    return Run(
        _ANSI.sub("", result.output),
        result.exit_code,
        pressed.read,
        _json_errors(caplog),
        pressed.first,
    )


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
    """Each line without its border, its « ℹ️ » and runs of spaces."""
    lines = []
    for line in shown.splitlines():
        text = line.strip().strip("│").strip()
        text = re.sub(r"^ℹ️\s+", "", text)
        lines.append(re.sub(r"\s{2,}", " ", text))
    return lines


def _error_line(run: Run) -> str:
    """The whole « Error: » line, runs of spaces made one."""
    found = [line for line in _lines(run.shown) if line.startswith("Error:")]
    _pre(len(found) == 1, f"one « Error: » line: {run.shown!r}")
    return found[0]


def _result_lines(run: Run, *, batch: bool = False) -> tuple[str, ...]:
    """``process``: « • Entities detected: N », « • New entities: N », « •
    Reused entities: N »; ``batch``: its summary's three totals."""
    lines = _lines(run.shown)
    if batch:
        found = tuple(line for line in lines if _BATCH_LINE.fullmatch(line))
    else:
        found = tuple(line for line in lines if line.startswith(RESULT_LINES))
    _pre(len(found) == 3, f"three result lines: {found!r}")
    return found


def _lines_of(detected: int, new: int, reused: int) -> tuple[str, ...]:
    return tuple(
        f"{label} {value}"
        for label, value in zip(RESULT_LINES, (detected, new, reused))
    )


def _batch_lines_of(total: int, new: int, reused: int) -> tuple[str, ...]:
    return (
        f"Total entities {total}",
        f"New entities {new}",
        f"Reused entities {reused}",
    )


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


def _processing(run: Run) -> list[str]:
    """The « Validation complete. Processing N entities. » lines."""
    return [
        line for line in _lines(run.shown) if line.startswith("Validation complete")
    ]


def _processing_line(count: int) -> str:
    noun = "entity" if count == 1 else "entities"
    return f"Validation complete. Processing {count} {noun}."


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


def _failure_row(source: Path, message: str, model: str = MODEL_VERSION) -> dict:
    """The row of a failed write (``_handle_processing_error``)."""
    return {
        "operation_type": "PROCESS",
        "files_processed": [str(source)],
        "user_modifications": None,
        "model_name": MODEL_NAME,
        "model_version": model,
        "theme_selected": THEME,
        "entity_count": 0,
        "success": False,
        "error_message": message,
    }


def _success_row(source: Path, count: int) -> dict:
    return {
        "operation_type": "PROCESS",
        "files_processed": [str(source)],
        "user_modifications": None,
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "theme_selected": THEME,
        "entity_count": count,
        "success": True,
        "error_message": None,
    }


def _stats(db: Path) -> int:
    """The « Entities » value of ``gdpr-pseudo stats`` (Last Operation)."""
    result = CliRunner().invoke(
        app, ["stats", "--db", str(db)], env=ENV, catch_exceptions=False
    )
    shown = _ANSI.sub("", result.output)
    found = [m for line in _lines(shown) if (m := _STATS_LINE.fullmatch(line))]
    _pre(result.exit_code == 0 and len(found) == 1, f"one « Entities »: {shown!r}")
    return int(found[0].group(1))


def _stats_status(db: Path) -> str:
    """The « Status » value of ``gdpr-pseudo stats`` (Last Operation)."""
    with patch.object(Console, "size", new_callable=PropertyMock) as size:
        size.return_value = _WIDE
        result = CliRunner().invoke(
            app, ["stats", "--db", str(db)], env=ENV, catch_exceptions=False
        )
    shown = _ANSI.sub("", result.output)
    found = [line for line in _lines(shown) if line.startswith("Status ")]
    _pre(result.exit_code == 0 and len(found) == 1, f"one « Status »: {shown!r}")
    return found[0][len("Status ") :]


def _export_rows(db: Path) -> tuple[list[dict], list[dict]]:
    """The rows of ``gdpr-pseudo export`` to JSON and to CSV (newest first)."""
    rows: dict[str, list[dict]] = {}
    for kind in ("json", "csv"):
        target = db.parent / f"audit.{kind}"
        if target.exists():
            target.unlink()
        result = CliRunner().invoke(
            app, ["export", str(target), "--db", str(db)], env=ENV
        )
        _pre(result.exit_code == 0 and target.is_file(), f"export to {kind}")
        text = target.read_text(encoding="utf-8")
        if kind == "json":
            rows[kind] = list(json.loads(text)["operations"])
        else:
            rows[kind] = list(csv.DictReader(io.StringIO(text)))
    return rows["json"], rows["csv"]


def _export(db: Path) -> tuple[list[Any], list[str]]:
    """``entity_count`` of each export row, JSON and CSV (newest first)."""
    as_json, as_csv = _export_rows(db)
    return (
        [row["entity_count"] for row in as_json],
        [row["entity_count"] for row in as_csv],
    )


def _mappings(db: Path) -> list[tuple[str, str, str]]:
    """The sorted (full name, type, pseudonym) of every mapping row."""
    with open_database(str(db), PASSPHRASE) as session:
        rows = SQLiteMappingRepository(session).find_all()
        return sorted(
            (row.full_name, row.entity_type, row.pseudonym_full) for row in rows
        )


def _rows_of(db: Path) -> list[tuple[str, str]]:
    return [(name, kind) for name, kind, _ in _mappings(db)]


def _pseudonym(db: Path, name: str) -> str:
    found = [pseudonym for full, _, pseudonym in _mappings(db) if full == name]
    _pre(len(found) == 1, f"one row for {name!r}")
    return found[0]


def _listing(folder: Path) -> list[str]:
    """The sorted relative paths under ``folder`` (a folder ends with « / »),
    the database's files left out."""
    items = []
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder).as_posix()
        if _DB_FILES.search(path.name):
            continue
        items.append(relative + ("/" if path.is_dir() else ""))
    return items


def _signature(path: Path) -> tuple[int, bytes]:
    """An existing file's modification time (ns) and bytes."""
    return (path.stat().st_mtime_ns, path.read_bytes())


# ---------------------------------------------------------------------------
# The causes (each undone by ``undo``) and the oracle
# ---------------------------------------------------------------------------


def _not_root(what: str) -> None:
    if os.name != "nt" and os.geteuid() == 0:  # type: ignore[attr-defined]
        pytest.skip(f"root writes {what}")


def _read_only(path: Path, undo: Undo) -> Callable[[], None]:
    """An earlier output marked read-only; returns its undo."""
    _not_root("a read-only file")
    path.write_text(EARLIER, encoding="utf-8")
    os.chmod(path, stat.S_IREAD)
    back = undo.add(lambda: os.chmod(path, stat.S_IREAD | stat.S_IWRITE))
    _pre(not os.access(path, os.W_OK), f"{path.name} is read-only")
    return back


def _refusing_folder(folder: Path, undo: Undo) -> Callable[[], None]:
    """A folder that refuses writing: on Windows a deny ACL (as ``icacls
    /deny <user>:(W)``), elsewhere ``chmod 555``; returns its undo."""
    folder.mkdir()
    if sys.platform == "win32":
        user = os.environ.get("USERNAME", "")
        _pre(bool(user), "USERNAME is set")
        subprocess.run(
            ["icacls", str(folder), "/deny", f"{user}:(W)"],
            check=True,
            capture_output=True,
        )
        return undo.add(
            lambda: subprocess.run(
                ["icacls", str(folder), "/remove:d", user],
                check=True,
                capture_output=True,
            )
        )
    _not_root("into a folder of mode 555")
    os.chmod(folder, 0o555)
    return undo.add(lambda: os.chmod(folder, 0o755))


def _held_open(path: Path, undo: Undo) -> Callable[[], None]:
    """``path`` opened as Excel holds it (others may read it, nobody may
    write it); returns the call that closes it (Windows only)."""
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
    kernel32.CreateFileW.restype = ctypes.c_void_p
    kernel32.CreateFileW.argtypes = [
        ctypes.c_wchar_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint32,
        ctypes.c_void_p,
    ]
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING
    handle = kernel32.CreateFileW(str(path), 0x80000000, 1, None, 3, 0, None)
    _pre(handle not in (None, ctypes.c_void_p(-1).value), f"{path.name} held open")
    return undo.add(lambda: kernel32.CloseHandle(handle))


def _free_drive() -> str:
    """The first drive letter, from Z down to D, whose root does not exist."""
    for letter in "ZYXWVUTSRQPONMLKJIHGFED":
        if not os.path.exists(f"{letter}:\\"):
            return letter
    pytest.skip("every drive letter from D to Z exists")


def _one_cell(value: str = "x", sheet: str = "Sheet1") -> TabularDocument:
    return TabularDocument(
        cells=[CellData(sheet, 1, 1, "A", value, f"{sheet}!A1")],
        sheet_names=[sheet],
        row_count=1,
        column_count=1,
        source_format="csv",
    )


def _remove_new(folder: Path, before: Sequence[str]) -> None:
    """Remove what was made under ``folder`` since ``before``, deepest first."""
    for relative in sorted(set(_listing(folder)) - set(before), reverse=True):
        path = folder / relative.rstrip("/")
        if path.is_dir():
            path.rmdir()
        else:
            path.unlink()


def _writer_message(output: Path, work: Path, *, tabular: bool = False) -> str:
    """Today's message for ``output``: the writer the processor would use,
    called on the same path, its error cleaned as the audit row cleans it.
    What it made is removed. A system where it writes is a skip."""
    before = _listing(work)
    message = None
    try:
        if not tabular:
            write_file(str(output), "x")
        elif get_file_extension(str(output)) == ".xlsx":
            tabular_writer.write_excel(_one_cell(), str(output))
        elif get_file_extension(str(output)) == ".csv":
            tabular_writer.write_csv(_one_cell(), str(output))
        else:
            tabular_writer.write_tabular_as_text(_one_cell(), str(output))
    except Exception as error:  # noqa: BLE001 - the writer's own error is the oracle
        message = DocumentProcessor._sanitize_error_message(error)
    finally:
        _remove_new(work, before)
    if message is None:
        pytest.skip(f"this system writes {output.name}: the cause does not refuse")
    return message


def _cleaned(message: str) -> str:
    """A message as the audit row keeps it."""
    return DocumentProcessor._sanitize_error_message(FileProcessingError(message))


# ---------------------------------------------------------------------------
# A refused output, run 1 and run 2 (Test Plan, « What every marked cause
# case asserts »)
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class Cause:
    source: Path
    argv1: list[str]
    output: Path
    # undoes the cause before run 2
    fixed_by: Callable[[], None]
    argv2: list[str]
    tabular: bool = False
    # a patch for run 1 and the oracle (openpyxl not installed)
    during: Callable[[], Any] | None = None
    run2_keys: int = 3
    run2_lines: tuple[str, ...] = _lines_of(2, 2, 0)


def _refused(
    work: Path, db: Path, caplog: pytest.LogCaptureFixture, cause: Cause
) -> None:
    rows_before = _mappings(db)
    rows_audited = len(_operations(db))
    existing = _signature(cause.output) if cause.output.is_file() else None
    listing_before = _listing(work)
    with ExitStack() as stack:
        if cause.during is not None:
            stack.enter_context(cause.during())
        run1 = _cli(cause.argv1, caplog)
        listing_after = _listing(work)
        existing_after = _signature(cause.output) if existing is not None else None
        oracle = _writer_message(cause.output, work, tabular=cause.tabular)
    rows_after = _mappings(db)
    new_rows = [_fields(op) for op in _operations(db)[rows_audited:]]

    # 1. No review
    assert (run1.keys, REVIEW in run1.shown) == (0, False)
    # 2. Nothing saved
    assert rows_after == rows_before
    # 3. Today's message, on the screen and in the JSON lines
    assert run1.exit_code == 1
    assert _error_line(run1) == f"Error: {oracle}"
    assert run1.json_errors == [oracle, oracle]
    # 4. One failure row, as a failed write gives it
    assert new_rows == [_failure_row(cause.source, oracle)]
    # 5. No existing file changed, nothing made or left
    assert existing_after == existing
    assert listing_after == listing_before

    # 6. Run 2, the cause undone: the names are reviewed as new
    cause.fixed_by()
    run2 = _cli(cause.argv2, caplog)
    _pre(run2.exit_code == 0, f"run 2 succeeded: {run2.shown!r}")
    assert (run2.keys, _result_lines(run2)) == (cause.run2_keys, cause.run2_lines)


def _text_source(work: Path, text: str = TWO, name: str = "doc.txt") -> Path:
    source = work / name
    source.write_text(text, encoding="utf-8")
    return source


def _csv_source(work: Path, text: str = CSV1, name: str = "tab.csv") -> Path:
    source = work / name
    source.write_text(text, encoding="utf-8")
    return source


# ---------------------------------------------------------------------------
# TestProcessCauses (9 marked)
# ---------------------------------------------------------------------------


class TestProcessCauses:
    """``gdpr-pseudo process`` whose ``-o`` cannot be written."""

    def test_p_is_dir(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _text_source(work)
        folder = work / "resultats"
        folder.mkdir()
        fixed = work / "doc_out.txt"
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, folder),
                folder,
                lambda: None,
                _process(db, source, fixed),
            ),
        )

    def test_p_read_only(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        source = _text_source(work)
        output = work / "doc_out.txt"
        writable = _read_only(output, undo)
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                writable,
                _process(db, source, output),
            ),
        )

    def test_p_acl(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        source = _text_source(work)
        output = work / "partage" / "doc_out.txt"
        allowed = _refusing_folder(work / "partage", undo)
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                allowed,
                _process(db, source, output),
            ),
        )

    def test_p_acl_new_folder(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        source = _text_source(work)
        output = work / "partage" / "nouveau" / "doc_out.txt"
        allowed = _refusing_folder(work / "partage", undo)
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                allowed,
                _process(db, source, output),
            ),
        )

    def test_p_parent_file(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _text_source(work)
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, source / "doc_out.txt"),
                source / "doc_out.txt",
                lambda: None,
                _process(db, source, work / "doc_out.txt"),
            ),
        )

    @WINDOWS_DRIVE
    def test_p_no_drive(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _text_source(work)
        output = Path(f"{_free_drive()}:\\resultats\\doc_out.txt")
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                lambda: None,
                _process(db, source, work / "doc_out.txt"),
            ),
        )

    @WINDOWS_CHAR
    def test_p_bad_char(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _text_source(work)
        output = work / "doc_out?.txt"
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                lambda: None,
                _process(db, source, work / "doc_out.txt"),
            ),
        )

    @WINDOWS_CHAR
    def test_p_bad_char_new_folder(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # Today the failed write leaves the empty folder « nouveau »; the
        # listing assertion (5) holds no « nouveau » after the fix
        source = _text_source(work)
        output = work / "nouveau" / "doc_out?.txt"
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                lambda: None,
                _process(db, source, work / "doc_out.txt"),
            ),
        )

    @WINDOWS_LOCK
    def test_p_locked(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        source = _text_source(work)
        output = work / "doc_out.txt"
        output.write_text(EARLIER, encoding="utf-8")
        closed = _held_open(output, undo)
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                closed,
                _process(db, source, output),
            ),
        )


# ---------------------------------------------------------------------------
# TestTabularCauses (7 marked)
# ---------------------------------------------------------------------------


class TestTabularCauses:
    """``gdpr-pseudo process`` on a ``.csv`` whose ``-o`` cannot be written,
    for each tabular writer."""

    def _folder(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, name: str
    ) -> None:
        source = _csv_source(work)
        folder = work / name
        folder.mkdir()
        fixed = work / ("tab_out" + Path(name).suffix)
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, folder),
                folder,
                lambda: None,
                _process(db, source, fixed),
                tabular=True,
            ),
        )

    def test_t_csv_folder(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._folder(work, db, caplog, "dossier.csv")

    def test_t_xlsx_folder(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._folder(work, db, caplog, "dossier.xlsx")

    def test_t_txt_folder(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._folder(work, db, caplog, "dossier.txt")

    def test_t_csv_parent_file(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # The tabular writers make their folders before their try: the
        # folder error goes out bare (« FileExistsError: … »)
        source = _csv_source(work)
        output = source / "out.csv"
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                lambda: None,
                _process(db, source, work / "tab_out.csv"),
                tabular=True,
            ),
        )

    def test_t_no_openpyxl(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _csv_source(work)
        output = work / "tab_out.xlsx"
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                output,
                lambda: None,
                _process(db, source, output),
                tabular=True,
                during=lambda: patch.object(tabular_writer, "HAS_OPENPYXL", False),
            ),
        )

    def _locked(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        undo: Undo,
        output: Path | None,
    ) -> None:
        """CSV1 run once; its output held open; CSV2 (a new name) run again;
        after closing, run again: the new name reviewed."""
        source = _csv_source(work)
        written = output if output is not None else work / "tab_pseudonymized.csv"
        first = _cli(_process(db, source, output), caplog)
        _pre(first.exit_code == 0 and written.is_file(), "the first run wrote")
        _pre(_rows_of(db) == [(VM, PERSON), (ZQ, PERSON)], "two rows saved")
        source.write_text(CSV2, encoding="utf-8")
        closed = _held_open(written, undo)
        _refused(
            work,
            db,
            caplog,
            Cause(
                source,
                _process(db, source, output),
                written,
                closed,
                _process(db, source, output),
                tabular=True,
                run2_keys=2,
                run2_lines=_lines_of(3, 1, 2),
            ),
        )

    @WINDOWS_LOCK
    def test_t_csv_locked(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        self._locked(work, db, caplog, undo, None)

    @WINDOWS_LOCK
    def test_t_xlsx_locked(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        self._locked(work, db, caplog, undo, work / "tab_out.xlsx")


# ---------------------------------------------------------------------------
# TestBatch (5 marked)
# ---------------------------------------------------------------------------


def _batch_folders(work: Path) -> tuple[Path, Path, Path, Path]:
    """docs/a.txt (TWO), docs/b.txt (B_TEXT) and the output folder sortie."""
    folder = work / "docs"
    folder.mkdir()
    a, b = folder / "a.txt", folder / "b.txt"
    a.write_text(TWO, encoding="utf-8")
    b.write_text(B_TEXT, encoding="utf-8")
    out_folder = work / "sortie"
    out_folder.mkdir()
    return folder, a, b, out_folder


class TestBatch:
    """``gdpr-pseudo batch`` and the paths without review."""

    def _batch(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        undo: Undo,
        *,
        workers: int,
        locked: bool,
    ) -> None:
        folder, a, b, out_folder = _batch_folders(work)
        a_out = out_folder / "a_pseudonymized.txt"
        if locked:
            a_out.write_text(EARLIER, encoding="utf-8")
            fixed = _held_open(a_out, undo)
        else:
            fixed = _read_only(a_out, undo)
        run1 = _cli(
            _batch(db, folder, out_folder, workers), caplog, workers_2=workers == 2
        )
        if workers == 2:
            _pre("Using 2 worker processes" in run1.shown, "the parallel path ran")
        _pre(run1.exit_code == 1, f"run 1 exit code {run1.exit_code}")
        oracle = _writer_message(a_out, work)
        rows = _rows_of(db)
        audit = [_fields(op) for op in _operations(db)]
        b_written = (out_folder / "b_pseudonymized.txt").is_file()

        # Keys: b's only (Enter, Space); none in parallel mode
        assert run1.keys == (2 if workers == 1 else 0)
        assert rows == [(TV, PERSON)]
        assert _batch_errors(run1) == [f"a.txt: {oracle}"]
        assert audit == [_failure_row(a, oracle), _success_row(b, 1)]
        assert b_written

        fixed()
        run2 = _cli(
            _batch(db, folder, out_folder, workers), caplog, workers_2=workers == 2
        )
        _pre(run2.exit_code == 0, f"run 2 succeeded: {run2.shown!r}")
        assert _result_lines(run2, batch=True) == _batch_lines_of(3, 2, 1)

    def test_b_workers_1(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        self._batch(work, db, caplog, undo, workers=1, locked=False)

    @WINDOWS_LOCK
    def test_b_workers_1_locked(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        self._batch(work, db, caplog, undo, workers=1, locked=True)

    def test_b_workers_2(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        self._batch(work, db, caplog, undo, workers=2, locked=False)

    def test_n_without_review(self, work: Path, db: Path, undo: Undo) -> None:
        source = _text_source(work)
        output = work / "doc_out.txt"
        _read_only(output, undo)
        with ExitStack() as stack:
            _detector(stack)
            result = DocumentProcessor(
                db_path=str(db), passphrase=PASSPHRASE
            ).process_document(str(source), str(output), skip_validation=True)
        oracle = _writer_message(output, work)

        assert _rows_of(db) == []
        assert (result.success, result.error_message) == (False, oracle)

    def test_n_parallel_worker(self, work: Path, db: Path, undo: Undo) -> None:
        source = _text_source(work)
        output = work / "doc_out.txt"
        _read_only(output, undo)
        with ExitStack() as stack:
            _detector(stack)
            found = batch_module._process_single_document_worker(
                (str(source), str(output), str(db), PASSPHRASE, THEME, SPACY, None)
            )
        oracle = _writer_message(output, work)
        found.pop("processing_time", None)

        assert _rows_of(db) == []
        assert found == {
            "success": False,
            "file": str(source),
            "entities_detected": 0,
            "entities_new": 0,
            "entities_reused": 0,
            "error": oracle,
            "own_word_rows": 0,
        }


# ---------------------------------------------------------------------------
# TestLeak (3 marked)
# ---------------------------------------------------------------------------


class TestLeak:
    """``write_excel``'s message carries no cell text."""

    def test_l_csv_to_xlsx(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _csv_source(work, LEAK, "leak.csv")
        output = work / "tab_out.xlsx"
        run = _cli(_process(db, source, output), caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")
        operations = _operations(db)
        _pre(len(operations) == 1, "one audit row")
        audit = operations[0].error_message or ""
        status = _stats_status(db)
        as_json, as_csv = _export_rows(db)
        places = {
            "Error:": _error_line(run),
            "JSON": " ".join(run.json_errors),
            "audit": audit,
            "stats": status,
            "export JSON": " ".join(str(row["error_message"]) for row in as_json),
            "export CSV": " ".join(row["error_message"] for row in as_csv),
        }

        for where, text in places.items():
            for word in LEAK_WORDS:
                assert word not in text, f"{word!r} in {where}"
        expected = _cleaned(f"Cannot write Excel file {output}: IllegalCharacterError")
        assert audit == expected
        assert _error_line(run) == f"Error: {expected}"
        assert run.json_errors == [expected, expected]
        # Known limitations 3: the run is still reviewed and its names saved
        assert _rows_of(db) == [(VM, PERSON), (ZQ, PERSON)]

    def test_l_writer_cell(self, work: Path) -> None:
        output = work / "tab_out.xlsx"
        with pytest.raises(FileProcessingError) as raised:
            tabular_writer.write_excel(_one_cell(LEAK_CELL), str(output))

        assert str(raised.value) == (
            f"Cannot write Excel file {output}: IllegalCharacterError"
        )

    def test_l_writer_any(self, work: Path) -> None:
        output = work / "tab_out.xlsx"
        refused = ValueError("vu par Quillane hier")
        with patch.object(openpyxl.Workbook, "save", side_effect=refused):
            with pytest.raises(FileProcessingError) as raised:
                tabular_writer.write_excel(_one_cell(), str(output))

        assert str(raised.value) == f"Cannot write Excel file {output}: ValueError"


# ---------------------------------------------------------------------------
# TestCheckHelper (4 marked)
# ---------------------------------------------------------------------------


def _check(path: Path) -> None:
    """``file_handler.check_writable(path)``; its presence is asserted first
    (the AssertionError before the fix)."""
    assert hasattr(file_handler, "check_writable"), "no file_handler.check_writable"
    getattr(file_handler, "check_writable")(str(path))


class TestCheckHelper:
    """The check itself: it changes no existing file and leaves nothing."""

    def test_h_existing(self, work: Path) -> None:
        output = work / "doc_out.txt"
        output.write_text(EARLIER, encoding="utf-8")
        before, listing = _signature(output), _listing(work)

        _check(output)

        assert _signature(output) == before
        assert _listing(work) == listing

    def test_h_new(self, work: Path) -> None:
        listing = _listing(work)

        _check(work / "doc_out.txt")

        assert _listing(work) == listing

    def test_h_new_folders(self, work: Path) -> None:
        listing = _listing(work)

        _check(work / "nouveau" / "sous" / "doc_out.txt")

        assert _listing(work) == listing

    @WINDOWS_LOCK
    def test_h_locked(self, work: Path, undo: Undo) -> None:
        output = work / "doc_out.txt"
        output.write_text(EARLIER, encoding="utf-8")
        before = _signature(output)
        _held_open(output, undo)

        with pytest.raises(FileProcessingError) as raised:
            _check(output)

        assert str(raised.value) == f"Permission denied: {output}"
        assert _signature(output) == before


# ---------------------------------------------------------------------------
# TestControls (16; pass before and after the fix)
# ---------------------------------------------------------------------------


def _written_two(db: Path) -> str:
    return (
        f"Le contrat a été signé par {_pseudonym(db, ZQ)} " f"et {_pseudonym(db, VM)}."
    )


def _written_rows(db: Path) -> list[list[str]]:
    return [
        ["Nom", "Note"],
        [_pseudonym(db, ZQ), "a signé le contrat"],
        [_pseudonym(db, VM), "a refusé"],
    ]


class TestControls:
    """What the fix does not change."""

    def _ok_process(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        output: Path,
        on_first: Callable[[], Any] | None = None,
    ) -> Run:
        """A successful ``process`` of TWO: every channel as today."""
        source = _text_source(work)
        run = _cli(_process(db, source, output), caplog, on_first=on_first)
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")

        assert run.keys == 3
        assert _result_lines(run) == _lines_of(2, 2, 0)
        assert _processing(run) == [_processing_line(2)]
        assert _rows_of(db) == [(VM, PERSON), (ZQ, PERSON)]
        assert output.read_text(encoding="utf-8") == _written_two(db)
        assert [_fields(op) for op in _operations(db)] == [_success_row(source, 2)]
        assert _stats(db) == 2
        assert _export(db) == ([2], ["2"])
        return run

    def test_c_process(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._ok_process(work, db, caplog, work / "doc_out.txt")

    def test_c_existing_output(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        output = work / "doc_out.txt"
        output.write_text(EARLIER, encoding="utf-8")
        before = _signature(output)

        run = self._ok_process(
            work, db, caplog, output, on_first=lambda: _signature(output)
        )

        # While the review waits, the earlier output is as it was
        assert run.first == before

    def test_c_new_folders(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        output = work / "nouveau" / "sous" / "doc_out.txt"

        run = self._ok_process(
            work, db, caplog, output, on_first=lambda: (work / "nouveau").exists()
        )

        # While the review waits, no folder is there
        assert run.first is False

    def test_c_quit(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _text_source(work)
        output = work / "nouveau" / "sous" / "doc_out.txt"
        listing = _listing(work)

        run = _cli(_process(db, source, output), caplog, keys=[ENTER, QUIT])

        assert run.exit_code == 0
        assert "Processing cancelled by user" in _lines(run.shown)
        assert _mappings(db) == []
        assert _operations(db) == []
        assert _listing(work) == listing

    def _ok_tabular(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, output: Path
    ) -> None:
        source = _csv_source(work)
        run = _cli(_process(db, source, output), caplog)
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")

        assert run.keys == 3
        assert _result_lines(run) == _lines_of(2, 2, 0)
        assert _processing(run) == [_processing_line(2)]
        assert _rows_of(db) == [(VM, PERSON), (ZQ, PERSON)]
        assert [_fields(op) for op in _operations(db)] == [_success_row(source, 2)]
        assert _stats(db) == 2
        assert _export(db) == ([2], ["2"])

    def test_c_csv(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        output = work / "tab_out.csv"
        self._ok_tabular(work, db, caplog, output)
        with open(output, encoding="utf-8", newline="") as handle:
            assert list(csv.reader(handle)) == _written_rows(db)

    def test_c_xlsx(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        output = work / "tab_out.xlsx"
        self._ok_tabular(work, db, caplog, output)
        workbook = openpyxl.load_workbook(output)
        try:
            cells = [
                [str(cell) for cell in row]
                for sheet in workbook.worksheets
                for row in sheet.iter_rows(values_only=True)
            ]
        finally:
            workbook.close()
        assert cells == _written_rows(db)

    def test_c_csv_txt(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        output = work / "tab_out.txt"
        self._ok_tabular(work, db, caplog, output)
        assert output.read_text(encoding="utf-8") == "\n".join(
            "\t".join(row) for row in _written_rows(db)
        )

    def _ok_batch(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, workers: int
    ) -> None:
        folder, a, b, out_folder = _batch_folders(work)
        run = _cli(
            _batch(db, folder, out_folder, workers), caplog, workers_2=workers == 2
        )
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")
        if workers == 2:
            _pre("Using 2 worker processes" in run.shown, "the parallel path ran")

        assert run.keys == (3 + 2 if workers == 1 else 0)
        assert _result_lines(run, batch=True) == _batch_lines_of(3, 3, 0)
        assert _processing(run) == (
            [_processing_line(2), _processing_line(1)] if workers == 1 else []
        )
        assert _rows_of(db) == [(TV, PERSON), (VM, PERSON), (ZQ, PERSON)]
        assert (out_folder / "a_pseudonymized.txt").read_text(
            encoding="utf-8"
        ) == _written_two(db)
        assert (out_folder / "b_pseudonymized.txt").read_text(encoding="utf-8") == (
            f"Le rapport de {_pseudonym(db, TV)} est arrivé hier."
        )
        audit = sorted(
            (_fields(op) for op in _operations(db)),
            key=lambda row: row["files_processed"],
        )
        assert audit == [_success_row(a, 2), _success_row(b, 1)]
        # a then b (the in-process pool keeps the order): b's row is the last
        assert _stats(db) == 1
        assert _export(db) == ([1, 2], ["1", "2"])

    def test_c_batch(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._ok_batch(work, db, caplog, 1)

    def test_c_batch_workers_2(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        self._ok_batch(work, db, caplog, 2)

    def test_c_without_review(self, work: Path, db: Path) -> None:
        source = _text_source(work)
        output = work / "doc_out.txt"
        with ExitStack() as stack:
            _detector(stack)
            result = DocumentProcessor(
                db_path=str(db), passphrase=PASSPHRASE
            ).process_document(str(source), str(output), skip_validation=True)

        assert result.success is True
        assert (
            result.entities_detected,
            result.entities_new,
            result.entities_reused,
        ) == (2, 2, 0)
        assert output.read_text(encoding="utf-8") == _written_two(db)

    def test_c_fail_after(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # The writer refuses after the check (Known limitations 2): as today
        source = _text_source(work)
        refused = patch.object(
            processor_module, "write_file", side_effect=OSError("test refusal")
        )
        run = _cli(_process(db, source, work / "doc_out.txt"), caplog, extra=[refused])

        assert run.exit_code == 1
        assert _rows_of(db) == [(VM, PERSON), (ZQ, PERSON)]
        assert [_fields(op) for op in _operations(db)] == [
            _failure_row(source, "OSError: test refusal")
        ]

    def test_c_row_model(self, work: Path, db: Path) -> None:
        # The model loads at the first detection: a check after it keeps the
        # failure row's model version (Context 4)
        source = _text_source(work)
        folder = work / "resultats"
        folder.mkdir()
        detector = _LoadingDetector()
        with ExitStack() as stack:
            _detector(stack, detector)
            result = DocumentProcessor(
                db_path=str(db), passphrase=PASSPHRASE
            ).process_document(str(source), str(folder), skip_validation=True)
        _pre(result.success is False, "the write to a folder failed")
        operations = _operations(db)
        _pre(len(operations) == 1, "one audit row")

        assert operations[0].model_version == "fr_core_news_lg-3.8.0"

    @WINDOWS_STREAM
    def test_c_colon(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # Known limitations 4: a named stream of a 0-byte « doc_out »
        source = _text_source(work)
        run = _cli(_process(db, source, work / "doc_out:v2.txt"), caplog)

        assert run.exit_code == 0
        assert "✓ Processing Successful" in _lines(run.shown)
        assert (work / "doc_out").is_file()
        assert (work / "doc_out").stat().st_size == 0

    def test_c_writer_oserror(self, work: Path) -> None:
        output = work / "tab_out.xlsx"
        refused = PermissionError(13, "Permission denied", str(output))
        with patch.object(openpyxl.Workbook, "save", side_effect=refused):
            with pytest.raises(FileProcessingError) as raised:
                tabular_writer.write_excel(_one_cell(), str(output))

        # An OSError keeps today's text, the file name as Python gives it
        assert str(raised.value) == f"Cannot write Excel file {output}: {refused}"

    def test_c_writer_sheet(self, work: Path) -> None:
        output = work / "tab_out.xlsx"
        with pytest.raises(FileProcessingError) as raised:
            tabular_writer.write_excel(_one_cell(sheet="Quillane?"), str(output))

        assert "Quillane" not in str(raised.value)

    def test_c_xlsx_input(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # An .xlsx input whose XML holds U+0001 itself fails at the read,
        # with a message that holds no cell text (Context 7)
        seed = work / "seed.xlsx"
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        _pre(sheet is not None, "a workbook with a sheet")
        sheet.append(["Nom", "Note"])
        sheet.append([ZQ, "vu par Quillane CTLX hier"])
        workbook.save(seed)
        source = work / "tab.xlsx"
        with zipfile.ZipFile(seed) as old, zipfile.ZipFile(source, "w") as new:
            for item in old.infolist():
                new.writestr(item, old.read(item.filename).replace(b"CTLX", b"\x01"))
        seed.unlink()

        run = _cli(_process(db, source), caplog)
        operations = _operations(db)
        _pre(len(operations) == 1, "one audit row")

        assert run.exit_code == 1
        assert "Quillane" not in _error_line(run)
        assert "Quillane" not in (operations[0].error_message or "")


class _ModelInfo:
    """``spacy_detector.get_model_info``: « not_loaded » until the first
    detection (``nlp/spacy_detector.py:215-226``)."""

    def __init__(self) -> None:
        self.loaded = False

    def get_model_info(self) -> dict[str, str]:
        if not self.loaded:
            return {"name": "not_loaded", "version": "unknown", "language": "fr"}
        return {"name": "core_news_lg", "version": "3.8.0", "language": "fr"}


class _LoadingDetector(FakeDetector):
    """The stand-in detector whose model loads at its first detection."""

    def __init__(self) -> None:
        self.spacy_detector = _ModelInfo()

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        self.spacy_detector.loaded = True
        return super().detect_entities(text)


# ---------------------------------------------------------------------------
# TestErrorLines (13 marked) and TestErrorLineControls (1): every error line
# printed through Rich markup shows its message whole (orchestrator,
# 2026-12-13). Rich reads a bracket that opens with a lowercase letter as a
# style tag and drops it (« [excel] », « [nouveau] »), and eats a backslash
# before « [ »; « [1] » and « [Errno 13] » are shown whole today.
# ---------------------------------------------------------------------------

# A data word in brackets, as a tag would be read
TAG = "[nouveau]"
# The text a patched call raises, for the sites no real route reaches
RAISED = f"test {TAG}"


def _shown_line(run: Run, start: str) -> str:
    """The one line of the screen that starts with ``start``."""
    found = [line for line in _lines(run.shown) if line.startswith(start)]
    _pre(len(found) == 1, f"one line starts with {start!r}: {run.shown!r}")
    return found[0]


def _no_openpyxl_run(
    work: Path, db: Path, caplog: pytest.LogCaptureFixture
) -> tuple[Run, str]:
    """``process`` of a ``.csv`` to ``.xlsx`` with openpyxl not installed;
    the run and today's message (the writer's, cleaned)."""
    source = _csv_source(work)
    output = work / "tab_out.xlsx"
    with patch.object(tabular_writer, "HAS_OPENPYXL", False):
        run = _cli(_process(db, source, output), caplog)
        oracle = _writer_message(output, work, tabular=True)
    _pre(run.exit_code == 1, f"exit code {run.exit_code}")
    _pre("[excel]" in oracle, f"the message holds the extra's name: {oracle!r}")
    return run, oracle


def _config_error(path: Path) -> str:
    """Today's text of the config error ``load_config`` raises for ``path``."""
    try:
        load_config(config_path=path)
    except (ConfigValidationError, PassphraseInConfigError) as error:
        return str(error)
    pytest.fail(f"PRE: {path.name} is refused")


class TestErrorLines:
    """Each error line shows the whole text: the install hint's « [excel] »,
    a path or a value holding brackets."""

    def test_e_process_excel(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # process.py « Error: {result.error_message} »
        run, oracle = _no_openpyxl_run(work, db, caplog)

        assert _error_line(run) == f"Error: {oracle}"

    def test_e_process_path(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # A folder named « [nouveau] » as -o: a path the user typed
        source = _text_source(work)
        folder = work / TAG
        folder.mkdir()
        run = _cli(_process(db, source, folder), caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")
        oracle = _writer_message(folder, work)

        assert _error_line(run) == f"Error: {oracle}"

    def test_e_stats_excel(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # stats.py « Failed: {error_message} »
        _, oracle = _no_openpyxl_run(work, db, caplog)

        assert _stats_status(db) == f"Failed: {oracle}"

    def test_e_batch_path(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture, undo: Undo
    ) -> None:
        # batch.py « • {error} », the output folder named « [nouveau] »
        folder = work / "docs"
        folder.mkdir()
        (folder / "a.txt").write_text(TWO, encoding="utf-8")
        out_folder = work / TAG
        out_folder.mkdir()
        a_out = out_folder / "a_pseudonymized.txt"
        _read_only(a_out, undo)
        run = _cli(_batch(db, folder, out_folder, 1), caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")
        oracle = _writer_message(a_out, work)

        assert _batch_errors(run) == [f"a.txt: {oracle}"]

    def test_e_format_message(self, db: Path, caplog: pytest.LogCaptureFixture) -> None:
        # formatters.py format_error_message (every command's error box)
        run = _cli(
            ["export", str(db.parent / "audit.json"), "--db", str(db), "--from", TAG],
            caplog,
        )
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Cannot parse") == f"Cannot parse --from date: {TAG}"

    def test_e_config_missing(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # main.py « Error: Config file not found: {config} »
        missing = tmp_path / f"{TAG}.yaml"
        run = _cli(["--config", str(missing), "stats", "--db", str(db)], caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Error:") == f"Error: Config file not found: {missing}"

    def test_e_config_security(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # main.py « Security Error: {e} », the config file in « [nouveau] »
        folder = tmp_path / TAG
        folder.mkdir()
        config = folder / "config.yaml"
        config.write_text("database:\n  passphrase: test\n", encoding="utf-8")
        expected = _config_error(config)
        run = _cli(["--config", str(config), "stats", "--db", str(db)], caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Security Error:") == f"Security Error: {expected}"

    def test_e_config_error(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # main.py « Config Error: {e} », a theme the user typed
        config = tmp_path / "config.yaml"
        config.write_text(f'pseudonymization:\n  theme: "{TAG}"\n', encoding="utf-8")
        expected = _config_error(config)
        run = _cli(["--config", str(config), "stats", "--db", str(db)], caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Config Error:") == f"Config Error: {expected}"

    def test_e_process_init_error(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # process.py « Error: {e} » when the processor cannot start (no real
        # route carries brackets: its call is made to raise them)
        source = _text_source(work)
        refused = patch.object(
            DocumentProcessor, "__init__", side_effect=ValueError(RAISED)
        )
        run = _cli(_process(db, source, work / "doc_out.txt"), caplog, extra=[refused])
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Error:") == f"Error: {RAISED}"

    def test_e_batch_init_error(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # batch.py « Error: {e} » when the processor cannot start
        folder, _, _, out_folder = _batch_folders(work)
        refused = patch.object(
            DocumentProcessor, "__init__", side_effect=ValueError(RAISED)
        )
        run = _cli(_batch(db, folder, out_folder, 1), caplog, extra=[refused])
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Error:") == f"Error: {RAISED}"

    def test_e_init_error(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # init.py « Database initialization failed: {e} »
        refused = patch.object(
            init_module, "init_database", side_effect=ValueError(RAISED)
        )
        run = _cli(["init", "--db", str(tmp_path / "new.db")], caplog, extra=[refused])
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Database initialization failed:") == (
            f"Database initialization failed: {RAISED}"
        )

    def test_e_ensure_database_error(
        self, work: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # validators.py ensure_database « Database initialization failed: {e} »
        # (process on a database that does not exist yet)
        source = _text_source(work)
        refused = patch.object(
            validators_module, "init_database", side_effect=ValueError(RAISED)
        )
        run = _cli(
            _process(work.parent / "new.db", source, work / "doc_out.txt"),
            caplog,
            extra=[refused],
        )
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Database initialization failed:") == (
            f"Database initialization failed: {RAISED}"
        )

    def test_e_config_write_error(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # config_show.py « Error: Failed to write config file: {e} »
        refused = patch.object(Path, "write_text", side_effect=OSError(RAISED))
        run = _cli(["config", "--init"], caplog, extra=[refused])
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")
        _pre(not (tmp_path / ".gdpr-pseudo.yaml").exists(), "nothing written")

        assert _shown_line(run, "Error:") == (
            f"Error: Failed to write config file: {RAISED}"
        )


def _ansi_console() -> tuple[Console, io.StringIO]:
    stream = io.StringIO()
    console = Console(
        file=stream, force_terminal=True, color_system="standard", width=400
    )
    return console, stream


class TestErrorLineControls:
    """The error lines keep their styling: only the message is shown as
    text, the labels stay bold or red (today as after the fix)."""

    def test_c_error_styling(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        source = _text_source(work)
        folder = work / "resultats"
        folder.mkdir()
        shown: dict[str, io.StringIO] = {}
        consoles = []
        for name, module in (
            ("process", process_module),
            ("stats", stats_module),
            ("formatters", formatters_module),
        ):
            console, shown[name] = _ansi_console()
            consoles.append(patch.object(module, "console", new=console))
        with ExitStack() as stack:
            for item in consoles:
                stack.enter_context(item)
            failed = _cli(_process(db, source, folder), caplog)
            CliRunner().invoke(app, ["stats", "--db", str(db)], env=ENV)
            CliRunner().invoke(
                app,
                ["export", str(db.parent / "audit.json"), "--db", str(db)]
                + ["--from", "x"],
                env=ENV,
            )
        _pre(failed.exit_code == 1, f"exit code {failed.exit_code}")

        # « [bold]Error:[/bold] », « [red]Failed: …[/red] », « [bold red]X
        # Error: …[/bold red] » and « [red]{message}[/red] »
        assert (
            "\x1b[1mError:\x1b[0m FileProcessingError: " in shown["process"].getvalue()
        )
        assert "\x1b[31mFailed: FileProcessingError: " in shown["stats"].getvalue()
        assert "\x1b[1;31mX Error: Invalid Date Format\x1b[0m" in (
            shown["formatters"].getvalue()
        )
        assert "\x1b[31mCannot parse --from date: x\x1b[0m" in (
            shown["formatters"].getvalue()
        )
        for text in shown.values():
            assert "[bold]" not in text.getvalue()
            assert "[red]" not in text.getvalue()


# ---------------------------------------------------------------------------
# QA's gate of 2026-12-13 (orchestrator's decisions): format_styled_error's
# detail lines (ELINE-211-01), a text that ends with a backslash
# (ELINE-211-02), the lines byte for byte as before when they hold no markup,
# and the four wrong fixes QA's mutants QM1 to QM4 planted (TEST-211-01).
# ---------------------------------------------------------------------------

# A text that ends with a backslash: rich.markup.escape adds one to it
TRAIL = "test D:\\"
# A text with no markup, holding what the console's highlighter colours: a
# number, a quoted text, an « [Errno N] » and a path
PLAIN = "test 13 '[REDACTED]' [Errno 13] C:\\dossier\\doc_out.txt"


@dataclasses.dataclass(frozen=True)
class Site:
    """An error line: the module whose console prints it, the start of the
    line as shown, the line as the code before Story 21.1 printed it (its
    template), and the run that makes it print ``text``."""

    module: Any
    label: str
    template: Callable[[str], str]
    run: Callable[[Path, Path, pytest.LogCaptureFixture, str], str]
    # a table cell (stats): its bytes are the cell's, not a printed line's
    cell: bool = False


def _failed(text: str) -> ProcessingResult:
    """A failed result carrying ``text`` as its message."""
    return ProcessingResult(
        success=False,
        input_file="a.txt",
        output_file="a_out.txt",
        entities_detected=0,
        entities_new=0,
        entities_reused=0,
        processing_time_seconds=0.0,
        error_message=text,
    )


def _run_process_init(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    source = _text_source(tmp)
    raised = patch.object(DocumentProcessor, "__init__", side_effect=ValueError(text))
    _cli(_process(db, source, tmp / "doc_out.txt"), caplog, extra=[raised])
    return text


def _run_process_result(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    source = _text_source(tmp)
    failed = patch.object(
        DocumentProcessor, "process_document", return_value=_failed(text)
    )
    _cli(_process(db, source, tmp / "doc_out.txt"), caplog, extra=[failed])
    return text


def _run_batch_init(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    folder, _, _, out_folder = _batch_folders(tmp)
    raised = patch.object(DocumentProcessor, "__init__", side_effect=ValueError(text))
    _cli(_batch(db, folder, out_folder, 1), caplog, extra=[raised])
    return text


def _run_batch_errors(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    folder = tmp / "docs"
    folder.mkdir()
    (folder / "a.txt").write_text(TWO, encoding="utf-8")
    failed = patch.object(
        DocumentProcessor, "process_document", return_value=_failed(text)
    )
    _cli(_batch(db, folder, tmp / "sortie", 1), caplog, extra=[failed])
    return f"a.txt: {text}"


def _run_stats(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    with open_database(str(db), PASSPHRASE) as session:
        AuditRepository(session.session).log_operation(
            Operation(
                operation_type="PROCESS",
                files_processed=["a.txt"],
                model_name=MODEL_NAME,
                model_version=MODEL_VERSION,
                theme_selected=THEME,
                entity_count=0,
                processing_time_seconds=0.0,
                success=False,
                error_message=text,
            )
        )
    CliRunner().invoke(app, ["stats", "--db", str(db)], env=ENV)
    return f"Failed: {text}"


def _run_format_message(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    _cli(
        ["export", str(db.parent / "audit.json"), "--db", str(db), "--from", text],
        caplog,
    )
    return f"Cannot parse --from date: {text}"


def _run_styled(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    # Called directly: its detail text comes from its callers (a path, an
    # exception), none of which can end with a backslash on Windows
    formatters_module.format_styled_error(ErrorCode.DATABASE_NOT_FOUND, text)
    return text


def _run_styled_unknown(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    # The branch of a code missing from the catalog: no real route reaches it
    with patch.dict(formatters_module.ERROR_CATALOG, clear=True):
        formatters_module.format_styled_error(ErrorCode.DATABASE_NOT_FOUND, text)
    return text


def _run_config_missing(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    # The path the user typed: for TRAIL, a path that ends with a backslash
    # (a drive root with no drive on Windows, a file name ending with « \ »
    # elsewhere); otherwise a missing file named after PLAIN's words
    if text != TRAIL:
        missing = str(tmp / "test 13 doc_out.yaml")
    elif sys.platform == "win32":
        missing = f"{_free_drive()}:\\"
    else:
        missing = str(tmp / "test D:\\")
    _cli(["--config", missing, "stats", "--db", str(db)], caplog)
    return missing


def _run_config(error: type[Exception]) -> Callable[..., str]:
    def run(tmp: Path, db: Path, caplog: Any, text: str) -> str:
        config = tmp / "config.yaml"
        config.write_text("pseudonymization:\n  theme: neutral\n", encoding="utf-8")
        raised = patch.object(main_module, "load_config", side_effect=error(text))
        _cli(
            ["--config", str(config), "stats", "--db", str(db)], caplog, extra=[raised]
        )
        return text

    return run


def _run_init(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    raised = patch.object(init_module, "init_database", side_effect=ValueError(text))
    _cli(["init", "--db", str(tmp / "new.db")], caplog, extra=[raised])
    return text


def _run_ensure_database(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    source = _text_source(tmp)
    raised = patch.object(
        validators_module, "init_database", side_effect=ValueError(text)
    )
    _cli(
        _process(tmp.parent / "new.db", source, tmp / "doc_out.txt"),
        caplog,
        extra=[raised],
    )
    return text


def _run_config_write(tmp: Path, db: Path, caplog: Any, text: str) -> str:
    raised = patch.object(Path, "write_text", side_effect=OSError(text))
    _cli(["config", "--init"], caplog, extra=[raised])
    return text


SITES: dict[str, Site] = {
    # cli/commands/process.py:188
    "process-init": Site(
        process_module,
        "Error:",
        lambda t: f"\n[bold red]Error:[/bold red] {t}",
        _run_process_init,
    ),
    # cli/commands/process.py:248
    "process-result": Site(
        process_module,
        "Error:",
        lambda t: f"[bold]Error:[/bold] {t}\n",
        _run_process_result,
    ),
    # cli/commands/batch.py:536
    "batch-init": Site(
        batch_module,
        "Error:",
        lambda t: f"\n[bold red]Error:[/bold red] {t}",
        _run_batch_init,
    ),
    # cli/commands/batch.py:820
    "batch-errors": Site(
        batch_module, "• a.txt:", lambda t: f"  • {t}", _run_batch_errors
    ),
    # cli/commands/stats.py:183 (a table cell)
    "stats": Site(
        stats_module,
        "Status",
        lambda t: f"Status [red]{t}[/red]",
        _run_stats,
        cell=True,
    ),
    # cli/formatters.py:199 (format_error_message)
    "format-message": Site(
        formatters_module,
        "Cannot parse",
        lambda t: f"[red]{t}[/red]",
        _run_format_message,
    ),
    # cli/formatters.py:263 (format_styled_error)
    "styled": Site(formatters_module, "test", lambda t: f"[red]{t}[/red]", _run_styled),
    # cli/formatters.py:255 (format_styled_error, a code not in the catalog)
    "styled-unknown": Site(
        formatters_module, "test", lambda t: f"[red]{t}[/red]", _run_styled_unknown
    ),
    # cli/main.py:139
    "config-missing": Site(
        main_module,
        "Error:",
        lambda t: f"[bold red]Error:[/bold red] Config file not found: {t}",
        _run_config_missing,
    ),
    # cli/main.py:147
    "config-security": Site(
        main_module,
        "Security Error:",
        lambda t: f"[bold red]Security Error:[/bold red] {t}",
        _run_config(PassphraseInConfigError),
    ),
    # cli/main.py:150
    "config-error": Site(
        main_module,
        "Config Error:",
        lambda t: f"[bold red]Config Error:[/bold red] {t}",
        _run_config(ConfigValidationError),
    ),
    # cli/commands/init.py:116
    "init": Site(
        init_module,
        "Database initialization failed:",
        lambda t: f"\n[bold red]Database initialization failed:[/bold red] {t}",
        _run_init,
    ),
    # cli/validators.py:344 (ensure_database prints through process's console)
    "ensure-database": Site(
        process_module,
        "Database initialization failed:",
        lambda t: f"[bold red]Database initialization failed:[/bold red] {t}",
        _run_ensure_database,
    ),
    # cli/commands/config_show.py:196
    "config-write": Site(
        config_show_module,
        "Error:",
        lambda t: f"[bold red]Error:[/bold red] Failed to write config file: {t}",
        _run_config_write,
    ),
}


def _site_output(
    site: Site, tmp_path: Path, db: Path, caplog: Any, text: str
) -> tuple[str, str]:
    """What the site's console printed (with its ANSI codes) and the text
    the site was given (the path, for config-missing)."""
    work = tmp_path / "site"
    work.mkdir()
    console, stream = _ansi_console()
    with patch.object(site.module, "console", new=console):
        shown = site.run(work, db, caplog, text)
    return stream.getvalue(), shown


def _plain_line(output: str, label: str) -> str:
    """The one line of a console's output that starts with ``label``."""
    found = [line for line in _lines(_ANSI.sub("", output)) if line.startswith(label)]
    _pre(len(found) == 1, f"one line starts with {label!r}: {output!r}")
    return found[0]


def _template_bytes(template: str) -> str:
    """The template printed by a console like the site's (the code before)."""
    console, stream = _ansi_console()
    console.print(template)
    return stream.getvalue()


def _expected_line(site: Site, shown: str) -> str:
    """The line the site shows for ``shown`` when only its label is markup:
    the template's markup rendered, the text put in as it is."""
    marker = "\x00"
    plain = Text.from_markup(site.template(marker)).plain.replace(marker, shown)
    found = [line for line in _lines(plain) if line]
    _pre(len(found) == 1, f"one line in the template: {plain!r}")
    return found[0]


class TestTrailingBackslash:
    """A text that ends with a backslash is shown with one backslash, as
    before Story 21.1 (ELINE-211-02); stats and format_error_message, where
    a closing tag follows the text, show it right already."""

    @pytest.mark.parametrize(
        "name",
        list(SITES),
    )
    def test_trailing_backslash(
        self, name: str, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        site = SITES[name]
        output, shown = _site_output(site, tmp_path, db, caplog, TRAIL)
        line = _plain_line(output, site.label)

        assert line == _expected_line(site, shown)


class TestErrorLineBytes:
    """Each error line holding no markup prints the same bytes as before
    Story 21.1, colours of the console's highlighter included (a number, a
    quoted text, « [Errno N] », a path): only the reading of markup in the
    text changes. Passes before and after the fix."""

    @pytest.mark.parametrize("name", list(SITES))
    def test_same_bytes(
        self, name: str, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        site = SITES[name]
        output, shown = _site_output(site, tmp_path, db, caplog, PLAIN)
        _pre(shown in _ANSI.sub("", output), f"the text was printed: {output!r}")

        if site.cell:
            # The table prints its cells without highlighting
            assert f"\x1b[31m{shown}\x1b[0m" in output
        else:
            assert _template_bytes(site.template(shown)) in output


class TestStyledErrorLines:
    """format_styled_error's detail line shows its text whole
    (ELINE-211-01): real commands, and the branch of an unknown code."""

    def test_e_styled_destroy(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # destroy-table on a database in a folder named « [nouveau] »
        missing = tmp_path / TAG / "map.db"
        run = _cli(["destroy-table", "--db", str(missing), "--force"], caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")

        assert _shown_line(run, "Database file not found:") == (
            f"Database file not found: {missing.absolute()}"
        )

    def test_e_styled_config_set(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # config set with a value the user typed
        _, validator = config_show_module.CONFIG_KEY_VALIDATORS["batch.workers"]
        try:
            validator(TAG)
        except (ValueError, TypeError) as error:
            expected = f"Invalid value for batch.workers: {error}"
        else:
            pytest.fail(f"PRE: {TAG!r} is refused as batch.workers")
        run = _cli(["config", "set", "batch.workers", TAG], caplog)
        _pre(run.exit_code == 1, f"exit code {run.exit_code}")
        _pre(not (tmp_path / ".gdpr-pseudo.yaml").exists(), "nothing written")

        assert _shown_line(run, "Invalid value") == expected

    def test_e_styled_unknown(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # The branch of a code missing from the catalog (no real route)
        output, shown = _site_output(
            SITES["styled-unknown"], tmp_path, db, caplog, RAISED
        )

        assert _plain_line(output, "test") == shown


class TestQaControls:
    """The wrong fixes QA's mutants QM1 and QM2 planted fail here (the
    desktop's QM3 and QM4 are in the desktop file)."""

    def test_c_csv_no_openpyxl(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # QM1: a plain install (no openpyxl) still writes a .csv to .csv
        source = _csv_source(work)
        output = work / "tab_out.csv"
        with patch.object(tabular_writer, "HAS_OPENPYXL", False):
            run = _cli(_process(db, source, output), caplog)

        assert run.exit_code == 0
        assert _result_lines(run) == _lines_of(2, 2, 0)
        with open(output, encoding="utf-8", newline="") as handle:
            assert list(csv.reader(handle)) == _written_rows(db)

    def test_c_row_model_tabular(self, work: Path, db: Path) -> None:
        # QM2: the tabular check after detection, so the failure row names
        # the model (as C-row-model for a text document)
        source = _csv_source(work)
        folder = work / "dossier.csv"
        folder.mkdir()
        detector = _LoadingDetector()
        with ExitStack() as stack:
            _detector(stack, detector)
            result = DocumentProcessor(
                db_path=str(db), passphrase=PASSPHRASE
            ).process_document(str(source), str(folder), skip_validation=True)
        _pre(result.success is False, "the write to a folder failed")
        operations = _operations(db)
        _pre(len(operations) == 1, "one audit row")

        assert operations[0].model_version == "fr_core_news_lg-3.8.0"


# ---------------------------------------------------------------------------
# Codex review 1 of 446cd38 (orchestrator, 2026-12-13): an output that is a
# symbolic link (P2), an output that may be written but not read (P3)
# ---------------------------------------------------------------------------


def _stat_signature(path: Path) -> tuple[int, int]:
    """An existing file's size and modification time (ns), read without
    opening it."""
    status = path.stat()
    return (status.st_size, status.st_mtime_ns)


def _write_only(path: Path, undo: Undo) -> None:
    """An earlier output that may be written but not read: on Windows a deny
    ACL on reading its data (``icacls /deny <user>:(RD)``), elsewhere
    ``chmod 200``."""
    path.write_text(EARLIER, encoding="utf-8")
    if sys.platform == "win32":
        user = os.environ.get("USERNAME", "")
        _pre(bool(user), "USERNAME is set")
        subprocess.run(
            ["icacls", str(path), "/deny", f"{user}:(RD)"],
            check=True,
            capture_output=True,
        )
        undo.add(
            lambda: subprocess.run(
                ["icacls", str(path), "/remove:d", user],
                check=True,
                capture_output=True,
            )
        )
    else:
        _not_root("a file of mode 200")
        os.chmod(path, 0o200)
        undo.add(lambda: os.chmod(path, 0o600))
    try:
        path.read_bytes()
    except PermissionError:
        return
    pytest.fail(f"PRE: {path.name} cannot be read")


class TestCodexReview1:
    """The check accepts what the writer accepts: a symbolic link to an
    output still to be made (the writer's open(…, "w") follows it), and an
    existing output that may be written but not read."""

    @POSIX_LINK
    def test_h_dangling_link(self, work: Path) -> None:
        link = work / "out.txt"
        os.symlink("result.txt", link)
        listing = _listing(work)

        refused = None
        try:
            _check(link)
        except FileProcessingError as error:
            refused = str(error)

        assert refused is None
        assert _listing(work) == listing
        assert (link.is_symlink(), os.readlink(link)) == (True, "result.txt")

    @POSIX_LINK
    def test_p_dangling_link(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # ln -s result.txt out.txt; gdpr-pseudo process doc.txt -o out.txt
        source = _text_source(work)
        link = work / "out.txt"
        os.symlink("result.txt", link)

        run = _cli(_process(db, source, link), caplog)

        assert run.exit_code == 0
        assert (link.is_symlink(), os.readlink(link)) == (True, "result.txt")
        assert (work / "result.txt").read_text(encoding="utf-8") == _written_two(db)

    @POSIX_LINK
    def test_h_link_to_existing(self, work: Path) -> None:
        target = work / "result.txt"
        target.write_text(EARLIER, encoding="utf-8")
        link = work / "out.txt"
        os.symlink("result.txt", link)
        before, listing = _signature(target), _listing(work)

        _check(link)

        assert _signature(target) == before
        assert _listing(work) == listing
        assert (link.is_symlink(), os.readlink(link)) == (True, "result.txt")

    def test_h_write_only(self, work: Path, undo: Undo) -> None:
        output = work / "doc_out.txt"
        _write_only(output, undo)
        before, listing = _stat_signature(output), _listing(work)

        refused = None
        try:
            _check(output)
        except FileProcessingError as error:
            refused = str(error)

        assert refused is None
        assert _stat_signature(output) == before
        assert _listing(work) == listing


class TestCodexReview2:
    """A link to an existing file the writer may not write is refused before
    the review, as the file itself is (Codex review 2, P3: a check that
    returns for any link would pass every other link case)."""

    @POSIX_LINK
    def test_p_link_to_read_only(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        undo: Undo,
    ) -> None:
        # ln -s result.txt out.txt, result.txt read-only; process -o out.txt
        source = _text_source(work)
        target = work / "result.txt"
        _read_only(target, undo)
        link = work / "out.txt"
        os.symlink("result.txt", link)
        before, listing = _signature(target), _listing(work)

        run = _cli(_process(db, source, link), caplog)
        listing_after = _listing(work)
        oracle = _writer_message(link, work)

        assert (run.keys, REVIEW in run.shown) == (0, False)
        assert _mappings(db) == []
        assert run.exit_code == 1
        assert _error_line(run) == f"Error: {oracle}"
        assert [_fields(op) for op in _operations(db)] == [_failure_row(source, oracle)]
        assert _signature(target) == before
        assert listing_after == listing
        assert (link.is_symlink(), os.readlink(link)) == (True, "result.txt")


class TestLinkThroughFolders:
    """A link whose target runs through a folder and back (« sub/../result.txt »)
    is checked as the writer opens it, through the link: refused when the
    folder is missing, as the writer's open fails there; accepted when it
    exists (Lionel, 2026-12-14, Codex review 2's P2)."""

    @POSIX_LINK
    def test_p_link_through_missing(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # ln -s missing/../result.txt out.txt, no « missing »; process -o out.txt
        source = _text_source(work)
        link = work / "out.txt"
        os.symlink("missing/../result.txt", link)
        listing = _listing(work)

        run = _cli(_process(db, source, link), caplog)
        listing_after = _listing(work)
        oracle = _writer_message(link, work)

        assert (run.keys, REVIEW in run.shown) == (0, False)
        assert _mappings(db) == []
        assert run.exit_code == 1
        assert _error_line(run) == f"Error: {oracle}"
        assert [_fields(op) for op in _operations(db)] == [_failure_row(source, oracle)]
        assert listing_after == listing
        assert (link.is_symlink(), os.readlink(link)) == (
            True,
            "missing/../result.txt",
        )

    @POSIX_LINK
    def test_h_link_through_folder(self, work: Path) -> None:
        # « sub » exists: the link resolves, and the check leaves nothing
        (work / "sub").mkdir()
        link = work / "out.txt"
        os.symlink("sub/../result.txt", link)
        listing = _listing(work)

        refused = None
        try:
            _check(link)
        except FileProcessingError as error:
            refused = str(error)

        assert refused is None
        assert _listing(work) == listing
        assert (link.is_symlink(), os.readlink(link)) == (True, "sub/../result.txt")

    @POSIX_LINK
    def test_p_link_through_folder(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # The same link written by process: result.txt holds the written text
        source = _text_source(work)
        (work / "sub").mkdir()
        link = work / "out.txt"
        os.symlink("sub/../result.txt", link)

        run = _cli(_process(db, source, link), caplog)

        assert run.exit_code == 0
        assert (link.is_symlink(), os.readlink(link)) == (True, "sub/../result.txt")
        assert (work / "result.txt").read_text(encoding="utf-8") == _written_two(db)


# ---------------------------------------------------------------------------
# Codex amendment review 1 of 71103cf (Lionel, 2026-12-14: "yes, fix them"):
# a folder that existed is never removed; an append-only output is refused
# as the writer refuses it; a chain of two links is kept
# ---------------------------------------------------------------------------

# A path through a folder that does not exist and back to one that does: on
# Linux and macOS « missing/.. » resolves only once « missing » is made; on
# Windows the path is read as « keep\out.txt » from the start
THROUGH_MISSING = "missing/../keep/out"


class TestCodexAmendment1:
    """What the check removes is only what it made; what it opens is opened
    as the writer opens it."""

    def test_h_folder_through_missing(self, work: Path) -> None:
        (work / "keep").mkdir()
        listing = _listing(work)

        refused = None
        try:
            _check(work / f"{THROUGH_MISSING}.txt")
        except FileProcessingError as error:
            refused = str(error)

        assert refused is None
        # « keep » existed: it stays; « missing », made by the check, goes
        assert _listing(work) == listing

    @pytest.mark.parametrize("suffix", [".csv", ".xlsx"])
    def test_h_tabular_folder_through_missing(self, work: Path, suffix: str) -> None:
        (work / "keep").mkdir()
        listing = _listing(work)

        refused = None
        try:
            getattr(tabular_writer, "check_tabular_output")(
                str(work / f"{THROUGH_MISSING}{suffix}")
            )
        except FileProcessingError as error:
            refused = str(error)

        assert refused is None
        assert _listing(work) == listing

    def test_p_folder_through_missing(
        self, work: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        # process -o missing/../keep/out.txt, the review quit
        source = _text_source(work)
        (work / "keep").mkdir()
        listing = _listing(work)

        run = _cli(
            _process(db, source, work / f"{THROUGH_MISSING}.txt"),
            caplog,
            keys=[ENTER, QUIT],
        )
        _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")

        assert _listing(work) == listing
        assert _mappings(db) == []

    @FIRST_CREATE
    def test_h_open_flags(self, work: Path) -> None:
        # An existing output is opened as the writer's "w" opens it, O_CREAT
        # included (Codex amendment review 2), but without O_APPEND, which an
        # append-only file accepts, nor O_TRUNC, which would empty it
        output = work / "doc_out.txt"
        output.write_text(EARLIER, encoding="utf-8")
        real_open = os.open
        with patch.object(file_handler.os, "open", wraps=real_open) as spy:
            _check(output)

        assert [call.args for call in spy.call_args_list] == [
            (output, os.O_WRONLY | os.O_CREAT)
        ]

    @LINUX_ONLY
    def test_p_append_only(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        undo: Undo,
    ) -> None:
        # chattr +a result.txt; process -o result.txt: refused before the
        # review, as the writer's "w" is refused (EPERM)
        source = _text_source(work)
        output = work / "result.txt"
        output.write_text(EARLIER, encoding="utf-8")
        made = subprocess.run(["chattr", "+a", str(output)], capture_output=True)
        if made.returncode != 0:
            pytest.skip(
                "chattr +a needs root (CAP_LINUX_IMMUTABLE) and a filesystem "
                "that keeps the attribute"
            )
        undo.add(lambda: subprocess.run(["chattr", "-a", str(output)], check=True))
        before = _signature(output)

        run = _cli(_process(db, source, output), caplog)
        oracle = _writer_message(output, work)

        assert (run.keys, REVIEW in run.shown) == (0, False)
        assert _mappings(db) == []
        assert _error_line(run) == f"Error: {oracle}"
        assert _signature(output) == before

    @POSIX_LINK
    def test_h_link_chain(self, work: Path) -> None:
        # out.txt -> hop.txt -> result.txt, no result.txt: both links kept,
        # result.txt made and removed
        os.symlink("result.txt", work / "hop.txt")
        os.symlink("hop.txt", work / "out.txt")
        listing = _listing(work)

        _check(work / "out.txt")

        assert _listing(work) == listing
        assert (os.readlink(work / "out.txt"), os.readlink(work / "hop.txt")) == (
            "hop.txt",
            "result.txt",
        )


# ---------------------------------------------------------------------------
# Codex amendment review 2 of 4b384f5 (Lionel, 2026-12-15: "yes"): O_CREAT
# as the writer opens; a folder that still cannot be made raises once, as
# pathlib; a link into another folder is cleaned there
# ---------------------------------------------------------------------------


def _check_error(path: Path) -> str:
    """What the check gives for ``path``: its refusal, or the name of an
    error it lets out (a RecursionError, say), or « accepted »."""
    try:
        _check(path)
    except FileProcessingError as error:
        return f"FileProcessingError: {error}"
    except RecursionError:
        return "RecursionError"
    return "accepted"


def _writer_error(path: Path) -> str:
    """What today's writer gives for ``path``, in the same form."""
    try:
        write_file(str(path), "x")
    except FileProcessingError as error:
        return f"FileProcessingError: {error}"
    return "accepted"


class TestCodexAmendment2:
    """The check opens and makes folders exactly as the writer does."""

    @FIRST_RECURSE
    def test_h_mkdir_enoent(self, work: Path) -> None:
        # A folder its system refuses to make with ENOENT although its
        # parent exists (as procfs does): made once, then the writer's error
        child = work / "nouveau"
        real_mkdir = os.mkdir

        def refusing(path: Any, *args: Any, **kwargs: Any) -> None:
            if Path(path) == child:
                raise FileNotFoundError(2, "No such file or directory", str(path))
            real_mkdir(path, *args, **kwargs)

        with patch.object(os, "mkdir", side_effect=refusing):
            found = _check_error(child / "doc_out.txt")
            expected = _writer_error(child / "doc_out.txt")
        _pre(expected.startswith("FileProcessingError: "), f"writer: {expected}")

        assert found == expected
        assert not child.exists()

    @LINUX_ONLY
    @FIRST_RECURSE
    def test_h_proc(self) -> None:
        # -o /proc/rgpd-output/out.txt: procfs refuses the folder with ENOENT
        output = Path("/proc/rgpd-output/out.txt")
        try:
            os.mkdir(output.parent)
        except FileNotFoundError:
            pass
        except OSError as error:
            pytest.skip(f"procfs refuses the folder otherwise here: {error!r}")
        else:
            os.rmdir(output.parent)
            pytest.skip("procfs made the folder here")

        assert _check_error(output) == _writer_error(output)

    @LINUX_ONLY
    @FIRST_CREATE
    def test_p_protected_sticky(
        self,
        work: Path,
        db: Path,
        caplog: pytest.LogCaptureFixture,
        undo: Undo,
    ) -> None:
        # fs.protected_regular: another user's file in a sticky folder
        # refuses O_CREAT, as the writer's "w" uses it
        setting = Path("/proc/sys/fs/protected_regular")
        level = setting.read_text().strip() if setting.exists() else ""
        if os.geteuid() != 0 or level not in ("1", "2"):  # type: ignore[attr-defined]
            pytest.skip(
                "needs root to make another user's file and "
                "fs.protected_regular set to 1 or 2"
            )
        sticky = work / "partage"
        sticky.mkdir()
        os.chmod(sticky, 0o1777)
        output = sticky / "result.txt"
        output.write_text(EARLIER, encoding="utf-8")
        os.chmod(output, 0o666)
        os.chown(output, 65534, 65534)  # type: ignore[attr-defined]
        undo.add(lambda: os.chown(output, 0, 0))  # type: ignore[attr-defined]
        source = _text_source(work)
        before = _signature(output)

        run = _cli(_process(db, source, output), caplog)
        oracle = _writer_message(output, work)

        assert (run.keys, REVIEW in run.shown) == (0, False)
        assert _mappings(db) == []
        assert _error_line(run) == f"Error: {oracle}"
        assert _signature(output) == before

    @POSIX_LINK
    @pytest.mark.parametrize("absolute", [False, True], ids=["relative", "absolute"])
    def test_h_link_other_folder(self, tmp_path: Path, absolute: bool) -> None:
        # work/out.txt -> ../targets/result.txt, absent; work/result.txt a
        # sentinel: the target made in targets/ and removed there
        work = tmp_path / "work"
        work.mkdir()
        targets = tmp_path / "targets"
        targets.mkdir()
        sentinel = work / "result.txt"
        sentinel.write_text(EARLIER, encoding="utf-8")
        link = work / "out.txt"
        pointed = str(targets / "result.txt") if absolute else "../targets/result.txt"
        os.symlink(pointed, link)
        before = _signature(sentinel)
        listings = (_listing(work), _listing(targets))

        _check(link)

        assert _signature(sentinel) == before
        assert (_listing(work), _listing(targets)) == listings
        assert (link.is_symlink(), os.readlink(link)) == (True, pointed)
