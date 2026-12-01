"""Story 16.2: the shipped ``en.qm`` and the real widgets give English to every
text the desktop app asks to translate (L3, X1 to X5; control L4).

Written by the BMAD dev agent (Claude), tests first. No product text: the
pairs come from the guard module (``tests/unit/test_english_coverage_guard.py``),
which reads them from the code and the shortcut registry; the file-filter
pairs come from Story 16.1's test module (``FILE_FILTER``,
``FILTER_CONTEXTS``); the confirm window is built with invented one-letter
strings and the review list with the GUI conftest's sample entities.

* L3: every pair gets non-empty English from the shipped ``en.qm``; the
  three file-filter pairs get ``''`` (left out on purpose, BACKLOG-EN-QM).
* L4: every finished ``en.ts`` message gets its translation from ``en.qm``;
  the filter pairs ``''``.
* X1: in English, no displayed text, screen-reader name or description,
  tooltip, placeholder, table header or cell, or combo item of the main
  window with its 7 screens and of the shortcuts window equals a French
  source of the code whose English, in that source's context, differs from
  it; no label or button text ends with " " and such a source either.
* X2: in English, the settings screen's 9 shortcut group labels and 36
  action labels show ``translate("SettingsScreen", <value>)``, non-empty.
* X3: in French, the shortcut group headers of the shortcuts window and of
  the settings screen are ``GROUP_TITLES``'s, and the 36 action rows are
  the registry's actions.
* X4: the default cancel button of a confirm window shows its English.
* X5: in the review list, a part of a row's read-aloud text that is the
  same in French and English is shown on the row (the entity's text, its
  pseudonym), so no fixed word stays French.

``GROUP_TITLES`` is read with ``getattr(..., None)`` and the expected
values are built without indexing it, so on the unfixed code each marked
case fails at its ``assert``. A standalone ``QTranslator`` on this
checkout's ``en.qm`` is never installed; X1 to X5 install the language with
``switch_language`` before building any widget, and an autouse fixture
restores French. No window is shown and no dialog is run. A PRE checks that
the package and the translator module are this checkout's. Preconditions
fail with ``pytest.fail("PRE: ...")``, never with an ``assert``; the first
``assert`` after them is the expected failure on the unfixed code
(``# expected failure``). No spaCy, no database.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QCoreApplication, Qt, QTranslator
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QLabel,
    QLineEdit,
    QScrollArea,
    QTableWidget,
    QWidget,
)
from pytestqt.qtbot import QtBot

import gdpr_pseudonymizer
from gdpr_pseudonymizer.gui.accessibility import shortcuts as shortcuts_module
from gdpr_pseudonymizer.gui.dialogs.shortcuts_help import ShortcutsHelpDialog
from gdpr_pseudonymizer.gui.i18n import switch_language
from gdpr_pseudonymizer.gui.i18n import translator as translator_module
from gdpr_pseudonymizer.gui.main_window import MainWindow
from gdpr_pseudonymizer.gui.models.validation_state import GUIValidationState
from gdpr_pseudonymizer.gui.screens.settings import SettingsScreen
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.widgets.entity_panel import EntityPanel
from gdpr_pseudonymizer.gui.workers.detection_worker import DetectionResult
from tests.unit.gui.test_english_labels import FILE_FILTER, FILTER_CONTEXTS
from tests.unit.test_english_coverage_guard import (
    code_pairs,
    gui_calls,
    is_finished,
    load_registry,
    load_ts,
    sha256,
)

ROOT = Path(__file__).resolve().parents[3]
PACKAGE_DIR = ROOT / "gdpr_pseudonymizer"
I18N_DIR = PACKAGE_DIR / "gui" / "i18n"

# A row's read-aloud text is "<type>: <text>, <state>, <word>: <pseudonym>".
READ_ALOUD_PARTS = re.compile(", |: ")


@pytest.fixture(autouse=True)
def _restore_french(qapp: QCoreApplication) -> Iterator[None]:
    """Restore French (the source language) after each test."""
    yield
    switch_language(qapp, "fr")


def _pre_same_checkout() -> None:
    """The package and the translator module load from this checkout."""
    package = Path(gdpr_pseudonymizer.__file__).resolve().parent
    if package != PACKAGE_DIR.resolve():
        pytest.fail(f"PRE: gdpr_pseudonymizer is {package}, not {PACKAGE_DIR}")
    loaded = Path(translator_module._I18N_DIR).resolve()
    if loaded != I18N_DIR.resolve():
        pytest.fail(
            f"PRE: translator._I18N_DIR is {loaded}, not this checkout's {I18N_DIR}"
        )


def _en_qm() -> QTranslator:
    """A standalone translator on this checkout's en.qm, never installed."""
    _pre_same_checkout()
    path = I18N_DIR / "en.qm"
    if not path.is_file():
        pytest.fail(f"PRE: {path} not found")
    translator = QTranslator()
    if not translator.load(str(path)):
        pytest.fail(f"PRE: {path} does not load")
    return translator


