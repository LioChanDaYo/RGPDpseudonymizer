"""Story 19.1: the desktop app writes the singular for a count of 1 (S1 to
S16), and every other count reads as before (C1 to C16, R0).

Written by the BMAD dev agent (Claude), tests first. No product text: every
key is named by (context, sha256 of its French source) in ``KEYS``; the
French is read from this checkout's ``en.ts`` and the English from its
``en.qm`` (a standalone ``QTranslator``, never installed), at run time.

* 19 ``today`` keys: the keys the base code asks for (list D of Epic 19).
* 40 new keys, N1 to N40: Lionel's approved French (the story's "The new
  messages").

Each row D1 to D16 has a driver (the screen method that writes the text), its
count vectors (every combination of 0, 1 and 2; 2 in place of 0 where 0
cannot occur: D10, D12, D14, D15, D16), ``today`` (the text as the base code
builds it from today's keys) and ``fixed`` (the text as the fix builds it).
Two more rows (QA TEST-191-01) set a count apart from the count next to it:
D9f, D9 with the search filter on (rows shown, rows hidden, rows ticked), and
D13r, D13 in a report of two documents (each document's entities).

* S1 to S18, French and English: for every vector holding a 1, the shown text
  equals ``fixed``. On the unfixed code the new keys are missing, so
  ``fixed`` is ``None`` and each case fails at its ``assert``.
* C1 to C18, French and English: for every vector without a 1, the shown text
  equals ``today``.
* R0, French and English: after ``ResultsScreen.retranslateUi()`` the three
  labels read ``today`` at 0.
* E1: the English of N1 to N40 in en.ts and en.qm is the approved English,
  by the sha256 pinned in ``EN_KEYS`` (Codex review 1, P3); ``en()`` gives
  no English for a new key whose English is not the approved one.

The language is installed with ``switch_language`` before the main window is
built, and an autouse fixture restores French. No window is shown and no
dialog is run: the toast and the confirm windows are recorders, the file
dialog returns a ``tmp_path`` file, the batch screen's clock is a stub. A PRE
checks that the package and the translator module are this checkout's and
that every ``today`` key is found. Preconditions fail with
``pytest.fail("PRE: ...")``, never with an ``assert``. Messages name the row,
the vector and the language, never a text. No spaCy, no database.
"""

from __future__ import annotations

import functools
import hashlib
import itertools
import types
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock
from xml.etree import ElementTree

import pytest
from PySide6.QtCore import QCoreApplication, QTranslator
from pytestqt.qtbot import QtBot

import gdpr_pseudonymizer
from gdpr_pseudonymizer.core import saved_own_words
from gdpr_pseudonymizer.core.saved_own_words import OwnWordRow, ReplacementPlan
from gdpr_pseudonymizer.gui.i18n import switch_language
from gdpr_pseudonymizer.gui.i18n import translator as translator_module
from gdpr_pseudonymizer.gui.main_window import MainWindow
from gdpr_pseudonymizer.gui.screens import batch as batch_module
from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog
from gdpr_pseudonymizer.gui.widgets.toast import Toast
from gdpr_pseudonymizer.gui.workers.batch_worker import BatchResult, DocumentResult
from gdpr_pseudonymizer.gui.workers.database_worker import ListEntitiesResult
from gdpr_pseudonymizer.gui.workers.detection_worker import DetectionResult
from gdpr_pseudonymizer.gui.workers.processing_worker import GUIProcessingResult
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity

ROOT = Path(__file__).resolve().parents[3]
PACKAGE_DIR = ROOT / "gdpr_pseudonymizer"
I18N_DIR = PACKAGE_DIR / "gui" / "i18n"

