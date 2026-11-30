"""Story 18.1: every command exits 0, does its work and prints all its output
when that output goes to a file or a pipe on Windows.

Written by the BMAD dev agent (Claude). Each command runs the real
``gdpr-pseudo`` entry (``cli_main``) in a child process
(``cli_output_to_file_child.py``), with its standard output and error sent to
files (F, one file in F3) or through pipes in the cp1252 code page (P), and
the encoding variables removed from the child's environment, as a user's
``>`` gives it on Windows. Only detection (a stand-in that finds the invented
names below) and the review's keys are replaced there.

Each F and P case is compared with its U run: the same command on a UTF-8
stream (the child switches its streams to UTF-8 first, standing in for a
console window). The K tests are controls that pass before and after the
fix. Preconditions call ``pytest.fail("PRE: ...")``, never ``assert``; the
first ``assert`` after them is the expected failure on the unfixed code.

Invented names only; every other word fed to the code is a main-corpus word.
No spaCy model, no Qt.
"""

from __future__ import annotations

import codecs
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from gdpr_pseudonymizer.data.database import init_database, open_database
from gdpr_pseudonymizer.data.models import Entity, Operation
from gdpr_pseudonymizer.data.repositories.audit_repository import AuditRepository
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)

PASSPHRASE = "zorbalia_out181_A_7!"
WRONG_PASSPHRASE = "zorbalia_out181_B_8!"
CHILD = Path(__file__).with_name("cli_output_to_file_child.py")
REPO = Path(__file__).resolve().parents[2]
TIMEOUT = 120
WINDOWS = sys.platform == "win32"

XFAIL_REASON = "Story 18.1 tests first: output sent to a file on Windows is cp1252"
P_SKIP_REASON = (
    "Story 18.1 acts on Windows only; a cp1252 stream elsewhere keeps "
    "today's behaviour"
)
K5_SKIP_REASON = "Story 18.1: a cp1252 pipe is a Windows case"
K6_SKIP_REASON = "Story 18.1: on Windows a cp1252 stream is switched to UTF-8"

# ---------------------------------------------------------------------------
# Invented names (Dev Notes "Test strings")
# ---------------------------------------------------------------------------

ZQ = "Zorbal Quentrix"
LZ = "Łorvel Zbrontix"  # U+0141, outside cp1252
ZV = "Zorbaville"
ZT = "Zorbtech"
VM = "Vorlan Mestrix"
XB = "Xantor Brontel"
QD = "Quilla Dorn"
PD = "Pivel Drumox"
OWN = "Zorvane Quellix"
OWN_PSEUDONYM = "Zorvane Brontel"

CHILD_NAMES = [
    [ZQ, "PERSON"],
    [LZ, "PERSON"],
    [ZV, "LOCATION"],
    [ZT, "ORG"],
    [VM, "PERSON"],
    [XB, "PERSON"],
    [QD, "PERSON"],
    [PD, "PERSON"],
]

Row = tuple[str, str, str, str | None, str | None, str | None, str | None]

# (type, name, pseudonym, first, last, pseudonym first, pseudonym last)
ROWS: list[Row] = [
    ("PERSON", ZQ, "Vorlan Drumox", "Zorbal", "Quentrix", "Vorlan", "Drumox"),
    ("PERSON", LZ, "Quilla Mestrix", "Łorvel", "Zbrontix", "Quilla", "Mestrix"),
    ("LOCATION", ZV, "Quellix", None, None, None, None),
    ("ORG", ZT, "Brontel", None, None, None, None),
    ("PERSON", VM, "Pivel Zbrontix", "Vorlan", "Mestrix", "Pivel", "Zbrontix"),
    ("PERSON", XB, "Zorbal Dorn", "Xantor", "Brontel", "Zorbal", "Dorn"),
    ("PERSON", QD, "Xantor Quentrix", "Quilla", "Dorn", "Xantor", "Quentrix"),
    ("PERSON", PD, "Vorlan Zbrontix", "Pivel", "Drumox", "Vorlan", "Zbrontix"),
    # the own-word row (Story 11.7): its pseudonym holds a word of its name
    ("PERSON", OWN, OWN_PSEUDONYM, "Zorvane", "Quellix", "Zorvane", "Brontel"),
]
FIXTURE_PSEUDONYMS = {p for row in ROWS for p in row[2:3] + row[5:7] if p}

