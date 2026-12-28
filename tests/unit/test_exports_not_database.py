"""An export can never overwrite the mapping database (Story 23.3).

``gdpr-pseudo list-mappings --export`` and ``gdpr-pseudo export`` whose
export file is the mapping database, another name of it (a hard or symbolic
link, a junction, other letter case, a relative path, ``..``, a Windows
spelling) or one of its SQLite side files are refused before the passphrase
is asked and before the database is opened: « X Error: File Error », Text 1
(the message of Story 23.2's ``check_not_database``), exit code 1; nothing
written, the database intact. Before the fix ``list-mappings`` wrote its CSV
over the database (« ✓ Exported 2 mappings »), and ``export`` wrote its JSON
or CSV over a database named ``.json`` or ``.csv``.

Written by the BMAD dev agent (Claude), before the fix. Three classes:
- ``TestListMappings`` (L-): ``list-mappings --db <db> --export <target>``;
- ``TestExport`` (E-): ``export <target> --db <db>``, the database named
  ``audit.json`` unless the case says otherwise;
- ``TestControls`` (K-): what does not change (an export to another name,
  ``export``'s format check and its message).

Story 23.2's and Story 21.1's harness (``test_output_not_database.py``,
``test_check_output_first.py``): Typer's runner, a 400-column console, seeded
draws, the stand-in detector, the settings under ``tmp_path``. Each database
starts with an ordinary first run (two mappings, one success row).
``resolve_passphrase`` and ``open_database`` of the two command modules are
counted during the export (``GDPR_PSEUDO_PASSPHRASE`` is set, so a prompt
would not show: the count is what tells). The database's state is read as
values (``_state``, the audit rows of every type), never as an uncaught
error, so each refusal case fails at its first assertion on the base
whatever the base did to the database. Text 1 is read from
``check_not_database`` at run time. Preconditions call ``pytest.fail("PRE:
...")``, never ``assert``. Invented names only (Story 10.3a's rule). No child
process, no Qt, no spaCy model.
"""

from __future__ import annotations

import csv
import dataclasses
import json
import os
import re
from collections.abc import Callable, Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from gdpr_pseudonymizer.cli.commands import export as export_module
from gdpr_pseudonymizer.cli.commands import list_mappings as list_mappings_module
from gdpr_pseudonymizer.data.database import open_database
from gdpr_pseudonymizer.data.repositories.audit_repository import AuditRepository
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from tests.unit.test_check_output_first import (  # noqa: F401 - _settings: autouse
    PASSPHRASE,
    POSIX_LINK,
    _fields,
    _settings,
)
from tests.unit.test_output_not_database import (
    ORLANE,
    TERENCE,
    WINDOWS,
    Run,
    _cli,
    _integrity,
    _junction,
    _pre,
    _seed,
    _spelled,
    _text1,
)

# The marker of the cases that fail before the fix (removed with the fix)
TESTS_FIRST = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 23.3 tests first: an export can overwrite the mapping database",
)
FILE_ERROR = "File Error"
FORMAT_ERROR = "Invalid Output Format"


# ---------------------------------------------------------------------------
# Harness (shared with gui/test_exports_not_database_desktop.py)
# ---------------------------------------------------------------------------


def _state(db: Path) -> dict[str, Any]:
    """The database as values: its integrity, whether ``open_database``
    opens it (True, or the error's type name), its mappings (sorted full
    name, type, pseudonym) and its audit rows of every type (oldest first),
    None when it does not open. (Story 23.2's ``_state`` reads the PROCESS
    rows only.)"""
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
            operations = AuditRepository(session.session).find_operations()
            ordered = sorted(
                operations,
                key=lambda operation: (operation.timestamp, str(operation.id)),
            )
            state["mappings"] = mappings
            state["operations"] = [_fields(operation) for operation in ordered]
    except Exception as error:  # noqa: BLE001 - a lost database is a value here
        state["opens"] = type(error).__name__
    return state


def _bytes(path: str | Path) -> bytes | None:
    """The file's bytes, or None when there is no file to read."""
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError:
        return None


