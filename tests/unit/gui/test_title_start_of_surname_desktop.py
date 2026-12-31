"""Story 23.4: a surname that starts like a title is pseudonymised whole, in
the desktop app.

Written by the BMAD dev agent (Claude), tests first (the story's Test Plan:
DS-, DB-, DQ-, DK-). The method is the SM's probe (``r234\\sm\\sm234.py``,
phases ``desktop``, ``batch``, ``more`` and ``acts``), itself QA's
(``r240\\verify2\\p0_title.py``):

- the file is written into ``tmp_path`` and read by the app's own reader
  through the real ``DetectionWorker`` (single document) or the real
  ``BatchScreen`` with « Valider les entités par document »; only
  ``DocumentProcessor._detect_and_filter_entities`` is replaced, by a stand-in
  that finds every occurrence of the case's names (and their types);
- the real ``ValidationScreen`` in the conftest's ``main_window``: a name the
  stand-in does not find is added by hand with the editor's own context menu
  (Story 23.1's driver, ``test_manual_add_position.py``: the menu labels read
  at run time); a type change and a text correction go through the screen's
  own ``_handle_entity_action``;
- the real finalization, then the results screen's « Enregistrer sous »
  (the save dialog answered with a path in ``tmp_path``);
- the « Base de correspondances » screen (``DatabaseScreen``): its search
  field, the row's box checked, « Supprimer la sélection » confirmed.

Each case compares, as one value, the written text, the list's value for the
name (left out for a row added by hand: it shows none right after the add,
on the base too) and the saved row's full name, with the pseudonym read from
the saved row at run time (on the unfixed code the row holds the cut name, so
it is found by type, or among the whole and the cut name, never by the whole
name alone). A row an earlier version saved in a cut form is seeded with
``SQLiteMappingRepository.save`` (the SM's seed values, an invented
pseudonym). Preconditions are ``pytest.fail("PRE: ...")`` calls, never
``assert``. Seeded draws. Invented names only.
"""

from __future__ import annotations

import dataclasses
import random
import types
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog
from pytestqt.exceptions import TimeoutError as QtWaitTimeout

import gdpr_pseudonymizer.pseudonym.library_manager as library_manager
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.data.database import init_database, open_database
from gdpr_pseudonymizer.data.models import Entity
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.widgets.toast import Toast
from gdpr_pseudonymizer.gui.workers.detection_worker import (
    DetectionResult,
    DetectionWorker,
)
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.validation.models import EntityReviewState
from tests.unit.gui.test_manual_add_position import _labels, add_selection, find_qt

# _launch_worker disconnects two slots that are not connected yet
# (batch.py:699-708). PySide6 warns instead of raising RuntimeError there, and
# pytest.ini turns warnings into errors, so exactly those two warnings are
# filtered (as in test_batch_review_real_worker.py). This is a warnings
# filter, not a skip.
pytestmark = pytest.mark.filterwarnings(
    r"ignore:Failed to disconnect \(<bound method BatchScreen\.(_on_validation_complete|_do_cancel) :RuntimeWarning"
)

TESTS_FIRST = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 23.4 tests first: a surname that starts like a title loses that start",
)

PASSPHRASE = "zorbalia_pass_A_234!"
WAIT_MS = 60000
PERSON = "PERSON"
LOCATION = "LOCATION"

ALONE = "Le dossier a été transmis par M'Bavéla le 3 mars 2025.\n"
M_DOT = "M. M'Doubrané a appelé hier pour son dossier.\n"
MAITRE = "Contact : Maître-Valorge signe.\n"
MME_CURLY = "Mme Awa M\u2019Bavéla est absente cette semaine.\n"
NOTHING_FOUND = "Contact : M'Bavéla signe.\n"
MONSIEUR_CURLY = "Monsieur M\u2019Kessilo a appelé hier pour son dossier.\n"
INITIALS = "Le dossier a été transmis à M.-C. Vaupré le 3 mars 2025.\n"
CURLY_ALONE = "Le dossier a été transmis par M\u2019Bavéla le 3 mars 2025.\n"
PARTIAL = "Contact : M'Doubrané signe.\n"
CONTROL_M_DOT = "Contact : M. Vaupré signe.\n"
CONTROL_MAITRE = "Contact : Maître Valorge signe.\n"


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