DOCUMENTS = {
    "doc.txt": f"{ZQ} travaille à {ZV}.\n{LZ} a signé le contrat de {ZT}.\n",
    "in_par/a.txt": f"{VM} travaille à {ZV}.\n",
    "in_par/b.txt": f"{XB} a signé le contrat de {ZT}.\n",
    "in_seq/c.txt": f"{QD} travaille à {ZV}.\n",
    "in_seq/d.txt": f"{PD} a signé le contrat de {ZT}.\n",
}
ANSWERS = {
    "y1.txt": "y\n" + "n\n" * 11,
    "y2.txt": "y\ny\n" + "n\n" * 10,
    "yes.txt": "y\n" * 12,
}

# Symbols the source writes that are hard to read in an editor
WARNING_SIGN = chr(0x26A0) + chr(0xFE0F)
CLIPBOARD = chr(0x1F4CB)

# ---------------------------------------------------------------------------
# The fixture: built once in the test process, never through the command
# line; every run gets its own copy of the folder
# ---------------------------------------------------------------------------


def _entity(row: Row) -> Entity:
    entity_type, name, pseudonym, first, last, part_first, part_last = row
    return Entity(
        entity_type=entity_type,
        full_name=name,
        pseudonym_full=pseudonym,
        first_name=first,
        last_name=last,
        pseudonym_first=part_first,
        pseudonym_last=part_last,
        theme="neutral",
    )


@dataclass
class DbState:
    names: list[str]
    pseudonyms: dict[str, str]
    parts: set[str]
    operations: list[str]


def _db_state(db: Path) -> DbState:
    with open_database(str(db), PASSPHRASE) as session:
        rows = SQLiteMappingRepository(session).find_all()
        operations = AuditRepository(session.session).find_operations()
        return DbState(
            names=[row.full_name for row in rows],
            pseudonyms={row.full_name: row.pseudonym_full for row in rows},
            parts={
                part
                for row in rows
                for part in (
                    row.pseudonym_full,
                    row.pseudonym_first,
                    row.pseudonym_last,
                )
                if part
            },
            operations=[op.operation_type for op in operations],
        )


@pytest.fixture(scope="session")
def fixture_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("fx181")
    mappings = folder / "mappings.db"
    init_database(str(mappings), PASSPHRASE)
    with open_database(str(mappings), PASSPHRASE) as session:
        repo = SQLiteMappingRepository(session)
        for row in ROWS:
            repo.save(_entity(row))
        audit = AuditRepository(session.session)
        for _ in range(3):
            audit.log_operation(
                Operation(
                    operation_type="PROCESS",
                    files_processed=["doc.txt"],
                    model_name="spacy",
                    model_version="3.8.0",
                    theme_selected="neutral",
                    entity_count=4,
                    processing_time_seconds=0.5,
                    success=True,
                    error_message=None,
                )
            )
    for name in ("new.db", "target.db"):
        init_database(str(folder / name), PASSPHRASE)
    for rel, text in {**DOCUMENTS, **ANSWERS}.items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    if any(folder.glob("mappings.db-*")):
        pytest.fail("PRE: the fixture database left a journal file beside it")
    shutil.copy(mappings, folder / "gone.db")
    state = _db_state(folder / "gone.db")
    if sorted(state.names) != sorted(row[1] for row in ROWS):
        pytest.fail(f"PRE: the fixture holds {state.names}")
    if state.operations != ["PROCESS"] * 3:
        pytest.fail(f"PRE: the fixture's operations are {state.operations}")
    return folder


# ---------------------------------------------------------------------------
# Running the child
# ---------------------------------------------------------------------------

