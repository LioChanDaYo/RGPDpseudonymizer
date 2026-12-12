"""Stats and « Entities detected » count each place once (Story 20.4).

« Entities detected » (``ProcessingResult.entities_detected``) and the audit
row's ``entity_count`` of a successful document (what ``gdpr-pseudo stats``
and ``gdpr-pseudo export`` show) count the places written in the document,
each once (``_ResolveResult.written_entities``), so they equal « New
entities » plus « Reused entities ». Before the fix they counted the list
sent to the writer: a place added with [A] and decided again is in it twice,
and a place another written place covers is in it too.

Written by the BMAD dev agent (Claude), before the fix. Five classes:
- ``TestProcessRun``: a real ``gdpr-pseudo process`` through ``CliRunner``
  (Story 20.3's harness), seeded;
- ``TestBatchRun``: a real ``gdpr-pseudo batch --workers 1``;
- ``TestWithoutReview``: ``process_document(skip_validation=True)``, the path
  of ``batch`` without review;
- ``TestFinalize``: ``finalize_document`` given the desktop's lists, and
  ``finalize_document_tabular``;
- ``TestControls``: what does not change (the written file, the mapping
  rows, the other audit fields) and the counts that are already right.

The detector is a stand-in that finds every occurrence of each name given,
with its type, and keeps a place inside a longer one (the runs without review
need both). Preconditions call ``pytest.fail("PRE: ...")``, never ``assert``,
so a broken harness fails loudly; the first ``assert`` is a compared value.
Every assert compares the whole value. Invented names only (Story 10.3a's
rule). No child process, no Qt, no spaCy model.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import json
import random
import re
import secrets
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import PropertyMock, patch

import openpyxl
import pytest
import readchar
from rich.console import Console, ConsoleDimensions
from rich.prompt import Confirm, Prompt
from typer.testing import CliRunner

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
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.utils.tabular_reader import read_csv_structured
from gdpr_pseudonymizer.validation.workflow import ADD_MISSED_NAME_QUESTION

PASSPHRASE = "zorbalia_pass_A_123!"
ENV = {"GDPR_PSEUDO_PASSPHRASE": PASSPHRASE}
PERSON = "PERSON"
LOCATION = "LOCATION"
SPACY = "spacy"
# A row the desktop adds by hand (gui/models/validation_state.py,
# _AddEntityCommand)
MANUAL = "manual"
CELL = "Sheet1!A2"

ZQ = "Zorbal Quentrix"
ZQT = "Zorbal Quentrix Talbe"
VM = "Vorlan Mestrix"
QD = "Quilla Dorn"
QT = "Quentrix Talbe"
TALBE = "Talbe"
MZ = "Mézor"
MEZOR = "MEZOR"
MZT = "Mézor Talbe"
TM = "Talbe Mézor"

TWO = "Zorbal Quentrix et Vorlan Mestrix ont signé."
EF = "Zorbal Quentrix Talbe et Vorlan Mestrix ont signé."
ADD = "Zorbal Quentrix et Vorlan Mestrix ont signé à Talbe."
ADDF = "Zorbal Quentrix et Vorlan Mestrix ont signé à Talbe Mézor."
ADD2 = "Zorbal Quentrix et Vorlan Mestrix ont signé à Talbe. Talbe valide."
STORE = "Zorbal Quentrix signe."
SENT = "MEZOR a signé. Mézor valide."
CSV = "nom,lieu\nZorbal Quentrix et Vorlan Mestrix ont signé à Talbe.,x\n"
CSV_HEADER = ["nom", "lieu"]
# QA TEST-204-01: one text in two or three cells, each name at the same
# position in every cell (a count by span that leaves the cell out merges them)
CSV_ROWS = "nom,lieu\n" + f"{TWO},x\n" * 3
CSV_ROWS_ADD = "nom,lieu\n" + f"{ADD},x\n" * 3
XLSX_ROWS = [["nom", "lieu"], [TWO, "x"], [TWO, TWO]]
# Codex review 1, P3: « Zorbal Quentrix » at Sheet1!A2 and at Sheet2!A2 (a count
# by cell address and span that leaves the sheet out merges them)
XLSX_SHEETS = [
    ("Sheet1", [["nom", "lieu"], [STORE, "x"]]),
    ("Sheet2", [["nom", "lieu"], [STORE, "x"]]),
]

# A name found: its text (a PERSON), or its text with its type
Names = Sequence[str | tuple[str, str]]
N2 = [ZQ, VM]
J = [MEZOR, MZ]

ENTER = "\r"
SPACE = " "
ADD_KEY = "a"
EDIT = "e"
CUSTOM = "c"
RETYPE = "t"
PREVIOUS = "p"
REJECT = "r"
ACCEPT_ALL = "A"
REJECT_ALL = "R"
MAX_EXTRA_KEYS = 20
# The seed of the pseudonym library's draws (Story 20.2)
SEED = 202
# Every console of a command run reads this size, so no line wraps
_WIDE = ConsoleDimensions(400, 100)
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
RESULT_LINES = ("• Entities detected:", "• New entities:", "• Reused entities:")
_BATCH_LINE = re.compile(r"(Total|New|Reused) entities \d+")
_STATS_LINE = re.compile(r"Entities (\d+)")
# The audit fields C-other-fields leaves out
_NOT_COMPARED = ("id", "timestamp", "processing_time_seconds", "entity_count")
_COMPARED = (
    "operation_type",
    "files_processed",
    "user_modifications",
    "model_name",
    "model_version",
    "theme_selected",
    "success",
    "error_message",
)


# ---------------------------------------------------------------------------
# Harness (Story 20.3's, test_cli_edit_keeps_type.py:1065-1276)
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
    return _new_db(tmp_path)


class FakeDetector:
    """Finds every occurrence of each name given, as a PERSON or with the
    type given beside it, and gives them in the order of the text. A place
    inside a longer one is kept (the runs without review need both)."""

    def __init__(self, names: Names) -> None:
        self.names = list(names)

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        found: list[DetectedEntity] = []
        for item in self.names:
            name, kind = (item, PERSON) if isinstance(item, str) else item
            start = text.find(name)
            while start != -1:
                found.append(
                    DetectedEntity(
                        text=name,
                        entity_type=kind,
                        start_pos=start,
                        end_pos=start + len(name),
                        confidence=0.9,
                        source=SPACY,
                    )
                )
                start = text.find(name, start + 1)
        return sorted(found, key=lambda entity: entity.start_pos)


class Keys:
    """``readchar.readkey``: the keys in order, then Space, counted."""

    def __init__(self, keys: Sequence[str]) -> None:
        self.keys = list(keys)
        self.extra = 0

    def __call__(self) -> str:
        if self.keys:
            return self.keys.pop(0)
        self.extra += 1
        if self.extra > MAX_EXTRA_KEYS:
            raise RuntimeError("more keys read than given")
        return SPACE


class Typed:
    """``Prompt.ask``: the typed texts in order."""

    def __init__(self, texts: Sequence[str]) -> None:
        self.texts = list(texts)

    def __call__(self, prompt: Any, *args: Any, **kwargs: Any) -> str:
        if not self.texts:
            raise RuntimeError("no typed text left")
        return self.texts.pop(0)


class Answers:
    """``Confirm.ask``: no to Story 10.18's question, yes otherwise."""

    def __call__(self, prompt: Any, *args: Any, **kwargs: Any) -> bool:
        return str(prompt) != ADD_MISSED_NAME_QUESTION