@dataclasses.dataclass
class Target:
    # the path as given to the command or returned by the save dialog
    path: str
    # None: a name of the database itself; "-wal", "-shm", "-journal": a
    # name of that side file
    side: str | None


def _side_present(db: Path, target: Target) -> bool:
    """Whether the side file the target names exists (False for a name of
    the database itself)."""
    return target.side is not None and os.path.exists(str(db) + target.side)


def _target(
    kind: str, folder: Path, db: Path, request: pytest.FixtureRequest
) -> Target:
    """The export path for ``kind``: a name of the database ``db`` (in
    ``folder``) or of one of its side files. ``rel`` needs the current
    folder to be ``folder``."""
    path = str(db)
    if kind == "db":
        target = Target(path, None)
    elif kind in ("wal", "shm", "journal"):
        target = Target(f"{path}-{kind}", f"-{kind}")
    elif kind == "case":
        target = Target(str(folder / db.name.upper()), None)
    elif kind == "rel":
        target = Target(db.name, None)
    elif kind == "dotdot":
        (folder / "sous").mkdir(exist_ok=True)
        target = Target(str(folder / "sous" / ".." / db.name), None)
    elif kind == "hardlink":
        link = folder / f"lien{db.suffix}"
        os.link(db, link)
        target = Target(str(link), None)
    elif kind == "symlink":
        link = folder / f"symbole{db.suffix}"
        os.symlink(db, link)
        target = Target(str(link), None)
    elif kind in ("junction", "junction_wal"):
        junction = folder.parent / "jonction"
        _junction(folder, junction, request)
        side = "-wal" if kind == "junction_wal" else None
        target = Target(str(junction / (db.name + (side or ""))), side)
        _pre(
            os.path.normcase(os.path.realpath(target.path))
            == os.path.normcase(os.path.realpath(path + (side or ""))),
            f"the junction leads to {db.name}{side or ''}",
        )
    elif kind in ("dot", "space", "ext", "unc", "ads"):
        target = Target(_spelled(kind, path), None)
    elif kind == "wal_dot":
        target = Target(_spelled("dot", path + "-wal"), "-wal")
    elif kind == "wal_unc":
        target = Target(_spelled("unc", path + "-wal"), "-wal")
    elif kind == "fwd":
        target = Target(path.replace("\\", "/"), None)
    else:
        raise ValueError(kind)
    if target.side is None:
        try:
            same = os.path.samefile(target.path, db)
        except OSError:
            same = False
        _pre(same, f"{target.path!r} is the database")
    return target


# The kinds and their legs; the Windows-only ones are marked so
_ALL_LEGS = ("db", "wal", "journal", "dotdot", "hardlink")
_WINDOWS_ONLY = (
    "shm",
    "case",
    "junction",
    "junction_wal",
    "dot",
    "space",
    "ext",
    "unc",
    "ads",
    "wal_dot",
    "wal_unc",
    "fwd",
)


def _kinds(all_legs: Sequence[str], windows_only: Sequence[str]) -> list[Any]:
    """``pytest.param`` per kind, each marked tests first; the symbolic link
    on Linux and macOS only, the Windows ones on Windows only."""
    return [
        *(pytest.param(kind, marks=TESTS_FIRST, id=kind) for kind in all_legs),
        pytest.param("symlink", marks=[TESTS_FIRST, POSIX_LINK], id="symlink"),
        *(
            pytest.param(kind, marks=[TESTS_FIRST, WINDOWS], id=kind)
            for kind in windows_only
        ),
    ]


def _counting(
    calls: dict[str, int], key: str, original: Callable[..., Any]
) -> Callable[..., Any]:
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        calls[key] += 1
        return original(*args, **kwargs)

    return wrapped


@dataclasses.dataclass
class Counted:
    run: Run
    # resolve_passphrase and open_database calls of the two commands
    asked: int
    opened: int


