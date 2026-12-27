"""The desktop never writes the document over the mapping database (Story 23.2).

- The desktop batch (with and without « Valider les entités par document »)
  refuses an output that is the database before its review: the document's
  result is the failed write's, « FileProcessingError: » and Text 1, with one
  failure row; the other document is written.
- « Enregistrer sous » refuses the database, another name of it or one of
  its side files before the copy: the toast shows Text 2 for 8 seconds,
  nothing is copied, no recent file is added, the temporary output is kept,
  and a second « Enregistrer sous » to another name saves the document.

Written by the BMAD dev agent (Claude), before the fix. Three classes:
``TestDesktopBatch`` (D-), ``TestSaveAs`` (S-), ``TestDesktopControls``
(DK-). The batch runs the real ``BatchWorker`` in a thread (Story 21.1's
``Desktop.run``); « Enregistrer sous » runs the real single document
(``DetectionWorker``, ``ValidationScreen``, its finalization and its handoff
to the results screen), then ``ResultsScreen._on_save`` with the save dialog
returning the case's path, the toast recorded and ``shutil.copy2`` recorded.
Text 2 and the success text are read from ``en.ts`` (absent: a fixed string,
so the base fails at the comparison). The database's state is read as
values (``_state``). Preconditions call ``pytest.fail("PRE: ...")``, never
``assert``. Invented names only (Story 10.3a's rule). Qt offscreen; no spaCy
model.
"""

from __future__ import annotations

import inspect
import json
import logging
import os
import random
import secrets
import shutil
import threading
import time
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QFileDialog
from pytestqt.exceptions import TimeoutError as QtWaitTimeout

from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.gui.main_window import MainWindow
from gdpr_pseudonymizer.gui.screens import results as results_module
from gdpr_pseudonymizer.gui.screens.results import ResultsScreen
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.widgets.toast import Toast
from gdpr_pseudonymizer.gui.workers.batch_worker import BatchResult, BatchWorker
from gdpr_pseudonymizer.gui.workers.detection_worker import (
    DetectionResult,
    DetectionWorker,
)
from gdpr_pseudonymizer.validation.models import EntityReviewState
from tests.unit.gui.test_spreadsheet_withdrawal_desktop import (  # noqa: F401
    _french_after,
    _in_english,
    _ts,
    _window,
)
from tests.unit.test_check_output_first import (  # noqa: F401 - _settings: autouse
    PASSPHRASE,
    POSIX_LINK,
    SEED,
    _cleaned,
    _failure_row,
    _settings,
    _success_row,
)
from tests.unit.test_output_not_database import (
    AUTRE,
    CELIANE,
    LETTRE,
    PERSON,
    SIDE_FILES,
    WIN_SPELLINGS,
    WINDOWS,
    XFAIL_LINK,
    YSALINE,
    FakeDetector,
    Lot,
    _by_file,
    _dangling,
    _pre,
    _pseudonym,
    _seed,
    _spelled,
    _state,
    _text1,
)

WAIT_SECONDS = 60
CONTEXT = "ResultsScreen"
SUCCESS = "Document enregistré avec succès."
# What stands for Text 2 where en.ts has none (no TypeError on the base)
NO_TEXT2 = "<Text 2 not in en.ts>"
# The toast's own default duration (the success toast passes none)
TOAST_DEFAULT = inspect.signature(Toast.show_message).parameters["duration_ms"].default


# ---------------------------------------------------------------------------
# The desktop batch (Story 21.1's Desktop.run)
# ---------------------------------------------------------------------------


def _patch_detector(stack: ExitStack) -> None:
    """The stand-in detector on the class (the worker's thread gets it) and
    the seeded draws."""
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


def _desk_lot(tmp_path: Path, db_name: str) -> Lot:
    """``in/autre.txt`` and ``in/lettre.txt``, the output folder ``out``
    holding the seeded database ``out/<db_name>``."""
    folder = tmp_path / "cas"
    inputs, out = folder / "in", folder / "out"
    inputs.mkdir(parents=True)
    out.mkdir()
    db = out / db_name
    before = _seed(folder, db)
    autre, lettre = inputs / "autre.txt", inputs / "lettre.txt"
    autre.write_text(AUTRE, encoding="utf-8")
    lettre.write_text(LETTRE, encoding="utf-8")
    return Lot(inputs, out, db, autre, lettre, before)


