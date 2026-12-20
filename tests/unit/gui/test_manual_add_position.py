"""Story 23.1: a name added by hand in the desktop review is the one written.

Written by the BMAD dev agent (Claude), tests first (the story's Test Plan:
A-, G-, O-, M-, BR-, F-). The method is QA's (``r240\\verify\\f1_desktop_add.py``)
as the SM's probe rewrote it (``r231e\\sm\\sm231.py``):

- the file is written into ``tmp_path`` and read by the app's own reader
  through the real ``DetectionWorker``; only
  ``DocumentProcessor._detect_and_filter_entities`` is replaced, by a stand-in
  that finds every occurrence of the listed names as ``PERSON``;
- the real ``ValidationScreen`` in the conftest's ``main_window`` (resized
  and shown, so the characters have boxes) and its ``EntityEditor``;
- a selection made in Qt's own document (``document().find``), a real
  ``QContextMenuEvent`` with the editor's ``QMenu`` replaced by a subclass
  whose ``exec`` records the actions and triggers the menu path (PySide6
  ignores a class-attribute patch of ``exec``), a ``QHelpEvent(ToolTip)``
  sent to ``viewportEvent`` with the editor module's ``QToolTip`` replaced by
  a recorder, a ``QMouseEvent`` press, real key presses;
- the real finalization (``vs._on_finalize()``), the written file read as
  bytes, and the pseudonym saved for the name read from the mapping database
  (the oracle of the written file: the review's text before and after the
  name, ``\\n`` written as ``os.linesep``, around exactly that pseudonym);
- the pseudonym draws seeded (``random.Random(231).choice``) in each test.

The menu labels are read at run time from the editor's own menus, built on a
scratch editor: the action whose signal adds a ``PERSON``, its menu, and the
action whose signal rejects a row.

Preconditions are ``pytest.fail("PRE: ...")`` calls (``pre``), never
``assert``, so a broken precondition is never read as a wrong position. At
the tests-first commit (0f9cf91) the 48 cases that failed on the unfixed code
(each file with a kind, the four wrong overlap cases, A-across, the two
probes, M-every-kind and BR-) were marked ``xfail(strict=True,
raises=AssertionError)``; each failed at its first ``assert``, and the
finalization of such a case runs only after that assertion has passed.
The two BR-BOM cases (QA's REQ-231-01) were marked the same way at 8cf7ca7,
before the batch signal kept the text's byte order mark.
The editor's position map is read with ``getattr(editor, "_positions", None)``
and taken as the identity when it is absent. Invented names only.
"""

from __future__ import annotations

import io
import os
import random
import types
import unicodedata
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import (
    QContextMenuEvent,
    QHelpEvent,
    QKeyEvent,
    QMouseEvent,
    QTextCursor,
)
from PySide6.QtWidgets import QApplication, QMenu
from pytestqt.exceptions import TimeoutError as QtWaitTimeout

import gdpr_pseudonymizer.gui.widgets.entity_editor as entity_editor_module
import gdpr_pseudonymizer.pseudonym.library_manager as library_manager
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.data.database import open_database
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.widgets.entity_editor import EntityEditor
from gdpr_pseudonymizer.gui.widgets.toast import Toast
from gdpr_pseudonymizer.gui.workers.detection_worker import (
    DetectionResult,
    DetectionWorker,
)
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.validation.models import EntityReviewState
from tests.unit.gui.test_batch_review_real_worker import _Batch

# _launch_worker disconnects two slots that are not connected yet
# (batch.py:699-708). PySide6 warns instead of raising RuntimeError there, and
# pytest.ini turns warnings into errors, so exactly those two warnings are
# filtered (as in test_batch_review_real_worker.py). This is a warnings
# filter, not a skip.
pytestmark = pytest.mark.filterwarnings(
    r"ignore:Failed to disconnect \(<bound method BatchScreen\.(_on_validation_complete|_do_cancel) :RuntimeWarning"
)

PASSPHRASE = "zorbalia_pass_A_123!"
WAIT_MS = 60000
NAME = "Céliane Vaupré"
OTHER = "Orlane Quistrel"
E = "\U0001f600"


def pre(condition: bool, message: str) -> None:
    """A precondition: ``pytest.fail``, never an ``AssertionError``."""
    if not condition:
        pytest.fail(f"PRE: {message}")


# ---------------------------------------------------------------------------
# The files (QA's writers and contents; the SM's extra and overlap files)
# ---------------------------------------------------------------------------

Writer = Callable[[Path], None]


def w_bytes(data: bytes) -> Writer:
    return lambda path: path.write_bytes(data)


def w_docx_br(path: Path) -> None:
    import docx

    document = docx.Document()
    paragraph = document.add_paragraph()
    run = paragraph.add_run("Bonjour, voici le suivi du dossier.")
    run.add_break()
    run2 = paragraph.add_run("Merci pour votre retour.")
    run2.add_break()
    paragraph.add_run(f"Contact : {NAME}")
    document.save(str(path))


def w_docx_paras(path: Path) -> None:
    import docx

    document = docx.Document()
    document.add_paragraph("Bonjour, voici le suivi du dossier.")
    document.add_paragraph("Merci pour votre retour.")
    document.add_paragraph(f"Contact : {NAME}")
    document.save(str(path))


def w_docx_emoji(path: Path) -> None:
    import docx

    document = docx.Document()
    document.add_paragraph(f"Bonjour {E} \U0001f44d !")
    document.add_paragraph("Merci pour votre retour.")
    document.add_paragraph(f"Contact : {NAME}")
    document.save(str(path))


def w_csv_python_no_newline(path: Path) -> None:
    """QA's ``csv.writer`` without ``newline=""``, as it writes on Windows:
    ``newline="\\r\\n"`` gives those bytes on every platform (each ``\\n`` of
    the cell written as ``\\r\\n``, each row ending ``\\r\\r\\n``), so the case
    is the same on every CI leg."""
    import csv

    with open(path, "w", encoding="utf-8", newline="\r\n") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["note", "nom"])
        writer.writerow(["Bonjour\nVoici le suivi.\nMerci.\nContact :", NAME])


def w_pdf(path: Path) -> None:
    lines = [
        "Bonjour, voici le suivi du dossier.",
        "Merci pour votre retour.",
        "Contact : Celiane Vaupre",
    ]
    content = "BT /F1 12 Tf 72 720 Td 14 TL\n"
    for index, line in enumerate(lines):
        content += ("" if index == 0 else "T* ") + f"({line}) Tj\n"
    content += "ET\n"
    content_bytes = content.encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length "
        + str(len(content_bytes)).encode()
        + b" >>\nstream\n"
        + content_bytes
        + b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for index, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{index} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n".encode())
    out.write(b"0000000000 65535 f \n")
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n".encode()
    )
    path.write_bytes(out.getvalue())