def _refused_write(*args: Any, **kwargs: Any) -> None:
    raise OSError("test: the writer refuses")


def _detector(stack: ExitStack, names: Names, draws: random.Random) -> None:
    """The stand-in detector and the seeded draws."""
    fake = FakeDetector(names)
    stack.enter_context(
        patch.object(DocumentProcessor, "_get_detector", new=lambda self: fake)
    )
    stack.enter_context(
        patch.object(
            DocumentProcessor,
            "_detect_and_filter_entities",
            new=lambda self, text, entity_type_filter=None: (
                fake.detect_entities(text)
            ),
        )
    )
    stack.enter_context(patch.object(secrets, "choice", new=draws.choice))


@dataclasses.dataclass
class Run:
    shown: str
    written: list[str]
    # the documents processed before it on the same database (``pre``)
    before: int = 0


@dataclasses.dataclass(frozen=True)
class Step:
    """One document's run: its text (or the texts of a batch folder), the
    names found, the keys after the summary's Enter and the typed texts."""

    text: str | Sequence[str]
    names: Names
    keys: Sequence[str]
    typed: Sequence[str] = ()
    # a workbook's rows, when the document is an ``.xlsx`` (``text`` unused)
    rows: Sequence[Sequence[str]] = ()
    # a workbook of several sheets: (title, rows) each, in order
    sheets: Sequence[tuple[str, Sequence[Sequence[str]]]] = ()


# A first ``process`` run that stores « Zorbal Quentrix » (the stored name)
STORED = Step(STORE, [ZQ], [SPACE])


def _cli(
    work: Path,
    db: Path,
    step: Step,
    draws: random.Random,
    *,
    command: str = "process",
    suffix: str = ".txt",
    stem: str = "in",
    exit_code: int = 0,
) -> Run:
    """One real ``gdpr-pseudo process`` (or ``batch --workers 1`` on a folder
    of the documents given, ``a``, ``b`` in that order): Enter at the
    summary, then the keys given. Checked: the exit code, every key read and
    no other, every typed text used, each output file written."""
    texts = [step.text] if isinstance(step.text, str) else list(step.text)
    if command == "batch":
        folder, out_folder = work / f"{stem}_in", work / f"{stem}_out"
        folder.mkdir(parents=True)
        stems = ["in"] if len(texts) == 1 else ["a", "b", "c"][: len(texts)]
        sources = [folder / f"{name}{suffix}" for name in stems]
        args = ["batch", str(folder), "--db", str(db), "-o", str(out_folder)]
        args += ["--workers", "1"]
    else:
        sources = [work / f"{stem}{suffix}"]
        output = work / f"{stem}_out{suffix}"
        args = ["process", str(sources[0]), "--db", str(db), "-o", str(output)]
    for source, text in zip(sources, texts):
        if suffix == ".xlsx":
            _write_xlsx(source, step.sheets or [("Sheet", step.rows)])
        else:
            source.write_text(text, encoding="utf-8")
    pressed = Keys([ENTER, *step.keys])
    typed = Typed(step.typed)
    with ExitStack() as stack:
        _detector(stack, step.names, draws)
        stack.enter_context(patch.object(readchar, "readkey", new=pressed))
        stack.enter_context(patch.object(Prompt, "ask", new=typed))
        stack.enter_context(patch.object(Confirm, "ask", new=Answers()))
        if exit_code != 0:
            stack.enter_context(
                patch.object(processor_module, "write_file", new=_refused_write)
            )
        size = stack.enter_context(
            patch.object(Console, "size", new_callable=PropertyMock)
        )
        size.return_value = _WIDE
        result = CliRunner().invoke(app, args, env=ENV, catch_exceptions=False)
    shown = _ANSI.sub("", result.output)
    _pre(result.exit_code == exit_code, f"exit code {result.exit_code}: {shown!r}")
    _pre(not pressed.keys and pressed.extra == 0, "every key read, no other")
    _pre(not typed.texts, "every typed text used")
    if exit_code != 0:
        return Run(shown, [])
    if command == "batch":
        outputs = sorted(out_folder.glob(f"*{suffix}"))
    else:
        outputs = [output] if output.is_file() else []
    _pre(len(outputs) == len(texts), f"{len(outputs)} output files written")
    return Run(shown, [_read_written(path) for path in outputs])