# name -> (context, sha256 of the French source). Built by script from the
# base code's literals (today's keys) and from the story's approved French
# (N1 to N40); never typed by hand.
KEYS: dict[str, tuple[str, str]] = {
    # today's keys (the base code's literals, sha256 of the French source)
    "d1_person": (
        "ResultsScreen",
        "171a45eb0e0c72405173e9d1f4fe7d2f6f149936fcb92d0ad54c6ae93a3562ba",
    ),
    "d1_location": (
        "ResultsScreen",
        "44334b62d3776a6e419b24fa1eaf04bc3a95e1ca794d46c3674059c6b9c1f922",
    ),
    "d1_org": (
        "ResultsScreen",
        "7bd34abba2aec0c6f00b4b111402581d36f7cfaeb310164f06ce85792ac34b64",
    ),
    "d2": (
        "ResultsScreen",
        "24bb4fc4ffcec65d5d469116fe115890ba3e806b2eb5e8a3f77fe3ce22bf4955",
    ),
    "d3": (
        "ProcessingScreen",
        "af1bc9c583fff2796e8ed7990da5d4ab88f58efccdc550e79b8bccc202592e2f",
    ),
    "d4": (
        "ValidationScreen",
        "1d9d1844edfc134af7a6a5c357eea9bd16ed4be92f3ad6cc03afa6a29c77aa9f",
    ),
    "d5": (
        "ValidationScreen",
        "640ac1e4f39fae17b871aa574ccd72b720a811fd07c9ac47715e08b7c09d122f",
    ),
    "d6": (
        "ValidationScreen",
        "4a786fbbb6bd5d397682aee9312115ad6a375df7dfb28d19238a97f4b13cac28",
    ),
    "d7": (
        "ValidationScreen",
        "6139b7daaee65dc4f1891b595f5336b443e95ff3776e74de437a6a5a91b98d29",
    ),
    "d8": (
        "DatabaseScreen",
        "2099c01c803a0bd75f90c82097a9a5d1645643a0e848e8165d5b9841fae37786",
    ),
    "d9": (
        "DatabaseScreen",
        "39e177bfdb62bd64f19160545f4a29be074c7a103741a6bf7c4c719c0b5ce04b",
    ),
    "d10": (
        "DatabaseScreen",
        "8607ff924bf63907898f6bd2527bc6fb7459ea1b0a448e8a27660947709eaa03",
    ),
    "d14": (
        "DatabaseScreen",
        "4cb1700f6cbac1a768754810ec2ed2053747d215f96125cb6076499d0784c563",
    ),
    "d15": (
        "DatabaseScreen",
        "153f30dd36e7b97ea4a72865f5db8694b723199786d14ea54a17f45f4f18e296",
    ),
    "d16": (
        "DatabaseScreen",
        "2765ff3ea87796c4ef876e5234a00256dc69ec7f887910de2fea20138a23baff",
    ),
    "eta": (
        "BatchScreen",
        "8fb8e44113af511d5b04f68af8fd6d160ad51205046504d9c2b593da81dc08a8",
    ),
    "eta_seconds": (
        "BatchScreen",
        "7189793a7e91ee8e4c26ae59fc2a2fe4e6bd2b180af08be37634136d8dfa37da",
    ),
    "eta_minutes": (
        "BatchScreen",
        "b2c64b736dba036fd09cb33fec7d128cece679753bf2cc9f4878d864a137fa42",
    ),
    "d13": (
        "BatchScreen",
        "3b050ba33fe9a8dfbeb26c6e67edf97aa1f6c2165cde47e175e36f889a2fad57",
    ),
    # the 40 new keys (sha256 of the approved French of N1 to N40)
    "N1": (
        "ResultsScreen",
        "040db0d289e7fa3b3308504620e0961126878084bb40add5b235cdfd78f2bdd3",
    ),
    "N2": (
        "ResultsScreen",
        "49dd011dd8455a455056b9c764080d4f5aa51f4d6b0a79ce067604ef88b496f7",
    ),
    "N3": (
        "ResultsScreen",
        "350be3643ce78043f7c268bdcee1df0bd01bc04f4eb83a62beb66e76c6e776a7",
    ),
    "N4": (
        "ResultsScreen",
        "23aa52a40559778063adfee38d151f1ab1bd5b491593cb7555d1e92a7d74b9a2",
    ),
    "N5": (
        "ResultsScreen",
        "57fdb2d8d3e70a8987a0195f3689779a67911fdd8c13f9259869d4b739c71f16",
    ),
    "N6": (
        "ResultsScreen",
        "8e9a8b353aa1cfe6a7b3cf66c01d1267bbcabaad65fe0f81e1a9536d1be3359b",
    ),
    "N7": (
        "ProcessingScreen",
        "e3cb3fe3221d8b549f646aa3e0319719b824fca276e2750cc278b412acf8b1e2",
    ),
    "N8": (
        "ProcessingScreen",
        "395a449fedfa18db8de98a18417b4dc39d6a9e5303c879c8cb2ca07677a38581",
    ),
    "N9": (
        "ProcessingScreen",
        "0522f4449bbd906bc6e4934082514d100a4ac0c2c282b48bce49a099ff85e070",
    ),
    "N10": (
        "ProcessingScreen",
        "8edd8881d9c86efe4c0a5cd99b703100164382829a031a5bacc6944b4013f041",
    ),
    "N11": (
        "ProcessingScreen",
        "c88823eaaf4fff4aa947d00c4cacef822514efa09d9714d371723371463f208e",
    ),
    "N12": (
        "ProcessingScreen",
        "f0a4e62fc6a3b96da9ed64c841f468316c88f94a1be66efc165ec4b4e8af6ce6",
    ),
    "N13": (
        "ProcessingScreen",
        "c7a99b82a76236b512d63bb01f46e88fa150dcfa004b657108467c9f9942c736",
    ),
    "N14": (
        "ValidationScreen",
        "eb9b745f3edccf996b5ff4fdb3504e9a326d0b5d8ee94943a556e0b16aeacdb2",
    ),
    "N15": (
        "ValidationScreen",
        "12983ca82c5bdbd65668ce16cfda7e8565410f6a5543cac972339067fdb10ecf",
    ),
    "N16": (
        "ValidationScreen",
        "5615ad64cdc65b4cd1dfcdaf3fb4c363d750de5b08cb85fdc680da22a0c19e3e",
    ),
    "N17": (
        "ValidationScreen",
        "ebf1c920eb325850f62e2484f16ed1489b80cdb274be552051f4de1486ea9f13",
    ),
    "N18": (
        "ValidationScreen",
        "fed8ef73923398e528bc25269e8bac59a48c5953552a6277fe5ece460ce151f6",
    ),
    "N19": (
        "ValidationScreen",
        "e1f0e10b76cf6d186fe7a4f424d61e6920e9d54ca388d89084d16b87a5279e8b",
    ),
    "N20": (
        "ValidationScreen",
        "42032a2bc76030ab944258a86e0f76468161a8aa3b85b652dd2c77895ace38fb",
    ),
    "N21": (
        "ValidationScreen",
        "bf2b682c75ec5228acedb612a0029fcda32e0c217bf4a88917ad64fbf296f6d6",
    ),
    "N22": (
        "ValidationScreen",
        "becb7377a8496388bbfeaa032755952aeeb426bb2137b6ab4d59ccd3eb779b99",
    ),
    "N23": (
        "ValidationScreen",
        "f75c09333246ad10972c060af5a99da0876bd59cec9ef83273f915c4519f266b",
    ),
    "N24": (
        "ValidationScreen",
        "c3bd4a876d62ae0ef053c029fdebc7f59c44769a0f84e2d524fe0fd89f07ce63",
    ),
    "N25": (
        "ValidationScreen",
        "d7f473fa7d79f3f35c2bc154fd5a6e699968e02de59e5cb8edf0c171d94bdd93",
    ),
    "N26": (
        "ValidationScreen",
        "6158658bd2fba17cf24ecc4c1117bde27c7a2b57f8f8ef9d40a1f08992dccb97",
    ),
    "N27": (
        "ValidationScreen",
        "fd90a2f01f80cfa56ce5ce737540f3109262fd438ad3e1833ff7c18339f6a9ea",
    ),
    "N28": (
        "DatabaseScreen",
        "9c991cc064fc300713a30f1d851a9f699290c7f58bd91c16612a04ef4fadb6ca",
    ),
    "N29": (
        "DatabaseScreen",
        "22944bf4093b66584da22b785637d1799ad48f5c1c7af6a6a480f103f4163479",
    ),
    "N30": (
        "DatabaseScreen",
        "34a4dbf7f9fcca3b44cefb4151c5a544403ace2dc482cb55417c958d6fc910aa",
    ),
    "N31": (
        "DatabaseScreen",
        "c00e018edcbd386ee910c59a0de80417201a69a82260c2f5e92862349815b884",
    ),
    "N32": (
        "DatabaseScreen",
        "91257847788e18e5526b6fe3b1cd7a89fb6a6767c0245461f505a00caa1bf33e",
    ),
    "N33": (
        "DatabaseScreen",
        "3560c3c5895da8480e8310c1d2f9b9350017fbce3b3491198f59d3631f0853ee",
    ),
    "N34": (
        "DatabaseScreen",
        "ebf7b4cc05794c261394f333a1a809db2090c3184bfbacd2bdb191baaac810c3",
    ),
    "N35": (
        "DatabaseScreen",
        "937bf2ea6a120053787e4b8dae0c2d9a1ed17087871a1cb496ed110c8f022ac6",
    ),
    "N36": (
        "DatabaseScreen",
        "e20593102363ae3edfd197af37e151bfc052ce87ff459b3996b49f36a7fbd22e",
    ),
    "N37": (
        "DatabaseScreen",
        "2321c37ac8185bb9fea1e6f3e478d79144f78c520d630742b358f05815d38df0",
    ),
    "N38": (
        "BatchScreen",
        "ced86c68caa10ab382f789b24923a98a66464e10af7e95b3d5fd4410930bad04",
    ),
    "N39": (
        "BatchScreen",
        "c34bdfe00a658725081cae8fcd8d313c84f0087b7dcd943bde0cb9cddd2d54b6",
    ),
    "N40": (
        "BatchScreen",
        "96a474713d1a248a85fafb704da00e7d0faee7c8c9278fc889e67a6beede1838",
    ),
}

