"""The desktop batch checks each output before its review (Story 21.1).

The real ``BatchWorker`` runs in a thread; the test's main thread delivers its
signals (``qapp.processEvents()`` every 10 ms), records each
``validation_required`` and answers it with the names found once the worker
waits. A document whose output cannot be written is never sent for review,
saves nothing, and gets the failed result and the failure row a failed write
gets today (the tooltip keeps « FileProcessingError: »).

Written by the BMAD dev agent (Claude), before the fix. Two classes:
``TestDesktopBatch`` (with and without per-document review) and
``TestDesktopControls``. The detector is a stand-in that finds the invented
names; the draws are seeded. Preconditions call ``pytest.fail("PRE: ...")``,
never ``assert``. Invented names only (Story 10.3a's rule). Qt offscreen; no
spaCy model.
"""

from __future__ import annotations

import os
import random
import secrets
import stat
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.data.database import init_database, open_database
from gdpr_pseudonymizer.data.models import Operation
from gdpr_pseudonymizer.data.repositories.audit_repository import AuditRepository
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.gui.workers.batch_worker import BatchResult, BatchWorker
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.utils.file_handler import write_file
from tests.unit.gui.test_spreadsheet_withdrawal_desktop import _only

WINDOWS_LOCK = pytest.mark.skipif(
    sys.platform != "win32",
    reason="a file held open refuses writing only on Windows",
)

PASSPHRASE = "Quentrix_Vornac_211!"
PERSON = "PERSON"
SPACY = "spacy"
MODEL_NAME = "spacy"
MODEL_VERSION = "fr_core_news_lg-unknown"
THEME = "neutral"
SEED = 211
WAIT_SECONDS = 60

ZQ = "Zorbal Quentrix"
VM = "Vorlan Mestrix"
TV = "Tessaly Vornac"
NAMES = (ZQ, VM, TV)

TWO = "Le contrat a été signé par Zorbal Quentrix et Vorlan Mestrix."
B_TEXT = "Le rapport de Tessaly Vornac est arrivé hier."
EARLIER = "contrat\n"


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


class Undo:
    """A read-only flag or a file held open, undone at the latest when the
    case ends, before ``tmp_path`` is cleaned."""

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
                        entity_type=PERSON,
                        start_pos=start,
                        end_pos=start + len(name),
                        confidence=0.9,
                        source=SPACY,
                    )
                )
                start = text.find(name, start + 1)
        return sorted(found, key=lambda entity: entity.start_pos)