def w_xlsx_value(value: str) -> Writer:
    def write(path: Path) -> None:
        import openpyxl

        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet["A1"] = "note"
        sheet["B1"] = "nom"
        sheet["A2"] = value
        sheet["B2"] = "suivi"
        workbook.save(str(path))

    return write


def w_xlsx_raw(raw_xml_text: str) -> Writer:
    def write(path: Path) -> None:
        scratch = path.with_suffix(".tmp.xlsx")
        w_xlsx_value("QAPLACEHOLDER")(scratch)
        with (
            zipfile.ZipFile(scratch) as zin,
            zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout,
        ):
            for item in zin.infolist():
                data = zin.read(item.filename)
                if b"QAPLACEHOLDER" in data:
                    data = data.replace(b"QAPLACEHOLDER", raw_xml_text.encode("utf-8"))
                zout.writestr(item, data)

    return write


CODEX_CSV = (
    'note;nom\r\n"Bonjour\r\nVoici\r\nle suivi\r\ndu dossier.\r\nMerci\r\npour votre\r\n'
    f'retour.\r\nContact :";"{NAME}"\r\n'
).encode()
TXT_CRLF = (
    "Bonjour,\r\nvoici le suivi du dossier.\r\nMerci pour votre retour.\r\n"
    f"Contact : {NAME}\r\n"
)
TXT_EMOJI = f"Bonjour {E} !\nMerci pour votre retour.\nContact : {NAME}\n"
SM_FIN = f'note;nom\r\n"Bonjour\r\nContact : {NAME}\r\nMerci";"x"\r\n'.encode()

BOM = "bom"  # the first character is U+FEFF
CRLF = "crlf"  # "\r\n" in the review's text
ASTRAL = "astral"  # a character above U+FFFF
INNER_FEFF = "inner_feff"  # U+FEFF after the first character


def kinds_of(text: str) -> frozenset[str]:
    """Which of Qt's three differences (and an inner U+FEFF) the text holds."""
    kinds = set()
    if text.startswith("\ufeff"):
        kinds.add(BOM)
    if "\ufeff" in text[1:]:
        kinds.add(INNER_FEFF)
    if "\r\n" in text:
        kinds.add(CRLF)
    if any(ord(char) > 0xFFFF for char in text):
        kinds.add(ASTRAL)
    return frozenset(kinds)


@dataclass(frozen=True)
class Doc:
    label: str
    filename: str
    write: Writer
    name: str
    kinds: frozenset[str]


def _doc(label: str, filename: str, write: Writer, name: str, *kinds: str) -> Doc:
    return Doc(label, filename, write, name, frozenset(kinds))


# QA's 19 files, in QA's order (QA's label csv_bom_excel_utf8 is csv_bom here),
# then the SM's three. The 11 files with a kind failed on the unfixed code.
DOCS = [
    _doc("codex_csv_crlf_exact", "suivi.csv", w_bytes(CODEX_CSV), NAME, CRLF),
    _doc("txt_crlf", "lettre.txt", w_bytes(TXT_CRLF.encode()), NAME),
    _doc("md_crlf", "lettre.md", w_bytes(TXT_CRLF.encode()), NAME),
    _doc(
        "txt_lone_cr",
        "lettre_cr.txt",
        w_bytes(TXT_CRLF.replace("\r\n", "\r").encode()),
        NAME,
    ),
    _doc(
        "txt_bom_crlf",
        "lettre_bom.txt",
        w_bytes(b"\xef\xbb\xbf" + TXT_CRLF.encode()),
        NAME,
        BOM,
    ),
    _doc("txt_emoji_lf", "lettre_emoji.txt", w_bytes(TXT_EMOJI.encode()), NAME, ASTRAL),
    _doc("docx_shift_enter", "lettre_br.docx", w_docx_br, NAME),
    _doc("docx_paragraphs", "lettre_paras.docx", w_docx_paras, NAME),
    _doc("pdf_three_lines", "lettre.pdf", w_pdf, "Celiane Vaupre"),
    _doc(
        "csv_lf_in_quoted",
        "suivi_lf.csv",
        w_bytes(CODEX_CSV.replace(b"\r\n", b"\n")),
        NAME,
    ),
    _doc(
        "csv_crlf_rows_lf_in_cell",
        "suivi_mixed.csv",
        w_bytes(
            'note;nom\r\n"Bonjour\nVoici\nle suivi\ndu dossier.\nMerci\npour votre\n'
            f'retour.\nContact :";"{NAME}"\r\n'.encode()
        ),
        NAME,
    ),
    _doc(
        "csv_lone_cr_in_quoted",
        "suivi_cr.csv",
        w_bytes(
            'note;nom\n"Bonjour\rVoici\rle suivi\rdu dossier.\rMerci\rpour votre\r'
            f'retour.\rContact :";"{NAME}"\n'.encode()
        ),
        NAME,
    ),
    _doc(
        "xlsx_lf_openpyxl",
        "suivi_lf.xlsx",
        w_xlsx_value(f"Bonjour\nVoici le suivi.\nMerci.\nContact : {NAME}"),
        NAME,
    ),
    _doc(
        "xlsx_crlf_openpyxl",
        "suivi_crlf.xlsx",
        w_xlsx_value(f"Bonjour\r\nVoici le suivi.\r\nMerci.\r\nContact : {NAME}"),
        NAME,
        CRLF,
    ),
    _doc(
        "xlsx_crlf_x000D_raw",
        "suivi_x000D.xlsx",
        w_xlsx_raw(
            "Bonjour_x000D_\nVoici le suivi._x000D_\nMerci._x000D_\n"
            f"Contact : {NAME}"
        ),
        NAME,
    ),
    _doc(
        "xlsx_crlf_amp13_raw",
        "suivi_amp13.xlsx",
        w_xlsx_raw(
            f"Bonjour&#13;\nVoici le suivi.&#13;\nMerci.&#13;\nContact : {NAME}"
        ),
        NAME,
        CRLF,
    ),
    _doc(
        "csv_bom",
        "liste_bom.csv",
        w_bytes(
            b"\xef\xbb\xbf" + f"nom;ville\r\n{OTHER};Lyon\r\n{NAME};Paris\r\n".encode()
        ),
        NAME,
        BOM,
    ),
    _doc("docx_emoji", "lettre_emoji.docx", w_docx_emoji, NAME, ASTRAL),
    _doc(
        "csv_python_writer_no_newline",
        "export_py.csv",
        w_csv_python_no_newline,
        NAME,
        CRLF,
    ),
    # the SM's: the name ends a line inside a cell; a second U+FEFF inside
    # the text; the name first in a file with a BOM
    _doc("sm_csv_name_ends_crlf_line", "fin.csv", w_bytes(SM_FIN), NAME, CRLF),
    _doc(
        "sm_txt_inner_feff",
        "feff.txt",
        w_bytes(
            b"\xef\xbb\xbf" + f"Bonjour,\n\ufeffMerci.\nContact : {NAME}.\n".encode()
        ),
        NAME,
        BOM,
        INNER_FEFF,
    ),
    _doc(
        "sm_txt_bom_name_first",
        "debut.txt",
        w_bytes(b"\xef\xbb\xbf" + f"{NAME} signe.\n".encode()),
        NAME,
        BOM,
    ),
]