def _switch(qapp: QCoreApplication, language: str) -> None:
    _pre_same_checkout()
    if not switch_language(qapp, language):
        pytest.fail(f"PRE: switch_language(qapp, {language!r}) returned False")


def _is_filter(context: str, source: str) -> bool:
    return source == FILE_FILTER and context in FILTER_CONTEXTS


def _main_window(qtbot: QtBot, gui_config: dict[str, Any]) -> MainWindow:
    """The main window with its 7 screens, as tests/unit/gui/conftest.py builds it."""
    from gdpr_pseudonymizer.gui.screens.batch import BatchScreen
    from gdpr_pseudonymizer.gui.screens.database import DatabaseScreen
    from gdpr_pseudonymizer.gui.screens.home import HomeScreen
    from gdpr_pseudonymizer.gui.screens.processing import ProcessingScreen
    from gdpr_pseudonymizer.gui.screens.results import ResultsScreen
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


def _settings_screen(qtbot: QtBot, gui_config: dict[str, Any]) -> SettingsScreen:
    window = MainWindow(config=gui_config)
    qtbot.addWidget(window)
    screen = SettingsScreen(window)
    window.add_screen("settings", screen)
    return screen


def _registry_rows() -> tuple[list[str], list[str]]:
    """(the keys of the non-empty groups, the action of every row), in order."""
    groups = shortcuts_module.get_all_shortcuts()
    keys = [key for key, shortcuts in groups.items() if shortcuts]
    actions = [shortcut.action for key in keys for shortcut in groups[key]]
    return keys, actions


def _texts_of(root: QWidget) -> list[tuple[str, str, str]]:
    """(widget class, kind, text) of every text of *root* and its children."""
    found: list[tuple[str, str, str]] = []
    for widget in [root, *root.findChildren(QWidget)]:
        cls = type(widget).__name__
        for kind, value in (
            ("name", widget.accessibleName()),
            ("desc", widget.accessibleDescription()),
            ("tip", widget.toolTip()),
            ("title", widget.windowTitle() if widget.isWindow() else ""),
        ):
            if value:
                found.append((cls, kind, value))
        if isinstance(widget, QLabel | QAbstractButton) and widget.text():
            found.append((cls, "text", widget.text()))
        if isinstance(widget, QLineEdit) and widget.placeholderText():
            found.append((cls, "placeholder", widget.placeholderText()))
        if isinstance(widget, QComboBox):
            for i in range(widget.count()):
                found.append((cls, "item", widget.itemText(i)))
        if isinstance(widget, QTableWidget):
            for column in range(widget.columnCount()):
                header = widget.horizontalHeaderItem(column)
                if header is not None and header.text():
                    found.append((cls, "header", header.text()))
            for row in range(widget.rowCount()):
                for column in range(widget.columnCount()):
                    item = widget.item(row, column)
                    if item is not None and item.text():
                        found.append((cls, "cell", item.text()))
    return found


def _shortcuts_window_rows(dialog: ShortcutsHelpDialog) -> tuple[list[str], list[str]]:
    """(the group headers, the action cells) of the shortcuts window, in order."""
    scroll = dialog.findChild(QScrollArea)
    if scroll is None or scroll.widget() is None:
        pytest.fail("PRE: the shortcuts window has no scroll area content")
    content = scroll.widget()
    direct = Qt.FindChildOption.FindDirectChildrenOnly
    headers = [
        label.text()
        for label in content.findChildren(QLabel, options=direct)
        if label.objectName() != "secondaryLabel"
    ]
    actions: list[str] = []
    for table in content.findChildren(QTableWidget, options=direct):
        for row in range(table.rowCount()):
            item = table.item(row, 1)
            actions.append(item.text() if item is not None else "")
    return headers, actions