def _counted(argv: Sequence[str]) -> Counted:
    """One real command (Story 23.2's ``_cli``), ``resolve_passphrase`` and
    ``open_database`` of ``list-mappings`` and ``export`` counted."""
    calls = {"asked": 0, "opened": 0}
    with ExitStack() as stack:
        for module in (list_mappings_module, export_module):
            stack.enter_context(
                patch.object(
                    module,
                    "resolve_passphrase",
                    new=_counting(calls, "asked", module.resolve_passphrase),
                )
            )
            stack.enter_context(
                patch.object(
                    module,
                    "open_database",
                    new=_counting(calls, "opened", module.open_database),
                )
            )
        run = _cli(argv)
    return Counted(run, calls["asked"], calls["opened"])


def _heading(run: Run) -> str | None:
    """The text after « X Error: », or None when there is none."""
    for line in run.shown.splitlines():
        text = line.strip()
        if text.startswith("X Error:"):
            return text[len("X Error:") :].strip()
    return None


def _shown(run: Run, text: str) -> bool:
    """Whether ``text`` is in the output, all whitespace removed (the console
    wraps a line, inside a path too)."""
    return re.sub(r"\s", "", text) in re.sub(r"\s", "", run.shown)


@dataclasses.dataclass
class Case:
    folder: Path
    db: Path
    # the database's state before the export
    before: dict[str, Any]


def _case(tmp_path: Path, db_name: str = "mappings.db") -> Case:
    """The folder « cas » (the current folder from here on) holding the
    seeded database ``db_name``."""
    folder = tmp_path / "cas"
    folder.mkdir()
    db = folder / db_name
    _seed(folder, db)
    return Case(folder, db, _state(db))


def _refused(case: Case, target: Target, argv: Sequence[str]) -> None:
    """The command is refused before the passphrase is asked and before the
    database is opened, with « X Error: File Error » and Text 1 naming the
    path as the command holds it; nothing written, the database intact."""
    expected = _text1(str(Path(target.path)), str(case.db))
    db_bytes = case.db.read_bytes()
    counted = _counted(argv)
    db_after = _bytes(case.db)
    side_present = _side_present(case.db, target)

    # 1. Refused before the passphrase and the opening, with Text 1
    assert (
        counted.run.exit_code,
        _heading(counted.run),
        _shown(counted.run, expected),
        counted.asked,
        counted.opened,
    ) == (1, FILE_ERROR, True, 0, 0)
    # 2. Nothing written: the database's bytes unchanged, no side file
    assert (db_after == db_bytes, side_present) == (True, False)
    # 3. The database intact, as values (mappings, every audit row)
    assert _state(case.db) == case.before


# ---------------------------------------------------------------------------
# TestListMappings (L-)
# ---------------------------------------------------------------------------


def _list_argv(case: Case, target: str, *extra: str) -> list[str]:
    return ["list-mappings", "--db", str(case.db), *extra, "--export", target]