def _write_xlsx(
    path: Path, sheets: Sequence[tuple[str, Sequence[Sequence[str]]]]
) -> None:
    """A workbook of the sheets given, each with its title and rows."""
    workbook = openpyxl.Workbook()
    first = workbook.active
    _pre(first is not None, "a workbook with a sheet")
    workbook.remove(first)
    for title, rows in sheets:
        sheet = workbook.create_sheet(title)
        for row in rows:
            sheet.append(list(row))
    workbook.save(path)


def _read_written(path: Path) -> str:
    """The written text; a workbook's cells, one row per line."""
    if path.suffix != ".xlsx":
        return path.read_text(encoding="utf-8")
    workbook = openpyxl.load_workbook(path)
    return "\n".join(
        ",".join(str(cell) for cell in row)
        for sheet in workbook.worksheets
        for row in sheet.iter_rows(values_only=True)
    )


def _process(
    work: Path,
    db: Path,
    step: Step,
    *,
    pre: Step | None = None,
    command: str = "process",
    suffix: str = ".txt",
    exit_code: int = 0,
) -> Run:
    """The run measured, after a first ``process`` run (``pre``) on the same
    database when one is given; one sequence of draws for both."""
    draws = random.Random(SEED)
    if pre is not None:
        _cli(work, db, pre, draws, stem="pre")
    run = _cli(
        work, db, step, draws, command=command, suffix=suffix, exit_code=exit_code
    )
    run.before = 0 if pre is None else 1
    return run


def _lines(shown: str) -> list[str]:
    """Each line without its border, its « ℹ️ » and runs of spaces."""
    lines = []
    for line in shown.splitlines():
        text = line.strip().strip("│").strip()
        text = re.sub(r"^ℹ️\s+", "", text)
        lines.append(re.sub(r"\s{2,}", " ", text))
    return lines


def _processing_line(count: int) -> str:
    noun = "entity" if count == 1 else "entities"
    return f"Validation complete. Processing {count} {noun}."


def _result_lines(run: Run, *, batch: bool) -> tuple[str, ...]:
    """``process``: « • Entities detected: N », « • New entities: N », « •
    Reused entities: N »; ``batch``: its summary's « Total entities N », «
    New entities N », « Reused entities N »."""
    lines = _lines(run.shown)
    if batch:
        found = tuple(line for line in lines if _BATCH_LINE.fullmatch(line))
    else:
        found = tuple(line for line in lines if line.startswith(RESULT_LINES))
    _pre(len(found) == 3, f"three result lines: {found!r}")
    return found


def _operations(db: Path) -> list[Operation]:
    """The PROCESS rows of the audit log, oldest first."""
    with open_database(str(db), PASSPHRASE) as session:
        operations = AuditRepository(session.session).find_operations(
            operation_type="PROCESS"
        )
    return sorted(operations, key=lambda operation: operation.timestamp)


def _audit(db: Path, rows: int) -> list[int]:
    """The PROCESS rows' ``entity_count``, oldest first."""
    operations = _operations(db)
    _pre(len(operations) == rows, f"{len(operations)} PROCESS rows, not {rows}")
    return [operation.entity_count for operation in operations]


def _stats(db: Path) -> int:
    """The « Entities » value of ``gdpr-pseudo stats`` (the row under « Last
    Operation »; not « Total Entities »)."""
    result = CliRunner().invoke(
        app, ["stats", "--db", str(db)], env=ENV, catch_exceptions=False
    )
    shown = _ANSI.sub("", result.output)
    found = [m for line in _lines(shown) if (m := _STATS_LINE.fullmatch(line))]
    _pre(result.exit_code == 0 and len(found) == 1, f"one « Entities »: {shown!r}")
    return int(found[0].group(1))


def _export(db: Path, work: Path) -> tuple[list[Any], list[str]]:
    """``entity_count`` of each row of ``gdpr-pseudo export`` to JSON and to
    CSV, as the export gives them (newest first)."""
    values: dict[str, list[Any]] = {}
    for kind in ("json", "csv"):
        target = work / f"audit.{kind}"
        result = CliRunner().invoke(
            app, ["export", str(target), "--db", str(db)], env=ENV
        )
        _pre(result.exit_code == 0 and target.is_file(), f"export to {kind}")
        text = target.read_text(encoding="utf-8")
        if kind == "json":
            operations = json.loads(text)["operations"]
            values[kind] = [operation["entity_count"] for operation in operations]
        else:
            rows = csv.DictReader(io.StringIO(text))
            values[kind] = [row["entity_count"] for row in rows]
    return values["json"], values["csv"]


def _mappings(db: Path) -> list[tuple[str, str, str]]:
    """The sorted (full name, type, pseudonym) of every mapping row."""
    with open_database(str(db), PASSPHRASE) as session:
        rows = SQLiteMappingRepository(session).find_all()
        return sorted(
            (row.full_name, row.entity_type, row.pseudonym_full) for row in rows
        )


def _pseudonyms(db: Path) -> dict[tuple[str, str], str]:
    return {(name, kind): pseudonym for name, kind, pseudonym in _mappings(db)}


def _rows_of(db: Path) -> list[tuple[str, str]]:
    return [(name, kind) for name, kind, _ in _mappings(db)]