@pytest.fixture()
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Seeded draws, every confirmation continues, no toast; the home folder
    in ``tmp_path``."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(
        library_manager,
        "secrets",
        types.SimpleNamespace(choice=random.Random(234).choice),
    )
    monkeypatch.setattr(ConfirmDialog, "exec", lambda self: 1)
    monkeypatch.setattr(Toast, "show_message", staticmethod(lambda *a, **k: None))


def _wait(qtbot: Any, condition: Callable[[], bool], timeout: int = WAIT_MS) -> bool:
    """``qtbot.waitUntil`` as a value (False at the timeout)."""
    try:
        qtbot.waitUntil(condition, timeout=timeout)
    except QtWaitTimeout:
        return False
    return True


Row = tuple[str, str, Any, Any, str, Any, Any]


def _rows(db: Path) -> list[Row]:
    """Every saved row: type, full name, first and last name, the pseudonyms."""
    if not db.exists():
        return []
    with open_database(str(db), PASSPHRASE) as session:
        return sorted(
            (
                row.entity_type,
                row.full_name,
                row.first_name,
                row.last_name,
                row.pseudonym_full,
                row.pseudonym_first,
                row.pseudonym_last,
            )
            for row in SQLiteMappingRepository(session).find_all()
        )


def _seed_db(db: Path, full: str, first: str | None, last: str | None) -> Row:
    """A new database holding one row as an earlier version saved it."""
    init_database(str(db), PASSPHRASE)
    with open_database(str(db), PASSPHRASE) as session:
        SQLiteMappingRepository(session).save(
            Entity(
                entity_type=PERSON,
                first_name=first,
                last_name=last,
                full_name=full,
                pseudonym_first="Tessaly",
                pseudonym_last="Quorvane",
                pseudonym_full="Tessaly Quorvane",
                theme="neutral",
            )
        )
    row = (PERSON, full, first, last, "Tessaly Quorvane", "Tessaly", "Quorvane")
    _pre(_rows(db) == [row], f"the seeded row is saved: {_rows(db)!r}")
    return row


def _standin(names: list[tuple[str, str]]) -> Callable[..., list[DetectedEntity]]:
    """Every occurrence of each (text, type), in the order of the text."""

    def detect(text: str, *args: Any, **kwargs: Any) -> list[DetectedEntity]:
        entities = []
        for name, entity_type in names:
            start = text.find(name)
            while start >= 0:
                entities.append(
                    DetectedEntity(
                        text=name,
                        entity_type=entity_type,
                        start_pos=start,
                        end_pos=start + len(name),
                        confidence=0.9,
                        source="spacy",
                    )
                )
                start = text.find(name, start + 1)
        return sorted(entities, key=lambda entity: entity.start_pos)

    return detect


def _act(vs: Any, state: Any, action: tuple[str, str, str]) -> None:
    """The review screen's own handler on the row of ``text``: ``kind`` is
    an action of the row's menu (``change_type:PERSON``, ``modify_text``),
    ``typed`` the text the dialog is answered with."""
    text, kind, typed = action
    ids = [r.entity_id for r in state.get_all_entities() if r.entity.text == text]
    _pre(len(ids) == 1, f"one row {text!a} to act on")
    with patch.object(
        QInputDialog, "getText", side_effect=lambda *a, **k: (typed, True)
    ):
        vs._handle_entity_action(ids[0], kind)
    QApplication.processEvents()


def _add_by_hand(vs: Any, state: Any, labels: Any, name: str) -> None:
    """Select ``name`` in the editor and « Ajouter comme entité › Personne »
    from its context menu."""
    added = add_selection(vs.editor, state, labels, find_qt(vs.editor, name))
    _pre([text for text, _span in added] == [name], f"{name!a} added by hand")


def _accept_pending(state: Any) -> None:
    for review in state.get_all_entities():
        if review.state == EntityReviewState.PENDING:
            state.accept_entity(review.entity_id)
    QApplication.processEvents()


def _one_value(state: Any) -> str:
    """The list's value of the review's one row."""
    reviews = list(state.get_all_entities())
    _pre(len(reviews) == 1, f"one row in the review: {len(reviews)}")
    return str(state.get_pseudonym(reviews[0].entity_id))


@dataclasses.dataclass(frozen=True)
class DeskCase:
    label: str
    text: str
    # the names the stand-in finds (none: the name is added by hand)
    found: tuple[tuple[str, str], ...]
    # the text the file replaces, the real title kept, the whole name saved
    replaced: str
    title: str
    whole: str
    add: str | None = None
    action: tuple[str, str, str] | None = None