# mode -> (folder name, stream, UTF-8 stream in the child). Folder names have
# the same length, so a path Rich cuts is cut at the same place in both runs.
MODES = {
    "F": ("f", "files", False),  # stdout to out, stderr to err, no variable
    "O": ("o", "one file", False),  # stdout and stderr to one file (2>&1)
    "P": ("p", "pipes", False),  # pipes, the cp1252 code page
    "U": ("u", "files", True),  # the UTF-8 run (a console window's stand-in)
    "V": ("v", "one file", True),  # the UTF-8 run of the one-file form
}


@dataclass
class Run:
    code: int
    out: bytes
    err: bytes
    meta: list[dict[str, Any]]
    folder: Path

    def phase(self, name: str) -> dict[str, Any]:
        lines = [m for m in self.meta if m["phase"] == name]
        if len(lines) != 1:
            pytest.fail(f"PRE: the child wrote {len(lines)} {name} meta lines")
        return lines[0]


def _run(
    tmp_path: Path,
    fixture_dir: Path,
    args: Sequence[str],
    mode: str,
    stdin: str | None = None,
    env: dict[str, str] | None = None,
) -> Run:
    letter, stream, utf8_stream = MODES[mode]
    folder = tmp_path / letter
    shutil.copytree(fixture_dir, folder)
    home = folder / "home"
    home.mkdir()
    meta = tmp_path / f"{letter}_meta.jsonl"
    child_env = dict(os.environ)
    for key in ("PYTHONIOENCODING", "PYTHONUTF8", "PYTHONPATH"):
        child_env.pop(key, None)
    child_env.update(
        PYTHONPATH=str(REPO),
        HOME=str(home),
        USERPROFILE=str(home),
        GDPR_PSEUDO_PASSPHRASE=PASSPHRASE,
        COLUMNS="400",
        CHILD_NAMES=json.dumps(CHILD_NAMES),
        CHILD_META=str(meta),
    )
    if mode == "P":
        child_env["PYTHONIOENCODING"] = "cp1252"
    if utf8_stream:
        child_env["CHILD_UTF8_STREAM"] = "1"
    child_env.update(env or {})
    command = [sys.executable, str(CHILD), *args]
    out_path = tmp_path / f"{letter}_out.txt"
    err_path = tmp_path / f"{letter}_err.txt"
    stdin_file = open(folder / stdin, "rb") if stdin else None
    try:
        kwargs: dict[str, Any] = dict(
            cwd=folder,
            env=child_env,
            stdin=stdin_file if stdin_file else subprocess.DEVNULL,
            timeout=TIMEOUT,
        )
        if stream == "pipes":
            result = subprocess.run(command, capture_output=True, **kwargs)
            code, out, err = result.returncode, result.stdout, result.stderr
        elif stream == "one file":
            with open(out_path, "wb") as out_file:
                code = subprocess.run(
                    command, stdout=out_file, stderr=subprocess.STDOUT, **kwargs
                ).returncode
            out, err = out_path.read_bytes(), b""
        else:
            with open(out_path, "wb") as out_file, open(err_path, "wb") as err_file:
                code = subprocess.run(
                    command, stdout=out_file, stderr=err_file, **kwargs
                ).returncode
            out, err = out_path.read_bytes(), err_path.read_bytes()
    except subprocess.TimeoutExpired:
        pytest.fail(f"PRE: the child did not end within {TIMEOUT} s")
    finally:
        if stdin_file:
            stdin_file.close()
    lines = meta.read_text(encoding="utf-8").splitlines() if meta.exists() else []
    run = Run(code, out, err, [json.loads(line) for line in lines], folder)
    pkg = os.path.normcase(os.path.abspath(run.phase("start")["pkg"]))
    if not pkg.startswith(os.path.normcase(str(REPO)) + os.sep):
        pytest.fail(f"PRE: the child imported the package from {pkg}")
    return run


def _utf8(data: bytes) -> str | None:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def _text(run: Run) -> tuple[str, str]:
    """stdout and stderr read as UTF-8 (asserted), ANSI codes dropped."""
    out, err = _utf8(run.out), _utf8(run.err)
    assert out is not None, "stdout is not UTF-8"
    assert err is not None, "stderr is not UTF-8"
    return _ANSI.sub("", out), _ANSI.sub("", err)


