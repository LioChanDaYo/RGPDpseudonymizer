"""The output can never be the mapping database (Story 23.2).

An output that names the mapping database, another name of it (a hard or
symbolic link, a junction, other letter case, a relative path, ``..``) or one
of its SQLite side files (``-wal``, ``-shm``, ``-journal``) is refused after
detection and before the review: no review, nothing saved, one failure row
holding Text 1, the database intact. Before the fix the review ran and the
document was written over the database (or its ``-wal`` file, with
« ✓ Processing Successful »).

Written by the BMAD dev agent (Claude), before the fix. Four classes:
- ``TestProcess`` (P-): a real ``gdpr-pseudo process`` whose ``-o`` is the
  database or one of its names;
- ``TestBatch`` (B-): ``gdpr-pseudo batch`` (``--workers 1`` and
  ``--workers 2`` in this process) with a database named like an output;
- ``TestCheck`` (C-): ``file_handler.check_not_database`` itself;
- ``TestControls`` (K-): what does not change.

Story 21.1's harness (``test_check_output_first.py``): Typer's runner, a
400-column console, every key of the review counted, seeded draws, a
stand-in detector that finds the invented names. Each database starts with
an ordinary first run (two mappings, one success row). The database's state
is read as values (``_state``), never as an uncaught error, and the check is
read with ``getattr``, so each refusal case failed at its first assertion on
the base whatever the base did to the database. Text 1 is the message of
``check_not_database`` (``TestCheck`` compares it with the approved words).
Preconditions call ``pytest.fail("PRE: ...")``, never ``assert``. Invented
names only (Story 10.3a's rule). No child process, no Qt, no spaCy model.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import os
import random
import secrets
import sqlite3
import sys
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import PropertyMock, patch

import pytest
import readchar
from rich.console import Console
from rich.prompt import Confirm, Prompt
from typer.testing import CliRunner

from gdpr_pseudonymizer.cli.commands import batch as batch_module
from gdpr_pseudonymizer.cli.config import load_config
from gdpr_pseudonymizer.cli.main import app
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.data.database import init_database, open_database
from gdpr_pseudonymizer.data.repositories.audit_repository import AuditRepository
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.exceptions import FileProcessingError
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.utils import file_handler
from tests.unit.test_check_output_first import (  # noqa: F401 - _settings: autouse
    _ANSI,
    _WIDE,
    ENV,
    PASSPHRASE,
    POSIX_LINK,
    REVIEW,
    SEED,
    Answers,
    Keys,
    _cleaned,
    _failure_row,
    _fields,
    _InProcessPool,
    _lines,
    _no_typing,
    _settings,
    _success_row,
)

WINDOWS = pytest.mark.skipif(
    sys.platform != "win32",
    reason="letter case, junctions and a -shm written while open: Windows only",
)

PERSON = "PERSON"
SPACY = "spacy"

ORLANE = "Orlane Quistrel"
TERENCE = "Térence Malvoisin"
CELIANE = "Céliane Vaupré"
YSALINE = "Ysaline Corbet"
NAMES = (ORLANE, TERENCE, CELIANE, YSALINE)

PREMIER = "Orlane Quistrel a rencontré Térence Malvoisin."
LETTRE = "Céliane Vaupré signe."
AUTRE = "Ysaline Corbet est venue."
LISTE = "nom,note\nCéliane Vaupré,signe\n"

# Text 1, as approved (Texts for Lionel); {path} is the output as given
TEXT1 = (
    "Cannot write file {path}: it is part of the mapping database, and writing "
    "the document there would destroy it. Choose another output file."
)
# What stands for Text 1 where the check is absent (no TypeError on the base)
NO_CHECK = "<no check_not_database>"
SIDE_FILES = ("-wal", "-shm", "-journal")


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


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
                detector.detect_entities(text)
            ),
        )
    )
    stack.enter_context(patch.object(secrets, "choice", new=random.Random(SEED).choice))


@dataclasses.dataclass
class Run:
    shown: str
    exit_code: int
    keys: int
    # the type of an error that escaped the command (None: none escaped)
    exception: str | None


def _cli(argv: Sequence[str], *, workers_2: bool = False) -> Run:
    """One real command: Space at every key, yes to every question but Story
    10.18's, a 400-column console, seeded draws. An error that escapes the
    command is kept as a value."""
    pressed = Keys()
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
        result = CliRunner().invoke(app, list(argv), env=ENV)
    escaped = result.exception
    return Run(
        _ANSI.sub("", result.output),
        result.exit_code,
        pressed.read,
        (
            None
            if escaped is None or isinstance(escaped, SystemExit)
            else type(escaped).__name__
        ),
    )


def _error_lines(run: Run) -> list[str]:
    """Every « Error: » line (none when the command said it succeeded)."""
    return [line for line in _lines(run.shown) if line.startswith("Error:")]


def _batch_errors(run: Run) -> list[str] | None:
    """The lines under ``batch``'s « Errors: », without their « • »; None
    when there is no « Errors: »."""
    lines = _lines(run.shown)
    if lines.count("Errors:") != 1:
        return None
    errors = []
    for line in lines[lines.index("Errors:") + 1 :]:
        if not line.startswith("• "):
            break
        errors.append(line[2:])
    return errors


def _text1(output: str, db: str) -> str:
    """Text 1 for ``output``, as the code gives it: the message of
    ``check_not_database``, or ``NO_CHECK`` where there is no such check or
    it refuses nothing."""
    check = getattr(file_handler, "check_not_database", None)
    if check is None:
        return NO_CHECK
    try:
        check(output, db)
    except FileProcessingError as error:
        return str(error)
    return NO_CHECK


def _integrity(db: Path) -> str:
    """``PRAGMA integrity_check`` read-only, or the error's type name."""
    try:
        connection = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            return str(connection.execute("PRAGMA integrity_check").fetchone()[0])
        finally:
            connection.close()
    except sqlite3.Error as error:
        return type(error).__name__