def _run_batch(
    qapp: Any, lot: Lot, *, review: bool
) -> tuple[list[BatchResult], list[str], list[tuple[int, list[str]]]]:
    """The real worker in a thread on autre then lettre; each review answered
    with the names found. The batch results, the worker's errors, and the
    reviews asked for (index, names)."""
    worker = BatchWorker(
        files=[lot.autre, lot.lettre],
        output_dir=lot.out,
        db_path=str(lot.db),
        passphrase=PASSPHRASE,
        validate_per_document=review,
    )
    worker.setAutoDelete(False)
    results: list[BatchResult] = []
    errors: list[str] = []
    sent: list[tuple[int, list[str]]] = []
    pending: list[list[Any]] = []
    worker.signals.finished.connect(results.append)
    worker.signals.error.connect(errors.append)
    if review:

        def on_review(entities: list[Any], text: str, index: int, total: int) -> None:
            sent.append((index, [entity.text for entity in entities]))
            pending.append(list(entities))

        worker.signals.validation_required.connect(  # type: ignore[attr-defined]
            on_review
        )
    with ExitStack() as stack:
        _patch_detector(stack)
        thread = threading.Thread(target=worker.run)
        thread.start()
        deadline = time.monotonic() + WAIT_SECONDS
        while thread.is_alive() and time.monotonic() < deadline:
            qapp.processEvents()
            if pending and worker._waiting_for_validation:
                worker.submit_validation_result(pending.pop(0))
            time.sleep(0.01)
        if thread.is_alive():
            worker.cancel()
        thread.join(5)
        for _ in range(20):
            qapp.processEvents()
            time.sleep(0.01)
    _pre(not thread.is_alive(), f"the worker ended within {WAIT_SECONDS} s")
    return results, errors, sent


def _documents(results: list[BatchResult]) -> list[tuple[str, bool, str | None]]:
    if len(results) != 1:
        return []
    return [
        (doc.filename, doc.success, doc.error_message)
        for doc in results[0].per_document_results
    ]


class TestDesktopBatch:
    """The database named like lettre's output (``out/lettre_pseudonymized
    .txt``): lettre is refused before its review, autre is written."""

    def _refused(self, qapp: Any, tmp_path: Path, *, review: bool) -> None:
        lot = _desk_lot(tmp_path, "lettre_pseudonymized.txt")
        # the output path as the worker builds it (gui/workers/batch_worker.py)
        expected = _text1(str(lot.out / "lettre_pseudonymized.txt"), str(lot.db))
        results, errors, sent = _run_batch(qapp, lot, review=review)
        message = _cleaned(expected)
        documents = _documents(results)
        lettre = [doc for doc in documents if doc[0] == "lettre.txt"]

        # 1. lettre refused with Text 1, never sent for review
        assert (errors, lettre, [index for index, _ in sent if index == 1]) == (
            [],
            [("lettre.txt", False, message)],
            [],
        )
        assert results[0].errors == [f"lettre.txt: {message}"]
        # 2. autre reviewed (with review) and written
        assert sent == ([(0, [YSALINE])] if review else [])
        after = _state(lot.db)
        assert (after["integrity"], after["opens"]) == ("ok", True)
        assert [m for m in after["mappings"] if m[0] != YSALINE] == (
            lot.before["mappings"]
        )
        assert [(n, t) for n, t, _ in after["mappings"] if n == YSALINE] == [
            (YSALINE, PERSON)
        ]
        assert (lot.out / "autre_pseudonymized.txt").read_text(encoding="utf-8") == (
            f"{_pseudonym(after, YSALINE)} est venue."
        )
        # 3. The rows: the first run's, autre's success, lettre's failure
        assert after["operations"][:1] == lot.before["operations"]
        assert _by_file(after["operations"][1:]) == _by_file(
            [_success_row(lot.autre, 1), _failure_row(lot.lettre, message)]
        )

    def test_d_review(self, qapp: Any, tmp_path: Path) -> None:
        self._refused(qapp, tmp_path, review=True)

    def test_d_norev(self, qapp: Any, tmp_path: Path) -> None:
        self._refused(qapp, tmp_path, review=False)


