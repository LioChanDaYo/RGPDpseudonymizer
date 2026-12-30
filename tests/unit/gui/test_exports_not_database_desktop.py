"""The desktop never exports over the mapping database (Story 23.3).

« Exporter les entités » (the « Base de correspondances » screen) and
« Exporter le rapport » (the batch screen's summary) refuse an export file
that is the mapping database, another name of it or one of its side files,
before the export starts: the toast shows Text 2 for 8 seconds, no export
worker starts and nothing is written, the database stays intact, the screen
stays usable, and a second export to another name works. Before the fix the
CSV or the report was written over the database, with « Export CSV terminé. »
or « Rapport exporté. ».

Written by the BMAD dev agent (Claude), before the fix. Three classes:
``TestEntitiesExport`` (DE-), ``TestReportExport`` (BR-),
``TestDesktopControls`` (DK-). « Exporter les entités » runs on the real
``DatabaseScreen`` of a real ``MainWindow``: the database opened with its
passphrase cached (as after « Mémoriser »), its entities loaded by the real
list worker, then ``_export_csv`` with the save dialog returning the case's
path, ``_start_worker`` recorded. « Exporter le rapport » runs on the real
``BatchScreen``: a real batch of two documents through ``_launch_worker`` (as
« Démarrer » does), then ``_export_report`` with the save dialog returning
the case's path, ``Path.write_text`` recorded. Toasts are recorded (message,
duration). Text 2 and the success texts are read from ``en.ts`` (Text 2
absent from a screen's context: a fixed string, so the base fails at the
comparison). The database's state is read as values (``_state``).
Preconditions call ``pytest.fail("PRE: ...")``, never ``assert``. Invented
names only (Story 10.3a's rule). Qt offscreen; no dialog is run; no spaCy
model.
"""

from __future__ import annotations

import csv
import os
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QDialog, QFileDialog
from pytestqt.exceptions import TimeoutError as QtWaitTimeout

from gdpr_pseudonymizer.data.database import init_database, open_database
from gdpr_pseudonymizer.gui.main_window import MainWindow
from gdpr_pseudonymizer.gui.screens.batch import BatchScreen
from gdpr_pseudonymizer.gui.screens.database import DatabaseScreen
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.widgets.passphrase_dialog import PassphraseDialog
from gdpr_pseudonymizer.gui.widgets.toast import Toast
from tests.unit.gui.test_output_not_database_desktop import (
    TOAST_DEFAULT,
    _patch_detector,
)
from tests.unit.gui.test_spreadsheet_withdrawal_desktop import (  # noqa: F401
    _french_after,
    _in_english,
    _ts,
    _window,
)
from tests.unit.test_check_output_first import (  # noqa: F401 - _settings: autouse
    PASSPHRASE,
    _settings,
)
from tests.unit.test_exports_not_database import (
    _ALL_LEGS,
    _WINDOWS_ONLY,
    WINDOWS,
    Target,
    _bytes,
    _kinds,
    _side_present,
    _state,
    _target,
)
from tests.unit.test_output_not_database import (
    AUTRE,
    CELIANE,
    LETTRE,
    ORLANE,
    TERENCE,
    _pre,
    _seed,
)

WAIT_MS = 60_000
DATABASE = "DatabaseScreen"
BATCH = "BatchScreen"
# The first words of Text 2's French source (the DatabaseScreen context also
# holds « Sélectionner une base de correspondances »)
TEXT2_START = "Ce fichier fait partie de votre base de correspondances"
CSV_DONE = "Export CSV terminé."
REPORT_DONE = "Rapport exporté."
# Another passphrase, for DE-stale's other database
OTHER_PASSPHRASE = "zzz_neuve_233!"


# ---------------------------------------------------------------------------
# Texts (from the en.ts of the package under test)
# ---------------------------------------------------------------------------