def _state(db: Path) -> dict[str, Any]:
    """The database as values: its integrity, whether ``open_database``
    opens it (True, or the error's type name), its mappings (sorted full
    name, type, pseudonym) and its PROCESS rows (oldest first), None when it
    does not open."""
    state: dict[str, Any] = {
        "integrity": _integrity(db),
        "opens": True,
        "mappings": None,
        "operations": None,
    }
    try:
        with open_database(str(db), PASSPHRASE) as session:
            rows = SQLiteMappingRepository(session).find_all()
            mappings = sorted(
                (row.full_name, row.entity_type, row.pseudonym_full) for row in rows
            )
            operations = AuditRepository(session.session).find_operations(
                operation_type="PROCESS"
            )
            ordered = sorted(operations, key=lambda operation: operation.timestamp)
            state["mappings"] = mappings
            state["operations"] = [_fields(operation) for operation in ordered]
    except Exception as error:  # noqa: BLE001 - a lost database is a value here
        state["opens"] = type(error).__name__
    return state


def _pseudonym(state: dict[str, Any], name: str) -> str:
    found = [p for full, _, p in state["mappings"] or [] if full == name]
    _pre(len(found) == 1, f"one row for {name!r}")
    return found[0]


def _holding(folder: Path, text: str) -> list[str]:
    """The files under ``folder`` whose bytes hold ``text`` (UTF-8)."""
    wanted = text.encode("utf-8")
    return sorted(
        path.relative_to(folder).as_posix()
        for path in folder.rglob("*")
        if path.is_file() and wanted in path.read_bytes()
    )


def _seed(folder: Path, db: Path) -> dict[str, Any]:
    """An ordinary first run into ``db`` (two mappings, one success row);
    the database's state after it."""
    premier = folder / "premier.txt"
    premier.write_text(PREMIER, encoding="utf-8")
    run = _cli(
        [
            "process",
            str(premier),
            "--db",
            str(db),
            "-o",
            str(folder / "premier_sortie.txt"),
        ]
    )
    _pre(run.exit_code == 0, f"the first run succeeded: {run.shown!r}")
    state = _state(db)
    _pre(
        state["integrity"] == "ok"
        and state["opens"] is True
        and [(n, t) for n, t, _ in state["mappings"]]
        == [(ORLANE, PERSON), (TERENCE, PERSON)]
        and state["operations"] == [_success_row(premier, 2)],
        f"the database holds the first run: {state!r}",
    )
    return state


def _junction(target: Path, link: Path, request: pytest.FixtureRequest) -> None:
    """A junction ``link`` to the folder ``target`` (no admin right needed),
    removed when the case ends (``os.rmdir`` removes the junction only)."""
    import _winapi  # Windows only

    _winapi.CreateJunction(str(target), str(link))
    request.addfinalizer(lambda: os.rmdir(link))
    _pre(os.path.isdir(link), f"the junction {link.name} was made")


@dataclasses.dataclass
class Case:
    folder: Path
    db: Path
    source: Path
    # the database's state before the run
    before: dict[str, Any]


def _case(tmp_path: Path, *, tabular: bool = False) -> Case:
    """The folder « cas »: the seeded database ``mappings.db`` and the input
    (``lettre.txt``, or ``liste.csv``), holding Céliane Vaupré."""
    folder = tmp_path / "cas"
    folder.mkdir()
    db = folder / "mappings.db"
    before = _seed(folder, db)
    if tabular:
        source = folder / "liste.csv"
        source.write_text(LISTE, encoding="utf-8")
    else:
        source = folder / "lettre.txt"
        source.write_text(LETTRE, encoding="utf-8")
    _pre(CELIANE in source.read_text(encoding="utf-8"), "the input holds the name")
    return Case(folder, db, source, before)