# ---------------------------------------------------------------------------
# Comparing with the UTF-8 run
# ---------------------------------------------------------------------------

_TS = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_HM = re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\b")
_DUR = re.compile(r"\b\d+(\.\d+)?\s?(s|sec|seconds|ms)\b")
_OPID = re.compile(r"operation [0-9a-f]{8}\.\.\.")
_SPIN = re.compile("[" + chr(0x2800) + "-" + chr(0x28FF) + "]")


def _folder_forms(folder: Path) -> list[str]:
    forms: list[str] = []
    for path in {str(folder), str(folder.resolve()), os.path.realpath(folder)}:
        forms += [path.replace("\\", "\\\\"), path, path.replace("\\", "/")]
    return sorted(set(forms), key=len, reverse=True)


def _normalise(text: str, folder: Path, masks: Sequence[str]) -> list[str]:
    for form in _folder_forms(folder):
        text = text.replace(form, "<WD>")
    for mask in masks:
        text = text.replace(mask, "<PS>")
        text = text.replace(json.dumps(mask)[1:-1], "<PS>")
    text = _TS.sub("<TS>", text)
    text = _DATE.sub("<D>", text)
    text = _HM.sub("<HM>", text)
    text = _DUR.sub("<DUR>", text)
    text = _OPID.sub("operation <ID>...", text)
    text = _SPIN.sub("<SP>", text)
    lines = []
    for line in text.splitlines():
        # structured log lines (out of scope, every symbol escaped), and one
        # glued after printed text by another process writing to the file
        if line.lstrip().startswith('{"'):
            continue
        line = re.sub(r'\{".*$', "", line)
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            lines.append(line)
    return lines


def _masks(runs: Sequence[Run], dbs: Sequence[str]) -> list[str]:
    """Pseudonyms drawn at random in the runs (not the fixture's)."""
    drawn: set[str] = set()
    for run in runs:
        for name in dbs:
            if (run.folder / name).exists():
                drawn |= _db_state(run.folder / name).parts
    return sorted(drawn - FIXTURE_PSEUDONYMS, key=len, reverse=True)


def _assert_same_output(run: Run, ref: Run, dbs: Sequence[str]) -> None:
    masks = _masks([run, ref], dbs)
    out, err = _text(run)
    ref_out, ref_err = _text(ref)
    assert _normalise(out, run.folder, masks) == _normalise(
        ref_out, ref.folder, masks
    ), "stdout differs from the UTF-8 run"
    assert _normalise(err, run.folder, masks) == _normalise(
        ref_err, ref.folder, masks
    ), "stderr differs from the UTF-8 run"


# ---------------------------------------------------------------------------
# The work each command must do
# ---------------------------------------------------------------------------


def _audit_json(count: int, name: str) -> Callable[[Path], None]:
    def check(folder: Path) -> None:
        data = json.loads((folder / name).read_text(encoding="utf-8"))
        assert len(data["operations"]) == count

    return check