# ---------------------------------------------------------------------------
# « Enregistrer sous » (the real single document up to the results screen)
# ---------------------------------------------------------------------------


def _text2(english: bool) -> str:
    """Text 2 as the toast shows it: the one ``ResultsScreen`` message of
    ``en.ts`` whose source holds « base de correspondances », translated in
    the app's language (English: its ``en.ts`` translation, which ``en.qm``
    must give); ``NO_TEXT2`` when there is none."""
    found = [
        (source, translation)
        for source, translation in _ts().get(CONTEXT, [])
        if "base de correspondances" in source
    ]
    if len(found) != 1:
        return NO_TEXT2
    source, translation = found[0]
    return translation if english else QCoreApplication.translate(CONTEXT, source)


def _success(english: bool) -> str:
    """« Document enregistré avec succès. », read from ``en.ts``."""
    found = [
        (source, translation)
        for source, translation in _ts().get(CONTEXT, [])
        if source == SUCCESS
    ]
    _pre(len(found) == 1, "en.ts holds the success text")
    source, translation = found[0]
    return translation if english else QCoreApplication.translate(CONTEXT, source)


class Saved:
    """A first run into ``cas/mappings.db``, then ``cas/lettre.txt`` (Céliane
    Vaupré) through the real single document, every row accepted, up to the
    results screen. Toasts recorded (message, duration); every confirmation
    continues."""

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
        self.folder = tmp_path / "cas"
        self.folder.mkdir()
        self.db = self.folder / "mappings.db"
        _seed(self.folder, self.db)
        lettre = self.folder / "lettre.txt"
        lettre.write_text(LETTRE, encoding="utf-8")
        if english:
            _in_english(qapp)
        self.toasts: list[tuple[str, int]] = []

        def record(
            cls: Any, message: str, parent: Any, duration_ms: int = TOAST_DEFAULT
        ) -> None:
            self.toasts.append((message, duration_ms))

        monkeypatch.setattr(Toast, "show_message", classmethod(record))
        monkeypatch.setattr(ConfirmDialog, "exec", lambda self: 1)
        detector = FakeDetector()
        monkeypatch.setattr(DocumentProcessor, "_get_detector", lambda self: detector)
        monkeypatch.setattr(
            DocumentProcessor,
            "_detect_and_filter_entities",
            lambda self, text, entity_type_filter=None: detector.detect_entities(text),
        )
        monkeypatch.setattr(secrets, "choice", random.Random(SEED).choice)

        self.window: MainWindow = _window(qtbot, gui_config)
        worker = DetectionWorker(str(lettre), str(self.db), PASSPHRASE)
        worker.setAutoDelete(False)
        found: list[Any] = []
        errors: list[str] = []
        worker.signals.finished.connect(found.append)
        worker.signals.error.connect(errors.append)
        worker.run()
        qapp.processEvents()
        _pre(
            not errors and len(found) == 1 and isinstance(found[0], DetectionResult),
            f"one detection result: {errors!a}",
        )
        self.window.resize(1200, 800)
        self.window.show()
        validation = self.window.stack.widget(self.window._screens["validation"])
        validation.start_validation(found[0])
        self.window.navigate_to("validation")
        qapp.processEvents()
        state = validation.validation_state
        _pre(state is not None, "a review is shown")
        for row in state.get_all_entities():
            if row.state == EntityReviewState.PENDING:
                state.accept_entity(row.entity_id)
        validation._on_finalize()
        try:
            qtbot.waitUntil(
                lambda: self.window.current_screen_name() == "results",
                timeout=WAIT_SECONDS * 1000,
            )
        except QtWaitTimeout:
            pass
        _pre(
            self.window.current_screen_name() == "results",
            "the finalization reached the results screen",
        )
        results = self.window.stack.currentWidget()
        _pre(isinstance(results, ResultsScreen), "the results screen")
        self.results: ResultsScreen = results
        temp = Path(self.results._temp_path)
        _pre(temp.is_file(), "the temporary output exists")
        self.temp_bytes = temp.read_bytes()
        _pre(
            CELIANE.encode("utf-8") not in self.temp_bytes,
            "the output is pseudonymized",
        )

    def save(self, target: str) -> tuple[list[tuple[str, int]], list[str]]:
        """« Enregistrer sous » with the dialog returning ``target``: the
        toasts shown and the copies made (their destinations)."""
        self.toasts.clear()
        copies: list[str] = []
        original = shutil.copy2

        def copy2(source: Any, destination: Any, *args: Any, **kwargs: Any) -> Any:
            copies.append(str(destination))
            return original(source, destination, *args, **kwargs)

        with ExitStack() as stack:
            stack.enter_context(
                patch.object(
                    QFileDialog,
                    "getSaveFileName",
                    new=lambda *args, **kwargs: (target, "Tous (*)"),
                )
            )
            stack.enter_context(patch.object(shutil, "copy2", new=copy2))
            self.results._on_save()
        self.qapp.processEvents()
        return list(self.toasts), copies

    def recent(self) -> list[str]:
        return list(self.window.config.get("recent_files", []))

    def temp(self) -> bytes | None:
        temp = Path(self.results._temp_path)
        return temp.read_bytes() if temp.is_file() else None