def _process_refused(case: Case, output: str, db_arg: str | None = None) -> None:
    """``process <input> [--db] -o output`` is refused before the review,
    with Text 1 naming ``output`` as the code gets it; the database intact,
    one failure row; the document written nowhere. ``db_arg`` None: the
    database given absolute; "" : no ``--db`` (the config's default)."""
    expected = _text1(str(Path(output)), str(case.db))
    argv = ["process", str(case.source)]
    if db_arg is None:
        argv += ["--db", str(case.db)]
    elif db_arg:
        argv += ["--db", db_arg]
    run = _cli([*argv, "-o", output])
    message = _cleaned(expected)

    # 1. Refused before the review, with Text 1
    assert (run.exit_code, _error_lines(run), run.keys, run.exception) == (
        1,
        [f"Error: {message}"],
        0,
        None,
    )
    # 2. The database intact: no new mapping, one failure row
    assert _state(case.db) == {
        **case.before,
        "operations": [*case.before["operations"], _failure_row(case.source, message)],
    }
    # 3. The document written nowhere
    assert _holding(case.folder, CELIANE) == [case.source.name]


# ---------------------------------------------------------------------------
# TestProcess (P-, 16 cases)
# ---------------------------------------------------------------------------


class TestProcess:
    """``gdpr-pseudo process`` whose ``-o`` is the database or one of its
    names."""

    def test_p_db(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        _process_refused(case, str(case.db))

    def test_p_default(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        # No --db: the database is the config's default, mappings.db in the
        # current folder
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        default = load_config().database.path
        _pre(
            os.path.exists(default) and os.path.samefile(default, case.db),
            f"the default database is {case.db}: {default!r}",
        )
        _process_refused(case, "mappings.db", db_arg="")

    def test_p_csv(self, tmp_path: Path) -> None:
        case = _case(tmp_path, tabular=True)
        _process_refused(case, str(case.db))

    def test_p_wal(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        _process_refused(case, str(case.db) + "-wal")

    def test_p_journal(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        _process_refused(case, str(case.db) + "-journal")

    @WINDOWS
    def test_p_shm(self, tmp_path: Path) -> None:
        # Windows only: elsewhere SQLite maps -shm into memory, and writing
        # over it on the base may stop the process (Decisions Recorded)
        case = _case(tmp_path)
        _process_refused(case, str(case.db) + "-shm")

    def test_p_wal_rel(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        _process_refused(case, "mappings.db-wal")

    @WINDOWS
    def test_p_wal_case(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        output = str(case.folder / "MAPPINGS.DB-WAL")
        _pre(
            os.path.normcase(output) == os.path.normcase(str(case.db) + "-wal"),
            "the name is the -wal file's in other letter case",
        )
        _process_refused(case, output)

    def test_p_hardlink(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        link = case.folder / "lien.db"
        os.link(case.db, link)
        _pre(os.path.samefile(link, case.db), "lien.db is the database")
        _process_refused(case, str(link))

    @POSIX_LINK
    def test_p_symlink(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        link = case.folder / "symbole.db"
        os.symlink(case.db, link)
        _pre(os.path.samefile(link, case.db), "symbole.db is the database")
        _process_refused(case, str(link))

    @WINDOWS
    def test_p_junction(self, tmp_path: Path, request: pytest.FixtureRequest) -> None:
        case = _case(tmp_path)
        junction = tmp_path / "jonction"
        _junction(case.folder, junction, request)
        output = junction / "mappings.db"
        _pre(os.path.samefile(output, case.db), "the junction leads to the database")
        _process_refused(case, str(output))

    @WINDOWS
    def test_p_junction_wal(
        self, tmp_path: Path, request: pytest.FixtureRequest
    ) -> None:
        case = _case(tmp_path)
        junction = tmp_path / "jonction"
        _junction(case.folder, junction, request)
        output = junction / "mappings.db-wal"
        _pre(
            os.path.normcase(os.path.realpath(output))
            == os.path.normcase(os.path.realpath(str(case.db) + "-wal")),
            "the junction leads to the database's -wal name",
        )
        _process_refused(case, str(output))

    @WINDOWS
    def test_p_case(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        output = case.folder / "MAPPINGS.DB"
        _pre(os.path.samefile(output, case.db), "MAPPINGS.DB is the database")
        _process_refused(case, str(output))

    def test_p_rel(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        _pre(os.path.samefile("mappings.db", case.db), "mappings.db is the database")
        _process_refused(case, "mappings.db")

    def test_p_dotdot(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        (case.folder / "sous").mkdir()
        output = case.folder / "sous" / ".." / "mappings.db"
        _pre(os.path.samefile(output, case.db), "sous/../mappings.db is the database")
        _process_refused(case, str(output))

    def test_p_new_db(self, tmp_path: Path) -> None:
        # --db neuve.db -o neuve.db, no database yet: the command line makes
        # it, then the output is refused; it holds the failure row only
        # (Known limitation 1)
        folder = tmp_path / "cas"
        folder.mkdir()
        db = folder / "neuve.db"
        source = folder / "lettre.txt"
        source.write_text(LETTRE, encoding="utf-8")
        _pre(not db.exists(), "no database yet")
        expected = _text1(str(db), str(db))
        run = _cli(["process", str(source), "--db", str(db), "-o", str(db)])
        message = _cleaned(expected)

        assert (run.exit_code, _error_lines(run), run.keys, run.exception) == (
            1,
            [f"Error: {message}"],
            0,
            None,
        )
        assert _state(db) == {
            "integrity": "ok",
            "opens": True,
            "mappings": [],
            "operations": [_failure_row(source, message)],
        }
        assert _holding(folder, CELIANE) == [source.name]


# ---------------------------------------------------------------------------
# TestBatch (B-, 2 cases)
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class Lot:
    inputs: Path
    out: Path
    db: Path
    autre: Path
    lettre: Path
    before: dict[str, Any]


def _lot(tmp_path: Path, *, db_named: bool) -> Lot:
    """``in/autre.txt`` and ``in/lettre.txt``, the output folder ``out``; the
    database named like lettre's output (``out/lettre_pseudonymized.txt``,
    QA's case) or an ordinary ``base/mappings.db``."""
    folder = tmp_path / "cas"
    inputs, out = folder / "in", folder / "out"
    inputs.mkdir(parents=True)
    out.mkdir()
    if db_named:
        db = out / "lettre_pseudonymized.txt"
    else:
        (folder / "base").mkdir()
        db = folder / "base" / "mappings.db"
    before = _seed(folder, db)
    autre, lettre = inputs / "autre.txt", inputs / "lettre.txt"
    autre.write_text(AUTRE, encoding="utf-8")
    lettre.write_text(LETTRE, encoding="utf-8")
    return Lot(inputs, out, db, autre, lettre, before)


def _batch_argv(lot: Lot, workers: int) -> list[str]:
    return [
        "batch",
        str(lot.inputs),
        "--db",
        str(lot.db),
        "-o",
        str(lot.out),
        "--workers",
        str(workers),
    ]


def _by_file(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(rows, key=lambda row: str(row["files_processed"]))


class TestBatch:
    """The database named like lettre's output: lettre is refused before its
    review, autre is written."""

    def _refused(self, tmp_path: Path, workers: int) -> None:
        lot = _lot(tmp_path, db_named=True)
        # the output path as the command builds it (cli/commands/batch.py)
        expected = _text1(str(lot.out / "lettre_pseudonymized.txt"), str(lot.db))
        run = _cli(_batch_argv(lot, workers), workers_2=workers == 2)
        message = _cleaned(expected)

        # 1. lettre refused with Text 1; only autre reviewed (sequential)
        assert (_batch_errors(run), run.shown.count(REVIEW), run.exception) == (
            [f"lettre.txt: {message}"],
            1 if workers == 1 else 0,
            None,
        )
        # 2. The database intact: autre's name and row, lettre's failure row
        after = _state(lot.db)
        assert (after["integrity"], after["opens"]) == ("ok", True)
        assert [(n, t) for n, t, _ in after["mappings"]] == sorted(
            [(ORLANE, PERSON), (TERENCE, PERSON), (YSALINE, PERSON)]
        )
        assert [m for m in after["mappings"] if m[0] != YSALINE] == (
            lot.before["mappings"]
        )
        operations = after["operations"]
        assert operations[:1] == lot.before["operations"]
        assert _by_file(operations[1:]) == _by_file(
            [_success_row(lot.autre, 1), _failure_row(lot.lettre, message)]
        )
        # 3. autre written
        assert (lot.out / "autre_pseudonymized.txt").read_text(encoding="utf-8") == (
            f"{_pseudonym(after, YSALINE)} est venue."
        )

    def test_b_seq(self, tmp_path: Path) -> None:
        self._refused(tmp_path, workers=1)

    def test_b_par(self, tmp_path: Path) -> None:
        self._refused(tmp_path, workers=2)


# ---------------------------------------------------------------------------
# TestCheck (C-, 21 cases)
# ---------------------------------------------------------------------------


def _outcome(output: str, db: str) -> str:
    """What ``check_not_database`` does with ``output``: « refused: <its
    message> », « accepted », or « absent » (no such check)."""
    check = getattr(file_handler, "check_not_database", None)
    if check is None:
        return "absent"
    try:
        check(output, db)
    except FileProcessingError as error:
        return f"refused: {error}"
    return "accepted"


def _refused_as(output: str) -> str:
    return f"refused: {TEXT1.format(path=output)}"


@pytest.fixture
def base(tmp_path: Path) -> Path:
    """A database ``cas/mappings.db`` (made, closed)."""
    folder = tmp_path / "cas"
    folder.mkdir()
    db = folder / "mappings.db"
    init_database(str(db), PASSPHRASE)
    _pre(db.is_file(), "the database was made")
    return db


class TestCheck:
    """``file_handler.check_not_database(file_path, db_path)``."""

    # Refused, Text 1 naming the path as given

    def test_c_db(self, base: Path) -> None:
        assert _outcome(str(base), str(base)) == _refused_as(str(base))

    @pytest.mark.parametrize("suffix", SIDE_FILES, ids=["wal", "shm", "journal"])
    def test_c_side_file(self, base: Path, suffix: str) -> None:
        # C-wal, C-shm, C-journal: the side file absent (the database closed)
        output = str(base) + suffix
        _pre(not os.path.exists(output), f"no {suffix} file")
        assert _outcome(output, str(base)) == _refused_as(output)

    @pytest.mark.parametrize("suffix", ["-wal", "-shm"], ids=["wal", "shm"])
    def test_c_side_file_open(self, base: Path, suffix: str) -> None:
        # C-wal-open, C-shm-open: the database open (and read), so its side
        # files exist
        output = str(base) + suffix
        with open_database(str(base), PASSPHRASE) as session:
            SQLiteMappingRepository(session).find_all()
            _pre(os.path.exists(output), f"the {suffix} file exists while open")
            found = _outcome(output, str(base))
        assert found == _refused_as(output)

    def test_c_hardlink(self, base: Path) -> None:
        link = base.parent / "lien.db"
        os.link(base, link)
        _pre(os.path.samefile(link, base), "lien.db is the database")
        assert _outcome(str(link), str(base)) == _refused_as(str(link))

    def test_c_rel(self, base: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(base.parent)
        assert _outcome("mappings.db", str(base)) == _refused_as("mappings.db")

    def test_c_dotdot(self, base: Path) -> None:
        (base.parent / "sous").mkdir()
        output = str(base.parent / "sous" / ".." / "mappings.db")
        _pre(os.path.samefile(output, base), "sous/../mappings.db is the database")
        assert _outcome(output, str(base)) == _refused_as(output)

    def test_c_wal_rel(self, base: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(base.parent)
        assert _outcome("mappings.db-wal", str(base)) == _refused_as("mappings.db-wal")

    @POSIX_LINK
    def test_c_symlink(self, base: Path) -> None:
        link = base.parent / "symbole.db"
        os.symlink(base, link)
        _pre(os.path.samefile(link, base), "symbole.db is the database")
        assert _outcome(str(link), str(base)) == _refused_as(str(link))

    @WINDOWS
    def test_c_case(self, base: Path) -> None:
        output = str(base.parent / "MAPPINGS.DB")
        _pre(os.path.samefile(output, base), "MAPPINGS.DB is the database")
        assert _outcome(output, str(base)) == _refused_as(output)

    @WINDOWS
    def test_c_wal_case(self, base: Path) -> None:
        output = str(base.parent / "MAPPINGS.DB-WAL")
        assert _outcome(output, str(base)) == _refused_as(output)

    # Accepted

    def test_c_new(self, base: Path) -> None:
        output = str(base.parent / "sortie.txt")
        _pre(not os.path.exists(output), "a new name")
        assert _outcome(output, str(base)) == "accepted"

    def test_c_other(self, base: Path) -> None:
        other = base.parent / "autre.txt"
        other.write_text(AUTRE, encoding="utf-8")
        _pre(not os.path.samefile(other, base), "another file")
        assert _outcome(str(other), str(base)) == "accepted"

    def test_c_folder(self, base: Path) -> None:
        assert _outcome(str(base.parent), str(base)) == "accepted"

    @pytest.mark.parametrize(
        "name",
        ["mappings.db.txt", "mappings.db-walx", "mappings.dbwal"],
        ids=["dot-txt", "walx", "dbwal"],
    )
    def test_c_near(self, base: Path, name: str) -> None:
        assert _outcome(str(base.parent / name), str(base)) == "accepted"

    def test_c_other_db(self, base: Path, tmp_path: Path) -> None:
        # Another database's side-file name
        other = tmp_path / "autre"
        other.mkdir()
        init_database(str(other / "mappings.db"), PASSPHRASE)
        output = str(other / "mappings.db-wal")
        assert _outcome(output, str(base)) == "accepted"

    def test_c_no_db(self, base: Path) -> None:
        assert _outcome(str(base), "") == "accepted"


# ---------------------------------------------------------------------------
# TestControls (K-, the controls)
# ---------------------------------------------------------------------------


class TestControls:
    """Outputs that are not the database: written as today."""

    def test_k_ok(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        output = case.folder / "sortie.txt"
        run = _cli(
            ["process", str(case.source), "--db", str(case.db), "-o", str(output)]
        )
        after = _state(case.db)

        assert (run.exit_code, _error_lines(run), run.exception) == (0, [], None)
        assert run.keys > 0
        assert after["operations"] == [
            *case.before["operations"],
            _success_row(case.source, 1),
        ]
        assert output.read_text(encoding="utf-8") == (
            f"{_pseudonym(after, CELIANE)} signe."
        )

    def test_k_ok_csv(self, tmp_path: Path) -> None:
        case = _case(tmp_path, tabular=True)
        output = case.folder / "liste_sortie.csv"
        run = _cli(
            ["process", str(case.source), "--db", str(case.db), "-o", str(output)]
        )
        after = _state(case.db)

        assert (run.exit_code, _error_lines(run), run.exception) == (0, [], None)
        assert after["operations"] == [
            *case.before["operations"],
            _success_row(case.source, 1),
        ]
        written = output.read_text(encoding="utf-8-sig")
        assert list(csv.reader(io.StringIO(written))) == [
            ["nom", "note"],
            [_pseudonym(after, CELIANE), "signe"],
        ]

    def test_k_batch(self, tmp_path: Path) -> None:
        lot = _lot(tmp_path, db_named=False)
        run = _cli(_batch_argv(lot, 1))
        after = _state(lot.db)

        assert (_batch_errors(run), run.shown.count(REVIEW), run.exception) == (
            None,
            2,
            None,
        )
        assert after["operations"][:1] == lot.before["operations"]
        assert _by_file(after["operations"][1:]) == _by_file(
            [_success_row(lot.autre, 1), _success_row(lot.lettre, 1)]
        )
        assert [
            (lot.out / "autre_pseudonymized.txt").read_text(encoding="utf-8"),
            (lot.out / "lettre_pseudonymized.txt").read_text(encoding="utf-8"),
        ] == [
            f"{_pseudonym(after, YSALINE)} est venue.",
            f"{_pseudonym(after, CELIANE)} signe.",
        ]


# ---------------------------------------------------------------------------
# TestWindowsSpellings (W-, QA's REL-232-01) and TestPosixNames
# ---------------------------------------------------------------------------

POSIX = pytest.mark.skipif(
    sys.platform == "win32",
    reason="a trailing dot or space, or a colon, is part of a file name outside Windows",
)
# The spellings Windows takes as the same file when it opens it (QA's
# REL-232-01): a trailing dot, a trailing space, the \\?\ prefix, the admin
# share \\localhost\<drive>$, the default stream ::$DATA
WIN_SPELLINGS = ("dot", "space", "ext", "unc", "ads")


def _unc(path: str) -> str:
    """``path`` through the admin share: ``\\\\localhost\\C$\\...``."""
    drive, rest = os.path.splitdrive(path)
    return "\\\\localhost\\" + drive[0] + "$" + rest


def _spelled(kind: str, path: str) -> str:
    """``path`` in one of Windows' other spellings of it."""
    if kind == "dot":
        return path + "."
    if kind == "space":
        return path + " "
    if kind == "ext":
        return "\\\\?\\" + path
    if kind == "unc":
        folder = _unc(os.path.dirname(path))
        if not os.path.isdir(folder):
            pytest.skip(f"the admin share is not reachable here: {folder}")
        return _unc(path)
    if kind == "ads":
        return path + "::$DATA"
    raise ValueError(kind)


@WINDOWS
class TestWindowsSpellings:
    """Windows' other spellings of the database and of its side files."""

    @pytest.mark.parametrize("kind", WIN_SPELLINGS)
    def test_w_process_wal(self, tmp_path: Path, kind: str) -> None:
        case = _case(tmp_path)
        _process_refused(case, _spelled(kind, str(case.db) + "-wal"))

    @pytest.mark.parametrize("kind", WIN_SPELLINGS)
    def test_w_process_db(self, tmp_path: Path, kind: str) -> None:
        case = _case(tmp_path)
        _process_refused(case, _spelled(kind, str(case.db)))

    @pytest.mark.parametrize("suffix", SIDE_FILES, ids=["wal", "shm", "journal"])
    @pytest.mark.parametrize("kind", WIN_SPELLINGS)
    def test_w_check_side_file(self, base: Path, kind: str, suffix: str) -> None:
        output = _spelled(kind, str(base) + suffix)
        _pre(not os.path.exists(str(base) + suffix), f"no {suffix} file")
        assert _outcome(output, str(base)) == _refused_as(output)

    @pytest.mark.parametrize("kind", WIN_SPELLINGS)
    def test_w_check_new_db(self, tmp_path: Path, kind: str) -> None:
        # The database not there yet (--db neuve.db -o neuve.db)
        folder = tmp_path / "cas"
        folder.mkdir()
        db = folder / "neuve.db"
        output = _spelled(kind, str(db))
        _pre(not db.exists(), "no database yet")
        assert _outcome(output, str(db)) == _refused_as(output)

    @pytest.mark.parametrize("kind", WIN_SPELLINGS)
    def test_w_check_other_folder(self, base: Path, tmp_path: Path, kind: str) -> None:
        # Control: the same spellings of another database's side file
        other = tmp_path / "autre"
        other.mkdir()
        init_database(str(other / "mappings.db"), PASSPHRASE)
        output = _spelled(kind, str(other / "mappings.db") + "-wal")
        assert _outcome(output, str(base)) == "accepted"

    @pytest.mark.parametrize(
        "name",
        [
            "mappings.db-wal.txt",
            "mappings.db-wal.x",
            "mappings.db-walx ",
            "lien.db-wal",
        ],
        ids=["wal-txt", "wal-dot-x", "walx-space", "other-stem"],
    )
    def test_w_check_near(self, base: Path, name: str) -> None:
        # Control: names that stay other files once Windows has normalised them
        assert _outcome(str(base.parent / name), str(base)) == "accepted"


@POSIX
class TestPosixNames:
    """Outside Windows these names are other files: they are written."""

    @pytest.mark.parametrize(
        "name",
        ["mappings.db-wal.", "mappings.db-wal ", "mappings.db-wal::$DATA"],
        ids=["dot", "space", "ads"],
    )
    def test_x_check_other_file(self, base: Path, name: str) -> None:
        assert _outcome(str(base.parent / name), str(base)) == "accepted"


# ---------------------------------------------------------------------------
# TestDanglingLinks (L-, Codex review 1's P1; Linux and macOS)
# ---------------------------------------------------------------------------


def _dangling(link: Path, target: str) -> None:
    """A symbolic link ``link`` to ``target`` (relative to the link's folder
    unless absolute), which does not exist."""
    os.symlink(target, link)
    _pre(
        os.path.islink(link) and os.readlink(link) == target,
        f"{link.name} is a link to {target}",
    )
    _pre(not os.path.exists(link), f"{link.name} leads nowhere yet")


@POSIX_LINK
class TestDanglingLinks:
    """An output that is a symbolic link to a database file not there yet."""

    # The check itself

    @pytest.mark.parametrize("suffix", SIDE_FILES, ids=["wal", "shm", "journal"])
    def test_l_check_side_file(self, base: Path, suffix: str) -> None:
        # Codex's example: ln -s mappings.db-wal output.txt
        link = base.parent / "sortie.txt"
        _dangling(link, "mappings.db" + suffix)
        assert _outcome(str(link), str(base)) == _refused_as(str(link))

    def test_l_check_new_db(self, tmp_path: Path) -> None:
        folder = tmp_path / "cas"
        folder.mkdir()
        db = folder / "neuve.db"
        link = folder / "sortie.txt"
        _dangling(link, str(db))
        assert _outcome(str(link), str(db)) == _refused_as(str(link))

    def test_l_check_chain(self, base: Path) -> None:
        # sortie.txt -> lien.txt -> mappings.db-wal
        _dangling(base.parent / "lien.txt", "mappings.db-wal")
        link = base.parent / "sortie.txt"
        _dangling(link, "lien.txt")
        assert _outcome(str(link), str(base)) == _refused_as(str(link))

    def test_l_check_absolute_target(self, base: Path) -> None:
        link = base.parent / "sortie.txt"
        _dangling(link, str(base) + "-wal")
        assert _outcome(str(link), str(base)) == _refused_as(str(link))

    def test_l_check_relative_target_elsewhere(self, base: Path) -> None:
        # The target is relative to the link's own folder: sous/../
        (base.parent / "sous").mkdir()
        link = base.parent / "sous" / "sortie.txt"
        _dangling(link, os.path.join("..", "mappings.db-wal"))
        assert _outcome(str(link), str(base)) == _refused_as(str(link))

    def test_l_check_unrelated(self, base: Path) -> None:
        # Control: a link to another missing file
        link = base.parent / "sortie.txt"
        _dangling(link, "cible.txt")
        assert _outcome(str(link), str(base)) == "accepted"

    # The command line

    @pytest.mark.parametrize("suffix", ["-wal", "-journal"], ids=["wal", "journal"])
    def test_l_process_side_file(self, tmp_path: Path, suffix: str) -> None:
        # -shm is left to the check: SQLite maps it into memory here
        case = _case(tmp_path)
        link = case.folder / "sortie.txt"
        _dangling(link, "mappings.db" + suffix)
        _process_refused(case, str(link))

    def test_l_process_chain(self, tmp_path: Path) -> None:
        case = _case(tmp_path)
        _dangling(case.folder / "lien.txt", "mappings.db-wal")
        link = case.folder / "sortie.txt"
        _dangling(link, "lien.txt")
        _process_refused(case, str(link))

    def test_l_process_new_db(self, tmp_path: Path) -> None:
        # --db neuve.db with -o a link to it: the command line makes the
        # database before the check, so the link then leads to it (refused
        # already before Codex review 1)
        folder = tmp_path / "cas"
        folder.mkdir()
        db = folder / "neuve.db"
        source = folder / "lettre.txt"
        source.write_text(LETTRE, encoding="utf-8")
        link = folder / "sortie.txt"
        _dangling(link, str(db))
        run = _cli(["process", str(source), "--db", str(db), "-o", str(link)])
        message = _cleaned(TEXT1.format(path=str(link)))

        assert (run.exit_code, _error_lines(run), run.keys, run.exception) == (
            1,
            [f"Error: {message}"],
            0,
            None,
        )
        assert _state(db) == {
            "integrity": "ok",
            "opens": True,
            "mappings": [],
            "operations": [_failure_row(source, message)],
        }

    def test_l_process_unrelated(self, tmp_path: Path) -> None:
        # Control: a link to another missing file is written through
        case = _case(tmp_path)
        link = case.folder / "sortie.txt"
        _dangling(link, "cible.txt")
        run = _cli(["process", str(case.source), "--db", str(case.db), "-o", str(link)])
        after = _state(case.db)

        assert (run.exit_code, _error_lines(run), run.exception) == (0, [], None)
        assert (os.path.islink(link), os.readlink(link)) == (True, "cible.txt")
        assert (case.folder / "cible.txt").read_text(encoding="utf-8") == (
            f"{_pseudonym(after, CELIANE)} signe."
        )


# ---------------------------------------------------------------------------
# TestDatabaseSpellings (N-, Codex review 2's P1; Windows only)
# ---------------------------------------------------------------------------

# The database named with Windows' other spellings (--db)
DB_SPELLINGS = ("dot", "space", "ext", "unc")
XFAIL_DB = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 23.2 tests first: the side files follow the database name as given",
)
# dot and space fail on the head (the side files built from the name as
# given); \\?\ and the admin share already lead to the same folder and name
DB_KINDS = [
    pytest.param("dot", marks=XFAIL_DB),
    pytest.param("space", marks=XFAIL_DB),
    "ext",
    "unc",
]
# --db with \\?\ cannot be opened by the database layer at all (« unable to
# open database file »): not a database a user can work with, so not run
# through the command line
DB_KINDS_CLI = [
    pytest.param("dot", marks=XFAIL_DB),
    pytest.param("space", marks=XFAIL_DB),
    "unc",
]


@WINDOWS
class TestDatabaseSpellings:
    """``--db`` in another spelling of the database: its side files are the
    ones SQLite opens, next to the database as Windows opens it."""

    @pytest.mark.parametrize("suffix", SIDE_FILES, ids=["wal", "shm", "journal"])
    @pytest.mark.parametrize("kind", DB_KINDS)
    def test_n_check_side_file(self, base: Path, kind: str, suffix: str) -> None:
        output = str(base) + suffix
        _pre(not os.path.exists(output), f"no {suffix} file")
        assert _outcome(output, _spelled(kind, str(base))) == _refused_as(output)

    @pytest.mark.parametrize("kind", DB_SPELLINGS)
    def test_n_check_db(self, base: Path, kind: str) -> None:
        # The database file itself, under every spelling of --db
        assert _outcome(str(base), _spelled(kind, str(base))) == _refused_as(str(base))

    @pytest.mark.parametrize(
        "name",
        ["mappings.db-wal.txt", "mappings.db.-walx", "mappings.dbwal"],
        ids=["wal-txt", "dot-walx", "dbwal"],
    )
    @pytest.mark.parametrize("kind", ["dot", "space"])
    def test_n_check_near(self, base: Path, kind: str, name: str) -> None:
        # Control: other files next to the database
        output = str(base.parent / name)
        assert _outcome(output, _spelled(kind, str(base))) == "accepted"

    @pytest.mark.parametrize("suffix", SIDE_FILES, ids=["wal", "shm", "journal"])
    @pytest.mark.parametrize("kind", DB_KINDS_CLI)
    def test_n_process_side_file(self, tmp_path: Path, kind: str, suffix: str) -> None:
        # Codex's example: --db C:\...\mappings.db. -o C:\...\mappings.db-wal
        case = _case(tmp_path)
        _process_refused(
            case, str(case.db) + suffix, db_arg=_spelled(kind, str(case.db))
        )

    @pytest.mark.parametrize("kind", ["dot", "space"])
    def test_n_process_near(self, tmp_path: Path, kind: str) -> None:
        # Control: a file whose name only looks like a side file is written
        case = _case(tmp_path)
        output = case.folder / "mappings.db-wal.txt"
        run = _cli(
            [
                "process",
                str(case.source),
                "--db",
                _spelled(kind, str(case.db)),
                "-o",
                str(output),
            ]
        )
        after = _state(case.db)

        assert (run.exit_code, _error_lines(run), run.exception) == (0, [], None)
        assert output.read_text(encoding="utf-8") == (
            f"{_pseudonym(after, CELIANE)} signe."
        )