def _audit_csv(folder: Path) -> None:
    with open(folder / "audit.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    assert len(rows) - 1 == 3


def _init_done(folder: Path) -> None:
    assert _db_state(folder / "i.db").names == []


def _batch_done(out_dir: str, db: str, files: Sequence[str]) -> Callable[[Path], None]:
    def check(folder: Path) -> None:
        written = sorted(p.name for p in (folder / out_dir).iterdir())
        assert written == [f"{stem}_pseudonymized.txt" for stem in files]
        assert _db_state(folder / db).operations == ["PROCESS", "PROCESS"]

    return check


def _import_done(folder: Path) -> None:
    names = _db_state(folder / "target.db").names
    assert len(names) == 9
    assert LZ in names


def _destroy_done(folder: Path) -> None:
    assert not (folder / "gone.db").exists()


def _maps_csv(folder: Path) -> None:
    with open(folder / "maps.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 9
    assert [row["full_name"] for row in rows].count(LZ) == 1


def _replaced(folder: Path) -> None:
    state = _db_state(folder / "mappings.db")
    assert state.pseudonyms[OWN] != OWN_PSEUDONYM
    assert state.operations.count("REPLACEMENT") == 1


def _no_database_made(folder: Path) -> None:
    assert not (folder / "Łorvel.db").exists()


def _process_done(folder: Path) -> None:
    assert (folder / "doc_out.txt").exists()
    assert _db_state(folder / "new.db").operations == ["PROCESS"]


def _nothing(folder: Path) -> None:
    pass


# ---------------------------------------------------------------------------
# The cases (Test Plan: F1 to F19; P runs the same commands but F3)
# ---------------------------------------------------------------------------


def _missing_db_first(run: Run) -> None:
    # expected failure: on the base the error handler itself crashes
    assert b"Traceback" not in run.err and b"UnicodeEncodeError" not in run.err


def _usage_first(line: str) -> Callable[[Run], None]:
    def first(run: Run) -> None:
        # expected failure: on the base the name is printed as a code
        assert line.encode("utf-8") in run.err

    return first


@dataclass(frozen=True)
class Case:
    args: tuple[str, ...]
    strings: tuple[str, ...]
    work: Callable[[Path], None] = _nothing
    code: int = 0
    stdin: str | None = None
    mode: str = "F"
    dbs: tuple[str, ...] = ()  # databases whose drawn pseudonyms are masked
    first: Callable[[Run], None] | None = None  # F17 to F19's first assert
    env: dict[str, str] = field(default_factory=dict)


EXPORTED_3 = "✓ Exported 3 operations to"
ALL_DONE = "✓ All files processed successfully"

CASES: dict[str, Case] = {
    "F1": Case(
        ("export", "audit.json", "--db", "mappings.db"),
        (EXPORTED_3,),
        _audit_json(3, "audit.json"),
    ),
    "F2": Case(
        ("export", "audit.csv", "--db", "mappings.db"), (EXPORTED_3,), _audit_csv
    ),
    "F3": Case(
        ("export", "audit.json", "--db", "mappings.db"),
        (EXPORTED_3,),
        _audit_json(3, "audit.json"),
        mode="O",
    ),
    "F4": Case(
        ("init", "--db", "i.db"),
        ("✓ Database initialized", "✓ Database Initialized Successfully"),
        _init_done,
    ),
    "F5": Case(
        ("batch", "in_par", "-o", "out_par", "--db", "new.db", "--workers", "2"),
        ("✓ Processing complete", ALL_DONE),
        _batch_done("out_par", "new.db", ("a", "b")),
        dbs=("new.db",),
    ),
    "F6": Case(
        ("batch", "in_seq", "-o", "out_seq", "--db", "new.db", "--workers", "1"),
        (
            "✓ Processor initialized",
            f"{CLIPBOARD} Entity Detection Summary",
            "✓ Processing complete",
            ALL_DONE,
        ),
        _batch_done("out_seq", "new.db", ("c", "d")),
        stdin="y2.txt",
        dbs=("new.db",),
    ),
    "F7": Case(
        ("batch", "in_par", "-o", "out_new", "--db", "n.db", "--workers", "2"),
        ("✓ New database created successfully", ALL_DONE),
        _batch_done("out_new", "n.db", ("a", "b")),
        dbs=("n.db",),
    ),
    "F8": Case(
        (
            "import-mappings",
            "mappings.db",
            "--db",
            "target.db",
            "--source-passphrase",
            PASSPHRASE,
        ),
        ("✓ Found 9 entities in source",),
        _import_done,
        dbs=("target.db",),
    ),
    "F9": Case(
        ("destroy-table", "--db", "gone.db", "--force", "--passphrase", PASSPHRASE),
        (
            f"{WARNING_SIGN}  WARNING: PERMANENT DATA LOSS",
            "✓ Secure deletion complete",
            "✓ Database Destroyed Successfully",
        ),
        _destroy_done,
    ),
    "F10": Case(("list-mappings", "--db", "mappings.db"), tuple(r[1] for r in ROWS)),
    "F11": Case(
        ("list-mappings", "--db", "mappings.db", "--export", "maps.csv"),
        ("✓ Exported 9 mappings to",),
        _maps_csv,
    ),
    "F12": Case(("list-entities", "--db", "mappings.db"), (LZ,)),
    "F13": Case(
        ("validate-mappings", "--db", "mappings.db"),
        (LZ, "• Total mappings: 9"),
        stdin="y1.txt",
    ),
    "F14": Case(
        ("validate-mappings", "--db", "mappings.db", "--interactive"),
        ("→ Flagged", "• Reviewed: 9/9", f"• {LZ} →"),
        stdin="yes.txt",
    ),
    "F15": Case(("config",), ("✗", "(not found)")),
    "F16": Case(
        ("replace-pseudonym", "--all", "--db", "mappings.db", "--force"),
        (
            "1 pseudonym replaced:",
            f"{OWN} (PERSON): {OWN_PSEUDONYM} →",
            "REPLACEMENT audit log entry created",
        ),
        _replaced,
        dbs=("mappings.db",),
    ),
    "F17": Case(
        ("list-mappings", "--db", "Łorvel.db"),
        ("X Error: Database Not Found", "Łorvel.db"),
        _no_database_made,
        code=1,
        first=_missing_db_first,
    ),
    "F18": Case(
        ("process", "Łorvel_absent.txt"),
        ("Łorvel_absent.txt' does not exist.",),
        code=2,
        first=_usage_first("Łorvel_absent.txt' does not exist."),
    ),
    "F19": Case(
        ("Łorvel",),
        ("No such command 'Łorvel'.",),
        code=2,
        first=_usage_first("No such command 'Łorvel'."),
    ),
}

PROCESS = Case(
    ("process", "doc.txt", "-o", "doc_out.txt", "--db", "new.db"),
    ("✓ Processor initialized",),
    _process_done,
    stdin="y1.txt",
    dbs=("new.db",),
)


def _check(case: Case, run: Run) -> None:
    """The work and the source strings (after the exit code)."""
    case.work(run.folder)
    out, err = _text(run)
    shown = out + "\n" + err
    for string in case.strings:
        assert string in shown, f"{string!r} is not in the output"
    if case is CASES["F15"]:
        not_found = [ln.strip() for ln in shown.splitlines() if "(not found)" in ln]
        assert not_found
        assert all(ln.startswith("✗ ") for ln in not_found)


def _go(tmp_path: Path, fixture_dir: Path, case: Case, mode: str) -> Run:
    return _run(tmp_path, fixture_dir, case.args, mode, case.stdin, case.env)


def _utf8_run(tmp_path: Path, fixture_dir: Path, case: Case) -> Run:
    return _go(tmp_path, fixture_dir, case, "V" if case.mode == "O" else "U")


def _redirected(tmp_path: Path, fixture_dir: Path, case: Case, mode: str) -> None:
    """An F or P case: the U run as reference, then the case itself."""
    ref = _utf8_run(tmp_path, fixture_dir, case)
    if ref.code != case.code:
        pytest.fail(f"PRE: the UTF-8 run exited {ref.code}, not {case.code}")
    run = _go(tmp_path, fixture_dir, case, mode)
    start = run.phase("start")
    if WINDOWS and codecs.lookup(start["stdout_enc"]).name == "utf-8":
        pytest.fail(
            "PRE: the child's stdout is already UTF-8; this runner cannot show the bug"
        )
    if case.first is not None:
        case.first(run)
    assert run.code == case.code  # expected failure (F1 to F16)
    _check(case, run)
    _assert_same_output(run, ref, case.dbs)
    end = run.phase("end")
    assert codecs.lookup(end["stdout_enc"]).name == "utf-8"
    assert codecs.lookup(end["stderr_enc"]).name == "utf-8"


def _k1(tmp_path: Path, fixture_dir: Path, case: Case) -> None:
    run = _utf8_run(tmp_path, fixture_dir, case)
    assert run.code == case.code
    _check(case, run)


def _f(*ids: str) -> list[Any]:
    marks = pytest.mark.xfail(
        WINDOWS, strict=True, raises=AssertionError, reason=XFAIL_REASON
    )
    return [pytest.param(i, marks=marks, id=i) for i in ids]


def _p(*ids: str) -> list[Any]:
    marks = [
        pytest.mark.skipif(not WINDOWS, reason=P_SKIP_REASON),
        pytest.mark.xfail(strict=True, raises=AssertionError, reason=XFAIL_REASON),
    ]
    return [pytest.param(i, marks=marks, id="P" + i[1:]) for i in ids]


def _k(*ids: str) -> list[Any]:
    return [pytest.param(i, id=f"K1-{i}") for i in ids]


# ---------------------------------------------------------------------------
# The tests, one class per command family (--dist loadscope spreads them)
# ---------------------------------------------------------------------------


class TestExport:
    @pytest.mark.parametrize("case_id", _f("F1", "F2", "F3"))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        case = CASES[case_id]
        _redirected(tmp_path, fixture_dir, case, case.mode)

    @pytest.mark.parametrize("case_id", _p("F1", "F2"))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k("F1", "F2", "F3"))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])

    @pytest.mark.parametrize(
        "args, env, strings",
        [
            pytest.param(
                ("export", "bad.json", "--db", "mappings.db"),
                {"GDPR_PSEUDO_PASSPHRASE": WRONG_PASSPHRASE},
                ("X Error: Authentication Failed", "Incorrect passphrase."),
                id="K3-wrong-passphrase",
            ),
            pytest.param(
                ("export", "miss.json", "--db", "missing.db"),
                {},
                ("X Error: Database Not Found",),
                id="K3-missing-database",
            ),
            pytest.param(
                ("export", "audit.txt", "--db", "mappings.db"),
                {},
                (
                    "X Error: Invalid Output Format",
                    "Output format '.txt' is not supported.",
                ),
                id="K3-unsupported-format",
            ),
        ],
    )
    def test_real_failure_still_fails(
        self,
        tmp_path: Path,
        fixture_dir: Path,
        args: tuple[str, ...],
        env: dict[str, str],
        strings: tuple[str, ...],
    ) -> None:
        run = _run(tmp_path, fixture_dir, args, "F", env=env)
        assert run.code == 1
        shown = (run.out + run.err).decode("utf-8", errors="replace")
        for string in strings:
            assert string in shown
        assert not (run.folder / args[1]).exists()