def _text2(context: str, english: bool) -> str:
    """Text 2 as the toast shows it: the one message of ``context`` in
    ``en.ts`` whose source starts with ``TEXT2_START``, translated in the
    app's language (English: its ``en.ts`` translation, which ``en.qm`` must
    give); a fixed string when there is none."""
    found = [
        (source, translation)
        for source, translation in _ts().get(context, [])
        if source.startswith(TEXT2_START)
    ]
    if len(found) != 1:
        return f"<Text 2 not in en.ts for {context}>"
    source, translation = found[0]
    return translation if english else QCoreApplication.translate(context, source)


def _success(context: str, text: str, english: bool) -> str:
    """A success text of ``context``, read from ``en.ts``."""
    found = [
        (source, translation)
        for source, translation in _ts().get(context, [])
        if source == text
    ]
    _pre(len(found) == 1, f"en.ts holds {text!r} in {context}")
    source, translation = found[0]
    return translation if english else QCoreApplication.translate(context, source)


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------


class Desk:
    """The folder « cas » holding the seeded database ``mappings.db``; the
    app (English if asked, before any widget); the toasts recorded (message,
    duration); every confirmation continues."""

    def __init__(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        *,
        english: bool = False,
    ) -> None:
        self.qapp = qapp
        self.qtbot = qtbot
        self.folder = tmp_path / "cas"
        self.folder.mkdir()
        self.db = self.folder / "mappings.db"
        _seed(self.folder, self.db)
        if english:
            _in_english(qapp)
        self.toasts: list[tuple[str, int]] = []

        def record(
            cls: Any, message: str, parent: Any, duration_ms: int = TOAST_DEFAULT
        ) -> None:
            self.toasts.append((message, duration_ms))

        monkeypatch.setattr(Toast, "show_message", classmethod(record))
        monkeypatch.setattr(ConfirmDialog, "exec", lambda self: 1)
        # The defaults' list is shared: never add a recent database to it
        gui_config["recent_databases"] = []
        self.window: MainWindow = _window(qtbot, gui_config)
        self.window.resize(1200, 800)
        self.window.show()
        self.holder: Any = None

    def wait(self, condition: Any, what: str) -> None:
        try:
            self.qtbot.waitUntil(condition, timeout=WAIT_MS)
        except QtWaitTimeout:
            pass
        _pre(bool(condition()), what)

    def hold(self) -> None:
        """Another session holds the database open (its -wal exists)."""
        self.holder = open_database(str(self.db), PASSPHRASE)
        self.holder.__enter__()
        _pre(os.path.exists(str(self.db) + "-wal"), "the -wal file exists while open")

    def release(self) -> str | None:
        """The other session closed; its error's type name, None if none."""
        if self.holder is None:
            return None
        holder, self.holder = self.holder, None
        try:
            holder.__exit__(None, None, None)
        except Exception as error:  # noqa: BLE001 - a value here
            return type(error).__name__
        return None


def _csv_names(path: Path) -> list[str]:
    """The ``full_name`` column of an exported entities CSV (sorted)."""
    data = _bytes(path)
    if data is None:
        return []
    rows = csv.DictReader(data.decode("utf-8-sig").splitlines())
    return sorted(row.get("full_name", "") for row in rows)