OV_BOM_CRLF = (
    b"\xef\xbb\xbf"
    + (
        'note;nom\r\n"Bonjour\r\nle suivi\r\ndu dossier\r\nretour";'
        f'"Contact {OTHER} signe"\r\n'
    ).encode()
)
OV_EMOJI = f"Bonjour {E}{E}{E} !\nContact {OTHER} signe\n".encode()


@dataclass(frozen=True)
class Overlap:
    label: str
    filename: str
    data: bytes
    select: str
    expect: str  # "offered" or "refused"
    kinds: frozenset[str]


OVERLAPS = [
    Overlap(
        "ov_bom_crlf_overlap",
        "ov.csv",
        OV_BOM_CRLF,
        "Contact Orl",
        "refused",
        frozenset({BOM, CRLF}),
    ),
    Overlap(
        "ov_bom_crlf_adjacent",
        "ov.csv",
        OV_BOM_CRLF,
        "Contact",
        "offered",
        frozenset({BOM, CRLF}),
    ),
    Overlap(
        "ov_emoji_overlap",
        "ov.txt",
        OV_EMOJI,
        "Contact Orl",
        "refused",
        frozenset({ASTRAL}),
    ),
    Overlap(
        "ov_emoji_adjacent",
        "ov.txt",
        OV_EMOJI,
        "Contact",
        "offered",
        frozenset({ASTRAL}),
    ),
    Overlap(
        "ov_mixed_overlap",
        "ov.csv",
        b"\xef\xbb\xbf"
        + (
            f'note;nom\r\n"Bonjour {E}\r\nle suivi\r\ndu dossier\r\nretour";'
            f'"Contact {OTHER} signe"\r\n'
        ).encode(),
        "Contact Orl",
        "refused",
        frozenset({BOM, CRLF, ASTRAL}),
    ),
    Overlap(
        "ov_mixed_adjacent",
        "ov.csv",
        b"\xef\xbb\xbf"
        + (
            f'note;nom\r\n"Bonjour {E * 6}\r\nle suivi\r\nretour";'
            f'"Contact {OTHER} signe"\r\n'
        ).encode(),
        "Contact",
        "offered",
        frozenset({BOM, CRLF, ASTRAL}),
    ),
]


def _params(docs: list[Doc]) -> list[Any]:
    """One parameter per file, named by its label."""
    return [pytest.param(doc, id=doc.label) for doc in docs]


# ---------------------------------------------------------------------------
# The oracle of Qt's document (Context 1; the SM's ``expected_units``)
# ---------------------------------------------------------------------------


def expected_units(text: str) -> list[tuple[int, int, str]]:
    """(Python start, Python end, what Qt's ``toPlainText()`` shows for it):
    Qt's measured behaviour, independent of the editor's code. Nothing for a
    first-character U+FEFF; ``\\n`` for ``\\r\\n``, ``\\n``, a lone ``\\r``,
    U+2028, U+2029, U+FDD0, U+FDD1; a space for U+00A0; else the character
    (two UTF-16 units above U+FFFF)."""
    units: list[tuple[int, int, str]] = []
    index = 0
    while index < len(text):
        char = text[index]
        if index == 0 and char == "\ufeff":
            units.append((0, 1, ""))
            index += 1
            continue
        if char == "\r" and text[index + 1 : index + 2] == "\n":
            units.append((index, index + 2, "\n"))
            index += 2
            continue
        if char in "\n\r\u2028\u2029\ufdd0\ufdd1":
            shown = "\n"
        elif char == "\xa0":
            shown = " "
        else:
            shown = char
        units.append((index, index + 1, shown))
        index += 1
    return units


def _map(editor: EntityEditor) -> tuple[Callable[[int], int], Callable[[int], int]]:
    """The editor's (to_qt, to_python); the identity where it has no map."""
    positions = getattr(editor, "_positions", None)
    if positions is None:
        return (lambda p: p), (lambda q: q)
    return positions.to_qt, positions.to_python


def map_check(editor: EntityEditor, text: str) -> tuple[list[str], int, bool]:
    """(mismatches, bad round trips, the end maps to Qt's count): Qt's
    document compared with the Python text through the editor's map."""
    to_qt, to_python = _map(editor)
    plain = editor.toPlainText().encode("utf-16-le")
    qt_len = len(plain) // 2
    count = editor.document().characterCount() - 1
    bad: list[str] = []
    round_bad = 0
    for start, end, shown in expected_units(text):
        q0, q1 = to_qt(start), to_qt(end)
        got = plain[2 * q0 : 2 * q1].decode("utf-16-le", "replace")
        if got != shown and len(bad) < 4:
            bad.append(f"py[{start}:{end}]={text[start:end]!a} qt[{q0}:{q1}]={got!a}")
        want = 1 if (start == 0 and text[:1] == "\ufeff") else start
        if to_python(to_qt(start)) != want:
            round_bad += 1
    return bad, round_bad, to_qt(len(text)) == count == qt_len


# ---------------------------------------------------------------------------
# Recorders and the desktop path
# ---------------------------------------------------------------------------


class _Tips:
    """Stands for ``QToolTip`` in the editor's module: records the text."""

    def __init__(self) -> None:
        self.shown: list[str] = []

    def showText(  # noqa: N802
        self, _pos: Any, text: str, *_args: Any, **_kwargs: Any
    ) -> None:
        self.shown.append(text)

    def hideText(self) -> None:  # noqa: N802
        self.shown.append("")

    def isVisible(self) -> bool:  # noqa: N802
        return bool(self.shown and self.shown[-1])


@dataclass
class _Env:
    tips: _Tips