class TestInit:
    @pytest.mark.parametrize("case_id", _f("F4"))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "F")

    @pytest.mark.parametrize("case_id", _p("F4"))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k("F4"))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])


class TestBatch:
    @pytest.mark.parametrize("case_id", _f("F5", "F6", "F7"))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "F")

    @pytest.mark.parametrize("case_id", _p("F5", "F6", "F7"))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k("F5", "F6", "F7"))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])


MAPPING_IDS = ("F8", "F10", "F11", "F12", "F13", "F14")


class TestMappings:
    @pytest.mark.parametrize("case_id", _f(*MAPPING_IDS))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "F")

    @pytest.mark.parametrize("case_id", _p(*MAPPING_IDS))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k(*MAPPING_IDS))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])

    def test_stats_unchanged(self, tmp_path: Path, fixture_dir: Path) -> None:
        """K4: no symbol on this path; exit 0 before and after the fix."""
        run = _run(tmp_path, fixture_dir, ("stats", "--db", "mappings.db"), "F")
        assert run.code == 0
        assert "Total Operations" in run.out.decode("utf-8", errors="replace")

    def test_delete_mapping_unchanged(self, tmp_path: Path, fixture_dir: Path) -> None:
        """K4: no symbol on this path; exit 0 before and after the fix."""
        args = ("delete-mapping", VM, "--db", "mappings.db", "--reason", "test")
        run = _run(tmp_path, fixture_dir, (*args, "--force"), "F")
        assert run.code == 0
        state = _db_state(run.folder / "mappings.db")
        assert VM not in state.names
        assert state.operations.count("ERASURE") == 1