# N1 to N40 -> sha256 of the approved English (the story's "The new messages",
# checked by the PO). Built by script from the story's cells, never typed by
# hand (Codex review 1, P3: the English is not read from the catalogue under
# test alone).
EN_KEYS: dict[str, str] = {
    "N1": "6007db63e18e532c7399975ed77d2e3900810aa75cad165b8d2e5d8b08085c3d",
    "N2": "15b61974b2707a7b3d4201385e0f01f4ff5eb1f17c5639d98788ee5add2025cd",
    "N3": "d764d42592fc968709b4c6c25c6e6b77919295dfce2c57ead02bedac5ddb3218",
    "N4": "376036ff3730511d4b9ced64b391edd96d8784d2c7a3b135e489d0fe45a19e74",
    "N5": "376036ff3730511d4b9ced64b391edd96d8784d2c7a3b135e489d0fe45a19e74",
    "N6": "376036ff3730511d4b9ced64b391edd96d8784d2c7a3b135e489d0fe45a19e74",
    "N7": "135d2e4a7306015882d3e3abf57be321ad32ef8e7bdba81265d94d7d3e1e3e3b",
    "N8": "063e1b087915901b020751c0f228faf7ac23a26d3e9ab39bc0c562604fc2bf07",
    "N9": "bc03f67720146e8dfd20cd73ac0b61e6ad46c42fc1f38dabffaaed65b9b62d0b",
    "N10": "a4528d1fffa4da104e7685651555f31488d938ade88ebd11f438e891fd80cf81",
    "N11": "89e2713d0d455d71735efb40b196920339768b390a2690dd2e28e77aa4629a99",
    "N12": "b099a40c07c7cf03702b6126ab38bfb574b10778c91e423228b94dbf86a992e2",
    "N13": "5f1da7565c53d272b556fc92a5877b5e0844ad1f040c67fb66acd7c84f66ce5c",
    "N14": "9150f43fd37f96112294ec8f85ce6543ed6cdeda302f88144160ed87938513d8",
    "N15": "f14efef830ebf00e2a03f9466590d569383dd290efbd07e9800d9412a4fa8e40",
    "N16": "848e97e39167dac8409fd232f28f0b7d9d5880335aa798f7ea97bd9c69dbad0d",
    "N17": "ab860d27a9af2fa69a237330d1adb3f902e8786048a90bec26da47ede3468acb",
    "N18": "030659ac411c05cbf5bc471a6390d7b4f2e521289b0c3f18ccdacd0782221768",
    "N19": "030659ac411c05cbf5bc471a6390d7b4f2e521289b0c3f18ccdacd0782221768",
    "N20": "1506d1d1f3ef732f3bcabcb4f2e38d84a561b749880f302b8fcbe690926c2655",
    "N21": "1506d1d1f3ef732f3bcabcb4f2e38d84a561b749880f302b8fcbe690926c2655",
    "N22": "280e57212c5868492832c90f17be836290942adc31a3c87d9453c62f97141786",
    "N23": "280e57212c5868492832c90f17be836290942adc31a3c87d9453c62f97141786",
    "N24": "c3bd4a876d62ae0ef053c029fdebc7f59c44769a0f84e2d524fe0fd89f07ce63",
    "N25": "930e07c390401fd1e8860b59131688ed5a488b2166107427de741522aab9f254",
    "N26": "293f05e5ab7251f9c55de275fd7da149a1e2b38ba5acee8d03afc29725ab9fe7",
    "N27": "a5f83e92f3a9be091f58587e3a2e38b95a7c5a72d5ad024d722152fad2c2175f",
    "N28": "321781d0bcc83f78d5a161765460962228f4f28e574ff6abef07fd686e76f1b2",
    "N29": "6f6838c74bf608be12165e62b725cbd75759e2dfc062eb2c0c5383ca6409398d",
    "N30": "6f6838c74bf608be12165e62b725cbd75759e2dfc062eb2c0c5383ca6409398d",
    "N31": "7ae14354f8ae49d8a06dcab8d4bea2b1ba7764cf98a5c753b1658f182837f642",
    "N32": "daace5f90cd68f1bea1c42da8ba4f6f89d53bef118feebe5c69903606ddf708d",
    "N33": "a39ebae081c46e01e606a64756b6d682895459a7322940d80bc04572c48b908a",
    "N34": "168bb719715d9e5af7a9ef121eaa46bda9e3bb7b4e5cd9f9d34fda3711f34f67",
    "N35": "8d0f84cc6462946294301b0907d5b7488fb0f5573a155262258aaa75879871a3",
    "N36": "c181b310ac0ad457caba3907111b453ec84cd909e792080d3a1f87f463187353",
    "N37": "9654410a3b6891b7862cc3882c49f8944afd904ebfd4e0adac4891f5bcb9bcb7",
    "N38": "d9445f9a5d461e99a58bb9a98947a69932b6b26e7c8797b052ab7cc0bf901231",
    "N39": "a802aaa1dea7d98c89ff3705b49d351ab45c00d5e6bc65648ce769ddc8547e5f",
    "N40": "fec1cf5b2546a8f17a3f671abbdae50bfed6fdd88c877d2683065e3524664e44",
}