DESK_CASES = [
    DeskCase(
        "accept_alone", ALONE, (("M'Bavéla", PERSON),), "M'Bavéla", "", "M'Bavéla"
    ),
    DeskCase(
        "accept_m_dot",
        M_DOT,
        (("M. M'Doubrané", PERSON),),
        "M. M'Doubrané",
        "M.",
        "M'Doubrané",
    ),
    DeskCase(
        "accept_maitre_hyphen",
        MAITRE,
        (("Maître-Valorge", PERSON),),
        "Maître-Valorge",
        "",
        "Maître-Valorge",
    ),
    DeskCase(
        "accept_mme_first_last_curly",
        MME_CURLY,
        (("Mme Awa M\u2019Bavéla", PERSON),),
        "Mme Awa M\u2019Bavéla",
        "Mme",
        "Awa M\u2019Bavéla",
    ),
    DeskCase(
        "add_when_nothing_found",
        NOTHING_FOUND,
        (),
        "M'Bavéla",
        "",
        "M'Bavéla",
        add="M'Bavéla",
    ),
    DeskCase(
        "add_curly_monsieur",
        MONSIEUR_CURLY,
        (),
        "M\u2019Kessilo",
        "",
        "M\u2019Kessilo",
        add="M\u2019Kessilo",
    ),
    DeskCase(
        "accept_initials",
        INITIALS,
        (("M.-C. Vaupré", PERSON),),
        "M.-C. Vaupré",
        "",
        "M.-C. Vaupré",
    ),
    DeskCase(
        "type_change",
        CURLY_ALONE,
        (("M\u2019Bavéla", LOCATION),),
        "M\u2019Bavéla",
        "",
        "M\u2019Bavéla",
        action=("M\u2019Bavéla", "change_type:PERSON", ""),
    ),
    DeskCase(
        "modify_text",
        PARTIAL,
        (("Doubrané", PERSON),),
        "M'Doubrané",
        "",
        "M'Doubrané",
        action=("Doubrané", "modify_text", "M'Doubrané"),
    ),
]


class _Single:
    """One desktop single-document review: the file read by the app's
    reader, only detection replaced."""

    def __init__(
        self,
        qtbot: Any,
        main_window: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        text: str,
        found: list[tuple[str, str]],
        db: Path,
    ) -> None:
        self.qtbot = qtbot
        self.mw = main_window
        self.tmp_path = tmp_path
        path = tmp_path / "lettre.txt"
        path.write_text(text, encoding="utf-8")
        worker = DetectionWorker(str(path), str(db), PASSPHRASE)
        worker.setAutoDelete(False)
        results: list[Any] = []
        errors: list[str] = []
        worker.signals.finished.connect(results.append)
        worker.signals.error.connect(errors.append)
        with patch.object(
            DocumentProcessor,
            "_detect_and_filter_entities",
            side_effect=_standin(found),
        ):
            worker.run()
        _pre(not errors, f"detection error {errors!a}")
        _pre(
            len(results) == 1 and isinstance(results[0], DetectionResult),
            "one detection result",
        )
        main_window.resize(1200, 800)
        main_window.show()
        self.vs = main_window.stack.widget(main_window._screens["validation"])
        self.vs.start_validation(results[0])
        main_window.navigate_to("validation")
        QApplication.processEvents()
        _pre(not self.vs.batch_mode, "single-document mode")
        self.finalize_errors: list[str] = []
        original = self.vs._on_finalize_error

        def record_error(message: str) -> None:
            self.finalize_errors.append(message)
            original(message)

        monkeypatch.setattr(self.vs, "_on_finalize_error", record_error)
        for name, _type in found:
            _pre(
                any(r.entity.text == name for r in self.state.get_all_entities()),
                f"the stand-in found {name!a}",
            )

    @property
    def state(self) -> Any:
        state = self.vs.validation_state
        _pre(state is not None, "a review is shown")
        return state

    def finalize_and_save(self) -> str:
        """Accept every pending row, finalize, wait for the results screen,
        « Enregistrer sous »: the saved file's text."""
        _accept_pending(self.state)
        self.vs._on_finalize()
        reached = _wait(
            self.qtbot,
            lambda: self.mw.current_screen_name() == "results"
            or bool(self.finalize_errors),
        )
        _pre(
            reached and self.mw.current_screen_name() == "results",
            f"the finalization reached the results screen {self.finalize_errors!a}",
        )
        saved = self.tmp_path / "lettre_pseudonymise.txt"
        results = self.mw.stack.currentWidget()
        with patch.object(
            QFileDialog, "getSaveFileName", side_effect=lambda *a, **k: (str(saved), "")
        ):
            results._on_save()
        QApplication.processEvents()
        _pre(saved.exists(), "« Enregistrer sous » wrote the file")
        return saved.read_text(encoding="utf-8")