@dataclasses.dataclass(frozen=True)
class Counts:
    """What a command run shows and records: the « Processing N » lines, the
    result lines, the audit counts (oldest first), ``stats``' « Entities »,
    and the export's counts (JSON, CSV; newest first)."""

    processing: list[str]
    lines: tuple[str, ...]
    audit: list[int]
    stats: int
    export: tuple[list[Any], list[str]]


def _processing(run: Run) -> list[str]:
    """The « Validation complete. Processing N entities. » lines, one per
    document reviewed."""
    processing = [
        line for line in _lines(run.shown) if line.startswith("Validation complete")
    ]
    _pre(
        len(processing) == len(run.written),
        f"one « Processing N » per document: {processing}",
    )
    return processing


def _counts(run: Run, db: Path, work: Path, *, batch: bool = False) -> Counts:
    rows = len(run.written)
    processing = _processing(run)
    return Counts(
        processing,
        _result_lines(run, batch=batch),
        _audit(db, run.before + rows),
        _stats(db),
        _export(db, work),
    )


def _expected(
    processing: Sequence[int],
    lines: tuple[int, int, int],
    audit: Sequence[int],
    *,
    batch: bool = False,
) -> Counts:
    """The counts of a run whose last document prints ``lines`` (Entities
    detected, New, Reused; or the batch's totals) and whose audit rows hold
    ``audit``, oldest first."""
    if batch:
        labels = ("Total entities ", "New entities ", "Reused entities ")
    else:
        labels = tuple(f"{label} " for label in RESULT_LINES)
    newest_first = list(reversed(audit))
    return Counts(
        [_processing_line(count) for count in processing],
        tuple(f"{label}{value}" for label, value in zip(labels, lines)),
        list(audit),
        audit[-1],
        (newest_first, [str(value) for value in newest_first]),
    )


def _direct(
    work: Path, db: Path, text: str, names: Names
) -> tuple[ProcessingResult, str]:
    """``process_document(skip_validation=True)``, the path of ``batch``
    without review, with the stand-in detector and seeded draws."""
    work.mkdir(parents=True, exist_ok=True)
    source, output = work / "in.txt", work / "out.txt"
    source.write_text(text, encoding="utf-8")
    with ExitStack() as stack:
        _detector(stack, names, random.Random(SEED))
        result = DocumentProcessor(
            db_path=str(db), passphrase=PASSPHRASE
        ).process_document(str(source), str(output), skip_validation=True)
    _pre(result.success and output.is_file(), f"processed: {result.error_message}")
    return result, output.read_text(encoding="utf-8")


def _finalize(
    work: Path, db: Path, text: str, sent: list[DetectedEntity]
) -> tuple[ProcessingResult, str]:
    """``finalize_document`` given the list the desktop sends, seeded draws;
    a model version is given, so no detector loads."""
    work.mkdir(parents=True, exist_ok=True)
    output = work / "out.txt"
    with patch.object(secrets, "choice", new=random.Random(SEED).choice):
        result = DocumentProcessor(
            db_path=str(db), passphrase=PASSPHRASE
        ).finalize_document(
            document_text=text,
            validated_entities=sent,
            output_path=str(output),
            input_path=str(work / "in.txt"),
            model_version="test-model",
        )
    _pre(result.success and output.is_file(), f"finalized: {result.error_message}")
    return result, output.read_text(encoding="utf-8")


def _numbers(result: ProcessingResult) -> tuple[int, int, int]:
    return (result.entities_detected, result.entities_new, result.entities_reused)


def _found(text: str, name: str, kind: str = PERSON) -> DetectedEntity:
    """The detector's entity for the first place of ``name``."""
    start = text.find(name)
    _pre(start != -1, f"{name!r} in {text!r}")
    return DetectedEntity(
        text=name,
        entity_type=kind,
        start_pos=start,
        end_pos=start + len(name),
        confidence=0.9,
        source=SPACY,
    )


def _by_hand(name: str, kind: str, start: int, end: int) -> DetectedEntity:
    """A row the desktop adds by hand, as it sends it (its span widened over
    a name it partly overlaps, ``_widen_typed_places``)."""
    return DetectedEntity(
        text=name,
        entity_type=kind,
        start_pos=start,
        end_pos=end,
        confidence=1.0,
        gender=None,
        is_ambiguous=False,
        source=MANUAL,
    )


# The desktop's lists (``g_base.log``: gOver, gWide, gSame, gTwice; the batch
# screen's gbOver and gbSame send the lists of gOver and gSame)
def _list_over() -> list[DetectedEntity]:
    return [_found(EF, ZQ), _found(EF, VM), _by_hand(QT, LOCATION, 0, 21)]


def _list_wide() -> list[DetectedEntity]:
    return [_found(EF, ZQ), _found(EF, VM), _by_hand(ZQT, LOCATION, 0, 21)]


def _list_same() -> list[DetectedEntity]:
    return [_found(TWO, ZQ), _found(TWO, VM), _by_hand(ZQ, LOCATION, 0, 15)]


def _list_twice() -> list[DetectedEntity]:
    return [_found(TWO, ZQ), _found(TWO, ZQ), _found(TWO, VM)]


# ---------------------------------------------------------------------------
# TestProcessRun (14 cases)
# ---------------------------------------------------------------------------

_ADD_THEN = [ADD_KEY, SPACE, SPACE]
_ADD_LOC = [TALBE, LOCATION]