TODAY_KEYS = [name for name in KEYS if not name.startswith("N")]
LANGS = ("fr", "en")

Look = Callable[[str], str | None]
Vec = tuple[int, ...]


# ---------------------------------------------------------------------------
# The keys, read at run time
# ---------------------------------------------------------------------------


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


@functools.cache
def _sources() -> dict[tuple[str, str], str]:
    """(context, sha256 of the source) -> source, from this checkout's en.ts."""
    path = I18N_DIR / "en.ts"
    if not path.is_file():
        pytest.fail(f"PRE: {path} not found")
    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as exc:
        pytest.fail(f"PRE: {path} does not parse: {exc}")
    found: dict[tuple[str, str], str] = {}
    for context in root.findall("context"):
        name = context.findtext("name") or ""
        for message in context.findall("message"):
            source = message.findtext("source") or ""
            found[(name, _sha256(source))] = source
    if len(found) < 300:
        pytest.fail(f"PRE: only {len(found)} messages in {path}")
    return found


@functools.cache
def _en_qm() -> QTranslator:
    """A standalone translator on this checkout's en.qm, never installed."""
    path = I18N_DIR / "en.qm"
    if not path.is_file():
        pytest.fail(f"PRE: {path} not found")
    translator = QTranslator()
    if not translator.load(str(path)):
        pytest.fail(f"PRE: {path} does not load")
    return translator


def fr(name: str) -> str | None:
    """The French source of key *name*, or None if en.ts has none."""
    return _sources().get(KEYS[name])


@functools.cache
def _ts_english() -> dict[tuple[str, str], str]:
    """(context, sha256 of the source) -> translation, from this checkout's en.ts."""
    root = ElementTree.parse(I18N_DIR / "en.ts").getroot()
    found: dict[tuple[str, str], str] = {}
    for context in root.findall("context"):
        name = context.findtext("name") or ""
        for message in context.findall("message"):
            source = message.findtext("source") or ""
            found[(name, _sha256(source))] = message.findtext("translation") or ""
    return found


def en(name: str) -> str | None:
    """The English of key *name* in en.qm, or None if empty or missing, or,
    for N1 to N40, if it is not the approved English (``EN_KEYS``)."""
    source = fr(name)
    if source is None:
        return None
    text = _en_qm().translate(KEYS[name][0], source) or None
    if text is not None and name in EN_KEYS and _sha256(text) != EN_KEYS[name]:
        return None
    return text


LOOKS: dict[str, Look] = {"fr": fr, "en": en}


def _pre_today_keys(look: Look, lang: str) -> None:
    missing = [name for name in TODAY_KEYS if look(name) is None]
    if missing:
        pytest.fail(f"PRE: today's keys not found ({lang}): {missing}")


# ---------------------------------------------------------------------------
# Building the expected texts (None anywhere gives None)
# ---------------------------------------------------------------------------


def _arg(template: str | None, *values: str | int | None) -> str | None:
    """``qarg``'s substitution of %1, %2, ... in order."""
    if template is None or any(value is None for value in values):
        return None
    for i, value in enumerate(values, start=1):
        template = template.replace(f"%{i}", str(value))
    return template


def _cat(sep: str, *parts: str | None) -> str | None:
    if any(part is None for part in parts):
        return None
    return sep.join(part for part in parts if part is not None)


def _first(text: str | None) -> str | None:
    """A window message's first paragraph (cut at a blank line)."""
    return None if text is None else text.split("\n\n")[0]


def _pick(one: bool, singular: str, plural: str) -> str:
    return singular if one else plural


# ---------------------------------------------------------------------------
# The drivers
# ---------------------------------------------------------------------------


class _NoRun:
    def exec(self) -> int:
        return 0


@dataclass
class Screens:
    window: MainWindow
    by_name: dict[str, Any]
    toasts: list[str]
    dialogs: list[tuple[str, str]]
    report: Path
    clock: list[float]
    plan: list[ReplacementPlan]

    def __getitem__(self, name: str) -> Any:
        return self.by_name[name]