# ---------------------------------------------------------------------------
# L3, L4: the shipped en.qm
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_l3_every_pair_gets_english_from_en_qm(qapp: QCoreApplication) -> None:
    qm = _en_qm()
    pairs, unresolved = code_pairs(gui_calls(), load_registry())
    filters = {(p.context, p.source) for p in pairs if _is_filter(p.context, p.source)}
    if len(filters) != len(FILTER_CONTEXTS):
        pytest.fail(f"PRE: the code asks for {len(filters)} file-filter pair(s)")
    offenders: set[str] = set()
    for pair in pairs:
        got = qm.translate(pair.context, pair.source)
        if _is_filter(pair.context, pair.source):
            if got != "":
                offenders.add(f"{pair.where} (file filter: must be left out)")
        elif not got:
            offenders.add(pair.where)
    # expected failure
    assert not offenders and not unresolved, (
        f"{len(offenders)} pair(s) with no English from the shipped en.qm, "
        f"and {len(unresolved)} unresolved variable value(s):\n"
        + "\n".join(sorted(offenders) + unresolved)
    )


def test_l4_en_qm_gives_every_finished_en_ts_translation(
    qapp: QCoreApplication,
) -> None:
    qm = _en_qm()
    offenders: list[str] = []
    for (context, source), entry in sorted(load_ts("en").items()):
        if not is_finished(entry):
            continue
        expected = "" if _is_filter(context, source) else entry[0]
        if qm.translate(context, source) != expected:
            offenders.append(f"[{context}] sha256 {sha256(source)[:12]}")
    assert not offenders, (
        f"{len(offenders)} finished en.ts message(s) that the shipped en.qm "
        f"does not give: {offenders}"
    )


# ---------------------------------------------------------------------------
# X1: the English app, swept
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_x1_english_app_shows_no_french_source(
    qapp: QCoreApplication, qtbot: QtBot, gui_config: dict[str, Any]
) -> None:
    qm = _en_qm()
    pairs, _ = code_pairs(gui_calls(), load_registry())
    french = {p.source for p in pairs if qm.translate(p.context, p.source) != p.source}
    _switch(qapp, "en")
    window = _main_window(qtbot, gui_config)
    dialog = ShortcutsHelpDialog()
    qtbot.addWidget(dialog)
    found = _texts_of(window) + _texts_of(dialog)
    if len(found) < 300:
        pytest.fail(f"PRE: only {len(found)} texts swept")
    hits = Counter(
        f"{cls} {kind}"
        for cls, kind, value in found
        if value in french
        or (kind == "text" and any(value.endswith(" " + s) for s in french))
    )
    # expected failure
    assert not hits, (
        f"{sum(hits.values())} text(s) of the English app equal to (or ending "
        f"with) a French source whose English differs, by widget and kind: "
        f"{dict(sorted(hits.items()))}"
    )


# ---------------------------------------------------------------------------
# X2: the settings screen's shortcut list in English
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_x2_settings_shortcut_list_shows_english(
    qapp: QCoreApplication, qtbot: QtBot, gui_config: dict[str, Any]
) -> None:
    qm = _en_qm()
    _switch(qapp, "en")
    screen = _settings_screen(qtbot, gui_config)
    keys, actions = _registry_rows()
    shown_titles = [label.text() for label in screen._shortcut_group_labels]
    shown_actions = [label.text() for _, label in screen._shortcut_desc_labels]
    if len(shown_titles) != len(keys) or len(shown_actions) != len(actions):
        pytest.fail(
            f"PRE: the settings screen shows {len(shown_titles)} group(s) and "
            f"{len(shown_actions)} action(s); the registry has {len(keys)} and "
            f"{len(actions)}"
        )
    titles = getattr(shortcuts_module, "GROUP_TITLES", None)
    expected_titles = (
        None
        if titles is None
        else [qm.translate("SettingsScreen", titles.get(key, "")) for key in keys]
    )
    expected_actions = [qm.translate("SettingsScreen", a) for a in actions]
    empty = sum(1 for value in (expected_titles or []) + expected_actions if not value)
    # expected failure
    assert (shown_titles, shown_actions, empty) == (
        expected_titles,
        expected_actions,
        0,
    )