PROCESS_CASES = [
    pytest.param(
        Step(ADD, N2, [*_ADD_THEN, SPACE], _ADD_LOC),
        None,
        ".txt",
        _expected([3], (3, 3, 0), [3]),
        id="R-add-space",
    ),
    pytest.param(
        Step(ADD, N2, [*_ADD_THEN, ACCEPT_ALL], _ADD_LOC),
        None,
        ".txt",
        _expected([3], (3, 3, 0), [3]),
        id="R-add-a",
    ),
    pytest.param(
        Step(ADD, N2, [*_ADD_THEN, CUSTOM], [*_ADD_LOC, QD]),
        None,
        ".txt",
        _expected([3], (3, 3, 0), [3]),
        id="R-add-custom",
    ),
    pytest.param(
        Step(ADD, N2, [*_ADD_THEN, RETYPE], [*_ADD_LOC, PERSON]),
        None,
        ".txt",
        _expected([3], (3, 3, 0), [3]),
        id="R-add-type",
    ),
    pytest.param(
        Step(ADD, N2, [*_ADD_THEN, EDIT], [*_ADD_LOC, MZT]),
        None,
        ".txt",
        _expected([3], (3, 3, 0), [3]),
        id="R-add-edit",
    ),
    pytest.param(
        Step(ADDF, N2, [*_ADD_THEN, EDIT], [*_ADD_LOC, TM]),
        None,
        ".txt",
        _expected([3], (3, 3, 0), [3]),
        id="R-add-edit-found",
    ),
    pytest.param(
        Step(ADD2, N2, [*_ADD_THEN, SPACE], _ADD_LOC),
        None,
        ".txt",
        _expected([4], (4, 3, 1), [4]),
        id="R-add-twice",
    ),
    pytest.param(
        Step(EF, N2, [*_ADD_THEN, SPACE], [QT, LOCATION]),
        None,
        ".txt",
        _expected([3], (2, 2, 0), [2]),
        id="R-add-over",
    ),
    pytest.param(
        Step(EF, N2, [ADD_KEY, EDIT, SPACE, SPACE], [QT, LOCATION, ZQT]),
        None,
        ".txt",
        _expected([3], (2, 2, 0), [2]),
        id="R-add-edit-over",
    ),
    pytest.param(
        Step(
            EF,
            N2,
            [ADD_KEY, EDIT, PREVIOUS, EDIT, SPACE, SPACE],
            [QT, LOCATION, ZQT, ZQ],
        ),
        None,
        ".txt",
        _expected([3], (2, 2, 0), [2]),
        id="R-add-undo",
    ),
    pytest.param(
        Step(EF, N2, [*_ADD_THEN, SPACE], [ZQ, LOCATION]),
        None,
        ".txt",
        _expected([3], (2, 2, 0), [2]),
        id="R-add-same",
    ),
    pytest.param(
        Step(ADD, N2, _ADD_THEN, _ADD_LOC),
        STORED,
        ".txt",
        _expected([2], (3, 2, 1), [1, 3]),
        id="R-stored-add",
    ),
    pytest.param(
        Step(EF, N2, _ADD_THEN, [QT, LOCATION]),
        STORED,
        ".txt",
        _expected([2], (2, 2, 0), [1, 2]),
        id="R-stored-over",
    ),
    pytest.param(
        Step(CSV, N2, [*_ADD_THEN, SPACE], _ADD_LOC),
        None,
        ".csv",
        _expected([3], (3, 3, 0), [3]),
        id="R-csv-add",
    ),
]


class TestProcessRun:
    """A real ``gdpr-pseudo process``: « Entities detected », the audit row,
    ``stats`` and ``export`` count each place written once, and « Processing
    N » stays as today."""

    @pytest.mark.parametrize(("step", "pre", "suffix", "expected"), PROCESS_CASES)
    def test_process(
        self,
        tmp_path: Path,
        db: Path,
        step: Step,
        pre: Step | None,
        suffix: str,
        expected: Counts,
    ) -> None:
        run = _process(tmp_path, db, step, pre=pre, suffix=suffix)
        assert _counts(run, db, tmp_path) == expected

    @pytest.mark.parametrize(
        ("step", "suffix", "expected"),
        [
            pytest.param(
                Step(CSV_ROWS, N2, [SPACE, SPACE]),
                ".csv",
                _expected([6], (6, 2, 4), [6]),
                id="R-csv-cells",
            ),
            pytest.param(
                Step(CSV_ROWS_ADD, N2, [*_ADD_THEN, SPACE], _ADD_LOC),
                ".csv",
                _expected([9], (9, 3, 6), [9]),
                id="R-csv-cells-add",
            ),
            pytest.param(
                Step("", N2, [SPACE, SPACE], rows=XLSX_ROWS),
                ".xlsx",
                _expected([6], (6, 2, 4), [6]),
                id="R-xlsx-cells",
            ),
            pytest.param(
                Step("", [ZQ], [SPACE], sheets=XLSX_SHEETS),
                ".xlsx",
                _expected([2], (2, 1, 1), [2]),
                id="R-xlsx-sheets",
            ),
        ],
    )
    def test_spreadsheet_cells(
        self, tmp_path: Path, db: Path, step: Step, suffix: str, expected: Counts
    ) -> None:
        """QA TEST-204-01 and Codex review 1 (P3): a spreadsheet whose names
        stand at the same position in two or three cells, or in two
        worksheets: each cell's place counts, so « Entities detected », the
        audit row, ``stats`` and ``export`` equal New plus Reused."""
        run = _process(tmp_path, db, step, suffix=suffix)
        counts = _counts(run, db, tmp_path)
        numbers = [int(line.rsplit(" ", 1)[1]) for line in counts.lines]
        assert (counts, numbers[0], counts.audit[-1]) == (
            expected,
            numbers[1] + numbers[2],
            numbers[1] + numbers[2],
        )


# ---------------------------------------------------------------------------
# TestBatchRun (2 cases)
# ---------------------------------------------------------------------------


