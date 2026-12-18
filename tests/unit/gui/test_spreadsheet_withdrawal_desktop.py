"""The desktop app warns about spreadsheets and refuses a damaged ``.csv``
(Story 22.1).

- ``TestDetectionWorker``: the real ``DetectionWorker`` (its ``run()`` in the
  test thread) on a refused ``.csv`` emits Text 2 (its English in the
  English app), not ``finished``, and writes the failure row of a read
  error; the refusal is tested before the « password » and « corrupt »
  branches, so a folder name holding those words changes nothing.
- ``TestProcessingScreen`` and ``TestBatchScreen``: the real screens in a
  ``MainWindow``; the spreadsheet panel shows Text 1 for a ``.xlsx`` or a
  ``.csv`` (from the start of the analysis; while the batch list holds
  one) and hides otherwise.
- ``TestDesktopBatch``: the real ``BatchWorker`` in a thread (Story 21.1's
  harness). Without the review a refused ``.csv`` gets the read error's
  result and failure row; with « Valider les entités par document » every
  ``.xlsx`` and ``.csv`` is refused before its read with Text 3: never sent
  for review, nothing saved, no audit row, no output. DB-csv-permission
  (the orchestrator's decision of 2026-12-16 on Story 21.1's QM4): without
  the review, a ``.csv`` whose output is read-only reads ``write_file``'s
  « Permission denied », never the Excel writer's message.

Written by the BMAD dev agent (Claude), before the fix. No product text:
Texts 1 to 3 are read at run time from the ``en.ts`` of the package under
test (Text 1: the message of the screen's context whose English is
``process.SPREADSHEET_WARNING``; Text 2 and Text 3: the one message of the
contexts ``DetectionWorker`` and ``BatchWorker``), their English through
``QCoreApplication.translate`` with the shipped ``en.qm``; on the unfixed
code none exists, so the first comparison fails. Preconditions call
``pytest.fail("PRE: ...")``, never ``assert``. The detector is the stand-in
of ``tests/unit/test_spreadsheet_withdrawal.py``; the draws are seeded.
Invented names only (Story 10.3a's rule). Qt offscreen; no window is shown
and no dialog is run; no spaCy model.
"""

from __future__ import annotations

import os
import random
import secrets
import stat
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch
from xml.etree import ElementTree

import pytest
from PySide6.QtCore import QCoreApplication, QThreadPool
from PySide6.QtWidgets import QLabel, QWidget

import gdpr_pseudonymizer
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.data.database import init_database
from gdpr_pseudonymizer.gui.i18n import switch_language
from gdpr_pseudonymizer.gui.main_window import MainWindow
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.workers.batch_worker import BatchResult, BatchWorker
from gdpr_pseudonymizer.gui.workers.detection_worker import DetectionWorker
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.utils.file_handler import write_file
from tests.unit.test_spreadsheet_withdrawal import (
    FULL,
    LETTRE,
    LETTRE_NAME,
    NOTE_MD,
    NOTE_NAME,
    PASSPHRASE,
    PERSON,
    SEED,
    FakeDetector,
    _audit,
    _core,
    _listing,
    _pre,
    _replaced,
    _row,
    _rows_of,
    _warning,
    _workbook,
    _write_shape,
)

WAIT_SECONDS = 60
EARLIER = "contrat\n"
I18N = Path(gdpr_pseudonymizer.__file__).parent / "gui" / "i18n"


# ---------------------------------------------------------------------------
# Texts (from the en.ts of the package under test)
# ---------------------------------------------------------------------------


def _ts() -> dict[str, list[tuple[str, str]]]:
    """context -> [(French source, English translation)] of ``en.ts``."""
    path = I18N / "en.ts"
    _pre(path.is_file(), f"{path} exists")
    root = ElementTree.parse(path).getroot()
    messages: dict[str, list[tuple[str, str]]] = {}
    for context in root.findall("context"):
        name = context.findtext("name") or ""
        for message in context.findall("message"):
            messages.setdefault(name, []).append(
                (
                    message.findtext("source") or "",
                    message.findtext("translation") or "",
                )
            )
    _pre(sum(map(len, messages.values())) >= 300, "en.ts holds its messages")
    return messages


def _text1(context: str) -> str | None:
    """Text 1: the message of ``context`` whose English is the warning."""
    warning = _warning()
    found = [
        s for s, t in _ts().get(context, []) if warning is not None and t == warning
    ]
    return found[0] if len(found) == 1 else None