@pytest.fixture()
def env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[_Env]:
    """Seeded draws, every confirmation continues, no toast, the hover text
    recorded; the home folder in ``tmp_path``."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(
        library_manager,
        "secrets",
        types.SimpleNamespace(choice=random.Random(231).choice),
    )
    monkeypatch.setattr(ConfirmDialog, "exec", lambda self: 1)
    monkeypatch.setattr(Toast, "show_message", staticmethod(lambda *a, **k: None))
    tips = _Tips()
    monkeypatch.setattr(entity_editor_module, "QToolTip", tips)
    yield _Env(tips)


@dataclass(frozen=True)
class _Labels:
    add: str
    person: str
    reject: str
    # the scratch editor and its menus, kept alive for the test: PySide6 can
    # hand a new action the wrapper of a deleted one at the same address
    keep: tuple[Any, ...] = field(default=(), compare=False, repr=False)


def _labels() -> _Labels:
    """The labels of « Ajouter comme entité », its « Personne » and
    « Rejeter », read from the editor's own menus on a scratch editor: each
    action is triggered and the one whose signal adds a PERSON, or rejects,
    is kept."""
    scratch = EntityEditor()
    added: list[str] = []
    actions: list[str] = []
    scratch.add_entity_requested.connect(lambda t, s, e: added.append(t))
    scratch.entity_action_requested.connect(lambda i, a: actions.append(a))
    add_menu = QMenu()
    scratch._build_add_entity_menu(add_menu, 0, 1)
    pre(len(add_menu.actions()) == 1, "one « Ajouter comme entité » menu")
    add_action = add_menu.actions()[0]
    sub = add_action.menu()
    pre(sub is not None, "the add menu has a submenu")
    person = ""
    for action in sub.actions():
        added.clear()
        action.trigger()
        if added == ["PERSON"]:
            person = action.text()
    row_menu = QMenu()
    review = types.SimpleNamespace(entity=types.SimpleNamespace(entity_type="ORG"))
    scratch._build_entity_context_menu(row_menu, "row", review)  # type: ignore[arg-type]
    reject = ""
    for action in row_menu.actions():
        if action.menu() is not None or action.isSeparator():
            continue
        actions.clear()
        action.trigger()
        if actions == ["reject"]:
            reject = action.text()
    labels = _Labels(add_action.text(), person, reject, (scratch, add_menu, row_menu))
    pre(all([labels.add, labels.person, labels.reject]), "the three menu labels")
    return labels


def find_qt(editor: EntityEditor, text: str, n: int = 0) -> QTextCursor:
    """The ``n``-th occurrence of ``text`` in Qt's own document."""
    document = editor.document()
    cursor = QTextCursor(document)
    for _ in range(n + 1):
        cursor = document.find(text, cursor)
        pre(not cursor.isNull(), f"occurrence {n} of {text!a} in Qt's document")
    return cursor


def char_point(editor: EntityEditor, qt_pos: int, frac: float = 0.25) -> QPoint:
    """A point ``frac`` of a character's width into Qt character ``qt_pos``
    (its box from ``cursorRect``); at a line's end, 2 pixels after it."""
    cursor = QTextCursor(editor.document())
    cursor.setPosition(qt_pos)
    here = editor.cursorRect(cursor)
    cursor.setPosition(min(qt_pos + 1, editor.document().characterCount() - 1))
    after = editor.cursorRect(cursor)
    if after.top() == here.top():
        pre(after.x() > here.x(), f"character {qt_pos} has a box of its own")
        x = here.x() + max(1, int((after.x() - here.x()) * frac))
    else:
        x = here.x() + 2
    return QPoint(x, here.center().y())


def context_menu_at(
    editor: EntityEditor, qt_pos: int, path: list[str], points: list[Any] | None = None
) -> list[str]:
    """A right-click on Qt character ``qt_pos``: the labels of the menu shown
    (submenus along ``path`` prefixed « > »), ``[]`` when none; the action at
    the end of ``path`` is triggered."""
    seen: list[str] = []

    class AutoMenu(QMenu):
        def exec(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
            if points is not None:
                points.append(args[0] if args else None)
            # every action wrapper stays referenced until the menu closes:
            # releasing a menu's action lets PySide6 delete its submenu's
            # actions (measured; the SM's probe kept them in one list)
            held: list[Any] = []
            current = self.actions()
            held.append(current)
            seen.extend(action.text() for action in current)
            for index, label in enumerate(path):
                match = [action for action in current if action.text() == label]
                if not match:
                    return None
                if index == len(path) - 1:
                    match[0].trigger()
                    return None
                sub = match[0].menu()
                if sub is None:
                    return None
                current = sub.actions()
                held.append((match, sub, current))
                seen.extend("> " + action.text() for action in current)
            return None

    point = char_point(editor, qt_pos)
    event = QContextMenuEvent(
        QContextMenuEvent.Reason.Mouse, point, editor.viewport().mapToGlobal(point)
    )
    with patch.object(entity_editor_module, "QMenu", AutoMenu):
        editor.contextMenuEvent(event)
    return seen


def hover_at(editor: EntityEditor, tips: _Tips, qt_pos: int, frac: float = 0.25) -> str:
    """The hover text at ``frac`` of Qt character ``qt_pos``'s width: a
    quarter reaches ``_char_at``'s right-hand candidate, three quarters its
    left-hand one (QA's TEST-231-01)."""
    point = char_point(editor, qt_pos, frac)
    viewport = editor.viewport()
    tips.shown.clear()
    editor.viewportEvent(
        QHelpEvent(QEvent.Type.ToolTip, point, viewport.mapToGlobal(point))
    )
    return tips.shown[-1] if tips.shown else ""


def click_at(editor: EntityEditor, qt_pos: int) -> list[str]:
    got: list[str] = []
    editor.entity_selected.connect(got.append)
    point = QPointF(char_point(editor, qt_pos))
    event = QMouseEvent(
        QEvent.Type.MouseButtonPress,
        point,
        editor.viewport().mapToGlobal(point),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    editor.mousePressEvent(event)
    editor.entity_selected.disconnect(got.append)
    return got


def press(
    editor: EntityEditor,
    key: Qt.Key,
    modifiers: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier,
) -> None:
    """A key press given to the editor's own key handling (Enter, Shift+F10,
    Escape of its navigation mode), with no shortcut of the window."""
    editor.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, key, modifiers))


def _wait(qtbot: Any, condition: Callable[[], bool]) -> bool:
    """``qtbot.waitUntil`` as a value (False at the timeout)."""
    try:
        qtbot.waitUntil(condition, timeout=WAIT_MS)
    except QtWaitTimeout:
        return False
    return True


def stored_pseudonym(db: str, name: str) -> bytes | None:
    """The pseudonym saved for the PERSON ``name`` in the mapping database,
    as bytes; None unless exactly one row has that name."""
    with open_database(db, PASSPHRASE) as session:
        rows = SQLiteMappingRepository(session).find_all()
        hits = [
            r.pseudonym_full
            for r in rows
            if r.full_name == name and r.entity_type == "PERSON"
        ]
    return hits[0].encode("utf-8") if len(hits) == 1 else None


def written_parts(
    raw: bytes, text: str, start: int, end: int
) -> tuple[bool, bool, bytes | None]:
    """(starts with the review's text before ``start``, ends with its text
    after ``end``, the bytes between them): ``\\n`` written as
    ``os.linesep`` (the writer opens the file in text mode)."""
    before = text[:start].replace("\n", os.linesep).encode("utf-8")
    after = text[end:].replace("\n", os.linesep).encode("utf-8")
    middle = (
        raw[len(before) : len(raw) - len(after)]
        if len(raw) >= len(before) + len(after)
        else None
    )
    return raw.startswith(before), raw.endswith(after), middle


def _at_all(text: str, name: str, entity_type: str = "PERSON") -> list[DetectedEntity]:
    """Every occurrence of ``name`` in ``text`` as a found ``entity_type``."""
    entities = []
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
    return entities