def _save_refused(saved: Saved, target: str, *, english: bool = False) -> None:
    """« Enregistrer sous » to ``target`` is refused with Text 2 (8 s);
    nothing else happens; a second « Enregistrer sous » to a new name saves
    the document."""
    text2 = _text2(english)
    before = _state(saved.db)
    db_bytes = saved.db.read_bytes()
    recent = saved.recent()
    toasts, copies = saved.save(target)

    # 1. Text 2 for 8 seconds, nothing copied
    assert (toasts, copies) == ([(text2, 8000)], [])
    # 2. The database unchanged, byte for byte, and as values
    assert (saved.db.read_bytes() == db_bytes, _state(saved.db)) == (True, before)
    # 3. The temporary output kept, no recent file
    assert (saved.temp(), saved.recent()) == (saved.temp_bytes, recent)
    # 4. A second « Enregistrer sous » to a new name saves the document
    second = saved.folder / "lettre_sortie.txt"
    toasts, copies = saved.save(str(second))
    assert (
        toasts,
        copies,
        second.read_bytes() if second.is_file() else None,
    ) == ([(_success(english), 3000)], [str(second)], saved.temp_bytes)


def _log_events(caplog: pytest.LogCaptureFixture) -> list[tuple[str, list[str]]]:
    """(event, its other keys) of each JSON log line of the case, in order."""
    found: list[tuple[str, list[str]]] = []
    for record in caplog.records:
        try:
            data = json.loads(record.getMessage())
        except ValueError:
            continue
        if isinstance(data, dict) and "event" in data:
            others = set(data) - {"event", "logger", "level", "timestamp"}
            found.append((str(data["event"]), sorted(others)))
    return found