def _build(
    qtbot: QtBot,
    gui_config: dict[str, Any],
    qapp: QCoreApplication,
    lang: str,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Screens:
    """The main window with its 7 screens, built after the language is set."""
    from gdpr_pseudonymizer.gui.screens.batch import BatchScreen
    from gdpr_pseudonymizer.gui.screens.database import DatabaseScreen
    from gdpr_pseudonymizer.gui.screens.home import HomeScreen
    from gdpr_pseudonymizer.gui.screens.processing import ProcessingScreen
    from gdpr_pseudonymizer.gui.screens.results import ResultsScreen
    from gdpr_pseudonymizer.gui.screens.settings import SettingsScreen
    from gdpr_pseudonymizer.gui.screens.validation import ValidationScreen

    _pre_same_checkout()
    if not switch_language(qapp, lang):
        pytest.fail(f"PRE: switch_language(qapp, {lang!r}) returned False")

    toasts: list[str] = []
    dialogs: list[tuple[str, str]] = []

    def toast(cls: Any, message: str, *args: Any, **kwargs: Any) -> None:
        toasts.append(message)

    def dialog(cls: Any, title: str, message: str, *args: Any, **kwargs: Any) -> Any:
        dialogs.append((title, message))
        return _NoRun()

    monkeypatch.setattr(Toast, "show_message", classmethod(toast))
    monkeypatch.setattr(ConfirmDialog, "destructive", classmethod(dialog))
    monkeypatch.setattr(ConfirmDialog, "proceeding", classmethod(dialog))

    report = tmp_path / "b.txt"
    monkeypatch.setattr(
        batch_module.QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *args, **kwargs: (str(report), "")),
    )
    clock = [1000.0]
    monkeypatch.setattr(
        batch_module, "time", types.SimpleNamespace(time=lambda: clock[0])
    )
    plan: list[ReplacementPlan] = []
    monkeypatch.setattr(
        saved_own_words, "plan_replacement", lambda entities, ids: plan[0]
    )

    window = MainWindow(config=gui_config)
    qtbot.addWidget(window)
    by_name: dict[str, Any] = {
        "home": HomeScreen(window),
        "settings": SettingsScreen(window),
        "processing": ProcessingScreen(window),
        "validation": ValidationScreen(window),
        "results": ResultsScreen(window),
        "batch": BatchScreen(window),
        "database": DatabaseScreen(window),
    }
    for name, screen in by_name.items():
        window.add_screen(name, screen)
    window.navigate_to("home")
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    return Screens(window, by_name, toasts, dialogs, report, clock, plan)


def _after_dot(text: str) -> str:
    """A results label without its coloured dot."""
    return text.split("</span> ", 1)[-1]


def _labels(s: Screens) -> str:
    rs = s["results"]
    return "\n".join(
        _after_dot(label.text())
        for label in (rs._person_label, rs._location_label, rs._org_label)
    )


def _show_results(s: Screens, p: int, loc: int, o: int, new: int, reused: int) -> Any:
    result = GUIProcessingResult(
        success=True,
        input_file="a",
        output_file="b",
        entities_detected=p + loc + o,
        entities_new=new,
        entities_reused=reused,
        processing_time_seconds=1.5,
        pseudonymized_content="x",
        entity_type_counts={"PERSON": p, "LOCATION": loc, "ORG": o},
        entity_mappings=[],
    )
    rs = s["results"]
    rs.show_results(result, "x", [], "a.txt", str(s.report.parent / "a.txt"))
    return rs


def drive_d1(s: Screens, p: int, loc: int, o: int) -> str:
    _show_results(s, p, loc, o, 2, 2)
    return _labels(s)


def drive_d2(s: Screens, new: int, reused: int) -> str:
    return str(_show_results(s, 2, 2, 2, new, reused)._stats_label.text())


def drive_d3(s: Screens, p: int, loc: int, o: int) -> str:
    ps = s["processing"]
    result = DetectionResult(
        document_text="a",
        detected_entities=[
            DetectedEntity(text="a", entity_type="PERSON", start_pos=0, end_pos=1)
        ],
        pseudonym_previews={},
        entity_type_counts={"PERSON": p, "LOCATION": loc, "ORG": o},
        db_path=str(s.report.parent / "x.db"),
        passphrase="x",
        theme="neutral",
        input_file="a.txt",
        detection_time_seconds=1.0,
    )
    ps._on_finished(result)
    return str(ps._summary_label.text())


def _bulk(s: Screens, action: str, n: int) -> str:
    vs = s["validation"]
    vs._validation_state = MagicMock()
    vs._finalizing = False
    s.toasts.clear()
    vs._handle_bulk_action(action, [f"e{i}" for i in range(n)])
    return s.toasts[-1] if s.toasts else ""


def drive_d4(s: Screens, n: int) -> str:
    return _bulk(s, "accept", n)


def drive_d5(s: Screens, n: int) -> str:
    return _bulk(s, "reject", n)


def drive_d6(s: Screens, total: int, acc: int, rej: int, mod: int) -> str:
    vs = s["validation"]
    state = MagicMock()
    state.get_summary.return_value = {
        "total": total,
        "accepted": acc,
        "rejected": rej,
        "modified": mod,
        "added": 0,
    }
    vs._validation_state = state
    vs._update_status_label()
    return str(vs._status_label.text())


def drive_d7(s: Screens, acc: int, rej: int, add: int, mod: int) -> str:
    vs = s["validation"]
    state = MagicMock()
    state.expand_validated_entities.return_value = []
    state.get_summary.return_value = {
        "total": 9,
        "accepted": acc,
        "rejected": rej,
        "modified": mod,
        "added": add,
    }
    vs._validation_state = state
    vs._batch_mode = False
    vs._confirm_names_left_in_clear = lambda sent: True
    s.dialogs.clear()
    vs._on_finalize()
    return s.dialogs[-1][1] if s.dialogs else ""


def drive_d8(s: Screens, n: int) -> str:
    ds = s["database"]
    ds._on_entities_loaded(
        ListEntitiesResult(
            entities=[], db_created_str="A", entity_count=n, last_op_str="B"
        )
    )
    return str(ds._info_label.text())


def _entity(entity_id: str) -> MagicMock:
    entity = MagicMock()
    entity.id = entity_id
    entity.entity_type = "PERSON"
    entity.full_name = f"n{entity_id}"
    entity.pseudonym_full = f"p{entity_id}"
    entity.first_seen_timestamp = None
    return entity