class TestBatchRun:
    """``gdpr-pseudo batch --workers 1``: the summary's totals are the sum of
    each document's places written; each audit row counts its own."""

    def test_two_documents(self, tmp_path: Path, db: Path) -> None:
        """B-two-docs: a.txt STORE (Space), b.txt ADD ([A] « Talbe »
        LOCATION, Space, Space)."""
        step = Step([STORE, ADD], N2, [SPACE, ENTER, *_ADD_THEN], [TALBE, LOCATION])
        run = _process(tmp_path, db, step, command="batch")
        assert _counts(run, db, tmp_path, batch=True) == _expected(
            [1, 2], (4, 3, 1), [1, 3], batch=True
        )

    def test_add(self, tmp_path: Path, db: Path) -> None:
        """B-add: addLocSpace through ``batch``."""
        step = Step(ADD, N2, [*_ADD_THEN, SPACE], _ADD_LOC)
        run = _process(tmp_path, db, step, command="batch")
        assert _counts(run, db, tmp_path, batch=True) == _expected(
            [3], (3, 3, 0), [3], batch=True
        )


# ---------------------------------------------------------------------------
# TestWithoutReview (2 cases)
# ---------------------------------------------------------------------------


class TestWithoutReview:
    """``process_document(skip_validation=True)``: a detector that sends two
    places at one spot, or one inside the other, counts the place written."""

    def test_nested(self, tmp_path: Path, db: Path) -> None:
        """N-nested: EF, « Zorbal Quentrix » PERSON 0-15 and « Zorbal
        Quentrix Talbe » LOCATION 0-21, VM."""
        result, _ = _direct(tmp_path, db, EF, [ZQ, (ZQT, LOCATION), VM])
        assert (_numbers(result), _audit(db, 1)) == ((2, 2, 0), [2])

    def test_same(self, tmp_path: Path, db: Path) -> None:
        """N-same: TWO, « Zorbal Quentrix » PERSON and LOCATION at 0-15,
        VM."""
        result, _ = _direct(tmp_path, db, TWO, [ZQ, (ZQ, LOCATION), VM])
        assert (_numbers(result), _audit(db, 1)) == ((2, 2, 0), [2])


# ---------------------------------------------------------------------------
# TestFinalize (5 cases)
# ---------------------------------------------------------------------------


class TestFinalize:
    """``finalize_document`` given the desktop's lists (``g_base.log``) and
    ``finalize_document_tabular``: one number per place written."""

    def test_twice(self, tmp_path: Path, db: Path) -> None:
        """F-twice: one place twice in the list."""
        result, _ = _finalize(tmp_path, db, TWO, _list_twice())
        assert (_numbers(result), _audit(db, 1)) == ((2, 2, 0), [2])

    def test_over(self, tmp_path: Path, db: Path) -> None:
        """F-over (gOver): « Quentrix Talbe » added by hand at 7-21, sent
        widened to 0-21 over the found « Zorbal Quentrix »."""
        result, _ = _finalize(tmp_path, db, EF, _list_over())
        assert (_numbers(result), _audit(db, 1)) == ((2, 2, 0), [2])

    def test_wide(self, tmp_path: Path, db: Path) -> None:
        """F-wide (gWide): « Zorbal Quentrix Talbe » added by hand over the
        found « Zorbal Quentrix »."""
        result, _ = _finalize(tmp_path, db, EF, _list_wide())
        assert (_numbers(result), _audit(db, 1)) == ((2, 2, 0), [2])

    def test_same(self, tmp_path: Path, db: Path) -> None:
        """F-same (gSame): « Zorbal Quentrix » added by hand as a LOCATION at
        the found PERSON's place."""
        result, _ = _finalize(tmp_path, db, TWO, _list_same())
        assert (_numbers(result), _audit(db, 1)) == ((2, 2, 0), [2])

    def test_tabular(self, tmp_path: Path, db: Path) -> None:
        """F-tab: ``finalize_document_tabular``, cell Sheet1!A2 given
        [ZQ, ZQ, VM]; it writes no audit row."""
        source, output = tmp_path / "in.csv", tmp_path / "out.csv"
        source.write_text(CSV, encoding="utf-8")
        document = read_csv_structured(str(source))
        cells = [cell.value for cell in document.cells if cell.cell_ref == CELL]
        _pre(cells == [ADD], f"the cell {CELL}: {cells!r}")
        sent = [
            dataclasses.replace(entity, context_label=CELL)
            for entity in (_found(ADD, ZQ), _found(ADD, ZQ), _found(ADD, VM))
        ]
        with patch.object(secrets, "choice", new=random.Random(SEED).choice):
            result = DocumentProcessor(
                db_path=str(db), passphrase=PASSPHRASE
            ).finalize_document_tabular(
                document, sent, str(output), input_path=str(source)
            )
        _pre(result.success and output.is_file(), f"finalized: {result.error_message}")
        assert (_numbers(result), _audit(db, 0)) == ((2, 2, 0), [])


# ---------------------------------------------------------------------------
# TestControls (18; passed on the base and pass after the fix)
# ---------------------------------------------------------------------------


def _written_csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