class TestListMappings:
    """``gdpr-pseudo list-mappings --export`` naming the database, another
    name of it or one of its side files, run in the database's folder."""

    @pytest.mark.parametrize("kind", _kinds(("rel", *_ALL_LEGS), _WINDOWS_ONLY))
    def test_l(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        request: pytest.FixtureRequest,
        kind: str,
    ) -> None:
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        target = _target(kind, case.folder, case.db, request)
        _refused(case, target, _list_argv(case, target.path))

    @TESTS_FIRST
    def test_l_default(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        # No --db: the database is the default mappings.db in the current
        # folder
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        _pre(os.path.samefile("mappings.db", case.db), "the default database")
        _refused(
            case,
            Target("mappings.db", None),
            ["list-mappings", "--export", "mappings.db"],
        )

    @TESTS_FIRST
    def test_l_norows(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        # --search zzz matches no row: refused all the same (the refusal does
        # not depend on the rows)
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        _pre(
            all("zzz" not in name.lower() for name, _, _ in case.before["mappings"]),
            "no row matches zzz",
        )
        target = Target(str(case.db), None)
        _refused(case, target, _list_argv(case, target.path, "--search", "zzz"))


# ---------------------------------------------------------------------------
# TestExport (E-)
# ---------------------------------------------------------------------------


def _export_argv(case: Case, target: str) -> list[str]:
    return ["export", target, "--db", str(case.db)]


class TestExport:
    """``gdpr-pseudo export`` (the audit log) onto a database named ``.json``
    or ``.csv``, or a name of the database that ends so."""

    @pytest.mark.parametrize(
        "kind",
        _kinds(
            ("db", "rel", "dotdot", "hardlink"),
            ("case", "junction", "ext", "unc", "fwd"),
        ),
    )
    def test_e(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        request: pytest.FixtureRequest,
        kind: str,
    ) -> None:
        case = _case(tmp_path, "audit.json")
        monkeypatch.chdir(case.folder)
        target = _target(kind, case.folder, case.db, request)
        _refused(case, target, _export_argv(case, target.path))

    @TESTS_FIRST
    def test_e_csvdb(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        # The database named audit.csv, the export audit.csv
        case = _case(tmp_path, "audit.csv")
        monkeypatch.chdir(case.folder)
        target = Target(str(case.db), None)
        _refused(case, target, _export_argv(case, target.path))

    @TESTS_FIRST
    def test_e_hardlink_mdb(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # An ordinary mappings.db, the export lien.json a hard link to it
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        link = case.folder / "lien.json"
        os.link(case.db, link)
        _pre(os.path.samefile(link, case.db), "lien.json is the database")
        _refused(case, Target(str(link), None), _export_argv(case, str(link)))


# ---------------------------------------------------------------------------
# TestControls (K-)
# ---------------------------------------------------------------------------


def _written(path: Path) -> str | None:
    text = _bytes(path)
    return None if text is None else text.decode("utf-8")


class TestControls:
    """Exports that are not the database, and ``export``'s format check:
    as today."""

    def test_k_list_ok(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        case = _case(tmp_path)
        monkeypatch.chdir(case.folder)
        output = case.folder / "export_ok.csv"
        counted = _counted(_list_argv(case, str(output)))
        written = _written(output)

        assert (
            counted.run.exit_code,
            _heading(counted.run),
            counted.asked,
            counted.opened,
        ) == (0, None, 1, 1)
        rows = list(csv.DictReader((written or "").splitlines()))
        assert sorted(row["full_name"] for row in rows) == [ORLANE, TERENCE]
        assert _state(case.db) == case.before

    def test_k_export_ok(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        case = _case(tmp_path, "audit.json")
        monkeypatch.chdir(case.folder)
        output = case.folder / "autre_audit.json"
        counted = _counted(_export_argv(case, str(output)))
        written = _written(output)

        assert (
            counted.run.exit_code,
            _heading(counted.run),
            counted.asked,
            counted.opened,
        ) == (0, None, 1, 1)
        document = json.loads(written or "null")
        assert [
            (operation["operation_type"], operation["success"])
            for operation in document["operations"]
        ] == [("PROCESS", True)]
        assert _state(case.db) == case.before

    @pytest.mark.parametrize(
        ("db_name", "name"),
        [
            ("mappings.db", "mappings.db"),
            ("audit.json", "audit.json-wal"),
            ("audit.json", "audit.json-shm"),
            ("audit.json", "audit.json-journal"),
            ("audit.json", "audit.json."),
            ("audit.json", "audit.json "),
            ("audit.json", "audit.json::$DATA"),
        ],
        ids=["dbext", "wal", "shm", "journal", "dot", "space", "ads"],
    )
    def test_k_export_format(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        db_name: str,
        name: str,
    ) -> None:
        # The format check comes first and keeps its message: the database
        # untouched, never opened
        case = _case(tmp_path, db_name)
        monkeypatch.chdir(case.folder)
        target = str(case.folder / name)
        # Today's message, the suffix as the command reads it from its Path
        message = f"Output format '{Path(target).suffix.lower()}' is not supported."
        db_bytes = case.db.read_bytes()
        counted = _counted(_export_argv(case, target))

        assert (
            counted.run.exit_code,
            _heading(counted.run),
            _shown(counted.run, message),
            counted.asked,
            counted.opened,
            _bytes(case.db) == db_bytes,
        ) == (1, FORMAT_ERROR, True, 0, 0, True)
        assert _state(case.db) == case.before