def drive_d9(s: Screens, total: int, selected: int) -> str:
    ds = s["database"]
    ds._entities = [_entity(f"e{i}") for i in range(total)]
    ds._populate_entity_table()
    ds._selected_ids = {f"s{i}" for i in range(selected)}
    ds._update_status()
    return str(ds._status_label.text())


def _delete(s: Screens, n: int) -> tuple[str, str]:
    ds = s["database"]
    ds._current_worker = None
    ds._entities = [_entity(f"e{i}") for i in range(n)]
    ds._selected_ids = {f"e{i}" for i in range(n)}
    s.dialogs.clear()
    ds._delete_selected()
    return s.dialogs[-1] if s.dialogs else ("", "")


def drive_d10(s: Screens, n: int) -> str:
    return _delete(s, n)[0]


def drive_d14(s: Screens, n: int) -> str:
    return _delete(s, n)[1].split("\n\n")[0]


def _replace(s: Screens, leaking: int, others: int) -> list[str]:
    """The replace window's message, cut at its blank lines."""
    ds = s["database"]
    ds._current_worker = None
    ds._entities = [_entity(f"e{i}") for i in range(leaking)] + [
        _entity(f"o{i}") for i in range(others)
    ]
    ds._ticked_own_words = lambda: ["e0"]
    s.plan[:] = [
        ReplacementPlan(
            leaking=[
                OwnWordRow(entity_id=f"e{i}", entity_type="PERSON", word="w")
                for i in range(leaking)
            ],
            others=[f"o{i}" for i in range(others)],
        )
    ]
    s.dialogs.clear()
    ds._replace_selected()
    return (s.dialogs[-1][1] if s.dialogs else "").split("\n\n")


def drive_d15(s: Screens, leaking: int, others: int) -> str:
    return _replace(s, leaking, others)[0]


def drive_d16(s: Screens, leaking: int, others: int) -> str:
    # [D15's sentence, its list, (D16's sentence, its list,) the closing text]
    return "\n\n".join(_replace(s, leaking, others)[2:-2])


def _progress(s: Screens, elapsed: float) -> str:
    bs = s["batch"]
    bs._files = ["a", "b"]
    bs._doc_table.setRowCount(2)
    bs._docs_completed = 0
    bs._batch_start_time = 1000.0
    bs._cumulative_validation_time = 0.0
    bs._worker = None
    s.clock[0] = 1000.0 + elapsed
    bs._on_progress(50, "DOC_DONE:0")
    return str(bs._eta_label.text())


def drive_d11(s: Screens, n: int) -> str:
    return _progress(s, n + 0.5)  # one document left: n seconds


def drive_d12(s: Screens, n: int) -> str:
    return _progress(s, 60 * n + 30)  # one document left: n minutes


DOCS = ("a.txt", "b.txt")


def _report(s: Screens, counts: Sequence[int]) -> list[str]:
    """The batch report's line for each document (a.txt, b.txt)."""
    bs = s["batch"]
    names = DOCS[: len(counts)]
    bs._batch_result = BatchResult(
        total_files=len(counts),
        successful_files=len(counts),
        total_entities=sum(counts),
        per_document_results=[
            DocumentResult(
                index=i,
                filename=name,
                success=True,
                entities_detected=n,
                processing_time=1.5,
            )
            for i, (name, n) in enumerate(zip(names, counts, strict=True))
        ],
    )
    if s.report.exists():
        s.report.unlink()
    bs._export_report()
    if not s.report.exists():
        return ["" for _ in names]
    lines = s.report.read_text(encoding="utf-8").splitlines()
    return [
        next((line for line in lines if line.startswith(f"  {name}")), "")
        for name in names
    ]


def drive_d13(s: Screens, n: int) -> str:
    return _report(s, [n])[0]


def drive_d13r(s: Screens, a: int, b: int) -> str:
    """D13 in a report of two documents: each line follows its own count,
    not the report's total (QA TEST-191-01)."""
    return "\n".join(_report(s, [a, b]))


def drive_d9f(s: Screens, shown: int, hidden: int, selected: int) -> str:
    """D9 with the search filter on: ``shown`` rows match it and ``hidden``
    rows do not, so the count is the rows shown, not the rows loaded (QA
    TEST-191-01)."""
    ds = s["database"]
    ds._entities = [_entity(f"e{i}") for i in range(shown)] + [
        _entity(f"o{i}") for i in range(hidden)
    ]
    ds._populate_entity_table()
    ds._search_field.setText("e")
    ds._apply_filters()
    rows = ds._entity_table.rowCount()
    if rows != shown:
        pytest.fail(f"PRE: the filter shows {rows} rows, not {shown}")
    ds._selected_ids = {f"s{i}" for i in range(selected)}
    ds._update_status()
    text = str(ds._status_label.text())
    ds._search_field.setText("")
    return text


# ---------------------------------------------------------------------------
# The rows: today's text and the fixed text
# ---------------------------------------------------------------------------


def today_d1(v: Vec, look: Look) -> str | None:
    return _cat(
        "\n",
        _cat(" ", str(v[0]), look("d1_person")),
        _cat(" ", str(v[1]), look("d1_location")),
        _cat(" ", str(v[2]), look("d1_org")),
    )


def fixed_d1(v: Vec, look: Look) -> str | None:
    return _cat(
        "\n",
        _cat(" ", str(v[0]), look(_pick(v[0] == 1, "N1", "d1_person"))),
        _cat(" ", str(v[1]), look(_pick(v[1] == 1, "N2", "d1_location"))),
        _cat(" ", str(v[2]), look(_pick(v[2] == 1, "N3", "d1_org"))),
    )


def today_d2(v: Vec, look: Look) -> str | None:
    return _arg(look("d2"), v[0], v[1], "1.5")