def _only(context: str) -> str | None:
    """The one message of ``context`` (Text 2, Text 3)."""
    found = [source for source, _ in _ts().get(context, [])]
    return found[0] if len(found) == 1 else None


def _english(context: str, source: str | None) -> str | None:
    return None if source is None else QCoreApplication.translate(context, source)


@pytest.fixture(autouse=True)
def _french_after(qapp: Any) -> Iterator[None]:
    """Each case ends in French (Story 16.2)."""
    yield
    switch_language(qapp, "fr")


def _in_english(qapp: Any) -> None:
    """English, before any widget or worker of the case is made."""
    _pre(switch_language(qapp, "en"), "switch_language en")
    QCoreApplication.processEvents()


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------


def _detector(stack: ExitStack) -> None:
    """The stand-in detector on the class (the workers' threads get it) and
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


def _new_db(folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "mappings.db"
    init_database(str(path), PASSPHRASE)
    return path


class Undo:
    """A read-only flag, undone at the latest when the case ends."""

    def __init__(self) -> None:
        self._steps: list[Callable[[], None]] = []

    def add(self, step: Callable[[], None]) -> None:
        self._steps.append(step)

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


def _read_only(path: Path, undo: Undo) -> None:
    """An earlier output marked read-only (Story 21.1's)."""
    if os.name != "nt" and os.geteuid() == 0:  # type: ignore[attr-defined]
        pytest.skip("root writes a read-only file")
    path.write_text(EARLIER, encoding="utf-8")
    os.chmod(path, stat.S_IREAD)
    undo.add(lambda: os.chmod(path, stat.S_IREAD | stat.S_IWRITE))
    _pre(not os.access(path, os.W_OK), f"{path.name} is read-only")


def _writer_message(path: Path) -> str:
    """Story 21.1's oracle: ``write_file`` on the same path, its error
    cleaned as the failure row cleans it. A system where it writes is a
    skip."""
    try:
        write_file(str(path), "x")
    except Exception as error:  # noqa: BLE001 - the writer's own error is the oracle
        return DocumentProcessor._sanitize_error_message(error)
    pytest.skip(f"this system writes {path.name}: the cause does not refuse")


def _lot(tmp_path: Path, *names: str) -> list[Path]:
    """lot/ holding the named documents (a shape name, « liste.xlsx » or
    « MAJ.XLSX », « lettre.txt », « note.md »), in the order given."""
    folder = tmp_path / "lot"
    folder.mkdir(exist_ok=True)
    files = []
    for name in names:
        if name in ("liste.xlsx", "MAJ.XLSX"):
            files.append(_workbook(folder / name))
        elif name == "lettre.txt":
            (folder / name).write_text(LETTRE, encoding="utf-8")
            files.append(folder / name)
        elif name == "note.md":
            (folder / name).write_text(NOTE_MD, encoding="utf-8")
            files.append(folder / name)
        else:
            files.append(_write_shape(folder, name))
    return files


# ---------------------------------------------------------------------------
# TestDetectionWorker (8 marked, 3 controls)
# ---------------------------------------------------------------------------


def _detect(qapp: Any, path: Path, db: Path) -> tuple[list[str], list[Any]]:
    """The real worker's ``run()`` in this thread: its error and finished
    signals, in order."""
    worker = DetectionWorker(
        file_path=str(path), db_path=str(db), passphrase=PASSPHRASE, theme="neutral"
    )
    errors: list[str] = []
    finished: list[Any] = []
    worker.signals.error.connect(errors.append)
    worker.signals.finished.connect(finished.append)
    with ExitStack() as stack:
        _detector(stack)
        worker.run()
    qapp.processEvents()
    return errors, finished


DETECTION_REFUSED = [
    pytest.param("r_nohdr_full_crlf", "docs", id="r_nohdr_full_crlf"),
    pytest.param("r_nohdr_email", "docs", id="r_nohdr_email"),
    pytest.param("r_nohdr_first_3rows", "docs", id="r_nohdr_first_3rows"),
    pytest.param("r_bom_nohdr_full", "docs", id="r_bom_nohdr_full"),
    pytest.param("r_nohdr_full_crlf", "password_lists", id="path_password_lists"),
    pytest.param("r_nohdr_full_crlf", "corrupt_files", id="path_corrupt_files"),
    pytest.param("r_nohdr_full_crlf", "protégé", id="path_protege"),
]


class TestDetectionWorker:
    """A single document opened or dropped in the desktop app."""

    def _refused(
        self, qapp: Any, tmp_path: Path, name: str, folder: str, expected: str | None
    ) -> None:
        source = _write_shape(tmp_path / folder, name)
        db = _new_db(tmp_path / "base")

        errors, finished = _detect(qapp, source, db)
        audit = _audit(db)

        # Text 2 (the error signal), no « finished », one failure row
        assert (errors, finished) == ([expected], [])
        assert audit == [_row(source, 0, f"FileProcessingError: {_core(source)}")]
        assert _rows_of(db) == []

    @pytest.mark.parametrize(("name", "folder"), DETECTION_REFUSED)
    def test_d_refused(self, qapp: Any, tmp_path: Path, name: str, folder: str) -> None:
        self._refused(qapp, tmp_path, name, folder, _only("DetectionWorker"))

    def test_d_en(self, qapp: Any, tmp_path: Path) -> None:
        _in_english(qapp)
        expected = _english("DetectionWorker", _only("DetectionWorker"))
        self._refused(qapp, tmp_path, "r_nohdr_full_crlf", "docs", expected)

    def _ok(self, qapp: Any, tmp_path: Path, source: Path, names: list[str]) -> None:
        db = _new_db(tmp_path / "base")

        errors, finished = _detect(qapp, source, db)

        assert errors == []
        assert len(finished) == 1
        found = sorted(entity.text for entity in finished[0].detected_entities)
        assert found == sorted(names)

    def test_d_ok_csv(self, qapp: Any, tmp_path: Path) -> None:
        source = _write_shape(tmp_path / "docs", "a_comma_hdr")
        self._ok(qapp, tmp_path, source, list(FULL[:3]))

    def test_d_ok_xlsx(self, qapp: Any, tmp_path: Path) -> None:
        (tmp_path / "docs").mkdir()
        source = _workbook(tmp_path / "docs" / "liste.xlsx")
        self._ok(qapp, tmp_path, source, list(FULL[:3]))

    def test_d_ok_txt(self, qapp: Any, tmp_path: Path) -> None:
        (source,) = _lot(tmp_path, "lettre.txt")
        self._ok(qapp, tmp_path, source, [LETTRE_NAME])


# ---------------------------------------------------------------------------
# The screens
# ---------------------------------------------------------------------------


def _window(qtbot: Any, gui_config: dict[str, Any]) -> MainWindow:
    """A ``MainWindow`` with its screens, as the GUI conftest's
    ``main_window`` (made here, after the case's language)."""
    from gdpr_pseudonymizer.gui.screens.batch import BatchScreen
    from gdpr_pseudonymizer.gui.screens.database import DatabaseScreen
    from gdpr_pseudonymizer.gui.screens.home import HomeScreen
    from gdpr_pseudonymizer.gui.screens.processing import ProcessingScreen
    from gdpr_pseudonymizer.gui.screens.results import ResultsScreen
    from gdpr_pseudonymizer.gui.screens.settings import SettingsScreen
    from gdpr_pseudonymizer.gui.screens.validation import ValidationScreen

    window = MainWindow(config=gui_config)
    qtbot.addWidget(window)
    window.add_screen("home", HomeScreen(window))
    window.add_screen("settings", SettingsScreen(window))
    window.add_screen("processing", ProcessingScreen(window))
    window.add_screen("validation", ValidationScreen(window))
    window.add_screen("results", ResultsScreen(window))
    window.add_screen("batch", BatchScreen(window))
    window.add_screen("database", DatabaseScreen(window))
    window.navigate_to("home")
    return window


def _screen(window: MainWindow, name: str) -> Any:
    return window.stack.widget(window._screens[name])


def _shown(screen: QWidget) -> bool:
    """The spreadsheet panel shows (on the base it does not exist)."""
    panel = getattr(screen, "sheet_panel", None)
    return panel is not None and panel.isVisibleTo(screen)


def _sheet_text(screen: QWidget) -> str | None:
    label = getattr(screen, "sheet_label", None)
    return None if label is None else label.text()


def _visible_labels(screen: QWidget, text: str | None) -> list[QLabel]:
    """The labels of ``screen`` that show ``text``."""
    return [
        label
        for label in screen.findChildren(QLabel)
        if text is not None and label.text() == text and label.isVisibleTo(screen)
    ]


class _Dismissed:
    def exec(self) -> int:
        return 0


class Single:
    """The processing screen of a single document: the model taken as
    installed, the stand-in detector, each informational window recorded
    (title, text) and never run."""

    def __init__(self, qapp: Any, window: MainWindow, tmp_path: Path) -> None:
        self.qapp = qapp
        self.window = window
        self.screen = _screen(window, "processing")
        self.db = _new_db(tmp_path / "base")
        self.dialogs: list[tuple[str, str]] = []

    def start(self, path: Path) -> tuple[bool, bool]:
        """Start the analysis of ``path``: the panel right after
        ``start_processing``, then once the analysis has ended."""

        def informational(
            title: str, message: str, dismiss_label: str = "", parent: object = None
        ) -> _Dismissed:
            self.dialogs.append((title, message))
            return _Dismissed()

        with ExitStack() as stack:
            _detector(stack)
            stack.enter_context(
                patch(
                    "gdpr_pseudonymizer.gui.workers.model_manager.ModelManager"
                    ".is_model_installed",
                    return_value=True,
                )
            )
            stack.enter_context(
                patch.object(
                    ConfirmDialog, "informational", new=staticmethod(informational)
                )
            )
            self.window.navigate_to("processing")
            self.screen.start_processing(str(path), str(self.db), PASSPHRASE)
            at_start = _shown(self.screen)
            pool = QThreadPool.globalInstance()
            deadline = time.monotonic() + WAIT_SECONDS
            while time.monotonic() < deadline:
                self.qapp.processEvents()
                if pool.activeThreadCount() == 0 and not self.screen.is_processing:
                    break
                time.sleep(0.01)
            for _ in range(20):
                self.qapp.processEvents()
                time.sleep(0.01)
            _pre(pool.activeThreadCount() == 0, "the analysis ended")
        return at_start, _shown(self.screen)


def _nonames(folder: Path) -> Path:
    """A .csv with no name in it (« Note,Montant », « contrat,10 »)."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "tableau.csv"
    # Bytes, so that every system gets the same CRLF file
    path.write_bytes(b"Note,Montant\r\ncontrat,10\r\n")
    return path


class TestProcessingScreen:
    """The panel of the processing screen."""

    def test_s_csv(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)
        source = _write_shape(tmp_path / "docs", "a_comma_hdr")

        at_start, after = single.start(source)

        assert (at_start, _sheet_text(single.screen)) == (
            True,
            _text1("ProcessingScreen"),
        )
        assert after is True

    def test_s_xlsx(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)
        (tmp_path / "docs").mkdir()
        source = _workbook(tmp_path / "docs" / "liste.xlsx")

        at_start, after = single.start(source)

        assert (at_start, after, _sheet_text(single.screen)) == (
            True,
            True,
            _text1("ProcessingScreen"),
        )

    def test_s_xlsx_upper(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        # QA follow-up (QA6): an upper-case extension shows the panel too
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)
        (tmp_path / "docs").mkdir()
        source = _workbook(tmp_path / "docs" / "MAJ.XLSX")

        at_start, after = single.start(source)

        assert (at_start, after, _sheet_text(single.screen)) == (
            True,
            True,
            _text1("ProcessingScreen"),
        )

    def test_s_zero(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)

        _, after = single.start(_nonames(tmp_path / "docs"))
        zero = single.screen.warning_panel.isVisibleTo(single.screen)

        # Both panels: the spreadsheet warning and « no name found »
        assert (after, zero) == (True, True)

    def test_s_txt_after_csv(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)
        _, after_csv = single.start(_write_shape(tmp_path / "docs", "a_comma_hdr"))
        (lettre,) = _lot(tmp_path, "lettre.txt")

        at_start, after_txt = single.start(lettre)

        assert (after_csv, at_start, after_txt) == (True, False, False)

    def test_s_refused(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)

        single.start(_write_shape(tmp_path / "docs", "r_nohdr_full_crlf"))

        # « Erreur de traitement » with Text 2, then the home screen
        assert [message for _, message in single.dialogs] == [_only("DetectionWorker")]
        assert single.window.current_screen_name() == "home"

    def test_s_en(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        _in_english(qapp)
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)

        at_start, _ = single.start(_write_shape(tmp_path / "docs", "a_comma_hdr"))

        assert (at_start, _sheet_text(single.screen)) == (True, _warning())

    def test_s_txt(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        single = Single(qapp, _window(qtbot, gui_config), tmp_path)
        (lettre,) = _lot(tmp_path, "lettre.txt")

        single.start(lettre)

        assert _visible_labels(single.screen, _text1("ProcessingScreen")) == []
        assert single.screen.summary_panel.isVisibleTo(single.screen)


class TestBatchScreen:
    """The panel of the batch screen, under « N fichier(s) supporté(s) »."""

    def _folder(self, qapp: Any, window: MainWindow, folder: Path, count: int) -> bool:
        screen = _screen(window, "batch")
        window.navigate_to("batch")
        screen.folder_input.setText(str(folder))
        qapp.processEvents()
        _pre(screen.file_table.rowCount() == count, f"{count} files listed")
        return _shown(screen)

    def _folders(self, tmp_path: Path) -> tuple[Path, Path, Path]:
        """avec_csv/ (a .csv, a .txt), avec_xlsx/ (a .xlsx, a .txt),
        texte/ (a .txt, a .md)."""
        with_csv = tmp_path / "avec_csv"
        _write_shape(with_csv, "a_comma_hdr")
        (with_csv / "lettre.txt").write_text(LETTRE, encoding="utf-8")
        with_xlsx = tmp_path / "avec_xlsx"
        with_xlsx.mkdir()
        _workbook(with_xlsx / "liste.xlsx")
        (with_xlsx / "lettre.txt").write_text(LETTRE, encoding="utf-8")
        text = tmp_path / "texte"
        text.mkdir()
        (text / "lettre.txt").write_text(LETTRE, encoding="utf-8")
        (text / "note.md").write_text(NOTE_MD, encoding="utf-8")
        return with_csv, with_xlsx, text

    def test_bs_csv(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        window = _window(qtbot, gui_config)
        with_csv, _, _ = self._folders(tmp_path)

        shown = self._folder(qapp, window, with_csv, 2)

        assert (shown, _sheet_text(_screen(window, "batch"))) == (
            True,
            _text1("BatchScreen"),
        )

    def test_bs_xlsx(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        window = _window(qtbot, gui_config)
        _, with_xlsx, _ = self._folders(tmp_path)

        shown = self._folder(qapp, window, with_xlsx, 2)

        assert (shown, _sheet_text(_screen(window, "batch"))) == (
            True,
            _text1("BatchScreen"),
        )

    def test_bs_leaves(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        window = _window(qtbot, gui_config)
        with_csv, _, text = self._folders(tmp_path)

        shown = [
            self._folder(qapp, window, with_csv, 2),
            self._folder(qapp, window, text, 2),
            self._folder(qapp, window, with_csv, 2),
        ]

        assert shown == [True, False, True]

    def test_bs_en(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        _in_english(qapp)
        window = _window(qtbot, gui_config)
        with_csv, _, _ = self._folders(tmp_path)

        shown = self._folder(qapp, window, with_csv, 2)

        assert (shown, _sheet_text(_screen(window, "batch"))) == (True, _warning())

    def test_bs_txt(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        window = _window(qtbot, gui_config)
        _, _, text = self._folders(tmp_path)

        self._folder(qapp, window, text, 2)

        assert _visible_labels(_screen(window, "batch"), _text1("BatchScreen")) == []

    def test_bs_add_upper(
        self, qapp: Any, qtbot: Any, gui_config: dict[str, Any], tmp_path: Path
    ) -> None:
        # Codex review 1: « Ajouter des fichiers » with LISTE.CsV (the list
        # the screen builds from the picked files) shows the panel
        window = _window(qtbot, gui_config)
        screen = _screen(window, "batch")
        window.navigate_to("batch")
        source = _write_shape(tmp_path / "docs", "a_comma_hdr", stem="LISTE")
        picked = source.with_name("LISTE.CsV")
        source.rename(picked)
        with patch(
            "gdpr_pseudonymizer.gui.screens.batch.QFileDialog.getOpenFileNames",
            return_value=([str(picked)], ""),
        ):
            screen._add_files()
        qapp.processEvents()
        _pre(screen.file_table.rowCount() == 1, "LISTE.CsV listed")

        assert (_shown(screen), _sheet_text(screen)) == (True, _text1("BatchScreen"))


# ---------------------------------------------------------------------------
# TestDesktopBatch (4 marked, 3 controls)
# ---------------------------------------------------------------------------


def _run_batch(
    qapp: Any,
    files: list[Path],
    out: Path,
    db: Path,
    *,
    review: bool,
    continue_on_error: bool = True,
) -> tuple[BatchResult, list[tuple[int, list[str]]]]:
    """The real worker in a thread (Story 21.1's harness); each review
    answered with the names found. Returns the batch result and the reviews
    asked for (document index, names)."""
    out.mkdir(exist_ok=True)
    worker = BatchWorker(
        files=files,
        output_dir=out,
        db_path=str(db),
        passphrase=PASSPHRASE,
        continue_on_error=continue_on_error,
        validate_per_document=review,
    )
    worker.setAutoDelete(False)
    results: list[BatchResult] = []
    errors: list[str] = []
    sent: list[tuple[int, list[str]]] = []
    pending: list[list[DetectedEntity]] = []
    worker.signals.finished.connect(results.append)
    worker.signals.error.connect(errors.append)
    if review:

        def on_review(
            entities: list[DetectedEntity], text: str, index: int, total: int
        ) -> None:
            sent.append((index, [entity.text for entity in entities]))
            pending.append(list(entities))

        worker.signals.validation_required.connect(  # type: ignore[attr-defined]
            on_review
        )
    with ExitStack() as stack:
        _detector(stack)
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
    _pre(not errors and len(results) == 1, f"one batch result: {errors}")
    return results[0], sent


def _documents(result: BatchResult) -> list[tuple[str, bool, str]]:
    """(file name, success, tooltip) of each document, in order."""
    return [
        (doc.filename, doc.success, doc.error_message)
        for doc in result.per_document_results
    ]


class TestDesktopBatch:
    """The desktop batch, with and without « Valider les entités par
    document »."""

    def test_db_no_review(self, qapp: Any, tmp_path: Path) -> None:
        files = _lot(tmp_path, "r_nohdr_full_crlf", "a_comma_hdr", "lettre.txt")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")
        message = f"FileProcessingError: {_core(files[0])}"

        result, _ = _run_batch(qapp, files, out, db, review=False)

        assert _documents(result) == [
            ("r_nohdr_full_crlf.csv", False, message),
            ("a_comma_hdr.csv", True, ""),
            ("lettre.txt", True, ""),
        ]
        assert result.errors == [f"r_nohdr_full_crlf.csv: {message}"]
        assert _rows_of(db) == sorted((n, PERSON) for n in (*FULL[:3], LETTRE_NAME))
        assert _audit(db) == [
            _row(files[1], 3, None),
            _row(files[2], 1, None),
            _row(files[0], 0, message),
        ]
        assert _listing(out) == [
            "a_comma_hdr_pseudonymized.csv",
            "lettre_pseudonymized.txt",
        ]

    def _review(self, qapp: Any, tmp_path: Path, text3: str | None) -> None:
        files = _lot(tmp_path, "liste.xlsx", "a_comma_hdr", "lettre.txt")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")

        result, sent = _run_batch(qapp, files, out, db, review=True)

        # Only lettre.txt is sent for review (today: every document)
        assert sent == [(2, [LETTRE_NAME])]
        assert _documents(result) == [
            ("liste.xlsx", False, text3),
            ("a_comma_hdr.csv", False, text3),
            ("lettre.txt", True, ""),
        ]
        assert result.errors == [f"liste.xlsx: {text3}", f"a_comma_hdr.csv: {text3}"]
        # Nothing saved, no audit row and no output for the spreadsheets
        assert _rows_of(db) == [(LETTRE_NAME, PERSON)]
        assert _audit(db) == [_row(files[2], 1, None)]
        assert _listing(out) == ["lettre_pseudonymized.txt"]
        assert (out / "lettre_pseudonymized.txt").read_text(
            encoding="utf-8"
        ) == _replaced(db, LETTRE)

    def test_q_review(self, qapp: Any, tmp_path: Path) -> None:
        self._review(qapp, tmp_path, _only("BatchWorker"))

    def test_q_review_en(self, qapp: Any, tmp_path: Path) -> None:
        _in_english(qapp)
        self._review(qapp, tmp_path, _english("BatchWorker", _only("BatchWorker")))

    def test_q_stop(self, qapp: Any, tmp_path: Path) -> None:
        files = _lot(tmp_path, "liste.xlsx", "lettre.txt")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")

        result, sent = _run_batch(
            qapp, files, out, db, review=True, continue_on_error=False
        )

        # « Continuer en cas d'erreur » off: the batch stops at liste.xlsx
        assert _documents(result) == [("liste.xlsx", False, _only("BatchWorker"))]
        assert sent == []
        assert _listing(out) == []
        assert _audit(db) == []

    # QA follow-up (QA's TEST-221-01): an upper-case extension (QA1) and a
    # damaged .csv (QA5) in the batch with review: refused before the read

    def test_q_review_upper(self, qapp: Any, tmp_path: Path) -> None:
        files = _lot(tmp_path, "MAJ.XLSX", "lettre.txt")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")
        text3 = _only("BatchWorker")

        result, sent = _run_batch(qapp, files, out, db, review=True)

        assert sent == [(1, [LETTRE_NAME])]
        assert _documents(result) == [
            ("MAJ.XLSX", False, text3),
            ("lettre.txt", True, ""),
        ]
        assert _audit(db) == [_row(files[1], 1, None)]
        assert _listing(out) == ["lettre_pseudonymized.txt"]

    def test_q_review_damaged(self, qapp: Any, tmp_path: Path) -> None:
        # Refused before its read: Text 3, not the core message, and no
        # failure row (the orchestrator's decision on Q1)
        files = _lot(tmp_path, "r_nohdr_full_crlf", "lettre.txt")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")
        text3 = _only("BatchWorker")

        result, sent = _run_batch(qapp, files, out, db, review=True)

        assert sent == [(1, [LETTRE_NAME])]
        assert _documents(result) == [
            ("r_nohdr_full_crlf.csv", False, text3),
            ("lettre.txt", True, ""),
        ]
        assert result.errors == [f"r_nohdr_full_crlf.csv: {text3}"]
        assert _audit(db) == [_row(files[1], 1, None)]
        assert _rows_of(db) == [(LETTRE_NAME, PERSON)]
        assert _listing(out) == ["lettre_pseudonymized.txt"]

    def test_db_ok_no_review(self, qapp: Any, tmp_path: Path) -> None:
        files = _lot(tmp_path, "a_comma_hdr", "liste.xlsx", "lettre.txt")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")

        result, _ = _run_batch(qapp, files, out, db, review=False)

        assert [success for _, success, _ in _documents(result)] == [True] * 3
        assert result.errors == []
        assert _listing(out) == [
            "a_comma_hdr_pseudonymized.csv",
            "lettre_pseudonymized.txt",
            "liste_pseudonymized.xlsx",
        ]
        assert (out / "lettre_pseudonymized.txt").read_text(
            encoding="utf-8"
        ) == _replaced(db, LETTRE)

    def test_db_ok_review(self, qapp: Any, tmp_path: Path) -> None:
        files = _lot(tmp_path, "lettre.txt", "note.md")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")

        result, sent = _run_batch(qapp, files, out, db, review=True)

        assert sent == [(0, [LETTRE_NAME]), (1, [NOTE_NAME])]
        assert [success for _, success, _ in _documents(result)] == [True, True]
        assert (out / "lettre_pseudonymized.txt").read_text(
            encoding="utf-8"
        ) == _replaced(db, LETTRE)
        assert (out / "note_pseudonymized.md").read_text(encoding="utf-8") == _replaced(
            db, NOTE_MD
        )

    def test_db_csv_permission(self, qapp: Any, tmp_path: Path, undo: Undo) -> None:
        # The orchestrator's decision on Story 21.1's QM4 (AC10): without the
        # review, a .csv whose output is read-only reads write_file's
        # « Permission denied », never the Excel writer's message (M17)
        files = _lot(tmp_path, "a_comma_hdr", "lettre.txt")
        out, db = tmp_path / "sortie", _new_db(tmp_path / "base")
        out.mkdir()
        output = out / "a_comma_hdr_pseudonymized.csv"
        _read_only(output, undo)

        result, _ = _run_batch(qapp, files, out, db, review=False)
        oracle = _writer_message(output)

        assert _documents(result) == [
            ("a_comma_hdr.csv", False, oracle),
            ("lettre.txt", True, ""),
        ]
        assert result.errors == [f"a_comma_hdr.csv: {oracle}"]
        assert _audit(db) == [_row(files[0], 0, oracle), _row(files[1], 1, None)]
        assert _rows_of(db) == [(LETTRE_NAME, PERSON)]
        assert (out / "lettre_pseudonymized.txt").read_text(
            encoding="utf-8"
        ) == _replaced(db, LETTRE)