class TestDestroy:
    @pytest.mark.parametrize("case_id", _f("F9"))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "F")

    @pytest.mark.parametrize("case_id", _p("F9"))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k("F9"))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])


class TestConfig:
    @pytest.mark.parametrize("case_id", _f("F15"))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "F")

    @pytest.mark.parametrize("case_id", _p("F15"))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k("F15"))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])

    def test_version_unchanged(self, tmp_path: Path, fixture_dir: Path) -> None:
        """K4: no symbol on this path; exit 0 before and after the fix."""
        run = _run(tmp_path, fixture_dir, ("--version",), "F")
        assert run.code == 0
        assert "gdpr-pseudo version" in run.out.decode("utf-8", errors="replace")

    @pytest.mark.skipif(WINDOWS, reason=K6_SKIP_REASON)
    def test_cp1252_stream_kept_elsewhere(
        self, tmp_path: Path, fixture_dir: Path
    ) -> None:
        """K6: on macOS and Linux a cp1252 stream stays cp1252."""
        run = _run(tmp_path, fixture_dir, ("--version",), "P")
        assert run.code == 0
        assert codecs.lookup(run.phase("end")["stdout_enc"]).name == "cp1252"


class TestReplace:
    @pytest.mark.parametrize("case_id", _f("F16"))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "F")

    @pytest.mark.parametrize("case_id", _p("F16"))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k("F16"))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])