class TestControls:
    """What does not change: the written file and the mapping rows on the
    marked paths, the other audit fields, the counts already right, a failed
    operation's row."""

    def test_files_add(self, tmp_path: Path) -> None:
        """C-files-add: addLocSpace, addLocEditF, addLocT: the mapping rows
        and the written text, each pseudonym read from its row."""
        cases = [
            ("space", Step(ADD, N2, [*_ADD_THEN, SPACE], _ADD_LOC), TALBE, LOCATION),
            (
                "found",
                Step(ADDF, N2, [*_ADD_THEN, EDIT], [*_ADD_LOC, TM]),
                TM,
                LOCATION,
            ),
            (
                "type",
                Step(ADD, N2, [*_ADD_THEN, RETYPE], [*_ADD_LOC, PERSON]),
                TALBE,
                PERSON,
            ),
        ]
        seen, expected = [], []
        for label, step, place, kind in cases:
            work = tmp_path / label
            db = _new_db(work)
            run = _process(work, db, step)
            names = _pseudonyms(db)
            seen.append((_processing(run), _rows_of(db), run.written))
            expected.append(
                (
                    [_processing_line(3)],
                    sorted([(place, kind), (VM, PERSON), (ZQ, PERSON)]),
                    [
                        f"{names.get((ZQ, PERSON))} et {names.get((VM, PERSON))}"
                        f" ont signé à {names.get((place, kind))}."
                    ],
                )
            )
        assert seen == expected

    def test_files_over(self, tmp_path: Path) -> None:
        """C-files-over: addPlain, addE, addPe: « Zorbal Quentrix » has no
        row and is not left in clear."""
        cases = [
            ("plain", Step(EF, N2, [*_ADD_THEN, SPACE], [QT, LOCATION]), QT, LOCATION),
            (
                "edit",
                Step(EF, N2, [ADD_KEY, EDIT, SPACE, SPACE], [QT, LOCATION, ZQT]),
                ZQT,
                PERSON,
            ),
            (
                "undo",
                Step(
                    EF,
                    N2,
                    [ADD_KEY, EDIT, PREVIOUS, EDIT, SPACE, SPACE],
                    [QT, LOCATION, ZQT, ZQ],
                ),
                QT,
                LOCATION,
            ),
        ]
        seen, expected = [], []
        for label, step, first, kind in cases:
            work = tmp_path / label
            db = _new_db(work)
            run = _process(work, db, step)
            names = _pseudonyms(db)
            seen.append((_processing(run), _rows_of(db), run.written))
            expected.append(
                (
                    [_processing_line(3)],
                    sorted([(first, kind), (VM, PERSON)]),
                    [
                        f"{names.get((first, kind))} et {names.get((VM, PERSON))}"
                        " ont signé."
                    ],
                )
            )
        assert seen == expected

    def test_files_stored(self, tmp_path: Path) -> None:
        """C-files-stored: storedAdd, storedOver: three rows each, the stored
        « Zorbal Quentrix » kept."""
        add = Step(ADD, N2, _ADD_THEN, _ADD_LOC)
        over = Step(EF, N2, _ADD_THEN, [QT, LOCATION])
        seen, expected = [], []
        for label, step, third in (
            ("add", add, (TALBE, LOCATION)),
            ("over", over, (QT, LOCATION)),
        ):
            work = tmp_path / label
            db = _new_db(work)
            run = _process(work, db, step, pre=STORED)
            names = _pseudonyms(db)
            seen.append((_processing(run), _rows_of(db), run.written))
            if label == "add":
                text = (
                    f"{names.get((ZQ, PERSON))} et {names.get((VM, PERSON))}"
                    f" ont signé à {names.get(third)}."
                )
            else:
                text = f"{names.get(third)} et {names.get((VM, PERSON))} ont signé."
            rows = sorted([third, (VM, PERSON), (ZQ, PERSON)])
            expected.append(([_processing_line(2)], rows, [text]))
        assert seen == expected

    def test_files_csv(self, tmp_path: Path, db: Path) -> None:
        """C-files-csv: csvAdd: three rows; the written cell Sheet1!A2, the
        header and « x » kept."""
        step = Step(CSV, N2, [*_ADD_THEN, SPACE], _ADD_LOC)
        run = _process(tmp_path, db, step, suffix=".csv")
        names = _pseudonyms(db)
        cell = (
            f"{names.get((ZQ, PERSON))} et {names.get((VM, PERSON))}"
            f" ont signé à {names.get((TALBE, LOCATION))}."
        )
        written = [_written_csv(text) for text in run.written]
        assert (_processing(run), _rows_of(db), written) == (
            [_processing_line(3)],
            sorted([(TALBE, LOCATION), (VM, PERSON), (ZQ, PERSON)]),
            [[CSV_HEADER, [cell, "x"]]],
        )

    def test_files_finalize(self, tmp_path: Path) -> None:
        """C-files-finalize: ``finalize_document`` given F-over's and F-same's
        lists (gOver, gSame): the LOCATION at « Zorbal Quentrix »'s place in
        gSame has no row."""
        seen, expected = [], []
        for label, text, sent in (
            ("over", EF, _list_over()),
            ("same", TWO, _list_same()),
        ):
            work = tmp_path / label
            db = _new_db(work)
            _, written = _finalize(work, db, text, sent)
            names = _pseudonyms(db)
            seen.append((_rows_of(db), written))
            first = (QT, LOCATION) if label == "over" else (ZQ, PERSON)
            expected.append(
                (
                    sorted([first, (VM, PERSON)]),
                    f"{names.get(first)} et {names.get((VM, PERSON))} ont signé.",
                )
            )
        assert seen == expected

    def test_other_fields(self, tmp_path: Path) -> None:
        """C-other-fields: addLocSpace's audit row equals a plain run's (TWO)
        in every field but ``id``, ``timestamp``, ``processing_time_seconds``
        and ``entity_count`` (the input file by its name)."""
        columns = set(Operation.__table__.columns.keys())
        _pre(
            columns == set(_COMPARED) | set(_NOT_COMPARED),
            f"the audit row's fields: {sorted(columns)}",
        )
        fields, processing = [], []
        for label, step in (
            ("plain", Step(TWO, N2, [SPACE, SPACE])),
            ("add", Step(ADD, N2, [*_ADD_THEN, SPACE], _ADD_LOC)),
        ):
            work = tmp_path / label
            db = _new_db(work)
            processing.append(_processing(_process(work, db, step)))
            operations = _operations(db)
            _pre(len(operations) == 1, f"{len(operations)} PROCESS rows")
            values = {name: getattr(operations[0], name) for name in _COMPARED}
            values["files_processed"] = [
                Path(name).name for name in values["files_processed"]
            ]
            fields.append(values)
        plain, add = fields
        assert (processing, add, plain["operation_type"], plain["success"]) == (
            [[_processing_line(2)], [_processing_line(3)]],
            plain,
            "PROCESS",
            True,
        )
        assert (
            plain["files_processed"],
            plain["model_name"],
            plain["theme_selected"],
            plain["user_modifications"],
            plain["error_message"],
        ) == (["in.txt"], SPACY, "neutral", None, None)

    def test_plain(self, tmp_path: Path, db: Path) -> None:
        """C-plain: twoPlain (TWO, Space, Space)."""
        run = _process(tmp_path, db, Step(TWO, N2, [SPACE, SPACE]))
        assert _counts(run, db, tmp_path) == _expected([2], (2, 2, 0), [2])

    def test_sent(self, tmp_path: Path, db: Path) -> None:
        """C-sent: sentA ([E] « Vorlan Mestrix », Shift+A)."""
        run = _process(tmp_path, db, Step(SENT, J, [EDIT, ACCEPT_ALL], [VM]))
        assert _counts(run, db, tmp_path) == _expected([2], (2, 2, 0), [2])

    def test_revisit(self, tmp_path: Path, db: Path) -> None:
        """C-revisit: twoRevisit (Space, [P], Space, Space)."""
        step = Step(TWO, N2, [SPACE, PREVIOUS, SPACE, SPACE])
        run = _process(tmp_path, db, step)
        assert _counts(run, db, tmp_path) == _expected([2], (2, 2, 0), [2])

    def test_undo(self, tmp_path: Path, db: Path) -> None:
        """C-undo: ePe (Story 20.3's undo, no [A])."""
        step = Step(EF, N2, [EDIT, PREVIOUS, EDIT, SPACE], [ZQT, ZQ])
        run = _process(tmp_path, db, step)
        assert _counts(run, db, tmp_path) == _expected([2], (2, 2, 0), [2])

    def test_reject(self, tmp_path: Path, db: Path) -> None:
        """C-reject: addLocReject ([R] on « Talbe »: the ADD record alone is
        sent)."""
        run = _process(tmp_path, db, Step(ADD, N2, [*_ADD_THEN, REJECT], _ADD_LOC))
        assert _counts(run, db, tmp_path) == _expected([3], (3, 3, 0), [3])

    def test_shift_r(self, tmp_path: Path, db: Path) -> None:
        """C-shift-r: addLocR (Shift+R on « Talbe »)."""
        step = Step(ADD, N2, [*_ADD_THEN, REJECT_ALL], _ADD_LOC)
        run = _process(tmp_path, db, step)
        assert _counts(run, db, tmp_path) == _expected([3], (3, 3, 0), [3])

    def test_add_person(self, tmp_path: Path, db: Path) -> None:
        """C-add-person: addPerson ([A] « Talbe » PERSON on « Zorbal Quentrix
        »: a name of the type under review is sent once)."""
        run = _process(tmp_path, db, Step(ADD, N2, _ADD_THEN, [TALBE, PERSON]))
        assert _counts(run, db, tmp_path) == _expected([3], (3, 3, 0), [3])

    def test_stored(self, tmp_path: Path, db: Path) -> None:
        """C-stored: storedTwo (pre STORE; TWO, Space): a stored name counts
        where it is written, higher than « Processing N »."""
        run = _process(tmp_path, db, Step(TWO, N2, [SPACE]), pre=STORED)
        assert _counts(run, db, tmp_path) == _expected([1], (2, 1, 1), [1, 2])

    def test_csv(self, tmp_path: Path, db: Path) -> None:
        """C-csv: csvPlain."""
        run = _process(tmp_path, db, Step(CSV, N2, [SPACE, SPACE]), suffix=".csv")
        assert _counts(run, db, tmp_path) == _expected([2], (2, 2, 0), [2])

    def test_fail(self, tmp_path: Path, db: Path) -> None:
        """C-fail: failRow (the writer raises): exit 1, one PROCESS row, not
        a success, ``entity_count`` 0."""
        _process(tmp_path, db, Step(TWO, N2, [SPACE, SPACE]), exit_code=1)
        rows = [(row.success, row.entity_count) for row in _operations(db)]
        assert rows == [(False, 0)]

    def test_cross(self, tmp_path: Path, db: Path) -> None:
        """C-cross: without review, EF: « Zorbal Quentrix » PERSON 0-15, «
        Quentrix Talbe » LOCATION 7-21, VM: the crossing rule writes « Talbe »
        for the second, a place written."""
        result, written = _direct(tmp_path, db, EF, [ZQ, (QT, LOCATION), VM])
        names = _pseudonyms(db)
        assert (_numbers(result), _audit(db, 1), written) == (
            (3, 3, 0),
            [3],
            f"{names.get((ZQ, PERSON))} {names.get((QT, LOCATION))}"
            f" et {names.get((VM, PERSON))} ont signé.",
        )

    def test_batch_plain(self, tmp_path: Path, db: Path) -> None:
        """C-batch-plain: bTwoPlain: a.txt STORE, b.txt TWO (Space)."""
        step = Step([STORE, TWO], N2, [SPACE, ENTER, SPACE])
        run = _process(tmp_path, db, step, command="batch")
        assert _counts(run, db, tmp_path, batch=True) == _expected(
            [1, 1], (3, 2, 1), [1, 2], batch=True
        )