class Entities(Desk):
    """« Base de correspondances »: ``mappings.db`` opened, its two
    entities loaded by the real list worker."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        screen = self.window.stack.widget(self.window._screens["database"])
        _pre(isinstance(screen, DatabaseScreen), "the database screen")
        self.screen: DatabaseScreen = screen
        self.open(self.db, PASSPHRASE, cached=True)
        self.wait(
            lambda: self.screen._current_worker is None
            and len(self.screen._entities) == 2,
            "the two entities are loaded",
        )

    def open(self, db: Path, passphrase: str, *, cached: bool) -> None:
        """Open ``db`` in the screen: its passphrase cached, or typed in the
        passphrase dialog (accepted, not remembered)."""
        if cached:
            self.window.cached_passphrase = (str(db), passphrase)
            self.screen._db_combo.setCurrentText(str(db))
            self.screen._open_database()
            return
        with ExitStack() as stack:
            stack.enter_context(
                patch.object(
                    PassphraseDialog,
                    "exec",
                    new=lambda self: QDialog.DialogCode.Accepted,
                )
            )
            stack.enter_context(
                patch.object(
                    PassphraseDialog,
                    "get_result",
                    new=lambda self: (str(db), passphrase, False),
                )
            )
            self.screen._db_combo.setCurrentText(str(db))
            self.screen._open_database()

    def export(self, target: str) -> tuple[list[tuple[str, int]], list[str]]:
        """« Exporter les entités » with the dialog returning ``target``: the
        toasts shown and the workers started (their operations)."""
        self.toasts.clear()
        workers: list[str] = []
        original = DatabaseScreen._start_worker

        def start(screen: Any, worker: Any, **kwargs: Any) -> None:
            workers.append(str(getattr(worker, "_operation", "?")))
            original(screen, worker, **kwargs)

        with ExitStack() as stack:
            stack.enter_context(
                patch.object(DatabaseScreen, "_start_worker", new=start)
            )
            stack.enter_context(
                patch.object(
                    QFileDialog,
                    "getSaveFileName",
                    new=lambda *args, **kwargs: (target, "Tous (*)"),
                )
            )
            self.screen._export_csv()
            self.wait(
                lambda: self.screen._current_worker is None, "the export worker ended"
            )
        self.qapp.processEvents()
        return list(self.toasts), workers

    def usable(self) -> tuple[bool, bool, bool]:
        return (
            self.screen._open_btn.isEnabled(),
            self.screen._export_btn.isEnabled(),
            self.screen._current_worker is None,
        )


class Report(Desk):
    """The batch screen after a real batch of ``in/autre.txt`` and
    ``in/lettre.txt`` into ``out``, with ``mappings.db``, « Valider les
    entités par document » unchecked."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        screen = self.window.stack.widget(self.window._screens["batch"])
        _pre(isinstance(screen, BatchScreen), "the batch screen")
        self.screen: BatchScreen = screen
        inputs, out = self.folder / "in", self.folder / "out"
        inputs.mkdir()
        autre, lettre = inputs / "autre.txt", inputs / "lettre.txt"
        autre.write_text(AUTRE, encoding="utf-8")
        lettre.write_text(LETTRE, encoding="utf-8")
        self.screen._files = [autre, lettre]
        self.screen._output_input.setText(str(out))
        self.screen._validate_checkbox.setChecked(False)
        with ExitStack() as stack:
            _patch_detector(stack)
            self.screen._launch_worker(str(self.db), PASSPHRASE)
            self.wait(
                lambda: self.screen._worker is None
                and getattr(self.screen, "_batch_result", None) is not None,
                "the batch finished",
            )
        result = self.screen._batch_result
        _pre(
            (result.successful_files, result.total_files) == (2, 2),
            "both documents processed",
        )
        _pre(
            CELIANE.encode("utf-8")
            not in (_bytes(out / "lettre_pseudonymized.txt") or CELIANE.encode()),
            "lettre's output is pseudonymized",
        )

    def export(self, target: str) -> tuple[list[tuple[str, int]], list[str]]:
        """« Exporter le rapport » with the dialog returning ``target``: the
        toasts shown and the files ``Path.write_text`` wrote."""
        self.toasts.clear()
        writes: list[str] = []
        original = Path.write_text

        def write_text(path: Path, *args: Any, **kwargs: Any) -> Any:
            writes.append(str(path))
            return original(path, *args, **kwargs)

        with ExitStack() as stack:
            stack.enter_context(patch.object(Path, "write_text", new=write_text))
            stack.enter_context(
                patch.object(
                    QFileDialog,
                    "getSaveFileName",
                    new=lambda *args, **kwargs: (target, "Tous (*)"),
                )
            )
            self.screen._export_report()
        self.qapp.processEvents()
        return list(self.toasts), writes