FAILURE_IDS = ("F17", "F18", "F19")


class TestFailures:
    @pytest.mark.parametrize("case_id", _f(*FAILURE_IDS))
    def test_to_file(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "F")

    @pytest.mark.parametrize("case_id", _p(*FAILURE_IDS))
    def test_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path, case_id: str
    ) -> None:
        _redirected(tmp_path, fixture_dir, CASES[case_id], "P")

    @pytest.mark.parametrize("case_id", _k(*FAILURE_IDS))
    def test_utf8_stream(self, tmp_path: Path, fixture_dir: Path, case_id: str) -> None:
        _k1(tmp_path, fixture_dir, CASES[case_id])


class TestProcess:
    @pytest.mark.xfail(WINDOWS, strict=True, raises=AssertionError, reason=XFAIL_REASON)
    def test_streams_wrapped_once(self, tmp_path: Path, fixture_dir: Path) -> None:
        """W1: at the end of a ``process`` run both streams are the process's
        original objects, in UTF-8."""
        run = _go(tmp_path, fixture_dir, PROCESS, "F")
        if WINDOWS and codecs.lookup(run.phase("start")["stdout_enc"]).name == "utf-8":
            pytest.fail(
                "PRE: the child's stdout is already UTF-8; this runner cannot show the bug"
            )
        assert run.code == 0
        PROCESS.work(run.folder)
        end = run.phase("end")
        assert end["stdout_is_original"] and end["stderr_is_original"]
        assert codecs.lookup(end["stdout_enc"]).name == "utf-8"
        assert codecs.lookup(end["stderr_enc"]).name == "utf-8"

    def test_output_unchanged_to_file(self, tmp_path: Path, fixture_dir: Path) -> None:
        """K2: ``process`` with its review, output to a file, as its UTF-8 run."""
        ref = _utf8_run(tmp_path, fixture_dir, PROCESS)
        if ref.code != 0:
            pytest.fail(f"PRE: the UTF-8 run exited {ref.code}")
        run = _go(tmp_path, fixture_dir, PROCESS, "F")
        assert run.code == 0
        _check(PROCESS, run)
        _assert_same_output(run, ref, PROCESS.dbs)

    @pytest.mark.skipif(not WINDOWS, reason=K5_SKIP_REASON)
    def test_output_unchanged_to_cp1252_pipe(
        self, tmp_path: Path, fixture_dir: Path
    ) -> None:
        """K5: ``process`` with its review through a cp1252 pipe."""
        ref = _utf8_run(tmp_path, fixture_dir, PROCESS)
        if ref.code != 0:
            pytest.fail(f"PRE: the UTF-8 run exited {ref.code}")
        run = _go(tmp_path, fixture_dir, PROCESS, "P")
        assert run.code == 0
        _assert_same_output(run, ref, PROCESS.dbs)