def expected_written(text: str, names: list[tuple[str, bytes | None]]) -> bytes | None:
    """``text`` with each name (once in it) replaced by its saved pseudonym,
    ``\\n`` written as ``os.linesep``, as bytes; None when a pseudonym is
    missing."""
    out = text
    for name, pseudonym in names:
        pre(out.count(name) == 1, "each name once in the text")
        if pseudonym is None:
            return None
        out = out.replace(name, pseudonym.decode("utf-8"))
    return out.replace("\n", os.linesep).encode("utf-8")


class _Single:
    """One desktop single-document review of a file read by the app's reader;
    only detection is replaced (``found``: the names the stand-in finds, as
    ``found_type``)."""

    def __init__(
        self,
        qtbot: Any,
        main_window: Any,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        filename: str,
        write: Writer,
        found: list[str] | None = None,
        found_type: str = "PERSON",
    ) -> None:
        self.qtbot = qtbot
        self.mw = main_window
        path = tmp_path / filename
        write(path)
        self.db = str(tmp_path / "mappings.db")
        names = found or []

        def detect(text: str, *args: Any, **kwargs: Any) -> list[DetectedEntity]:
            entities = []
            for name in names:
                start = text.find(name)
                while start >= 0:
                    entities.append(
                        DetectedEntity(
                            text=name,
                            entity_type=found_type,
                            start_pos=start,
                            end_pos=start + len(name),
                            confidence=0.9,
                            source="spacy",
                        )
                    )
                    start = text.find(name, start + 1)
            return entities

        worker = DetectionWorker(str(path), self.db, PASSPHRASE)
        worker.setAutoDelete(False)
        results: list[Any] = []
        errors: list[str] = []
        worker.signals.finished.connect(results.append)
        worker.signals.error.connect(errors.append)
        with patch.object(
            DocumentProcessor, "_detect_and_filter_entities", side_effect=detect
        ):
            worker.run()
        pre(not errors, f"detection error {errors!a}")
        pre(
            len(results) == 1 and isinstance(results[0], DetectionResult),
            "one detection result",
        )
        main_window.resize(1200, 800)
        main_window.show()
        self.vs = main_window.stack.widget(main_window._screens["validation"])
        self.vs.start_validation(results[0])
        main_window.navigate_to("validation")
        QApplication.processEvents()
        pre(not self.vs.batch_mode, "single-document mode")
        self.editor: EntityEditor = self.vs.editor
        self.finalize_errors: list[str] = []
        original = self.vs._on_finalize_error

        def record_error(message: str) -> None:
            self.finalize_errors.append(message)
            original(message)

        monkeypatch.setattr(self.vs, "_on_finalize_error", record_error)
        for name in names:
            pre(
                any(r.entity.text == name for r in self.rows()),
                f"the stand-in found {name!a}",
            )

    @property
    def state(self) -> Any:
        state = self.vs.validation_state
        pre(state is not None, "a review is shown")
        return state

    @property
    def text(self) -> str:
        return str(self.state.session.document_text)

    def rows(self) -> list[Any]:
        return list(self.state.get_all_entities())

    def finalize(self) -> bytes:
        """Accept every pending row, finalize, wait for the results screen;
        the written file's bytes."""
        state = self.state
        for review in state.get_all_entities():
            if review.state == EntityReviewState.PENDING:
                state.accept_entity(review.entity_id)
        self.vs._on_finalize()
        reached = _wait(
            self.qtbot,
            lambda: self.mw.current_screen_name() == "results"
            or bool(self.finalize_errors),
        )
        pre(
            reached and self.mw.current_screen_name() == "results",
            f"the finalization reached the results screen {self.finalize_errors!a}",
        )
        results = self.mw.stack.currentWidget()
        return Path(results._temp_path).read_bytes()


def _single(
    qtbot: Any,
    main_window: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    doc: Doc,
    found: list[str] | None = None,
) -> _Single:
    review = _Single(
        qtbot, main_window, tmp_path, monkeypatch, doc.filename, doc.write, found
    )
    text = review.text
    pre(kinds_of(text) == doc.kinds, f"the review's text holds {sorted(doc.kinds)}")
    pre(text.count(doc.name) == 1, "the name once in the review's text")
    return review


def add_selection(
    editor: EntityEditor, state: Any, labels: _Labels, cursor: QTextCursor
) -> list[tuple[str, list[int]]]:
    """Select ``cursor``'s range in the editor, right-click its second Qt
    character, « Ajouter comme entité › Personne »: the rows added (text,
    Python span)."""
    editor.setTextCursor(cursor)
    QApplication.processEvents()
    before = {r.entity_id for r in state.get_all_entities()}
    context_menu_at(editor, cursor.selectionStart() + 1, [labels.add, labels.person])
    return [
        (r.entity.text, [r.entity.start_pos, r.entity.end_pos])
        for r in state.get_all_entities()
        if r.entity_id not in before
    ]


def _highlights(editor: EntityEditor, state: Any) -> list[tuple[str, str]]:
    """(the Qt text under each highlight, its row's text), U+2029 read as
    ``\\n`` and the row's ``\\r\\n`` as ``\\n``."""
    selections = editor.extraSelections()
    shown = editor._shown_ranges
    pre(
        bool(selections) and len(selections) == len(shown),
        "one highlight per row drawn",
    )
    pairs = []
    for selection, (_start, _end, entity_id) in zip(selections, shown, strict=True):
        qt_text = selection.cursor.selectedText().replace("\u2029", "\n")
        pairs.append(
            (qt_text, state.get_review(entity_id).entity.text.replace("\r\n", "\n"))
        )
    return pairs


# ---------------------------------------------------------------------------
# A-: « Ajouter comme entité › Personne » on the name, then finalize
# ---------------------------------------------------------------------------