def _desk_outcome(
    case: DeskCase,
    qtbot: Any,
    main_window: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Any, Any]:
    """(the outcome, the expected outcome) of one single-document case."""
    db = tmp_path / "mappings.db"
    review = _Single(
        qtbot, main_window, tmp_path, monkeypatch, case.text, list(case.found), db
    )
    state = review.state
    if case.add is not None:
        _add_by_hand(review.vs, state, _labels(), case.add)
    if case.action is not None:
        _act(review.vs, state, case.action)
    _accept_pending(state)
    value = None if case.add is not None else _one_value(state)
    written = review.finalize_and_save()
    persons = [row for row in _rows(db) if row[0] == PERSON]
    _pre(len(persons) == 1, f"one PERSON row saved: {_rows(db)!r}")
    pseudonym = persons[0][4]
    shown = f"{case.title} {pseudonym}".strip()
    expected_text = case.text.replace(case.replaced, shown)
    if value is None:
        return (written, persons[0][1]), (expected_text, case.whole)
    return (written, value, persons[0][1]), (expected_text, shown, case.whole)


class TestDesktopSingle:
    """DS-: the desktop single document writes the whole name replaced, with
    only the title the list shows, and saves the whole name (AC10)."""

    @pytest.mark.parametrize(
        "case",
        [
            pytest.param(case, marks=TESTS_FIRST, id=f"DS-{case.label}")
            for case in DESK_CASES
        ],
    )
    def test_single(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env, case: DeskCase
    ) -> None:
        outcome, expected = _desk_outcome(
            case, qtbot, main_window, tmp_path, monkeypatch
        )
        assert outcome == expected

    @TESTS_FIRST
    def test_reuse_alone(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """DS-reuse_alone: with « 'Bavéla » saved, « M'Bavéla » is listed and
        written with the saved pseudonym alone, and no row is added."""
        db = tmp_path / "mappings.db"
        seeded = _seed_db(db, "'Bavéla", "'Bavéla", None)
        review = _Single(
            qtbot, main_window, tmp_path, monkeypatch, ALONE, [("M'Bavéla", PERSON)], db
        )
        _accept_pending(review.state)
        value = _one_value(review.state)
        written = review.finalize_and_save()
        new_rows = [row for row in _rows(db) if row != seeded]
        assert (written, value, new_rows) == (
            ALONE.replace("M'Bavéla", seeded[4]),
            seeded[4],
            [],
        )


class _Batch:
    """A real desktop batch with « Valider les entités par document »: each
    document's review driven (adds by hand, actions), every pending row
    accepted, then validated. Only detection is replaced."""

    def __init__(
        self,
        qtbot: Any,
        main_window: Any,
        tmp_path: Path,
        texts: dict[str, str],
        found: list[tuple[str, str]],
        db: Path,
    ) -> None:
        self.qtbot = qtbot
        self.mw = main_window
        self.texts = texts
        self.found = found
        self.db = db
        self.folder = tmp_path / "dossier"
        self.folder.mkdir()
        self.out = tmp_path / "sortie"
        for name, text in texts.items():
            (self.folder / name).write_text(text, encoding="utf-8")
        self.values: dict[str, str | None] = {}

    def run(
        self,
        adds: dict[str, str],
        actions: dict[str, tuple[str, str, str]],
    ) -> None:
        mw = self.mw
        labels = _labels() if adds else None
        with patch.object(
            DocumentProcessor,
            "_detect_and_filter_entities",
            side_effect=_standin(self.found),
        ):
            mw.resize(1200, 800)
            mw.show()
            mw.cached_passphrase = (str(self.db), PASSPHRASE)
            mw.navigate_to("batch", reset=True)
            bs = mw.stack.widget(mw._screens["batch"])
            bs._folder_input.setText(str(self.folder))
            bs._discover_files()
            bs._output_input.setText(str(self.out))
            bs._validate_checkbox.setChecked(True)
            bs._start_batch()
            for _ in self.texts:
                reached = _wait(
                    self.qtbot,
                    lambda: mw.current_screen_name() == "validation"
                    or not bs.is_running,
                )
                _pre(
                    reached and mw.current_screen_name() == "validation",
                    "the batch reached a document's review",
                )
                vs = mw.stack.currentWidget()
                state = vs.validation_state
                _pre(state is not None, "a review is shown")
                name = Path(
                    bs._validation_contexts[bs._awaiting_doc_index]["document_path"]
                ).name
                if name in adds:
                    _add_by_hand(vs, state, labels, adds[name])
                if name in actions:
                    _act(vs, state, actions[name])
                _accept_pending(state)
                self.values[name] = None if name in adds else _one_value(state)
                vs._on_finalize()
                _wait(self.qtbot, lambda: mw.current_screen_name() != "validation")
            _pre(_wait(self.qtbot, lambda: not bs.is_running), "the batch ended")
        _pre(set(self.values) == set(self.texts), "every document was reviewed")

    def written(self, name: str) -> str:
        path = self.out / name.replace(".txt", "_pseudonymized.txt")
        _pre(path.exists(), f"the batch wrote {path.name}")
        return path.read_text(encoding="utf-8")

    def row(self, whole: str, cut: str) -> Row:
        """The one row saved for the document's name: its whole or its cut
        form (the unfixed code saves the cut form)."""
        rows = [row for row in _rows(self.db) if row[1] in (whole, cut)]
        _pre(len(rows) == 1, f"one row for {whole!a}: {_rows(self.db)!r}")
        return rows[0]


FOUR = {
    "a_accept.txt": ALONE,
    "b_add.txt": MONSIEUR_CURLY,
    "c_maitre.txt": MAITRE,
    "d_control.txt": CONTROL_MAITRE,
}
FOUR_FOUND = [
    ("M'Bavéla", PERSON),
    ("Maître-Valorge", PERSON),
    ("Maître Valorge", PERSON),
]
FOUR_ADDS = {"b_add.txt": "M\u2019Kessilo"}
ACTS = {"e_type.txt": CURLY_ALONE, "f_modify.txt": PARTIAL}
ACTS_FOUND = [("M\u2019Bavéla", LOCATION), ("Doubrané", PERSON)]
ACTS_DONE = {
    "e_type.txt": ("M\u2019Bavéla", "change_type:PERSON", ""),
    "f_modify.txt": ("Doubrané", "modify_text", "M'Doubrané"),
}


@dataclasses.dataclass(frozen=True)
class BatchCase:
    label: str
    doc: str
    replaced: str
    title: str
    whole: str
    cut: str


BATCH_CASES = [
    BatchCase("a_accept", "a_accept.txt", "M'Bavéla", "", "M'Bavéla", "'Bavéla"),
    BatchCase(
        "b_add", "b_add.txt", "M\u2019Kessilo", "", "M\u2019Kessilo", "\u2019Kessilo"
    ),
    BatchCase(
        "c_maitre", "c_maitre.txt", "Maître-Valorge", "", "Maître-Valorge", "-Valorge"
    ),
    BatchCase(
        "e_type", "e_type.txt", "M\u2019Bavéla", "", "M\u2019Bavéla", "\u2019Bavéla"
    ),
    BatchCase("f_modify", "f_modify.txt", "M'Doubrané", "", "M'Doubrané", "'Doubrané"),
]


def _batch_outcome(case: BatchCase, batch: _Batch) -> tuple[Any, Any]:
    """(the outcome, the expected outcome) of one document of a batch."""
    written = batch.written(case.doc)
    row = batch.row(case.whole, case.cut)
    shown = f"{case.title} {row[4]}".strip()
    expected_text = batch.texts[case.doc].replace(case.replaced, shown)
    value = batch.values[case.doc]
    if value is None:
        return (written, row[1]), (expected_text, case.whole)
    return (written, value, row[1]), (expected_text, shown, case.whole)


def _run_batch(
    qtbot: Any, main_window: Any, tmp_path: Path, doc: str, db: Path
) -> _Batch:
    if doc in FOUR:
        batch = _Batch(qtbot, main_window, tmp_path, FOUR, FOUR_FOUND, db)
        batch.run(FOUR_ADDS, {})
    else:
        batch = _Batch(qtbot, main_window, tmp_path, ACTS, ACTS_FOUND, db)
        batch.run({}, ACTS_DONE)
    return batch


class TestDesktopBatch:
    """DB-: the desktop batch with review writes the whole name replaced and
    saves the whole name, as the single document (AC10)."""

    @pytest.mark.parametrize(
        "case",
        [
            pytest.param(case, marks=TESTS_FIRST, id=f"DB-{case.label}")
            for case in BATCH_CASES
        ],
    )
    def test_batch(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, env, case: BatchCase
    ) -> None:
        batch = _run_batch(qtbot, main_window, tmp_path, case.doc, tmp_path / "m.db")
        outcome, expected = _batch_outcome(case, batch)
        assert outcome == expected

    @TESTS_FIRST
    def test_batch_reuse(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, env
    ) -> None:
        """DB-reuse: with « 'Bavéla » saved, a batch of one document naming
        « M'Bavéla » writes the saved pseudonym alone and adds no row."""
        db = tmp_path / "m.db"
        seeded = _seed_db(db, "'Bavéla", "'Bavéla", None)
        batch = _Batch(
            qtbot,
            main_window,
            tmp_path,
            {"a_reuse.txt": ALONE},
            [("M'Bavéla", PERSON)],
            db,
        )
        batch.run({}, {})
        new_rows = [row for row in _rows(db) if row != seeded]
        assert (
            batch.written("a_reuse.txt"),
            batch.values["a_reuse.txt"],
            new_rows,
        ) == (
            ALONE.replace("M'Bavéla", seeded[4]),
            seeded[4],
            [],
        )


# The « Base de correspondances » screen: each database holds one cut row
SEARCHES = [
    ("M'Bavéla", ("'Bavéla", "'Bavéla", None)),
    ("Maître-Valorge", ("-Valorge", "-Valorge", None)),
    ("M.-C. Vaupré", ("-C. Vaupré", "-C.", "Vaupré")),
    ("Awa M'Bavéla", ("Awa 'Bavéla", "Awa", "'Bavéla")),
]


class TestDesktopSearch:
    """DQ-: the screen's search lists the cut row from the name as written,
    and « Supprimer la sélection » deletes it (AC10)."""

    @pytest.mark.parametrize(
        ("term", "saved"),
        [
            pytest.param(term, saved, marks=TESTS_FIRST, id=f"DQ-{i}")
            for i, (term, saved) in enumerate(SEARCHES, 1)
        ],
    )
    def test_search_and_delete(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, env, term: str, saved: tuple[Any, ...]
    ) -> None:
        db = tmp_path / "m.db"
        full, first, last = saved
        _seed_db(db, full, first, last)
        mw = main_window
        mw.resize(1200, 800)
        mw.show()
        mw.cached_passphrase = (str(db), PASSPHRASE)
        mw.navigate_to("database")
        ds = mw.stack.widget(mw._screens["database"])
        ds._db_combo.setCurrentText(str(db))
        ds._open_database()
        _pre(
            _wait(qtbot, lambda: len(ds._entities) > 0 and not ds._change_running()),
            "the database opened",
        )
        _pre([e.full_name for e in ds._entities] == [full], "the screen loaded the row")
        ds._search_field.setText(term)
        ds._apply_filters()
        _pre(_wait(qtbot, lambda: not ds._change_running()), "the search ended")
        QApplication.processEvents()
        table = ds._entity_table
        listed = [table.item(r, 2).text() for r in range(table.rowCount())]
        for r in range(table.rowCount()):
            table.item(r, 0).setCheckState(Qt.CheckState.Checked)
        QApplication.processEvents()
        ds._delete_selected()
        _pre(_wait(qtbot, lambda: not ds._change_running()), "the deletion ended")
        QApplication.processEvents()
        assert (listed, [row[1] for row in _rows(db)]) == ([full], [])


class TestDesktopControls:
    """DK-: a title before a space is kept, as on the base."""

    def test_single_m_dot(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """DK-single: « M. Vaupré » in the single document."""
        case = DeskCase(
            "control_m_dot",
            CONTROL_M_DOT,
            (("M. Vaupré", PERSON),),
            "M. Vaupré",
            "M.",
            "Vaupré",
        )
        outcome, expected = _desk_outcome(
            case, qtbot, main_window, tmp_path, monkeypatch
        )
        assert outcome == expected

    def test_batch_d_control(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, env
    ) -> None:
        """DK-batch: the batch's « Maître Valorge »."""
        case = BatchCase(
            "d_control",
            "d_control.txt",
            "Maître Valorge",
            "Maître",
            "Valorge",
            "Valorge",
        )
        batch = _run_batch(qtbot, main_window, tmp_path, case.doc, tmp_path / "m.db")
        outcome, expected = _batch_outcome(case, batch)
        assert outcome == expected