def _refused(
    desk: Entities | Report,
    target: Target,
    context: str,
    *,
    english: bool = False,
    hold: bool = False,
) -> None:
    """The export to ``target`` is refused with Text 2 (8 s): no worker, no
    write, the database intact (with ``hold``, held open by another session
    during the export, then closed)."""
    text2 = _text2(context, english)
    before = _state(desk.db)
    db_bytes = desk.db.read_bytes()
    if hold:
        desk.hold()
    target_before = _bytes(target.path)
    toasts, started = desk.export(target.path)
    target_after = _bytes(target.path)
    closed = desk.release()
    written = target_after is not None and target_after != target_before

    # 1. Text 2 for 8 seconds; no export worker, no write; nothing at the
    # export's path
    assert (toasts, started, written) == ([(text2, 8000)], [], False)
    # 2. The database's bytes unchanged, no side file, the other session
    # closed cleanly
    assert (_bytes(desk.db) == db_bytes, _side_present(desk.db, target), closed) == (
        True,
        False,
        None,
    )
    # 3. The database intact, as values (mappings, every audit row)
    assert _state(desk.db) == before


# ---------------------------------------------------------------------------
# TestEntitiesExport (DE-)
# ---------------------------------------------------------------------------


def _entities_refused(
    entities: Entities, target: Target, *, english: bool = False, hold: bool = False
) -> None:
    """« Exporter les entités » refused; then the screen usable and a second
    export to a new name writes the CSV with « Export CSV terminé. »."""
    _refused(entities, target, DATABASE, english=english, hold=hold)
    assert entities.usable() == (True, True, True)
    second = entities.folder / "entites_export2.csv"
    toasts, started = entities.export(str(second))
    assert (toasts, started, _csv_names(second)) == (
        [(_success(DATABASE, CSV_DONE, english), TOAST_DEFAULT)],
        ["export"],
        [ORLANE, TERENCE],
    )


def _stale(entities: Entities) -> Path:
    """After ``mappings.db``, a failed opening of ``autre.db`` (made with
    another passphrase: « Phrase secrète incorrecte. »): the screen still
    shows mappings.db's names, its database path names autre.db. Returns
    autre.db."""
    autre = entities.folder / "autre.db"
    init_database(str(autre), OTHER_PASSPHRASE)
    entities.window.cached_passphrase = None
    entities.open(autre, PASSPHRASE, cached=False)
    entities.wait(
        lambda: entities.screen._current_worker is None, "the failed load ended"
    )
    _pre(
        (
            entities.screen._db_path,
            len(entities.screen._entities),
            entities.screen._export_btn.isEnabled(),
        )
        == (str(autre), 2, True),
        "the screen shows mappings.db's names under autre.db's path",
    )
    return autre