class TestManualAdd:
    @pytest.mark.parametrize("doc", _params(DOCS))
    def test_added_row_and_written_file(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env, doc
    ) -> None:
        review = _single(qtbot, main_window, tmp_path, monkeypatch, doc)
        text = review.text
        start = text.find(doc.name)
        end = start + len(doc.name)
        labels = _labels()
        cursor = find_qt(review.editor, doc.name)
        pre(review.editor.document().find(doc.name, cursor).isNull(), "once in Qt")
        added = add_selection(review.editor, review.state, labels, cursor)
        assert added == [(doc.name, [start, end])]
        raw = review.finalize()
        if doc.label == "txt_crlf":
            pre(
                raw.endswith(os.linesep.encode()),
                "the writer ends lines with os.linesep",
            )
        pseudonym = stored_pseudonym(review.db, doc.name)
        assert written_parts(raw, text, start, end) == (True, True, pseudonym)
        pre(pseudonym is not None and doc.name.encode() not in pseudonym, "a pseudonym")

    def test_selection_across_crlf(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """A-across (the SM's ``sm_select_across_crlf``): from « Vaupré » to
        « Merci », across the cell's ``\\r\\n``; no finalization."""
        review = _Single(
            qtbot, main_window, tmp_path, monkeypatch, "travers.csv", w_bytes(SM_FIN)
        )
        text = review.text
        pre(kinds_of(text) == {CRLF}, "the review's text holds \\r\\n")
        start = text.find("Vaupré")
        end = text.find("Merci", start) + len("Merci")
        pre(text[start:end] == "Vaupré\r\nMerci", "the slice crosses \\r\\n")
        first = find_qt(review.editor, "Vaupré")
        last = find_qt(review.editor, "Merci")
        cursor = QTextCursor(review.editor.document())
        cursor.setPosition(first.selectionStart())
        cursor.setPosition(last.selectionEnd(), QTextCursor.MoveMode.KeepAnchor)
        added = add_selection(review.editor, review.state, _labels(), cursor)
        assert added == [("Vaupré\r\nMerci", [start, end])]


# ---------------------------------------------------------------------------
# G-: the name found; every highlight, gesture, scroll and keyboard step
# ---------------------------------------------------------------------------


class TestReviewGestures:
    @pytest.mark.parametrize("doc", _params(DOCS))
    def test_gestures_land_on_the_name(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env, doc
    ) -> None:
        review = _single(qtbot, main_window, tmp_path, monkeypatch, doc, [doc.name])
        editor, state, text = review.editor, review.state, review.text
        labels = _labels()
        rows = [r for r in review.rows() if r.entity.text == doc.name]
        pre(len(rows) == 1, "one row for the name")
        row_id = rows[0].entity_id
        start = text.find(doc.name)
        end = start + len(doc.name)
        cursor = find_qt(editor, doc.name)
        qs, qe = cursor.selectionStart(), cursor.selectionEnd()
        pre(editor.document().find(doc.name, cursor).isNull(), "once in Qt")
        observed: dict[str, Any] = {}
        pairs = _highlights(editor, state)
        observed["highlights"] = [qt for qt, _row in pairs]
        expected: dict[str, Any] = {"highlights": [row for _qt, row in pairs]}
        last_qt = editor.document().characterCount() - 1
        sides = [
            ("first", qs, True),
            ("last", qe - 1, True),
            ("before", qs - 1, False),
            ("after", qe, False),
        ]
        outside = [s for s in sides if not s[2] and 0 <= s[1] < last_qt]
        pre(bool(outside), "a character just outside the name")
        for where, q, inside in sides:
            if not 0 <= q < last_qt:
                continue  # no character on that side (the name starts or ends it)
            editor.setTextCursor(QTextCursor(editor.document()))
            tip = hover_at(editor, env.tips, q)
            tip3 = hover_at(editor, env.tips, q, 0.75)
            clicked = click_at(editor, q)
            editor.setTextCursor(QTextCursor(editor.document()))
            menu = context_menu_at(editor, q, [])
            observed[where] = (
                doc.name in tip,
                doc.name in tip3,
                clicked,
                labels.reject in menu,
            )
            expected[where] = (
                (True, True, [row_id], True) if inside else (False, False, [], False)
            )
        editor.scroll_to_entity(row_id)
        observed["scroll"] = editor.textCursor().position()
        expected["scroll"] = qs
        press(editor, Qt.Key.Key_Return)
        pre(editor.nav_mode, "navigation mode")
        selections = editor.extraSelections()  # held: the cursors live in them
        observed["nav"] = (
            selections[-1].cursor.selectedText().replace("\u2029", "\n"),
            editor.textCursor().position(),
        )
        expected["nav"] = (doc.name, qs)
        points: list[Any] = []

        class NavMenu(QMenu):
            def exec(self, *args: Any, **kwargs: Any) -> Any:  # type: ignore[override]
                points.append(args[0] if args else None)
                return None

        with patch.object(entity_editor_module, "QMenu", NavMenu):
            press(editor, Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier)
        at_name = QTextCursor(editor.document())
        at_name.setPosition(qs)
        observed["nav_menu"] = points
        expected["nav_menu"] = [
            editor.mapToGlobal(editor.cursorRect(at_name).bottomLeft())
        ]
        press(editor, Qt.Key.Key_Escape)
        assert observed == expected
        raw = review.finalize()
        pseudonym = stored_pseudonym(review.db, doc.name)
        assert written_parts(raw, text, start, end) == (True, True, pseudonym)
        pre(pseudonym is not None and doc.name.encode() not in pseudonym, "a pseudonym")

    def test_probe_csv_reject(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """G-probe-csv (QA's ``codex_csv_reject_probe``): a right-click on the
        name shows « Rejeter », which changes that row and no other."""
        data = (
            f'note;nom\r\n"Bonjour {OTHER}\r\nVoici\r\nle suivi\r\ndu dossier.\r\n'
            f'Merci\r\npour votre\r\nretour.\r\nContact :";"{NAME}"\r\n'
        ).encode()
        review = _Single(
            qtbot,
            main_window,
            tmp_path,
            monkeypatch,
            "suivi_rej.csv",
            w_bytes(data),
            [OTHER, NAME],
        )
        pre(kinds_of(review.text) == {CRLF}, "the review's text holds \\r\\n")
        labels = _labels()
        state = review.state
        target = find_qt(review.editor, NAME)
        before = {r.entity_id: r.state for r in state.get_all_entities()}
        menu = context_menu_at(
            review.editor, target.selectionStart() + 1, [labels.reject]
        )
        changed = [
            r.entity.text
            for r in state.get_all_entities()
            if before.get(r.entity_id) != r.state
        ]
        assert (labels.reject in menu, changed) == (True, [NAME])

    def test_probe_emoji_highlights(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """G-probe-emoji (QA's ``txt_emoji_reject_probe``): the Qt text under
        each highlight is its row's text."""
        data = f"Bonjour {E}{E}{E} {OTHER} !\nContact : {NAME}\n".encode()
        review = _Single(
            qtbot,
            main_window,
            tmp_path,
            monkeypatch,
            "emoji_rej.txt",
            w_bytes(data),
            [OTHER, NAME],
        )
        pre(kinds_of(review.text) == {ASTRAL}, "the review's text holds emoji")
        pairs = _highlights(review.editor, review.state)
        pre(len(pairs) == 2, "two highlights")
        assert [qt for qt, _row in pairs] == [row for _qt, row in pairs]


# ---------------------------------------------------------------------------
# O-: whether « Ajouter comme entité » is offered next to a found name
# ---------------------------------------------------------------------------


class TestOverlap:
    @pytest.mark.parametrize(
        "case",
        [pytest.param(case, id=case.label) for case in OVERLAPS],
    )
    def test_add_offered_only_off_found_names(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env, case
    ) -> None:
        review = _Single(
            qtbot,
            main_window,
            tmp_path,
            monkeypatch,
            case.filename,
            w_bytes(case.data),
            [OTHER],
        )
        pre(kinds_of(review.text) == case.kinds, f"the text holds {sorted(case.kinds)}")
        labels = _labels()
        editor = review.editor
        editor.setTextCursor(find_qt(editor, case.select))
        QApplication.processEvents()
        click = find_qt(editor, "Contact").selectionStart()
        menu = context_menu_at(editor, click, [])
        assert (labels.add in menu) == (case.expect == "offered")


# ---------------------------------------------------------------------------
# M-: Qt's document compared with the review's text through the map
# ---------------------------------------------------------------------------

MAP_FILES = [
    pytest.param(
        (doc.filename, doc.write, doc.kinds),
        id=doc.label,
    )
    for doc in DOCS
] + [
    pytest.param(
        (case.filename, w_bytes(case.data), case.kinds),
        id=case.label,
    )
    for case in OVERLAPS
]

# M-every-kind: each character a reader can return, each kept apart from the
# next by a letter (so the lone \r is never followed by \n); the combining
# accent sits on « q », which has no composed form (the readers compose, NFC)
EVERY_KIND = [
    ("CRLF", "\r\n"),
    ("CARRIAGE RETURN", "\r"),
    ("LINE FEED", "\n"),
    ("NO-BREAK SPACE", "\xa0"),
    ("NARROW NO-BREAK SPACE", "\u202f"),
    ("LINE SEPARATOR", "\u2028"),
    ("PARAGRAPH SEPARATOR", "\u2029"),
    ("NONCHARACTER U+FDD0", "\ufdd0"),
    ("NONCHARACTER U+FDD1", "\ufdd1"),
    ("NULL", "\x00"),
    ("CHARACTER TABULATION", "\t"),
    ("ZERO WIDTH SPACE", "\u200b"),
    ("ZERO WIDTH NO-BREAK SPACE (inside)", "\ufeff"),
    ("GRINNING FACE", E),
    ("ZWJ SEQUENCE", "\U0001f469\u200d\U0001f4bb"),
    ("MATHEMATICAL BOLD CAPITAL A", "\U0001d400"),
    ("CJK UNIFIED IDEOGRAPH-20000", "\U00020000"),
    ("COMBINING ACUTE ACCENT on q", "q\u0301"),
    ("LATIN SMALL LIGATURE FI", "\ufb01"),
]
EVERY_KIND_CELL = "Bonjour " + "x".join(char for _name, char in EVERY_KIND) + "x"
EVERY_KIND_CSV = (
    b"\xef\xbb\xbf" + (f'note;nom\r\n"{EVERY_KIND_CELL}";"{NAME}"\r\n').encode()
)


class TestDocumentMap:
    @pytest.mark.parametrize("file", MAP_FILES)
    def test_qt_document_through_the_map(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env, file
    ) -> None:
        filename, write, kinds = file
        review = _Single(qtbot, main_window, tmp_path, monkeypatch, filename, write)
        text = review.text
        pre(kinds_of(text) == kinds, f"the review's text holds {sorted(kinds)}")
        assert map_check(review.editor, text) == ([], 0, True)

    def test_every_kind_of_character(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """M-every-kind: one .csv through the real reader holding each kind
        of character; the map, then A-'s add on the name."""
        review = _Single(
            qtbot,
            main_window,
            tmp_path,
            monkeypatch,
            "liste.csv",
            w_bytes(EVERY_KIND_CSV),
        )
        text = review.text
        kept = [
            name
            for index, (name, char) in enumerate(EVERY_KIND)
            if ("Bonjour " if index == 0 else "x") + char + "x" in text
        ]
        print("M-every-kind kept:", "; ".join(kept))
        pre(
            len(kept) == len(EVERY_KIND),
            "the reader kept "
            + "; ".join(kept)
            + " (lost: "
            + "; ".join(n for n, _c in EVERY_KIND if n not in kept)
            + ")",
        )
        pre(text.startswith("\ufeff"), "the review's text starts with U+FEFF")
        pre(text.count(NAME) == 1, "the name once in the review's text")
        pre(unicodedata.is_normalized("NFC", text), "the reader's text is composed")
        assert map_check(review.editor, text) == ([], 0, True)
        start = text.find(NAME)
        end = start + len(NAME)
        cursor = find_qt(review.editor, NAME)
        added = add_selection(review.editor, review.state, _labels(), cursor)
        assert added == [(NAME, [start, end])]
        raw = review.finalize()
        pseudonym = stored_pseudonym(review.db, NAME)
        assert written_parts(raw, text, start, end) == (True, True, pseudonym)
        pre(pseudonym is not None and NAME.encode() not in pseudonym, "a pseudonym")


# ---------------------------------------------------------------------------
# BR-: the desktop batch with « Valider les entités par document »
# ---------------------------------------------------------------------------


class TestBatchReview:
    def test_batch_review_manual_add(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, env
    ) -> None:
        """Story 10.10's ``_Batch`` on ``txt_emoji_lf``'s text, no name found:
        the name added through the editor's menu; the row asserted before the
        document is validated, then the written file."""
        main_window.resize(1200, 800)
        batch = _Batch(qtbot, main_window, tmp_path, [(TXT_EMOJI, [])])
        labels = _labels()

        def body(record: dict[str, Any]) -> None:
            state = batch.wait_doc(0)
            text = str(state.session.document_text)
            pre(kinds_of(text) == {ASTRAL}, "the review's text holds an emoji")
            pre(text.count(NAME) == 1, "the name once in the review's text")
            pre(batch.vs.batch_mode, "batch mode")
            editor = batch.vs.editor
            start = text.find(NAME)
            end = start + len(NAME)
            added = add_selection(editor, state, labels, find_qt(editor, NAME))
            assert added == [(NAME, [start, end])]
            record["text"], record["span"] = text, (start, end)
            batch.vs.finalize_button.click()

        record = batch.run(body)
        raw = (batch.out / "doc0_pseudonymized.txt").read_bytes()
        pseudonym = stored_pseudonym(batch.db, NAME)
        start, end = record["span"]
        assert written_parts(raw, record["text"], start, end) == (True, True, pseudonym)
        pre(pseudonym is not None and NAME.encode() not in pseudonym, "a pseudonym")

    @pytest.mark.parametrize(
        ("suffix", "text"),
        [
            pytest.param(
                ".txt",
                f"\ufeffBonjour,\n{OTHER} et\nContact : {NAME} signe.\n",
                id="bom_txt",
            ),
            pytest.param(
                ".md",
                f"\ufeff# Suivi {E}{E}\n{OTHER} et\nContact : {NAME} signe.\n",
                id="bom_md",
            ),
        ],
    )
    def test_batch_review_with_bom(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, env, suffix, text
    ) -> None:
        """BR-BOM (QA's REQ-231-01): a .txt or .md starting with a UTF-8 BOM in
        the batch with review, through the real ``BatchScreen``: the found
        name's highlight is its text, the name added by hand is the selected
        slice, and the file written is the file's text with exactly the two
        names replaced."""
        main_window.resize(1200, 800)
        found = _at_all(text, OTHER)
        batch = _Batch(qtbot, main_window, tmp_path, [(text, found)])
        path = batch.bs._files[0].with_suffix(suffix)
        path.write_bytes(text.encode())
        batch.bs._files = [path]
        pre(path.read_bytes()[:3] == b"\xef\xbb\xbf", "the file starts with a BOM")
        labels = _labels()

        def body(record: dict[str, Any]) -> None:
            state = batch.wait_doc(0)
            review_text = str(state.session.document_text)
            pre(batch.vs.batch_mode, "batch mode")
            pre(
                review_text.lstrip("\ufeff") == text.lstrip("\ufeff"),
                "the review shows the file's text (a leading U+FEFF aside)",
            )
            editor = batch.vs.editor
            pairs = _highlights(editor, state)
            pre(len(pairs) == 1, "one highlight, the found name's")
            assert pairs == [(OTHER, OTHER)]
            start = review_text.find(NAME)
            added = add_selection(editor, state, labels, find_qt(editor, NAME))
            assert added == [(NAME, [start, start + len(NAME)])]
            for review in state.get_all_entities():
                if review.state == EntityReviewState.PENDING:
                    state.accept_entity(review.entity_id)
            batch.vs.finalize_button.click()

        batch.run(body)
        raw = (batch.out / f"doc0_pseudonymized{suffix}").read_bytes()
        expected = expected_written(
            text,
            [
                (OTHER, stored_pseudonym(batch.db, OTHER)),
                (NAME, stored_pseudonym(batch.db, NAME)),
            ],
        )
        assert raw == expected

    def test_batch_place_pseudonym_as_single_document(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """BR-place (Codex review 1, P2), Codex's case with an invented place:
        « \\ufeffLa Vellionie est agréable. », « Vellionie » found as LOCATION,
        accepted, no manual addition, neutral theme, a fresh database and the
        same seeded draws. The batch
        with review writes the same bytes as the single document, and the
        place pseudonym is one Story 13.1 draws first after « la »."""
        from gdpr_pseudonymizer.core.place_word import word_before
        from gdpr_pseudonymizer.pseudonym.library_manager import (
            LibraryBasedPseudonymManager,
        )
        from gdpr_pseudonymizer.pseudonym.place_names import LA, draw_tiers

        text = "\ufeffLa Vellionie est agréable.\n"
        place = "Vellionie"
        start = text.find(place)
        pre(word_before(text, start, start + len(place)) == LA, "« la » before it")

        def seed() -> None:
            monkeypatch.setattr(
                library_manager,
                "secrets",
                types.SimpleNamespace(choice=random.Random(231).choice),
            )

        main_window.resize(1200, 800)
        batch_dir = tmp_path / "batch"
        batch_dir.mkdir()
        seed()
        batch = _Batch(
            qtbot, main_window, batch_dir, [(text, _at_all(text, place, "LOCATION"))]
        )

        def body(record: dict[str, Any]) -> None:
            state = batch.wait_doc(0)
            pre(batch.vs.batch_mode, "batch mode")
            pre(
                [r.entity.text for r in state.get_all_entities()] == [place],
                "one row, the place",
            )
            for review in state.get_all_entities():
                if review.state == EntityReviewState.PENDING:
                    state.accept_entity(review.entity_id)
            batch.vs.finalize_button.click()

        batch.run(body)
        batch_raw = (batch.out / "doc0_pseudonymized.txt").read_bytes()
        with open_database(batch.db, PASSPHRASE) as session:
            batch_places = [
                r.pseudonym_full
                for r in SQLiteMappingRepository(session).find_all()
                if r.full_name == place and r.entity_type == "LOCATION"
            ]
        pre(len(batch_places) == 1, "one place saved by the batch")

        single_dir = tmp_path / "single"
        single_dir.mkdir()
        seed()
        review = _Single(
            qtbot,
            main_window,
            single_dir,
            monkeypatch,
            "lettre.txt",
            w_bytes(text.encode()),
            [place],
            "LOCATION",
        )
        pre(review.text == text, "the single document's text is the file's")
        single_raw = review.finalize()

        assert batch_raw == single_raw
        manager = LibraryBasedPseudonymManager()
        manager.load_library("neutral")
        first_tier = draw_tiers("neutral", manager.locations, LA, place)[0]
        assert batch_places[0] in first_tier


# ---------------------------------------------------------------------------
# F-: a row holding U+FEFF, finalized on the real path (Task 1.2a)
# ---------------------------------------------------------------------------


class TestFeffFinalize:
    def test_row_with_feff_finalizes(  # type: ignore[no-untyped-def]
        self, qtbot, main_window, tmp_path, monkeypatch, env
    ) -> None:
        """A .txt starting with a BOM, a second U+FEFF before the name, no name
        found; Qt's own « \\ufeffCéliane Vaupré » selected and added; the
        finalization reaches the results screen and writes the row's own span
        replaced."""
        data = b"\xef\xbb\xbf" + f"Bonjour,\nContact : \ufeff{NAME} signe.\n".encode()
        review = _Single(
            qtbot, main_window, tmp_path, monkeypatch, "feff.txt", w_bytes(data)
        )
        text = review.text
        pre(text.startswith("\ufeff"), "the review's text starts with U+FEFF")
        pre(text.find("\ufeff", 1) == text.find(NAME) - 1, "a U+FEFF before the name")
        # Qt's find skips U+FEFF (« \ufeffCéliane Vaupré » finds the 14 units of
        # the name; measured), so the selection starts at Qt's own U+FEFF
        name = find_qt(review.editor, NAME)
        qs, qe = name.selectionStart(), name.selectionEnd()
        units = review.editor.toPlainText().encode("utf-16-le")
        pre(units[2 * (qs - 1) : 2 * qs] == "\ufeff".encode("utf-16-le"), "Qt's U+FEFF")
        cursor = QTextCursor(review.editor.document())
        cursor.setPosition(qs - 1)
        cursor.setPosition(qe, QTextCursor.MoveMode.KeepAnchor)
        added = add_selection(review.editor, review.state, _labels(), cursor)
        pre(bool(added) and "\ufeff" in added[0][0], f"the row holds U+FEFF {added!a}")
        row_text, (row_start, row_end) = added[0]
        state = review.state
        for r in state.get_all_entities():
            if r.state == EntityReviewState.PENDING:
                state.accept_entity(r.entity_id)
        review.vs._on_finalize()
        reached = _wait(
            qtbot,
            lambda: main_window.current_screen_name() == "results"
            or bool(review.finalize_errors),
        )
        reached = reached and main_window.current_screen_name() == "results"
        assert (reached, review.finalize_errors) == (True, [])
        raw = Path(main_window.stack.currentWidget()._temp_path).read_bytes()
        starts, ends, middle = written_parts(raw, text, row_start, row_end)
        assert (starts, ends, middle != row_text.encode("utf-8")) == (True, True, True)