class TestSaveAs:
    """« Enregistrer sous » to the database, another name of it, or its
    ``-wal`` file."""

    def test_s_db(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        _save_refused(saved, str(saved.db))

    def test_s_wal(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        target = str(saved.db) + "-wal"
        _pre(not os.path.exists(target), "no -wal file (the database closed)")
        _save_refused(saved, target)

    def test_s_hardlink(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        link = saved.folder / "lien.db"
        os.link(saved.db, link)
        _pre(os.path.samefile(link, saved.db), "lien.db is the database")
        _save_refused(saved, str(link))

    @WINDOWS
    def test_s_case(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        target = saved.folder / "MAPPINGS.DB"
        _pre(os.path.samefile(target, saved.db), "MAPPINGS.DB is the database")
        _save_refused(saved, str(target))

    @POSIX_LINK
    def test_s_symlink(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        link = saved.folder / "symbole.db"
        os.symlink(saved.db, link)
        _pre(os.path.samefile(link, saved.db), "symbole.db is the database")
        _save_refused(saved, str(link))

    def test_s_english(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # The English app (en.qm): Text 2's English in the toast
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config, english=True)
        _save_refused(saved, str(saved.db), english=True)

    @WINDOWS
    @pytest.mark.parametrize("kind", WIN_SPELLINGS)
    def test_s_wal_spelled(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        kind: str,
    ) -> None:
        # QA's REL-232-01: Windows' other spellings of the -wal file
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        _save_refused(saved, _spelled(kind, str(saved.db) + "-wal"))

    @POSIX_LINK
    @XFAIL_LINK
    @pytest.mark.parametrize("suffix", SIDE_FILES, ids=["wal", "shm", "journal"])
    def test_s_link_side_file(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        suffix: str,
    ) -> None:
        # Codex review 1: « Enregistrer sous » to a link to a side file not
        # there yet (the database is closed here)
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        link = saved.folder / "sortie.txt"
        _dangling(link, "mappings.db" + suffix)
        _save_refused(saved, str(link))

    def test_s_refusal_saves_no_config(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        # QA's QM6: a refused « Enregistrer sous » saves no settings (a
        # saved document does, once)
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        calls: list[str] = []
        monkeypatch.setattr(
            results_module, "save_gui_config", lambda config: calls.append("saved")
        )
        saved.save(str(saved.db))
        refused = list(calls)
        saved.save(str(saved.folder / "lettre_sortie.txt"))

        assert (refused, calls) == ([], ["saved"])

    def test_s_refusal_logs_no_path(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        # QA's QM7: the refusal's log line holds no path
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        caplog.set_level(logging.INFO, logger=results_module.__name__)
        caplog.clear()
        saved.save(str(saved.db))
        saved.save(str(saved.folder / "lettre_sortie.txt"))
        events = _log_events(caplog)
        _pre(
            [event for event, _ in events].count("document_saved") == 1,
            f"the log reaches caplog: {events!r}",
        )

        assert [
            (event, keys)
            for event, keys in events
            if event == "document_save_refused_database"
        ] == [("document_save_refused_database", [])]
        assert [
            record.getMessage()
            for record in caplog.records
            if any(
                spelling in record.getMessage()
                for spelling in (
                    str(saved.db),
                    saved.db.as_posix(),
                    json.dumps(str(saved.db))[1:-1],
                )
            )
        ] == []


# ---------------------------------------------------------------------------
# TestDesktopControls (DK-, the controls)
# ---------------------------------------------------------------------------


class TestDesktopControls:
    """Outputs that are not the database: written as today."""

    def _folder(self, qapp: Any, tmp_path: Path, *, review: bool) -> None:
        # The output folder holds the database mappings.db: no output takes
        # its name
        lot = _desk_lot(tmp_path, "mappings.db")
        results, errors, sent = _run_batch(qapp, lot, review=review)
        after = _state(lot.db)

        assert (errors, _documents(results)) == (
            [],
            [("autre.txt", True, ""), ("lettre.txt", True, "")],
        )
        assert sent == ([(0, [YSALINE]), (1, [CELIANE])] if review else [])
        assert (after["integrity"], after["opens"]) == ("ok", True)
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

    def test_dk_review_folder(self, qapp: Any, tmp_path: Path) -> None:
        self._folder(qapp, tmp_path, review=True)

    def test_dk_norev_folder(self, qapp: Any, tmp_path: Path) -> None:
        self._folder(qapp, tmp_path, review=False)

    def test_dk_save_ok(
        self,
        qapp: Any,
        qtbot: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        gui_config: dict[str, Any],
    ) -> None:
        saved = Saved(qapp, qtbot, tmp_path, monkeypatch, gui_config)
        target = saved.folder / "autre_sortie.txt"
        recent = saved.recent()
        toasts, copies = saved.save(str(target))

        assert (toasts, copies) == ([(_success(False), 3000)], [str(target)])
        assert target.read_bytes() == saved.temp_bytes
        assert saved.recent() == [str(target), *recent]