class TestEntitiesExport:
    """« Exporter les entités » onto the database, another name of it or
    one of its side files."""

    @pytest.mark.parametrize("kind", _kinds(_ALL_LEGS, _WINDOWS_ONLY))
    def test_de(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        request: pytest.FixtureRequest,
        kind: str,
    ) -> None:
        entities = Entities(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        target = _target(kind, entities.folder, entities.db, request)
        _entities_refused(entities, target)

    def test_de_open(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # The database held open by another session during the export
        entities = Entities(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        _entities_refused(entities, Target(str(entities.db), None), hold=True)

    @WINDOWS
    def test_de_open_wal(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # Its -wal file while another session holds the database open
        entities = Entities(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        _entities_refused(
            entities, Target(str(entities.db) + "-wal", "-wal"), hold=True
        )

    def test_de_stale(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # After a failed opening of autre.db (« Phrase secrète incorrecte. »)
        # the screen still shows mappings.db's names, and its database path
        # names autre.db: the export onto mappings.db is refused all the same
        entities = Entities(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        _stale(entities)
        _entities_refused(entities, Target(str(entities.db), None))

    def test_de_stale_other(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # TEST-233-01 (QA's d_stale_other): the same state, the export onto
        # autre.db itself, the database last opened: refused, autre.db kept
        entities = Entities(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        autre = _stale(entities)
        autre_bytes = autre.read_bytes()
        before = _state(entities.db)
        db_bytes = entities.db.read_bytes()
        toasts, started = entities.export(str(autre))

        assert (toasts, started, _bytes(autre) == autre_bytes) == (
            [(_text2(DATABASE, False), 8000)],
            [],
            True,
        )
        assert (entities.db.read_bytes() == db_bytes, _state(entities.db)) == (
            True,
            before,
        )
        assert entities.usable() == (True, True, True)

    def test_de_english(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # The English app (en.qm): Text 2's English in the toast
        entities = Entities(
            qapp, qtbot, tmp_path, monkeypatch, gui_config, english=True
        )
        _entities_refused(entities, Target(str(entities.db), None), english=True)


# ---------------------------------------------------------------------------
# TestReportExport (BR-)
# ---------------------------------------------------------------------------


def _report_refused(
    report: Report, target: Target, *, english: bool = False, hold: bool = False
) -> None:
    """« Exporter le rapport » refused; then a second export to a new name
    writes the report with « Rapport exporté. »."""
    _refused(report, target, BATCH, english=english, hold=hold)
    second = report.folder / "rapport2.txt"
    toasts, writes = report.export(str(second))
    assert (toasts, writes, b"lettre.txt" in (_bytes(second) or b"")) == (
        [(_success(BATCH, REPORT_DONE, english), TOAST_DEFAULT)],
        [str(second)],
        True,
    )


class TestReportExport:
    """« Exporter le rapport » onto the database, another name of it or one
    of its side files."""

    @pytest.mark.parametrize("kind", _kinds(_ALL_LEGS, _WINDOWS_ONLY))
    def test_br(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        request: pytest.FixtureRequest,
        kind: str,
    ) -> None:
        report = Report(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        target = _target(kind, report.folder, report.db, request)
        _report_refused(report, target)

    @WINDOWS
    def test_br_open_wal(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # Its -wal file while another session holds the database open
        report = Report(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        _report_refused(report, Target(str(report.db) + "-wal", "-wal"), hold=True)

    def test_br_english(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        report = Report(qapp, qtbot, tmp_path, monkeypatch, gui_config, english=True)
        _report_refused(report, Target(str(report.db), None), english=True)


# ---------------------------------------------------------------------------
# TestDesktopControls (DK-)
# ---------------------------------------------------------------------------


class TestDesktopControls:
    """Exports to another name: written as today."""

    @pytest.mark.parametrize("english", [False, True], ids=["french", "english"])
    def test_dk_entities_ok(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        english: bool,
    ) -> None:
        entities = Entities(
            qapp, qtbot, tmp_path, monkeypatch, gui_config, english=english
        )
        target = entities.folder / "entites_export.csv"
        toasts, started = entities.export(str(target))

        assert (toasts, started, _csv_names(target)) == (
            [(_success(DATABASE, CSV_DONE, english), TOAST_DEFAULT)],
            ["export"],
            [ORLANE, TERENCE],
        )

    @pytest.mark.parametrize("english", [False, True], ids=["french", "english"])
    def test_dk_report_ok(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        english: bool,
    ) -> None:
        report = Report(qapp, qtbot, tmp_path, monkeypatch, gui_config, english=english)
        target = report.folder / "rapport.txt"
        toasts, writes = report.export(str(target))

        assert (toasts, writes, b"lettre.txt" in (_bytes(target) or b"")) == (
            [(_success(BATCH, REPORT_DONE, english), TOAST_DEFAULT)],
            [str(target)],
            True,
        )