def fixed_d2(v: Vec, look: Look) -> str | None:
    new, reused = v[0] == 1, v[1] == 1
    key = "N4" if new and reused else "N5" if new else "N6" if reused else "d2"
    return _arg(look(key), v[0], v[1], "1.5")


def today_d3(v: Vec, look: Look) -> str | None:
    return _arg(look("d3"), *v)


def fixed_d3(v: Vec, look: Look) -> str | None:
    return _arg(
        look("N13"),
        _arg(look(_pick(v[0] == 1, "N7", "N8")), v[0]),
        _arg(look(_pick(v[1] == 1, "N9", "N10")), v[1]),
        _arg(look(_pick(v[2] == 1, "N11", "N12")), v[2]),
    )


def today_d4(v: Vec, look: Look) -> str | None:
    return _arg(look("d4"), v[0])


def fixed_d4(v: Vec, look: Look) -> str | None:
    return _arg(look(_pick(v[0] == 1, "N14", "d4")), v[0])


def today_d5(v: Vec, look: Look) -> str | None:
    return _arg(look("d5"), v[0])


def fixed_d5(v: Vec, look: Look) -> str | None:
    return _arg(look(_pick(v[0] == 1, "N15", "d5")), v[0])


def today_d6(v: Vec, look: Look) -> str | None:
    total, acc, rej, mod = v
    return _arg(look("d6"), acc + rej + mod, total, acc, rej, mod)


def fixed_d6(v: Vec, look: Look) -> str | None:
    total, acc, rej, mod = v
    return _arg(
        look("N24"),
        _arg(look(_pick(total == 1, "N16", "N17")), acc + rej + mod, total),
        _arg(look(_pick(acc == 1, "N18", "N19")), acc),
        _arg(look(_pick(rej == 1, "N20", "N21")), rej),
        _arg(look(_pick(mod == 1, "N22", "N23")), mod),
    )


def today_d7(v: Vec, look: Look) -> str | None:
    return _arg(look("d7"), *v)


def fixed_d7(v: Vec, look: Look) -> str | None:
    acc, mod = v[0] == 1, v[3] == 1
    key = "N25" if acc and mod else "N26" if acc else "N27" if mod else "d7"
    return _arg(look(key), *v)


def today_d8(v: Vec, look: Look) -> str | None:
    return _arg(look("d8"), "A", v[0], "B")


def fixed_d8(v: Vec, look: Look) -> str | None:
    return _arg(look(_pick(v[0] == 1, "N28", "d8")), "A", v[0], "B")


def today_d9(v: Vec, look: Look) -> str | None:
    return _arg(look("d9"), *v)


def fixed_d9(v: Vec, look: Look) -> str | None:
    total, selected = v[0] == 1, v[1] == 1
    key = (
        "N29" if total and selected else "N30" if total else "N31" if selected else "d9"
    )
    return _arg(look(key), *v)


def today_d10(v: Vec, look: Look) -> str | None:
    return _arg(look("d10"), v[0])


def fixed_d10(v: Vec, look: Look) -> str | None:
    return _arg(look(_pick(v[0] == 1, "N32", "d10")), v[0])


def today_d11(v: Vec, look: Look) -> str | None:
    return _arg(look("eta"), _arg(look("eta_seconds"), v[0]))


def fixed_d11(v: Vec, look: Look) -> str | None:
    return _arg(look("N38"), v[0]) if v[0] == 1 else today_d11(v, look)


def today_d12(v: Vec, look: Look) -> str | None:
    return _arg(look("eta"), _arg(look("eta_minutes"), v[0]))


def fixed_d12(v: Vec, look: Look) -> str | None:
    return _arg(look("N39"), v[0]) if v[0] == 1 else today_d12(v, look)


def today_d13(v: Vec, look: Look) -> str | None:
    return _arg(look("d13"), "a.txt", "OK", v[0], "1.5")


def fixed_d13(v: Vec, look: Look) -> str | None:
    return _arg(look(_pick(v[0] == 1, "N40", "d13")), "a.txt", "OK", v[0], "1.5")


def today_d14(v: Vec, look: Look) -> str | None:
    return _first(look("d14"))


def fixed_d14(v: Vec, look: Look) -> str | None:
    return _first(look(_pick(v[0] == 1, "N33", "d14")))


def today_d15(v: Vec, look: Look) -> str | None:
    return _first(look("d15"))


def fixed_d15(v: Vec, look: Look) -> str | None:
    return _first(look(_pick(v[0] == 1, "N34", "d15")))


def today_d16(v: Vec, look: Look) -> str | None:
    return "" if v[1] == 0 else _first(look("d16"))


def fixed_d16(v: Vec, look: Look) -> str | None:
    if v[1] == 0:
        return ""  # no second sentence
    one_leaking, one_other = v[0] == 1, v[1] == 1
    key = (
        "N35"
        if one_other and one_leaking
        else "N36" if one_other else "N37" if one_leaking else "d16"
    )
    return _first(look(key))


def today_d9f(v: Vec, look: Look) -> str | None:
    return today_d9((v[0], v[2]), look)  # (shown, selected)


def fixed_d9f(v: Vec, look: Look) -> str | None:
    return fixed_d9((v[0], v[2]), look)


def today_d13r(v: Vec, look: Look) -> str | None:
    return _cat(
        "\n",
        *(
            _arg(look("d13"), name, "OK", n, "1.5")
            for name, n in zip(DOCS, v, strict=True)
        ),
    )


def fixed_d13r(v: Vec, look: Look) -> str | None:
    return _cat(
        "\n",
        *(
            _arg(look(_pick(n == 1, "N40", "d13")), name, "OK", n, "1.5")
            for name, n in zip(DOCS, v, strict=True)
        ),
    )


V3 = (0, 1, 2)
V12 = (1, 2)  # 0 cannot occur