# ---------------------------------------------------------------------------
# X3: the French app's shortcut group titles
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_x3_french_app_shows_the_group_titles(
    qapp: QCoreApplication, qtbot: QtBot, gui_config: dict[str, Any]
) -> None:
    _switch(qapp, "fr")
    dialog = ShortcutsHelpDialog()
    qtbot.addWidget(dialog)
    screen = _settings_screen(qtbot, gui_config)
    keys, actions = _registry_rows()
    window_titles, window_actions = _shortcuts_window_rows(dialog)
    settings_titles = [label.text() for label in screen._shortcut_group_labels]
    settings_actions = [label.text() for _, label in screen._shortcut_desc_labels]
    if len(window_titles) != len(keys) or len(settings_titles) != len(keys):
        pytest.fail(
            f"PRE: {len(window_titles)} group header(s) in the shortcuts window "
            f"and {len(settings_titles)} on the settings screen; the registry "
            f"has {len(keys)} non-empty groups"
        )
    titles = getattr(shortcuts_module, "GROUP_TITLES", None)
    expected_titles = None if titles is None else [titles.get(key) for key in keys]
    # expected failure
    assert (window_titles, settings_titles, window_actions, settings_actions) == (
        expected_titles,
        expected_titles,
        actions,
        actions,
    )


# ---------------------------------------------------------------------------
# X4: the confirm windows' default cancel button
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_x4_confirm_window_default_cancel_button_is_translated(
    qapp: QCoreApplication, qtbot: QtBot
) -> None:
    qm = _en_qm()
    _switch(qapp, "fr")
    french_dialog = ConfirmDialog.destructive("t", "m", "c")
    qtbot.addWidget(french_dialog)
    french = french_dialog.cancel_button.text()
    if not french:
        pytest.fail("PRE: the French cancel button has no text")
    _switch(qapp, "en")
    english_dialog = ConfirmDialog.destructive("t", "m", "c")
    qtbot.addWidget(english_dialog)
    shown = english_dialog.cancel_button.text()
    expected = qm.translate("ConfirmDialog", french)
    # expected failure
    assert (shown, expected != "", expected != french) == (expected, True, True)


# ---------------------------------------------------------------------------
# X5: the review list's rows read aloud
# ---------------------------------------------------------------------------


def _rows_read_aloud(panel: EntityPanel) -> dict[str, tuple[str, str]]:
    """entity id -> (the row's displayed text, its read-aloud text)."""
    rows: dict[str, tuple[str, str]] = {}
    for entity_id, row in panel._entity_row_map.items():
        item = panel.list_widget.item(row)
        if item is None:
            continue
        spoken = item.data(Qt.ItemDataRole.AccessibleTextRole)
        rows[entity_id] = (item.text(), spoken if isinstance(spoken, str) else "")
    return rows


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_x5_review_row_read_aloud_keeps_no_french_word(
    qapp: QCoreApplication, qtbot: QtBot, sample_detection_result: DetectionResult
) -> None:
    state = GUIValidationState()
    state.init_from_detection_result(sample_detection_result)
    rows: dict[str, dict[str, tuple[str, str]]] = {}
    for language in ("fr", "en"):
        _switch(qapp, language)
        panel = EntityPanel()
        qtbot.addWidget(panel)
        panel.set_validation_state(state)
        rows[language] = _rows_read_aloud(panel)
    if not rows["fr"] or not all(spoken for _, spoken in rows["fr"].values()):
        pytest.fail("PRE: no entity row, or a row with no read-aloud text")
    if rows["fr"].keys() != rows["en"].keys():
        pytest.fail("PRE: the French and English panels show different entities")
    offenders: list[str] = []
    for number, entity_id in enumerate(sorted(rows["fr"]), 1):
        _, french = rows["fr"][entity_id]
        displayed, english = rows["en"][entity_id]
        parts = zip(READ_ALOUD_PARTS.split(french), READ_ALOUD_PARTS.split(english))
        for position, (fr_part, en_part) in enumerate(parts, 1):
            if fr_part == en_part and fr_part not in displayed:
                offenders.append(f"entity row {number}, part {position}")
    # expected failure
    assert not offenders, (
        f"{len(offenders)} read-aloud part(s) the same in French and English "
        f"and not shown on the row: {offenders}"
    )