class Desktop:
    """a.txt (TWO) and b.txt (B_TEXT), the output folder « sortie », the
    database made first."""

    def __init__(self, tmp_path: Path, a_suffix: str = ".txt") -> None:
        folder = tmp_path / "docs"
        folder.mkdir()
        self.a, self.b = folder / f"a{a_suffix}", folder / "b.txt"
        if a_suffix == ".xlsx":
            # A workbook whose one cell holds TWO (QA's QM4)
            import openpyxl

            workbook = openpyxl.Workbook()
            sheet = workbook.active
            _pre(sheet is not None, "a workbook with a sheet")
            sheet.append([TWO])
            workbook.save(self.a)
        else:
            self.a.write_text(TWO, encoding="utf-8")
        self.b.write_text(B_TEXT, encoding="utf-8")
        self.out = tmp_path / "sortie"
        self.out.mkdir()
        self.a_out = self.out / f"a_pseudonymized{a_suffix}"
        self.b_out = self.out / "b_pseudonymized.txt"
        self.db = tmp_path / "mappings.db"
        init_database(str(self.db), PASSPHRASE)

    def run(
        self, qapp: Any, *, review: bool, detector: FakeDetector | None = None
    ) -> tuple[BatchResult, list[tuple[int, list[str]]]]:
        """The real worker in a thread; each review answered with the names
        found. Returns the batch result and the reviews asked for."""
        worker = BatchWorker(
            files=[self.a, self.b],
            output_dir=self.out,
            db_path=str(self.db),
            passphrase=PASSPHRASE,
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
        detector = detector if detector is not None else FakeDetector()
        with ExitStack() as stack:
            stack.enter_context(
                patch.object(
                    DocumentProcessor, "_get_detector", new=lambda self: detector
                )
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
            stack.enter_context(
                patch.object(secrets, "choice", new=random.Random(SEED).choice)
            )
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


def _operations(db: Path) -> list[Operation]:
    """The PROCESS rows of the audit log, oldest first."""
    with open_database(str(db), PASSPHRASE) as session:
        operations = AuditRepository(session.session).find_operations(
            operation_type="PROCESS"
        )
    return sorted(operations, key=lambda operation: operation.timestamp)


def _fields(operation: Operation) -> dict[str, Any]:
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


def _row(source: Path, count: int, error: str | None) -> dict[str, Any]:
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


def _read_only(path: Path, undo: Undo) -> None:
    if os.name != "nt" and os.geteuid() == 0:  # type: ignore[attr-defined]
        pytest.skip("root writes a read-only file")
    path.write_text(EARLIER, encoding="utf-8")
    os.chmod(path, stat.S_IREAD)
    undo.add(lambda: os.chmod(path, stat.S_IREAD | stat.S_IWRITE))
    _pre(not os.access(path, os.W_OK), f"{path.name} is read-only")


def _held_open(path: Path, undo: Undo) -> None:
    """``path`` opened as Excel holds it (others may read it, nobody may
    write it), Windows only."""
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
    path.write_text(EARLIER, encoding="utf-8")
    # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING
    handle = kernel32.CreateFileW(str(path), 0x80000000, 1, None, 3, 0, None)
    _pre(handle not in (None, ctypes.c_void_p(-1).value), f"{path.name} held open")
    undo.add(lambda: kernel32.CloseHandle(handle))


def _writer_message(path: Path) -> str:
    """Today's message for ``path``: ``write_file`` on the same path, its
    error cleaned as the failure row cleans it. A system where it writes is
    a skip."""
    try:
        write_file(str(path), "x")
    except Exception as error:  # noqa: BLE001 - the writer's own error is the oracle
        return DocumentProcessor._sanitize_error_message(error)
    pytest.skip(f"this system writes {path.name}: the cause does not refuse")


def _b_written(desk: Desktop) -> str:
    return f"Le rapport de {_pseudonym(desk.db, TV)} est arrivé hier."


class TestDesktopBatch:
    """a's output cannot be written: a is never reviewed and saves nothing."""

    def _refused(
        self, qapp: Any, tmp_path: Path, undo: Undo, *, review: bool, locked: bool
    ) -> None:
        desk = Desktop(tmp_path)
        if locked:
            _held_open(desk.a_out, undo)
        else:
            _read_only(desk.a_out, undo)
        result, sent = desk.run(qapp, review=review)
        oracle = _writer_message(desk.a_out)
        a_result = result.per_document_results[0]
        b_result = result.per_document_results[1]

        if review:
            assert sent == [(1, [TV])]
        assert _rows_of(desk.db) == [(TV, PERSON)]
        assert (a_result.success, a_result.error_message) == (False, oracle)
        assert result.errors == [f"a.txt: {oracle}"]
        assert [_fields(op) for op in _operations(desk.db)] == [
            _row(desk.a, 0, oracle),
            _row(desk.b, 1, None),
        ]
        assert b_result.success is True
        assert desk.b_out.read_text(encoding="utf-8") == _b_written(desk)

    def test_d_review(self, qapp: Any, tmp_path: Path, undo: Undo) -> None:
        self._refused(qapp, tmp_path, undo, review=True, locked=False)

    @WINDOWS_LOCK
    def test_d_review_locked(self, qapp: Any, tmp_path: Path, undo: Undo) -> None:
        self._refused(qapp, tmp_path, undo, review=True, locked=True)

    def test_d_no_review(self, qapp: Any, tmp_path: Path, undo: Undo) -> None:
        self._refused(qapp, tmp_path, undo, review=False, locked=False)


class TestDesktopControls:
    """Both outputs writable: two « Traité », as today."""

    def _ok(self, qapp: Any, tmp_path: Path, *, review: bool) -> None:
        desk = Desktop(tmp_path)
        result, sent = desk.run(qapp, review=review)

        assert [doc.success for doc in result.per_document_results] == [True, True]
        assert result.errors == []
        assert sent == ([(0, [ZQ, VM]), (1, [TV])] if review else [])
        assert _rows_of(desk.db) == [(TV, PERSON), (VM, PERSON), (ZQ, PERSON)]
        assert desk.a_out.read_text(encoding="utf-8") == (
            f"Le contrat a été signé par {_pseudonym(desk.db, ZQ)} "
            f"et {_pseudonym(desk.db, VM)}."
        )
        assert desk.b_out.read_text(encoding="utf-8") == _b_written(desk)
        assert [_fields(op) for op in _operations(desk.db)] == [
            _row(desk.a, 2, None),
            _row(desk.b, 1, None),
        ]

    def test_d_ok_review(self, qapp: Any, tmp_path: Path) -> None:
        self._ok(qapp, tmp_path, review=True)

    def test_d_ok_no_review(self, qapp: Any, tmp_path: Path) -> None:
        self._ok(qapp, tmp_path, review=False)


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


class TestDesktopQaControls:
    """The wrong fixes QA's mutants QM3 and QM4 planted fail here."""

    def test_d_row_model(self, qapp: Any, tmp_path: Path, undo: Undo) -> None:
        # QM3: the desktop check after detection, so a's failure row names
        # the model (as C-row-model on the command line)
        desk = Desktop(tmp_path)
        _read_only(desk.a_out, undo)
        result, _ = desk.run(qapp, review=True, detector=_LoadingDetector())
        _pre(result.per_document_results[0].success is False, "a refused")
        failed = [op for op in _operations(desk.db) if not op.success]
        _pre(len(failed) == 1, "one failure row")

        assert failed[0].model_version == "fr_core_news_lg-3.8.0"

    def test_d_xlsx_refused(self, qapp: Any, tmp_path: Path, undo: Undo) -> None:
        # Story 22.1 moved it: with the review a spreadsheet is refused before
        # its read (Text 3, read from en.ts), so it never reaches the output
        # check and QM4 is no longer reachable by a spreadsheet; the check of
        # a text document is D-review, and the batch without review keeps
        # « Permission denied » for a .csv (Story 22.1's DB-csv-permission)
        desk = Desktop(tmp_path, a_suffix=".xlsx")
        _read_only(desk.a_out, undo)
        result, sent = desk.run(qapp, review=True)
        a_result = result.per_document_results[0]

        assert sent == [(1, [TV])]
        assert (a_result.success, a_result.error_message) == (
            False,
            _only("BatchWorker"),
        )