@dataclass(frozen=True)
class Row:
    name: str
    axes: Sequence[Sequence[int]]
    drive: Callable[..., str]
    today: Callable[[Vec, Look], str | None]
    fixed: Callable[[Vec, Look], str | None]

    def vectors(self, with_one: bool) -> list[Vec]:
        return [vec for vec in itertools.product(*self.axes) if (1 in vec) == with_one]


ROWS = [
    Row("D1", [V3, V3, V3], drive_d1, today_d1, fixed_d1),
    Row("D2", [V3, V3], drive_d2, today_d2, fixed_d2),
    Row("D3", [V3, V3, V3], drive_d3, today_d3, fixed_d3),
    Row("D4", [V3], drive_d4, today_d4, fixed_d4),
    Row("D5", [V3], drive_d5, today_d5, fixed_d5),
    Row("D6", [V3, V3, V3, V3], drive_d6, today_d6, fixed_d6),
    Row("D7", [V3, V3, V3, V3], drive_d7, today_d7, fixed_d7),
    Row("D8", [V3], drive_d8, today_d8, fixed_d8),
    Row("D9", [V3, V3], drive_d9, today_d9, fixed_d9),
    Row("D10", [V12], drive_d10, today_d10, fixed_d10),
    Row("D11", [V3], drive_d11, today_d11, fixed_d11),
    Row("D12", [V12], drive_d12, today_d12, fixed_d12),
    Row("D13", [V3], drive_d13, today_d13, fixed_d13),
    Row("D14", [V12], drive_d14, today_d14, fixed_d14),
    Row("D15", [V12, V3], drive_d15, today_d15, fixed_d15),
    Row("D16", [V12, V3], drive_d16, today_d16, fixed_d16),
    # QA TEST-191-01: counts that differ from the count next to them
    Row("D9f", [V3, V12, V3], drive_d9f, today_d9f, fixed_d9f),
    Row("D13r", [V3, V3], drive_d13r, today_d13r, fixed_d13r),
]


@pytest.fixture(autouse=True)
def _restore_french(qapp: QCoreApplication) -> Iterator[None]:
    """Restore French (the source language) after each test."""
    yield
    switch_language(qapp, "fr")


def _differing(
    row: Row, lang: str, s: Screens, with_one: bool
) -> tuple[list[Vec], int]:
    look = LOOKS[lang]
    vectors = row.vectors(with_one)
    if not vectors:
        pytest.fail(f"PRE: {row.name} has no vector (with a 1: {with_one})")
    expected_of = row.fixed if with_one else row.today
    differing = []
    for vec in vectors:
        shown = row.drive(s, *vec)  # every vector runs the screen code
        expected = expected_of(vec, look)
        if expected is None or shown != expected:
            differing.append(vec)
    return differing, len(vectors)


S_CASES = [
    pytest.param(row, lang, id=f"S{i}-{row.name}-{lang}")
    for i, row in enumerate(ROWS, start=1)
    for lang in LANGS
]
C_CASES = [
    pytest.param(row, lang, id=f"C{i}-{row.name}-{lang}")
    for i, row in enumerate(ROWS, start=1)
    for lang in LANGS
]


@pytest.mark.parametrize(("row", "lang"), S_CASES)
def test_count_of_one_reads_the_singular(
    row: Row,
    lang: str,
    qtbot: QtBot,
    qapp: QCoreApplication,
    gui_config: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """S1 to S16 (AC2): every vector holding a 1 shows the fixed text."""
    s = _build(qtbot, gui_config, qapp, lang, monkeypatch, tmp_path)
    _pre_today_keys(LOOKS[lang], lang)
    differing, total = _differing(row, lang, s, with_one=True)
    assert not differing, (
        f"{row.name} ({lang}): {len(differing)} of {total} vectors with a 1 "
        f"differ: {differing}"
    )


@pytest.mark.parametrize(("row", "lang"), C_CASES)
def test_other_counts_read_as_today(
    row: Row,
    lang: str,
    qtbot: QtBot,
    qapp: QCoreApplication,
    gui_config: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """C1 to C16 (AC3): every vector without a 1 shows today's text."""
    s = _build(qtbot, gui_config, qapp, lang, monkeypatch, tmp_path)
    _pre_today_keys(LOOKS[lang], lang)
    differing, total = _differing(row, lang, s, with_one=False)
    assert not differing, (
        f"{row.name} ({lang}): {len(differing)} of {total} vectors without a 1 "
        f"differ: {differing}"
    )


@pytest.mark.parametrize("lang", LANGS, ids=[f"R0-{lang}" for lang in LANGS])
def test_retranslate_reads_today_at_zero(
    lang: str,
    qtbot: QtBot,
    qapp: QCoreApplication,
    gui_config: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """R0 (AC3): after retranslateUi() the three labels read today's 0."""
    s = _build(qtbot, gui_config, qapp, lang, monkeypatch, tmp_path)
    look = LOOKS[lang]
    _pre_today_keys(look, lang)
    s["results"].retranslateUi()
    assert _labels(s) == today_d1((0, 0, 0), look), f"R0 ({lang}) differs"


def test_shipped_english_is_the_approved_english(qapp: QCoreApplication) -> None:
    """E1 (Codex review 1, P3): for N1 to N40, the English of en.ts and of the
    shipped en.qm is the approved English, by its sha256 (``EN_KEYS``)."""
    _pre_same_checkout()
    if set(EN_KEYS) != {f"N{i}" for i in range(1, 41)}:
        pytest.fail("PRE: EN_KEYS does not name N1 to N40")
    differing = []
    for name, digest in EN_KEYS.items():
        source = fr(name)
        if source is None:
            differing.append(f"{name} (no source)")
            continue
        in_ts = _ts_english().get(KEYS[name], "")
        in_qm = _en_qm().translate(KEYS[name][0], source)
        if _sha256(in_ts) != digest:
            differing.append(f"{name} (en.ts)")
        if _sha256(in_qm) != digest:
            differing.append(f"{name} (en.qm)")
    assert not differing, f"English not the approved text: {differing}"
