"""Story 23.5: cancelling an analysis drops its result (desktop, single document).

An analysis cancelled with « Annuler », or left running when another document
is opened, must reach nothing the user sees, reviews or saves: only the
document the processing screen's header names shows its summary, reaches
« Continuer », the review and the saved file; no message of the earlier
analysis sends the user away; no model download of the earlier analysis
starts a detection; a remembered passphrase the database refuses is forgotten
(Story 11.4) even when the earlier analysis's refusal is handled first.

Written by the BMAD dev agent (Claude), before the fix. Classes
``TestQAOrders`` (Q-), ``TestLateSignals`` (S-), ``TestDownload`` (D-),
``TestOtherRoutes`` (M-, R-), ``TestClearedResult`` (X-) and
``TestControls`` (C-), as the story's Test Plan names them.

The harness (the SM's probe ``sm235.py``, with the stand-in detector):

- the real ``MainWindow`` and its screens (the conftest's ``main_window``),
  the real ``DetectionWorker`` and ``ModelDownloadWorker`` threads, the real
  review, its finalization and « Enregistrer sous »;
- detection: the real ``DocumentProcessor.detect_entities`` reads the real
  file; the detector behind it is a stand-in that finds this file's invented
  names (Story 23.2's pattern); a gate per document waits on a
  ``threading.Event`` before (or, for R-edited, after) the real call;
- a late error: A is ``rapport_A.pdf`` holding bytes that are not a PDF, so
  the real reader fails and the real worker sends its error;
- the model download: ``ModelManager.is_model_installed`` answers per test
  and the ``subprocess`` of the real ``ModelDownloadWorker`` is replaced by a
  stand-in held per call (the real ``spacy download`` never runs);
- every detection and download worker is a recording subclass that keeps its
  ``signals`` object alive until the test ends (except in C-normal,
  C-download and C-download-error), so a late signal of an earlier analysis
  really reaches the screen. Its recorders are connected in ``run()``, after
  the screen's own connections, directly (in the worker's thread): a signal
  is recorded only once the screen's event for it is queued;
- ``ConfirmDialog.informational`` is recorded (title, message), every other
  ``ConfirmDialog`` answers yes, toasts are recorded, the file dialogs return
  the case's path, the passphrase window answers per test.

Each case outside ``TestControls`` (marked xfail at the tests-first commit)
waits only on what the base and the fix both reach, then compares one value
per step, the run's own outcome first, so it failed at an ``AssertionError``
on the base. Preconditions call ``pytest.fail("PRE: ...")``
(``pre``), never ``assert``. Expected values are computed at run time (the
documents' texts, the pseudonyms read from the database, the workers' own
messages). Invented names only (Story 10.3a's rule). Qt offscreen; no spaCy
model; no child process.
"""

from __future__ import annotations

import gc
import os
import random
import secrets
import subprocess
import threading
import time
import weakref
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent, Qt, QThreadPool
from PySide6.QtWidgets import QDialog, QFileDialog
from pytestqt.exceptions import TimeoutError as QtWaitTimeout

import gdpr_pseudonymizer.data.database as database_module
import gdpr_pseudonymizer.gui.screens.processing as processing_module
import gdpr_pseudonymizer.gui.workers.detection_worker as detection_module
import gdpr_pseudonymizer.gui.workers.model_manager as model_module
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.data.database import init_database, open_database
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.gui.widgets import passphrase_dialog as passphrase_module
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.widgets.toast import Toast
from gdpr_pseudonymizer.gui.workers.detection_worker import DetectionResult
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.validation.models import EntityReviewState

PASSPHRASE = "quistrel_pass_235_A!"
WRONG = "malvoisin_faux_235!"
SEED = 235
WAIT_MS = 60000
SETTLE_MS = 300
GATE_SECONDS = 120

# A holds three names and B one, so their summaries differ (A: 3, B: 1)
TEXT_A = (
    "Objet : bail du local commercial\n\n"
    "Orlane Quistrel signe le contrat de location le 4 avril.\n"
    "Le garant, Térence Malvoisin, a transmis ses justificatifs.\n"
    "Copie adressée à Céliane Vaupré.\n"
)
TEXT_A2 = (
    "Objet : bail du local commercial, version corrigée\n\n"
    "Le garant, Térence Malvoisin, a transmis ses justificatifs.\n"
)
TEXT_B = (
    "Objet : commande de fournitures\n\n"
    "La commande numéro 2291 est validée.\n"
    "La livraison est prévue à l'atelier de Gaspard Ollivrin.\n"
)
TEXT_X = "Ombeline Darbosse a écrit.\n"
TEXT_Y = "Tancrelin Plessard a répondu.\n"
A_NAMES = ["Orlane Quistrel", "Térence Malvoisin", "Céliane Vaupré"]
A2_NAMES = ["Térence Malvoisin"]
B_NAMES = ["Gaspard Ollivrin"]
NAMES = A_NAMES + B_NAMES + ["Ombeline Darbosse", "Tancrelin Plessard"]
BAD_PDF = b"%PDF-1.4\nce fichier n'est pas un PDF lisible\n%%EOF\n"

_REAL_DETECT = DocumentProcessor.detect_entities
_REAL_PROCESS = DocumentProcessor.process_document
_REAL_DETECTION_WORKER = detection_module.DetectionWorker
_REAL_DOWNLOAD_WORKER = model_module.ModelDownloadWorker

# The window of the earlier test of this file, and whether Qt reported it
# destroyed (the PRE of ``_window_deleted``)
_PREVIOUS: dict[str, Any] = {}


def pre(condition: bool, message: str) -> None:
    """A precondition: fails the test with "PRE: ..." (``pytest.fail``
    raises ``Failed``, not ``AssertionError``)."""
    if not condition:
        pytest.fail(f"PRE: {message}")


def _key(path: Any) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


class FakeDetector:
    """Finds every occurrence of each invented name, as a PERSON."""

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        found: list[DetectedEntity] = []
        for name in NAMES:
            start = text.find(name)
            while start != -1:
                found.append(
                    DetectedEntity(
                        text=name,
                        entity_type="PERSON",
                        start_pos=start,
                        end_pos=start + len(name),
                        confidence=0.9,
                        source="spacy",
                    )
                )
                start = text.find(name, start + 1)
        return sorted(found, key=lambda entity: entity.start_pos)


@pytest.fixture(autouse=True)
def _window_deleted(qapp: Any) -> Iterator[None]:
    """Each test's window really deleted (the probe's fourth round): the
    posted ``DeferredDelete`` events are sent after each test, once its
    kept workers and signals are released (``h``'s teardown runs first);
    the window of the earlier test must be gone on the Qt side."""
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    previous = _PREVIOUS.pop("window", None)
    if previous is not None:
        window, destroyed = previous
        pre(
            bool(destroyed) or not shiboken6.isValid(window),
            "the window of the earlier test was deleted",
        )
    yield
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


class Harness:
    """One test's window, documents, gates, recorders and stand-ins."""

    def __init__(
        self,
        qtbot: Any,
        main_window: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        self.qtbot = qtbot
        self.mw = main_window
        self.tmp = tmp_path
        self.monkeypatch = monkeypatch
        self.lock = threading.Lock()
        self.events: list[threading.Event] = []
        self.keep = True
        self.model_installed = True

        self.home = self.screen("home")
        self.ps = self.screen("processing")
        self.vs = self.screen("validation")
        self.db = tmp_path / "scratch.db"
        self.adir, self.bdir = tmp_path / "dossier_A", tmp_path / "dossier_B"
        self.adir.mkdir()
        self.bdir.mkdir()
        self.a = self.adir / "bail_A.txt"
        self.b = self.bdir / "commande_B.txt"
        self.a.write_bytes(TEXT_A.encode("utf-8"))
        self.b.write_bytes(TEXT_B.encode("utf-8"))
        self.a_inputs = [self.a.name]
        self.mw.cached_passphrase = (str(self.db), PASSPHRASE)
        self.mw.resize(1200, 800)
        self.mw.show()
        destroyed: list[bool] = []
        self.mw.destroyed.connect(lambda *args: destroyed.append(True))
        _PREVIOUS["window"] = (self.mw, destroyed)

        self.messages: list[tuple[str, str]] = []
        self.confirmed: list[str] = []
        self.toasts: list[str] = []
        self.passphrase_window = {"mode": "reject", "count": 0, "result": None}
        self._patch_dialogs()

        self.pre_gates: dict[str, list[threading.Event | None]] = {}
        self.post_gates: dict[str, list[threading.Event | None]] = {}
        self.reached: dict[str, int] = {}
        self.done: dict[str, int] = {}
        self.pd_gates: dict[str, list[threading.Event | None]] = {}
        self.pd_reached: dict[str, int] = {}
        self._patch_detection()

        self.dl_calls: list[int] = []
        self.dl_done: list[int] = []
        self.dl_gates: list[threading.Event | None] = []
        self.dl_rc: list[int] = []
        self.dl_entered = [threading.Event() for _ in range(8)]
        self.detections: list[dict[str, Any]] = []
        self.downloads: list[dict[str, Any]] = []
        self._patch_workers()
        self.stale: list[str] = []
        self._patch_log()

    # -- stand-ins -----------------------------------------------------

    def _patch_dialogs(self) -> None:
        harness = self

        class _Shown:
            def exec(self) -> int:
                return 1

        def informational(  # type: ignore[no-untyped-def]
            cls, title, message, dismiss_label="", parent=None
        ):
            harness.messages.append((str(title), str(message)))
            return _Shown()

        def answer(dialog: ConfirmDialog) -> int:
            harness.confirmed.append(dialog.windowTitle())
            return 1

        def toast(cls: Any, message: str, *args: Any, **kwargs: Any) -> None:
            harness.toasts.append(str(message))

        def passphrase_exec(dialog: Any) -> Any:
            harness.passphrase_window["count"] += 1
            if harness.passphrase_window["mode"] == "accept":
                return QDialog.DialogCode.Accepted
            return QDialog.DialogCode.Rejected

        self.monkeypatch.setattr(
            ConfirmDialog, "informational", classmethod(informational)
        )
        self.monkeypatch.setattr(ConfirmDialog, "exec", answer)
        self.monkeypatch.setattr(Toast, "show_message", classmethod(toast))
        self.monkeypatch.setattr(
            passphrase_module.PassphraseDialog, "exec", passphrase_exec
        )
        self.monkeypatch.setattr(
            passphrase_module.PassphraseDialog,
            "get_result",
            lambda dialog: harness.passphrase_window["result"],
        )

    def _patch_detection(self) -> None:
        harness = self
        detector = FakeDetector()
        self.monkeypatch.setattr(
            DocumentProcessor, "_get_detector", lambda processor: detector
        )
        self.monkeypatch.setattr(
            DocumentProcessor,
            "_detect_and_filter_entities",
            lambda processor, text, entity_type_filter=None: (
                detector.detect_entities(text)
            ),
        )
        self.monkeypatch.setattr(secrets, "choice", random.Random(SEED).choice)

        def gated_detect(
            processor: Any, input_path: str, *args: Any, **kwargs: Any
        ) -> Any:
            key = _key(input_path)
            with harness.lock:
                harness.reached[key] = harness.reached.get(key, 0) + 1
                before = _pop(harness.pre_gates, key)
                after = _pop(harness.post_gates, key)
            if before is not None:
                before.wait(GATE_SECONDS)
            try:
                found = _REAL_DETECT(processor, input_path, *args, **kwargs)
            finally:
                with harness.lock:
                    harness.done[key] = harness.done.get(key, 0) + 1
            if after is not None:
                after.wait(GATE_SECONDS)
            return found

        def gated_process(
            processor: Any, input_path: Any, *args: Any, **kwargs: Any
        ) -> Any:
            key = _key(input_path)
            with harness.lock:
                harness.pd_reached[key] = harness.pd_reached.get(key, 0) + 1
                before = _pop(harness.pd_gates, key)
            if before is not None:
                before.wait(GATE_SECONDS)
            return _REAL_PROCESS(processor, input_path, *args, **kwargs)

        self.monkeypatch.setattr(DocumentProcessor, "detect_entities", gated_detect)
        self.monkeypatch.setattr(DocumentProcessor, "process_document", gated_process)

    def _patch_workers(self) -> None:
        harness = self

        def download(args: Any, **kwargs: Any) -> Any:
            with harness.lock:
                index = len(harness.dl_calls)
                harness.dl_calls.append(index)
                gate = (
                    harness.dl_gates[index] if index < len(harness.dl_gates) else None
                )
                code = harness.dl_rc[index] if index < len(harness.dl_rc) else 0
            if index < len(harness.dl_entered):
                harness.dl_entered[index].set()
            if gate is not None:
                gate.wait(GATE_SECONDS)
            with harness.lock:
                harness.dl_done.append(index)
            return SimpleNamespace(returncode=code, stderr="", stdout="")

        self.monkeypatch.setattr(
            model_module,
            "subprocess",
            SimpleNamespace(run=download, TimeoutExpired=subprocess.TimeoutExpired),
        )
        self.monkeypatch.setattr(
            model_module.ModelManager,
            "is_model_installed",
            staticmethod(
                lambda model_name=model_module.SPACY_MODEL: harness.model_installed
            ),
        )

        class RecordedDetection(_REAL_DETECTION_WORKER):  # type: ignore[misc, valid-type]
            def __init__(
                self,
                file_path: str,
                db_path: str,
                passphrase: str,
                theme: str = "neutral",
            ) -> None:
                super().__init__(file_path, db_path, passphrase, theme)
                record: dict[str, Any] = {
                    "file": Path(file_path).name,
                    "emitted": [],
                    "obj": self if harness.keep else None,
                    "ref": weakref.ref(self.signals),
                }
                harness.detections.append(record)
                self._record = record

            def run(self) -> None:
                _recorders(self.signals, self._record)
                super().run()

        class RecordedDownload(_REAL_DOWNLOAD_WORKER):  # type: ignore[misc, valid-type]
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                super().__init__(*args, **kwargs)
                record: dict[str, Any] = {
                    "file": None,
                    "emitted": [],
                    "obj": self if harness.keep else None,
                    "ref": weakref.ref(self.signals),
                }
                harness.downloads.append(record)
                self._record = record

            def run(self) -> None:
                _recorders(self.signals, self._record)
                super().run()

        self.monkeypatch.setattr(detection_module, "DetectionWorker", RecordedDetection)
        self.monkeypatch.setattr(model_module, "ModelDownloadWorker", RecordedDownload)
        pre(
            model_module.subprocess.run is download,
            "the model download is stood in before the first document",
        )

    def _patch_log(self) -> None:
        """The processing screen's log: each signal it ignores as stale is
        recorded by name (the event ``processing_stale_signal_ignored``)."""
        harness = self
        real = processing_module.logger

        class _Log:
            def __getattr__(self, level: str) -> Any:
                method = getattr(real, level)

                def record(event: str, *args: Any, **fields: Any) -> Any:
                    if event == "processing_stale_signal_ignored":
                        harness.stale.append(str(fields.get("signal")))
                    return method(event, *args, **fields)

                return record

        self.monkeypatch.setattr(processing_module, "logger", _Log())

    # -- set-up helpers ------------------------------------------------

    def screen(self, name: str) -> Any:
        return self.mw.stack.widget(self.mw._screens[name])

    def event(self) -> threading.Event:
        ev = threading.Event()
        self.events.append(ev)
        return ev

    def hold(self, path: Path, *pattern: bool, after: bool = False) -> list[Any]:
        """A gate per detection of ``path``, in order: True holds it."""
        table = self.post_gates if after else self.pre_gates
        gates: list[threading.Event | None] = [
            self.event() if held else None for held in pattern
        ]
        table[_key(path)] = gates
        return [gate for gate in gates if gate is not None]

    def hold_process(self, path: Path) -> threading.Event:
        gate = self.event()
        self.pd_gates[_key(path)] = [gate]
        return gate

    def hold_downloads(self, codes: list[int]) -> list[threading.Event]:
        """The model missing; each download held, then ending with its code."""
        self.model_installed = False
        gates = [self.event() for _ in codes]
        self.dl_gates.extend(gates)
        self.dl_rc.extend(codes)
        return gates

    def bad_pdf(self) -> Path:
        path = self.adir / "rapport_A.pdf"
        path.write_bytes(BAD_PDF)
        self.a_inputs.append(path.name)
        return path

    # -- user steps (none of them handles a Qt event) ---------------------

    def open_home(self, path: Path) -> None:
        self.home._on_file_selected(str(path))

    def open_menu(self, path: Path) -> None:
        with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")):
            self.mw._on_open_file()

    def open_recent(self, path: Path) -> None:
        self.mw._open_recent(str(path))

    def cancel(self) -> None:
        self.ps.cancel_button.click()

    def cont(self) -> None:
        self.ps.continue_button.click()

    def back(self) -> None:
        self.vs._back_btn.click()

    # -- waits -------------------------------------------------------------

    def wait(self, condition: Callable[[], bool], what: str) -> None:
        try:
            self.qtbot.waitUntil(condition, timeout=WAIT_MS)
        except QtWaitTimeout:
            pre(False, f"waited for {what}")

    def spin(self, condition: Callable[[], bool], what: str) -> None:
        """Waits without handling any Qt event."""
        deadline = time.monotonic() + WAIT_MS / 1000
        while not condition():
            if time.monotonic() > deadline:
                pre(False, f"waited (no event handled) for {what}")
            time.sleep(0.02)

    def settle(self) -> None:
        """Lets the events already queued run."""
        self.qtbot.wait(SETTLE_MS)

    def reached_count(self, path: Path) -> int:
        with self.lock:
            return self.reached.get(_key(path), 0)

    def done_count(self, path: Path) -> int:
        with self.lock:
            return self.done.get(_key(path), 0)

    def worker_done(self, index: int) -> bool:
        """The ``index``-th detection worker sent its last signal."""
        if index >= len(self.detections):
            return False
        return any(
            kind in ("finished", "error")
            for kind, _ in self.detections[index]["emitted"]
        )

    def all_workers_done(self) -> bool:
        return all(self.worker_done(i) for i in range(len(self.detections)))

    def download_sent(self, index: int) -> list[str]:
        if index >= len(self.downloads):
            return []
        return [kind for kind, _ in self.downloads[index]["emitted"]]

    def error_of(self, index: int) -> str | None:
        found = [v for kind, v in self.detections[index]["emitted"] if kind == "error"]
        return found[-1] if found else None

    # -- what the user sees ------------------------------------------------

    def result_file(self) -> str | None:
        result = self.ps._detection_result
        return Path(result.input_file).name if result is not None else None

    def view(self) -> tuple[str, str, bool, bool, str | None]:
        """(screen, header, summary shown, « Continuer » shown, the result
        the processing screen holds)."""
        ps = self.ps
        return (
            self.mw.current_screen_name(),
            ps._file_header.text(),
            ps.summary_panel.isVisibleTo(ps),
            ps.continue_button.isVisibleTo(ps),
            self.result_file(),
        )

    def started(self) -> list[str]:
        """The detections started, by document."""
        return [record["file"] for record in self.detections]

    def review(self) -> tuple[str, str | None, list[str]]:
        """(screen, the review's document, its rows)."""
        screen = self.mw.current_screen_name()
        result = self.vs._detection_result
        if screen != "validation" or result is None:
            return (screen, None, [])
        rows = sorted(
            r.entity.text for r in self.vs.validation_state.get_all_entities()
        )
        return (screen, Path(result.input_file).name, rows)

    def finish_and_save(self) -> Path | None:
        """Every row accepted, « Finaliser », then « Enregistrer sous » with
        the path the dialog offers."""
        if self.mw.current_screen_name() != "validation":
            return None
        state = self.vs.validation_state
        for row in state.get_all_entities():
            if row.state == EntityReviewState.PENDING:
                state.accept_entity(row.entity_id)
        self.vs._on_finalize()
        self.wait(
            lambda: self.mw.current_screen_name() == "results",
            "the results screen after « Finaliser »",
        )
        results = self.mw.stack.currentWidget()
        offered: list[str] = []

        def save_as(parent: Any, title: str, default: str, *a: Any, **k: Any) -> Any:
            offered.append(default)
            return default, ""

        with patch.object(QFileDialog, "getSaveFileName", side_effect=save_as):
            results._on_save()
        return Path(offered[-1]) if offered else None

    def outcome(self) -> tuple[Any, ...]:
        """The review, the file written (folder/name, text), the files of
        A's and B's folders, the messages shown."""
        review = self.review()
        saved = self.finish_and_save()
        written = None
        if saved is not None and saved.is_file():
            written = (f"{saved.parent.name}/{saved.name}", saved.read_text("utf-8"))
        return (
            review,
            written,
            _files(self.adir),
            _files(self.bdir),
            list(self.messages),
        )

    def expected(
        self, path: Path, text: str, names: list[str], a_files: list[str]
    ) -> tuple[Any, ...]:
        """``outcome`` when ``path`` (text, names) was reviewed and written,
        its names replaced by the pseudonyms the database holds."""
        with open_database(str(self.db), PASSPHRASE) as session:
            rows = SQLiteMappingRepository(session).find_all()
        pseudonyms = {row.full_name: row.pseudonym_full for row in rows}
        written = text
        for name in names:
            written = written.replace(name, pseudonyms.get(name, f"<{name}?>"))
        out = f"{path.stem}_pseudonymise.txt"
        b_files = [self.b.name]
        if path.parent == self.adir:
            a_files = sorted(a_files + [out])
        else:
            b_files = sorted(b_files + [out])
        return (
            ("validation", path.name, sorted(names)),
            (f"{path.parent.name}/{out}", written),
            a_files,
            b_files,
            [],
        )

    def expected_b(self) -> tuple[Any, ...]:
        return self.expected(self.b, TEXT_B, B_NAMES, sorted(self.a_inputs))

    def expected_a(self, text: str, names: list[str]) -> tuple[Any, ...]:
        return self.expected(self.a, text, names, [self.a.name])

    # -- the end -----------------------------------------------------------

    def drain(self) -> None:
        """Every gate released; waits until no worker runs and no new worker
        started in a full pass (a released download can still start one)."""
        pool = QThreadPool.globalInstance()
        seen = -1
        for _ in range(200):
            for gate in self.events:
                gate.set()
            pool.waitForDone(5000)
            # processEvents runs the queued signals, not DeferredDelete
            QCoreApplication.processEvents()
            time.sleep(0.02)
            QCoreApplication.processEvents()
            count = len(self.detections) + len(self.downloads)
            if pool.activeThreadCount() == 0 and count == seen:
                break
            seen = count

    def released_by_pool(self) -> None:
        """No Qt event is handled until the worker's thread has ended and the
        pool has let the worker go (the test keeps none): the screen must get
        the queued signal through the worker it keeps itself (the probe's
        Context 5, mutant M14). Then the queued events run."""
        pre(
            QThreadPool.globalInstance().waitForDone(WAIT_MS),
            "the worker's thread ended with no event handled",
        )
        gc.collect()
        self.settle()

    @staticmethod
    def alive(record: dict[str, Any]) -> bool:
        """Whether the worker's ``signals`` object still exists (after a
        garbage collection): something still holds the worker."""
        gc.collect()
        return record["ref"]() is not None

    def release(self) -> None:
        """The kept workers and signals let go."""
        for record in self.detections + self.downloads:
            record["obj"] = None


def _pop(table: dict[str, list[Any]], key: str) -> Any:
    gates = table.get(key)
    return gates.pop(0) if gates else None


def _files(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def _recorders(signals: Any, record: dict[str, Any]) -> None:
    """Connected in the worker's thread, after the screen's connections, and
    called there at once: a signal is recorded once the screen's event for it
    is queued. The closures hold only ``record``, never the worker."""
    direct = Qt.ConnectionType.DirectConnection
    emitted = record["emitted"]
    signals.progress.connect(
        lambda percent, phase, e=emitted: e.append(("progress", percent)), direct
    )
    signals.finished.connect(
        lambda result, e=emitted: e.append(
            (
                "finished",
                (
                    Path(result.input_file).name
                    if isinstance(result, DetectionResult)
                    else None
                ),
            )
        ),
        direct,
    )
    signals.error.connect(
        lambda message, e=emitted: e.append(("error", str(message))), direct
    )


@pytest.fixture()
def h(
    qtbot: Any,
    main_window: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[Harness]:
    harness = Harness(qtbot, main_window, tmp_path, monkeypatch)
    try:
        yield harness
    finally:
        harness.drain()
        harness.release()


# ---------------------------------------------------------------------------
# QA's four orders: A held before its detection, « Annuler », B opened
# ---------------------------------------------------------------------------


class TestQAOrders:
    """Q-: a cancelled A that ends during or after B's analysis."""

    def test_q_codex(self, h: Harness) -> None:
        """Q-codex: A ends while B is held; « Continuer » clicked at once."""
        try:
            (ga,) = h.hold(h.a, True)
            (gb,) = h.hold(h.b, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.open_home(h.b)
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
            h.settle()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            # 1. While B is held: nothing of A, the bar at B's 40
            assert (h.view(), h.ps.progress_bar.value()) == (
                ("processing", h.b.name, False, False, None),
                40,
            )
            h.cont()
            assert h.mw.current_screen_name() == "processing"
            gb.set()
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            h.cont()
            # 2. B's review, B written, nothing in A's folder
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_q_summary(self, h: Harness) -> None:
        """Q-summary: B ends first; A ends on B's summary."""
        try:
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.open_home(h.b)
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            summary_b = h.ps.summary_label.text()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            # 1. B's summary unchanged
            assert (h.view(), h.ps.summary_label.text()) == (
                ("processing", h.b.name, True, True, h.b.name),
                summary_b,
            )
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_q_back(self, h: Harness) -> None:
        """Q-back: A ends during B's review; « ◀ Retour », « Continuer »."""
        try:
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.open_home(h.b)
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            h.cont()
            pre(h.review()[1] == h.b.name, "B's review is open")
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            h.back()
            # 1. Back on the processing screen: B's summary and result
            assert h.view() == ("processing", h.b.name, True, True, h.b.name)
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_q_after(self, h: Harness) -> None:
        """Q-after: A ends while B is held; B released; « Continuer »."""
        try:
            (ga,) = h.hold(h.a, True)
            (gb,) = h.hold(h.b, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.open_home(h.b)
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
            h.settle()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            # 1. While B is held: no summary, no « Continuer »
            assert h.view() == ("processing", h.b.name, False, False, None)
            gb.set()
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()


# ---------------------------------------------------------------------------
# Late signals: an error, a progress, signals already queued, a refusal
# ---------------------------------------------------------------------------


class TestLateSignals:
    """S-: a cancelled A's error, progress or queued signals."""

    def _error_then_b(self, h: Harness, where: str) -> list[threading.Event]:
        """A unreadable, held; « Annuler »; B opened (held, finished or in
        review); A's error released."""
        a = h.bad_pdf()
        (ga,) = h.hold(a, True)
        gb = h.hold(h.b, True) if where == "detect" else []
        h.open_home(a)
        h.wait(lambda: h.reached_count(a) >= 1, "A at its gate")
        h.cancel()
        h.open_home(h.b)
        if where == "detect":
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
        else:
            h.wait(lambda: h.worker_done(1), "B's last signal")
        h.settle()
        if where == "review":
            h.cont()
            pre(h.review()[1] == h.b.name, "B's review is open")
        h.messages.clear()
        ga.set()
        h.wait(lambda: h.worker_done(0), "A's last signal")
        h.settle()
        pre(h.error_of(0) is not None, "A's worker sent its error")
        return gb

    def test_s_error_detect(self, h: Harness) -> None:
        """S-error-detect: A's error arrives while B is held."""
        try:
            gb = self._error_then_b(h, "detect")
            # 1. No message; the processing screen, B's header
            assert (h.view(), h.messages) == (
                ("processing", h.b.name, False, False, None),
                [],
            )
            gb[0].set()
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_s_error_summary(self, h: Harness) -> None:
        """S-error-summary: A's error arrives on B's summary."""
        try:
            self._error_then_b(h, "summary")
            # 1. No message; B's summary
            assert (h.view(), h.messages) == (
                ("processing", h.b.name, True, True, h.b.name),
                [],
            )
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_s_error_review(self, h: Harness) -> None:
        """S-error-review: A's error arrives during B's review."""
        try:
            self._error_then_b(h, "review")
            # 1. No message; B's review still open
            assert (h.review(), h.messages) == (
                ("validation", h.b.name, sorted(B_NAMES)),
                [],
            )
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_s_error_home(self, h: Harness) -> None:
        """S-error-home: A unreadable, held; « Annuler »; A's error arrives."""
        try:
            a = h.bad_pdf()
            (ga,) = h.hold(a, True)
            h.open_home(a)
            h.wait(lambda: h.reached_count(a) >= 1, "A at its gate")
            h.cancel()
            h.messages.clear()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            pre(h.error_of(0) is not None, "A's worker sent its error")
            # 1. No message; the home screen
            assert (h.mw.current_screen_name(), h.messages) == ("home", [])
        finally:
            h.drain()

    def test_s_error_batch(self, h: Harness) -> None:
        """S-error-batch: A's error arrives while a batch runs."""
        try:
            a = h.bad_pdf()
            (ga,) = h.hold(a, True)
            h.open_home(a)
            h.wait(lambda: h.reached_count(a) >= 1, "A at its gate")
            h.cancel()
            bs = h.screen("batch")
            h.home._on_batch_button()
            lot = h.tmp / "lot"
            lot.mkdir()
            x, y = lot / "lettre_X.txt", lot / "lettre_Y.txt"
            x.write_bytes(TEXT_X.encode("utf-8"))
            y.write_bytes(TEXT_Y.encode("utf-8"))
            gx = h.hold_process(x)
            bs._files = [x, y]
            bs._output_input.setText(str(h.tmp / "lot_sortie"))
            bs._validate_checkbox.setChecked(False)
            bs._launch_worker(str(h.db), PASSPHRASE)
            h.wait(lambda: h.pd_reached.get(_key(x), 0) >= 1, "the batch at X")
            pre(bs.is_running, "the batch runs")
            h.messages.clear()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            pre(h.error_of(0) is not None, "A's worker sent its error")
            # 1. No message; the batch screen
            assert (h.mw.current_screen_name(), h.messages) == ("batch", [])
            gx.set()
            h.wait(lambda: bs._worker is None, "the batch's end")
            h.settle()
            result = bs._batch_result
            # 2. The batch ends with both documents written
            assert (
                result.cancelled,
                result.successful_files,
                _files(h.tmp / "lot_sortie"),
                h.messages,
            ) == (
                False,
                2,
                ["lettre_X_pseudonymized.txt", "lettre_Y_pseudonymized.txt"],
                [],
            )
        finally:
            h.drain()

    def test_s_progress(self, h: Harness) -> None:
        """S-progress: B held; A released: B's bar does not move."""
        try:
            (ga,) = h.hold(h.a, True)
            (gb,) = h.hold(h.b, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.open_home(h.b)
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
            h.settle()
            phase_b = h.ps.phase_label.text()
            values: list[int] = []
            h.ps.progress_bar.valueChanged.connect(values.append)
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            # 1. No value on B's bar; B's phase; no summary, no « Continuer »
            assert (
                values,
                h.ps.phase_label.text(),
                h.ps.summary_panel.isVisibleTo(h.ps),
                h.ps.continue_button.isVisibleTo(h.ps),
            ) == ([], phase_b, False, False)
            gb.set()
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            assert h.view() == ("processing", h.b.name, True, True, h.b.name)
        finally:
            h.drain()

    def test_s_queued_result(self, h: Harness) -> None:
        """S-queued-result: A ends while no event is handled; « Annuler »;
        B held; then the events."""
        try:
            (gb,) = h.hold(h.b, True)
            h.open_home(h.a)
            h.spin(lambda: h.done_count(h.a) >= 1, "A's detection")
            pre(
                QThreadPool.globalInstance().waitForDone(WAIT_MS),
                "A's worker ended with no event handled",
            )
            pre(h.worker_done(0), "A's worker sent its result before « Annuler »")
            h.cancel()
            h.open_home(h.b)
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
            h.settle()
            # 1. While B is held: no summary, no « Continuer »
            assert h.view() == ("processing", h.b.name, False, False, None)
            gb.set()
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_s_queued_passphrase(self, h: Harness) -> None:
        """S-queued-passphrase: a remembered wrong passphrase; A's and B's
        refusals both queued before any event is handled."""
        try:
            init_database(str(h.db), PASSPHRASE)
            h.mw.cached_passphrase = (str(h.db), WRONG)
            pool = QThreadPool.globalInstance()
            h.open_home(h.a)
            h.spin(
                lambda: bool(h.detections)
                and h.detections[0]["obj"].is_passphrase_error,
                "A refused",
            )
            pre(pool.waitForDone(WAIT_MS), "A's worker ended with no event handled")
            h.cancel()
            h.open_home(h.b)
            h.spin(
                lambda: len(h.detections) > 1
                and h.detections[1]["obj"].is_passphrase_error,
                "B refused",
            )
            pre(pool.waitForDone(WAIT_MS), "B's worker ended with no event handled")
            pre(
                h.error_of(0) is not None and h.error_of(1) is not None,
                "both refusals sent before any event",
            )
            h.wait(lambda: h.worker_done(0) and h.worker_done(1), "both refusals")
            h.settle()
            # 1. One message (B's refusal); the passphrase forgotten
            assert ([m for _, m in h.messages], h.mw.cached_passphrase) == (
                [h.error_of(1)],
                None,
            )
        finally:
            h.drain()

    def test_s_held_passphrase(self, h: Harness) -> None:
        """S-held-passphrase: A's refusal queued; « Annuler »; B held inside
        its own passphrase check while A's refusal is handled; then B is
        refused."""
        try:
            init_database(str(h.db), PASSPHRASE)
            h.mw.cached_passphrase = (str(h.db), WRONG)
            gate = h.event()
            calls = [0]
            real_open = database_module.open_database

            def gated_open(*args: Any, **kwargs: Any) -> Any:
                if threading.current_thread() is not threading.main_thread():
                    with h.lock:
                        calls[0] += 1
                        second = calls[0] == 2
                    if second:
                        gate.wait(GATE_SECONDS)
                return real_open(*args, **kwargs)

            h.monkeypatch.setattr(database_module, "open_database", gated_open)
            h.open_home(h.a)
            h.spin(
                lambda: bool(h.detections)
                and h.detections[0]["obj"].is_passphrase_error,
                "A refused",
            )
            pre(
                QThreadPool.globalInstance().waitForDone(WAIT_MS),
                "A's worker ended with no event handled",
            )
            h.cancel()
            h.open_home(h.b)
            h.spin(lambda: calls[0] >= 2, "B inside its passphrase check")
            pre(
                calls[0] == 2 and not h.detections[1]["obj"].is_passphrase_error,
                "B held in its check, not refused yet",
            )
            h.wait(lambda: h.worker_done(0), "A's refusal")
            h.settle()
            # 1. At A's refusal: no message, the passphrase still remembered
            assert (h.messages, h.mw.cached_passphrase) == (
                [],
                (str(h.db), WRONG),
            )
            gate.set()
            h.wait(lambda: h.worker_done(1), "B's refusal")
            h.settle()
            # 2. One message in all (B's); the passphrase forgotten
            assert ([m for _, m in h.messages], h.mw.cached_passphrase) == (
                [h.error_of(1)],
                None,
            )
        finally:
            h.drain()

    def _cancelled_refusal(self, h: Harness) -> None:
        """A remembered passphrase the database refuses; A's refusal is sent
        with no event handled; « Annuler »; then the events."""
        init_database(str(h.db), PASSPHRASE)
        h.mw.cached_passphrase = (str(h.db), WRONG)
        h.open_home(h.a)
        h.spin(
            lambda: bool(h.detections) and h.detections[0]["obj"].is_passphrase_error,
            "A refused",
        )
        pre(
            QThreadPool.globalInstance().waitForDone(WAIT_MS),
            "A's worker ended with no event handled",
        )
        pre(h.error_of(0) is not None, "A's refusal sent before « Annuler »")
        h.cancel()
        h.settle()

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="Story 23.5 tests first: a dropped analysis's refusal keeps the passphrase",
    )
    def test_s_cancel_passphrase(self, h: Harness) -> None:
        """S-cancel-passphrase (QA k4): « Annuler » before A's refusal is
        handled, no other document: the refused passphrase is forgotten,
        silently; the next document asks for one."""
        try:
            self._cancelled_refusal(h)
            # 1. No message; the refused passphrase forgotten
            assert (h.messages, h.mw.cached_passphrase) == ([], None)
            h.open_home(h.b)
            h.settle()
            # 2. B asks for a passphrase (the window closed): nothing starts
            assert (h.passphrase_window["count"], h.started(), h.messages) == (
                1,
                [h.a.name],
                [],
            )
        finally:
            h.drain()

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="Story 23.5 tests first: a dropped analysis's refusal keeps the passphrase",
    )
    def test_s_cancel_passphrase_batch(self, h: Harness) -> None:
        """S-cancel-passphrase-batch (QA k5): the same, then a batch: it asks
        for a passphrase instead of running with the refused one."""
        try:
            self._cancelled_refusal(h)
            bs = h.screen("batch")
            h.home._on_batch_button()
            lot = h.tmp / "lot"
            lot.mkdir()
            x, y = lot / "lettre_X.txt", lot / "lettre_Y.txt"
            x.write_bytes(TEXT_X.encode("utf-8"))
            y.write_bytes(TEXT_Y.encode("utf-8"))
            bs._files = [x, y]
            bs._output_input.setText(str(h.tmp / "lot_sortie"))
            bs._validate_checkbox.setChecked(False)
            bs._start_batch()
            h.settle()
            # 1. The batch asks (the window closed): no run, no message
            assert (
                h.passphrase_window["count"],
                bs._worker is None,
                h.messages,
                h.mw.cached_passphrase,
            ) == (1, True, [], None)
        finally:
            h.drain()


# ---------------------------------------------------------------------------
# The model download (the model missing; each download held)
# ---------------------------------------------------------------------------


class TestDownload:
    """D-: a cancelled or replaced A's model download ends or fails."""

    def _a_then_b(self, h: Harness, codes: list[int], menu: bool = False) -> Any:
        """A's and B's downloads held; « Annuler » then B from the home
        screen, or B from the File menu."""
        gates = h.hold_downloads(codes)
        h.open_home(h.a)
        h.wait(lambda: len(h.dl_calls) >= 1, "A's download")
        if menu:
            h.open_menu(h.b)
        else:
            h.cancel()
            h.open_home(h.b)
        h.wait(lambda: len(h.dl_calls) >= 2, "B's download")
        h.settle()
        return gates

    def _b_download_ends(self, h: Harness, gate: threading.Event) -> None:
        gate.set()
        h.wait(lambda: "finished" in h.download_sent(1), "B's download end")
        h.settle()
        h.wait(lambda: len(h.detections) >= 1, "a detection started")
        h.wait(h.all_workers_done, "every detection ended")
        h.settle()

    def test_d_end_detect(self, h: Harness) -> None:
        """D-end-detect: A's download ends, then B's."""
        try:
            ga, gb = self._a_then_b(h, [0, 0])
            ga.set()
            h.wait(lambda: "finished" in h.download_sent(0), "A's download end")
            h.settle()
            # 1. A's download end starts nothing
            assert h.started() == []
            self._b_download_ends(h, gb)
            # 2. B analysed once
            assert h.started() == [h.b.name]
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_d_end_home(self, h: Harness) -> None:
        """D-end-home: no event handled between A's opening and « Annuler »;
        A's download then ends while the user is home."""
        try:
            (ga,) = h.hold_downloads([0])
            h.open_home(h.a)
            pre(h.dl_entered[0].wait(WAIT_MS / 1000), "A's download running")
            label = h.ps.phase_label.text()
            h.cancel()
            ga.set()
            h.wait(lambda: "finished" in h.download_sent(0), "A's download end")
            h.settle()
            h.wait(h.all_workers_done, "every detection ended")
            h.settle()
            # 1. No detection; home; the hidden screen's phase label unchanged
            assert (
                h.started(),
                h.mw.current_screen_name(),
                h.ps.phase_label.text(),
            ) == ([], "home", label)
        finally:
            h.drain()

    def test_d_error_detect(self, h: Harness) -> None:
        """D-error-detect: A's download fails after B is opened."""
        try:
            ga, gb = self._a_then_b(h, [1, 0])
            h.messages.clear()
            ga.set()
            h.wait(lambda: "error" in h.download_sent(0), "A's download failure")
            h.settle()
            # 1. No message; B's processing screen; nothing started
            assert (h.view(), h.messages, h.started()) == (
                ("processing", h.b.name, False, False, None),
                [],
                [],
            )
            self._b_download_ends(h, gb)
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_d_end_menu(self, h: Harness) -> None:
        """D-end-menu: B from the File menu (no « Annuler ») while A's
        download runs; A's ends, then B's."""
        try:
            ga, gb = self._a_then_b(h, [0, 0], menu=True)
            ga.set()
            h.wait(lambda: "finished" in h.download_sent(0), "A's download end")
            h.settle()
            # 1. A's download end starts nothing
            assert h.started() == []
            self._b_download_ends(h, gb)
            # 2. B analysed once
            assert h.started() == [h.b.name]
        finally:
            h.drain()


# ---------------------------------------------------------------------------
# B opened from the File menu while A is analysed; the same document again
# ---------------------------------------------------------------------------


class TestOtherRoutes:
    """M-: B from the File menu or the recent files, A held; R-: A edited
    and opened again."""

    def _menu(self, h: Harness, route: str) -> None:
        try:
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            if route == "uncached":
                h.mw.cached_passphrase = None
                h.passphrase_window.update(
                    mode="accept", result=(str(h.db), PASSPHRASE, False)
                )
            if route == "recent":
                h.open_recent(h.b)
            else:
                h.open_menu(h.b)
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            summary_b = h.ps.summary_label.text()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            # 1. B's summary unchanged
            assert (h.view(), h.ps.summary_label.text()) == (
                ("processing", h.b.name, True, True, h.b.name),
                summary_b,
            )
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_m_open(self, h: Harness) -> None:
        """M-open: « Ouvrir un document » while A is analysed."""
        self._menu(h, "open")

    def test_m_recent(self, h: Harness) -> None:
        """M-recent: « Fichiers récents » while A is analysed."""
        self._menu(h, "recent")

    def test_m_uncached(self, h: Harness) -> None:
        """M-uncached: the passphrase window shown and accepted for B."""
        self._menu(h, "uncached")

    def test_r_edited(self, h: Harness) -> None:
        """R-edited: A held after its detection; « Annuler »; A edited and
        opened again; the first analysis's result arrives last."""
        try:
            (g1,) = h.hold(h.a, True, False, after=True)
            h.open_home(h.a)
            h.wait(lambda: h.done_count(h.a) >= 1, "A's first detection done")
            h.cancel()
            h.a.write_bytes(TEXT_A2.encode("utf-8"))
            h.open_home(h.a)
            h.wait(lambda: h.worker_done(1), "the second analysis's last signal")
            h.settle()
            g1.set()
            h.wait(lambda: h.worker_done(0), "the first analysis's last signal")
            h.settle()
            result = h.ps._detection_result
            # 1. The result held is the edited text's
            assert (
                h.view(),
                result is not None and "version corrigée" in result.document_text,
            ) == (("processing", h.a.name, True, True, h.a.name), True)
            h.cont()
            got = h.outcome()
            assert got == h.expected_a(TEXT_A2, A2_NAMES)
        finally:
            h.drain()


# ---------------------------------------------------------------------------
# The result cleared (seen only inside the hidden processing screen)
# ---------------------------------------------------------------------------


class TestClearedResult:
    """X-: « Annuler » and each new document clear the result."""

    def test_x_cancel(self, h: Harness) -> None:
        """X-cancel: « Annuler » on A's summary."""
        try:
            h.open_home(h.a)
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            pre(h.result_file() == h.a.name, "A's summary")
            h.cancel()
            assert (h.mw.current_screen_name(), h.result_file()) == ("home", None)
        finally:
            h.drain()

    def test_x_start(self, h: Harness) -> None:
        """X-start: A's summary; B from the File menu, held."""
        try:
            h.open_home(h.a)
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            pre(h.result_file() == h.a.name, "A's summary")
            (gb,) = h.hold(h.b, True)
            h.open_menu(h.b)
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
            h.settle()
            assert h.view() == ("processing", h.b.name, False, False, None)
        finally:
            h.drain()

    def test_x_home(self, h: Harness) -> None:
        """X-home: A held; « Annuler »; A ends while the user is home."""
        try:
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            # The hidden screen holds no result, no summary, no « Continuer »
            assert h.view() == ("home", h.a.name, False, False, None)
        finally:
            h.drain()


# ---------------------------------------------------------------------------
# The dropped analysis's worker (QA, REL-235-01): nothing of the test holds it
# ---------------------------------------------------------------------------


class TestDroppedWorkers:
    """W-: the screen holds each dropped worker until its last signal is
    handled, and no longer. No worker is kept alive by the test; no Qt event
    is handled between the dropped worker's end and the check, so the pool
    has already let the worker go."""

    def _held_until_last_signal(self, h: Harness, record: dict[str, Any]) -> None:
        """The dropped worker's thread has ended with no event handled: is
        its ``signals`` object still held, and let go once its last signal
        has been handled?"""
        pre(
            QThreadPool.globalInstance().waitForDone(WAIT_MS),
            "the dropped worker's thread ended with no event handled",
        )
        kinds = [kind for kind, _ in record["emitted"]]
        pre(
            "finished" in kinds or "error" in kinds,
            "the dropped worker sent its last signal",
        )
        held = h.alive(record)
        h.settle()
        let_go = not h.alive(record)
        # 1. Held until its last signal is handled, then let go
        assert (held, let_go) == (True, True)

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="Story 23.5 tests first: a dropped analysis's worker is not held",
    )
    def test_w_cancel(self, h: Harness) -> None:
        """W-cancel: A held; « Annuler »; A ends."""
        try:
            h.keep = False
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            ga.set()
            self._held_until_last_signal(h, h.detections[0])
        finally:
            h.drain()

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="Story 23.5 tests first: a dropped analysis's worker is not held",
    )
    def test_w_open(self, h: Harness) -> None:
        """W-open: A held; B from the File menu (held); A ends."""
        try:
            h.keep = False
            (ga,) = h.hold(h.a, True)
            (gb,) = h.hold(h.b, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.open_menu(h.b)
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
            ga.set()
            h.spin(lambda: h.worker_done(0), "A's last signal")
            gb.set()
            self._held_until_last_signal(h, h.detections[0])
        finally:
            h.drain()

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="Story 23.5 tests first: a dropped analysis's worker is not held",
    )
    def test_w_download(self, h: Harness) -> None:
        """W-download: A's model download held; « Annuler »; it ends."""
        try:
            h.keep = False
            (ga,) = h.hold_downloads([0])
            h.open_home(h.a)
            h.wait(lambda: len(h.dl_calls) >= 1, "A's download")
            h.cancel()
            ga.set()
            self._held_until_last_signal(h, h.downloads[0])
        finally:
            h.drain()

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="Story 23.5 tests first: a dropped analysis's worker is not held",
    )
    def test_w_late_summary(self, h: Harness) -> None:
        """W-late-summary: A held; « Annuler »; B ends; A ends on B's
        summary. A's late signals reach the screen and change nothing."""
        try:
            h.keep = False
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.open_home(h.b)
            h.wait(lambda: h.ps.continue_button.isVisibleTo(h.ps), "B's summary")
            h.settle()
            summary_b = h.ps.summary_label.text()
            h.stale.clear()
            ga.set()
            h.released_by_pool()
            pre(h.worker_done(0), "A's worker sent its result")
            # 1. B's summary unchanged; A's late signals handled as stale
            assert (h.view(), h.ps.summary_label.text(), h.messages, h.stale) == (
                ("processing", h.b.name, True, True, h.b.name),
                summary_b,
                [],
                ["progress", "progress", "progress", "finished"],
            )
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()


# ---------------------------------------------------------------------------
# Controls (the same on the base and after the fix)
# ---------------------------------------------------------------------------


class TestControls:
    """C-: what does not change."""

    def test_c_normal(self, h: Harness) -> None:
        """C-normal: B opened, not held (no worker kept alive)."""
        try:
            h.keep = False
            h.open_home(h.b)
            h.wait(
                lambda: h.worker_done(0) or h.ps.continue_button.isVisibleTo(h.ps),
                "B's end",
            )
            h.wait(lambda: h.ps.continue_button.isVisibleTo(h.ps), "« Continuer »")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_c_cancel_home(self, h: Harness) -> None:
        """C-cancel-home: A cancelled, ends while home; then B."""
        try:
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.messages.clear()
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            assert (h.mw.current_screen_name(), h.messages) == ("home", [])
            h.open_home(h.b)
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_c_after_summary(self, h: Harness) -> None:
        """C-after-summary: « Annuler » on A's summary; then B."""
        try:
            h.open_home(h.a)
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            h.cancel()
            (gb,) = h.hold(h.b, True)
            h.open_home(h.b)
            h.wait(lambda: h.reached_count(h.b) >= 1, "B at its gate")
            gb.set()
            h.wait(lambda: h.worker_done(1), "B's last signal")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_c_back(self, h: Harness) -> None:
        """C-back: B; « Continuer »; « ◀ Retour »; « Continuer »."""
        try:
            h.open_home(h.b)
            h.wait(lambda: h.worker_done(0), "B's last signal")
            h.settle()
            h.cont()
            h.back()
            assert h.view() == ("processing", h.b.name, True, True, h.b.name)
            h.cont()
            got = h.outcome()
            assert got == h.expected_b()
        finally:
            h.drain()

    def test_c_retry_same(self, h: Harness) -> None:
        """C-retry-same: A held; « Annuler »; A opened again; both end."""
        try:
            (g1,) = h.hold(h.a, True, False)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.cancel()
            h.open_home(h.a)
            h.wait(lambda: h.worker_done(1), "the second analysis's last signal")
            h.settle()
            g1.set()
            h.wait(lambda: h.worker_done(0), "the first analysis's last signal")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_a(TEXT_A, A_NAMES)
        finally:
            h.drain()

    def test_c_dismissed(self, h: Harness) -> None:
        """C-dismissed: A held; B from the File menu, the passphrase window
        closed: A stays the document."""
        try:
            (ga,) = h.hold(h.a, True)
            h.open_home(h.a)
            h.wait(lambda: h.reached_count(h.a) >= 1, "A at its gate")
            h.mw.cached_passphrase = None
            h.passphrase_window.update(mode="reject")
            h.open_menu(h.b)
            ga.set()
            h.wait(lambda: h.worker_done(0), "A's last signal")
            h.settle()
            h.cont()
            got = h.outcome()
            assert (got, h.passphrase_window["count"], h.started()) == (
                h.expected_a(TEXT_A, A_NAMES),
                1,
                [h.a.name],
            )
        finally:
            h.drain()

    def test_c_download(self, h: Harness) -> None:
        """C-download: one document; its download ends (no worker kept alive
        by the test)."""
        try:
            h.keep = False
            (g1,) = h.hold_downloads([0])
            h.open_home(h.a)
            h.wait(lambda: len(h.dl_calls) >= 1, "the download")
            g1.set()
            h.released_by_pool()
            # 1. The download's end reached the screen: one detection
            assert h.started() == [h.a.name]
            h.wait(
                lambda: h.worker_done(0) or h.ps.continue_button.isVisibleTo(h.ps),
                "the detection's end",
            )
            h.wait(lambda: h.ps.continue_button.isVisibleTo(h.ps), "« Continuer »")
            h.settle()
            h.cont()
            got = h.outcome()
            assert got == h.expected_a(TEXT_A, A_NAMES)
        finally:
            h.drain()

    def test_c_download_error(self, h: Harness) -> None:
        """C-download-error: one document; its download fails (no worker kept
        alive by the test)."""
        try:
            h.keep = False
            (g1,) = h.hold_downloads([1])
            h.open_home(h.a)
            h.wait(lambda: len(h.dl_calls) >= 1, "the download")
            g1.set()
            h.released_by_pool()
            sent = [v for kind, v in h.downloads[0]["emitted"] if kind == "error"]
            pre(len(sent) == 1, "the download worker sent its error")
            title = QCoreApplication.translate(
                "ProcessingScreen", "Erreur de téléchargement"
            )
            assert (h.messages, h.mw.current_screen_name(), h.started()) == (
                [(title, sent[0])],
                "home",
                [],
            )
        finally:
            h.drain()

    def test_c_batch(self, h: Harness) -> None:
        """C-batch: run 1 held, « Annuler le lot », a launch refused while it
        ends, run 2; run 1's signals after run 2 change nothing."""
        try:
            bs = h.screen("batch")
            h.home._on_batch_button()
            lot = h.tmp / "lot"
            lot.mkdir()
            x, y = lot / "lettre_X.txt", lot / "lettre_Y.txt"
            x.write_bytes(TEXT_X.encode("utf-8"))
            y.write_bytes(TEXT_Y.encode("utf-8"))
            gx = h.hold_process(x)
            bs._files = [x, y]
            bs._output_input.setText(str(h.tmp / "lot_sortie"))
            bs._validate_checkbox.setChecked(False)
            bs._launch_worker(str(h.db), PASSPHRASE)
            h.wait(lambda: h.pd_reached.get(_key(x), 0) >= 1, "the batch at X")
            old = bs._worker
            old_signals = old.signals
            run1 = bs.run_id
            bs._cancel_btn.click()
            h.messages.clear()
            bs._launch_worker(str(h.db), PASSPHRASE)
            second = ([title for title, _ in h.messages], bs.run_id, bs._worker is old)
            gx.set()
            h.wait(lambda: bs._worker is None, "run 1's end")
            first = bs._batch_result
            bs._launch_worker(str(h.db), PASSPHRASE)
            h.wait(
                lambda: bs._worker is None and bs._batch_result is not first,
                "run 2's end",
            )
            run2 = bs._batch_result
            before = (bs._progress_label.text(), h.mw.current_screen_name())
            h.messages.clear()
            old_signals.progress.emit(37, "stale")
            old_signals.error.emit("stale error of run 1")
            old_signals.finished.emit(first)
            h.settle()
            after = (bs._progress_label.text(), h.mw.current_screen_name())
            assert (
                second,
                (first.cancelled, first.total_files),
                (bs.run_id, run2.cancelled, run2.successful_files, run2.total_files),
                (after == before, bs._batch_result is run2, h.messages),
                _files(h.tmp / "lot_sortie"),
            ) == (
                (
                    [QCoreApplication.translate("BatchScreen", "Lot en cours")],
                    run1,
                    True,
                ),
                (True, 2),
                (run1 + 1, False, 2, 2),
                (True, True, []),
                ["lettre_X_pseudonymized.txt", "lettre_Y_pseudonymized.txt"],
            )
        finally:
            h.drain()
