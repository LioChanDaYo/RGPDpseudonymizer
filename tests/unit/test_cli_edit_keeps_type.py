"""A correction after a type change keeps the type (Story 20.3).

In the command-line review, [E] on a name retyped with [T] keeps the type
chosen with [T]; [E] typing the name as detected undoes a correction made
with [E]: the place sends its detected entity again (text, span and source),
with the type a [T] gave it, if any. Each key undoes only its own change.

Written by the BMAD dev agent (Claude), before the fix. Four classes:
- ``TestEditAfterType``: [E] after [T], through ``_review_entities_by_type``
  with a real ``ReviewScreen`` on a capture console; the pseudonym assigner
  returns ``<TYPE>:<text>``, so a row shows which entity a pseudonym was
  drawn for (as Story 20.2's ``test_cli_p_screen_shows_change.py``);
- ``TestUndo``: [E] with the name as detected, the same way;
- ``TestControls``: every other path decides as today (controls);
- ``TestProcessRun``: a real ``gdpr-pseudo process`` (or ``batch --workers
  1``) through ``CliRunner``, seeded; the written text is compared with a
  text built from the pseudonyms read on the screens, never a fixed
  pseudonym.

Each place is compared with what its review sends
(``ValidationSession._sent_entity``): after an undo the review holds the
detected entity itself as its change, which every reader treats as no change.

Preconditions call ``pytest.fail("PRE: ...")``, never ``assert``, so a broken
harness fails loudly; the first ``assert`` is a compared value. Every assert
compares the whole value. Invented names only (Story 10.3a's rule). No child
process, no Qt, no spaCy model.
"""

from __future__ import annotations

import dataclasses
import io
import random
import re
import secrets
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any, cast
from unittest.mock import PropertyMock, patch

import pytest
import readchar
from rich.console import Console, ConsoleDimensions
from rich.prompt import Confirm, Prompt
from typer.testing import CliRunner

from gdpr_pseudonymizer.cli.main import app
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.validation import workflow as workflow_module
from gdpr_pseudonymizer.validation.models import ValidationSession
from gdpr_pseudonymizer.validation.ui import ReviewScreen
from gdpr_pseudonymizer.validation.workflow import (
    ADD_MISSED_NAME_QUESTION,
    ValidationWorkflow,
)

PASSPHRASE = "zorbalia_pass_A_123!"
ENV = {"GDPR_PSEUDO_PASSPHRASE": PASSPHRASE}
PERSON = "PERSON"
LOCATION = "LOCATION"
ORG = "ORG"
SPACY = "spacy"
CORRECTED = "corrected"

ZQ = "Zorbal Quentrix"
ZQT = "Zorbal Quentrix Talbe"
VM = "Vorlan Mestrix"
QD = "Quilla Dorn"
MZ = "Mézor"
MZT = "Mézor Talbe"
MEZOR = "MEZOR"
QT = "Quentrix Talbe"
TITLED = "Mme Zorbal Quentrix"
# QA TEST-203-01: a first correction found nowhere in EF
ZT = "Zorbal Talbe"

TWO = "Zorbal Quentrix et Vorlan Mestrix ont signé."
EF = "Zorbal Quentrix Talbe et Vorlan Mestrix ont signé."
PART = "MEZOR a signé. Mézor Talbe valide."
PART2 = "Mézor Talbe a signé. MEZOR valide."
BACK = "MEZOR a signé. Mézor Talbe valide. Zorbal Quentrix aussi."

N2 = [ZQ, VM]
# Codex review 1, P3: both names detected as places
N2_LOCATION = [(ZQ, LOCATION), (VM, LOCATION)]
# A name found: its text, or its text with its type
Names = Sequence[str | tuple[str, str]]
J = [MEZOR, MZ]
J3 = [MEZOR, MZ, ZQ]

# The actions ``get_user_action`` returns (``validation/ui.py``)
CONFIRM = "confirm"
REJECT = "reject"
EDIT = "modify"
RETYPE = "change_type"
PREVIOUS = "previous"
CUSTOM = "change_pseudonym"
ACCEPT_ALL = "batch_accept"
REJECT_ALL = "batch_reject"

LABELS = (
    "Entity:",
    "Changed from:",
    "Also appears as:",
    "Type:",
    "→ Pseudonym:",
    "Other change:",
    "Written instead:",
)
PSEUDONYM_ROW = "→ Pseudonym:"
PANEL_ROWS = (
    "✓ Confirmed:",
    "✗ Rejected:",
    "✏️ Modified:",
    "➕ Added:",
    "🔄 Custom Pseudonyms:",
    "Total entities to process:",
)

ENTER = "\r"
SPACE = " "
MAX_EXTRA_KEYS = 20
# The seed of the pseudonym library's draws in the process runs (Story 20.2)
SEED = 202
# Every console of a command run reads this size, so no row of the screen
# wraps: a real draw can be long
_WIDE = ConsoleDimensions(400, 100)
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_SCREEN = re.compile(r"(Entity \d+/\d+ \(\w+\).*?)Choose action:", re.S)
# An « Other change » row, whatever its type: its pseudonym
_OTHER_ROW = re.compile(r"Other change: .+, pseudonym (?P<pseudonym>.+)")


# ---------------------------------------------------------------------------
# Helpers (Story 20.2's harness, test_cli_p_screen_shows_change.py:167-290)
# ---------------------------------------------------------------------------


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


def _rows(screen: str) -> list[str]:
    """The labelled rows of one screen, each stripped, with every run of two
    or more spaces made one. « Confidence: » is left out."""
    return [
        re.sub(r"\s{2,}", " ", line.strip())
        for line in screen.splitlines()
        if line.strip().startswith(LABELS)
    ]


def _session(text: str, names: Names) -> ValidationSession:
    """A session holding, in the order of the text, one entity per occurrence
    of each name: a PERSON, or of the type given beside the name."""
    session = ValidationSession(document_path="a.txt", document_text=text)
    found = []
    for item in names:
        name, kind = (item, PERSON) if isinstance(item, str) else item
        start = text.find(name)
        while start != -1:
            found.append(
                DetectedEntity(
                    text=name,
                    entity_type=kind,
                    start_pos=start,
                    end_pos=start + len(name),
                    confidence=0.9,
                    source=SPACY,
                )
            )
            start = text.find(name, start + 1)
    for entity in sorted(found, key=lambda e: e.start_pos):
        session.add_entity(entity)
    return session


def _assigner(entity: DetectedEntity) -> str:
    return f"{entity.entity_type}:{entity.text}"


@dataclasses.dataclass(frozen=True)
class Case:
    """A review: the text, the names found (PERSON, or of the type
    given beside the name), the actions, the texts
    typed and the number of screens shown (the same today and after the
    fix). The cases keep the names of the SM's probe (``sm203u.py``)."""

    text: str
    names: Names
    actions: Sequence[str]
    typed: Sequence[str]
    screens: int


CASES = {
    # [E] after [T]
    "tPE": Case(TWO, N2, [RETYPE, PREVIOUS, EDIT, CONFIRM], [LOCATION, ZQT], 4),
    "tPEP": Case(
        TWO,
        N2,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [LOCATION, ZQT],
        6,
    ),
    "efTPE": Case(EF, N2, [RETYPE, PREVIOUS, EDIT, CONFIRM], [LOCATION, ZQT], 4),
    "efTPEP": Case(
        EF,
        N2,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [LOCATION, ZQT],
        6,
    ),
    "joinTPE": Case(
        BACK, J3, [RETYPE, PREVIOUS, EDIT, CONFIRM, CONFIRM], [LOCATION, MZT], 5
    ),
    "joinTPEP": Case(
        BACK,
        J3,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM, CONFIRM],
        [LOCATION, MZT],
        7,
    ),
    "joinTPEA": Case(
        BACK, J3, [RETYPE, PREVIOUS, EDIT, ACCEPT_ALL], [LOCATION, MZT], 4
    ),
    "joinTPER": Case(
        BACK, J3, [RETYPE, PREVIOUS, EDIT, REJECT_ALL], [LOCATION, MZT], 4
    ),
    "tPRPE": Case(
        TWO,
        N2,
        [RETYPE, PREVIOUS, REJECT, PREVIOUS, EDIT, CONFIRM],
        [LOCATION, ZQT],
        6,
    ),
    "tPEA": Case(TWO, N2, [RETYPE, PREVIOUS, EDIT, ACCEPT_ALL], [LOCATION, ZQT], 4),
    # QA TEST-203-01: a second [E] after [T] (QA's tPEPE and ePtPEP)
    "tPEPE": Case(
        EF,
        N2,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [LOCATION, ZQT, ZQT],
        8,
    ),
    "ePtPEP": Case(
        EF,
        N2,
        [EDIT, PREVIOUS, RETYPE, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [ZT, LOCATION, ZQT],
        8,
    ),
    # Codex review 1, P3: a type other than LOCATION (ORG), and LOCATION to
    # PERSON on names detected as places
    "efTOrgPE": Case(EF, N2, [RETYPE, PREVIOUS, EDIT, CONFIRM], [ORG, ZQT], 4),
    "efTOrgPEP": Case(
        EF, N2, [RETYPE, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM], [ORG, ZQT], 6
    ),
    "locTPE": Case(
        EF, N2_LOCATION, [RETYPE, PREVIOUS, EDIT, CONFIRM], [PERSON, ZQT], 4
    ),
    "tOrgPePe": Case(
        EF,
        N2,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, EDIT, CONFIRM],
        [ORG, ZQT, ZQ],
        6,
    ),
    "tOrgPePeP": Case(
        EF,
        N2,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [ORG, ZQT, ZQ],
        8,
    ),
    "locTPePe": Case(
        EF,
        N2_LOCATION,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, EDIT, CONFIRM],
        [PERSON, ZQT, ZQ],
        6,
    ),
    # [E] with the name as detected
    "ePe": Case(EF, N2, [EDIT, PREVIOUS, EDIT, CONFIRM], [ZQT, ZQ], 4),
    "ePeP": Case(
        EF, N2, [EDIT, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM], [ZQT, ZQ], 6
    ),
    "twoEPE": Case(TWO, N2, [EDIT, PREVIOUS, EDIT, CONFIRM], [ZQT, ZQ], 4),
    "ePcPe": Case(
        EF, N2, [EDIT, PREVIOUS, CUSTOM, PREVIOUS, EDIT, CONFIRM], [ZQT, QD, ZQ], 6
    ),
    "ePcPeP": Case(
        EF,
        N2,
        [EDIT, PREVIOUS, CUSTOM, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [ZQT, QD, ZQ],
        8,
    ),
    "cPePe": Case(
        EF, N2, [CUSTOM, PREVIOUS, EDIT, PREVIOUS, EDIT, CONFIRM], [QD, ZQT, ZQ], 6
    ),
    "tPePe": Case(
        EF,
        N2,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, EDIT, CONFIRM],
        [LOCATION, ZQT, ZQ],
        6,
    ),
    "tPePeP": Case(
        EF,
        N2,
        [RETYPE, PREVIOUS, EDIT, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [LOCATION, ZQT, ZQ],
        8,
    ),
    "ePtPe": Case(
        EF,
        N2,
        [EDIT, PREVIOUS, RETYPE, PREVIOUS, EDIT, CONFIRM],
        [ZQT, LOCATION, ZQ],
        6,
    ),
    "ePtPeP": Case(
        EF,
        N2,
        [EDIT, PREVIOUS, RETYPE, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM],
        [ZQT, LOCATION, ZQ],
        8,
    ),
    "ePRPe": Case(
        EF, N2, [EDIT, PREVIOUS, REJECT, PREVIOUS, EDIT, CONFIRM], [ZQT, ZQ], 6
    ),
    "ePeA": Case(EF, N2, [EDIT, PREVIOUS, EDIT, ACCEPT_ALL], [ZQT, ZQ], 4),
    "ePeR": Case(EF, N2, [EDIT, PREVIOUS, EDIT, REJECT_ALL], [ZQT, ZQ], 4),
    "partPe": Case(PART, J, [EDIT, PREVIOUS, EDIT, CONFIRM], [MZT, MEZOR], 4),
    "partPeP": Case(
        PART, J, [EDIT, PREVIOUS, EDIT, PREVIOUS, CONFIRM, CONFIRM], [MZT, MEZOR], 6
    ),
    "part2Pe": Case(PART2, J, [EDIT, PREVIOUS, EDIT, CONFIRM], [MZT, MZ], 4),
    "backPe": Case(
        BACK, J3, [EDIT, EDIT, PREVIOUS, EDIT, CONFIRM], [MZT, VM, MEZOR], 5
    ),
    # Controls
    "tOnlyE": Case(TWO, N2, [RETYPE, PREVIOUS, EDIT, CONFIRM], [LOCATION, ZQ], 4),
    "eFirst": Case(TWO, N2, [EDIT, CONFIRM], [ZQ], 2),
    "eEmptyP": Case(EF, N2, [EDIT, PREVIOUS, EDIT, CONFIRM], [ZQT, ""], 4),
    "tPtBack": Case(
        TWO,
        N2,
        [RETYPE, PREVIOUS, RETYPE, PREVIOUS, CONFIRM, CONFIRM],
        [LOCATION, PERSON],
        6,
    ),
    "partPvariant": Case(PART, J, [EDIT, PREVIOUS, EDIT, CONFIRM], [MZT, MZ], 4),
    "efEdit": Case(EF, N2, [EDIT, CONFIRM], [ZQT], 2),
    "efEditRevisit": Case(EF, N2, [EDIT, PREVIOUS, CONFIRM, CONFIRM], [ZQT], 4),
    "twoEditTypeRevisit": Case(
        TWO,
        N2,
        [EDIT, PREVIOUS, RETYPE, PREVIOUS, CONFIRM, CONFIRM],
        [ZQT, LOCATION],
        6,
    ),
    "efEditTypeRevisit": Case(
        EF,
        N2,
        [EDIT, PREVIOUS, RETYPE, PREVIOUS, CONFIRM, CONFIRM],
        [ZQT, LOCATION],
        6,
    ),
    "twoTypeRevisit": Case(
        TWO, N2, [RETYPE, PREVIOUS, CONFIRM, CONFIRM], [LOCATION], 4
    ),
    "twoType": Case(TWO, N2, [RETYPE, CONFIRM], [LOCATION], 2),
    "twoCustomRevisit": Case(TWO, N2, [CUSTOM, PREVIOUS, CONFIRM, CONFIRM], [QD], 4),
    "partPSpace": Case(PART, J, [EDIT, PREVIOUS, CONFIRM, CONFIRM], [MZT], 4),
    "part2PSpace": Case(PART2, J, [EDIT, PREVIOUS, CONFIRM, CONFIRM], [MZT], 4),
    "twoPlain": Case(TWO, N2, [CONFIRM, CONFIRM], [], 2),
    "efPlain": Case(EF, N2, [CONFIRM, CONFIRM], [], 2),
    # The PO's two controls (2026-12-11), measured by the dev (Task 0.3)
    "titleEcP": Case(
        TWO,
        N2,
        [EDIT, PREVIOUS, CUSTOM, PREVIOUS, CONFIRM, CONFIRM],
        [TITLED, QD],
        6,
    ),
    "cPe": Case(TWO, N2, [CUSTOM, PREVIOUS, EDIT, CONFIRM], [QD, ZQ], 4),
}


def _review(name: str) -> tuple[list[list[str]], ValidationSession]:
    """Run ``_review_entities_by_type`` on the case named; the rows of each
    screen shown (each ``display_entity`` call), and the session."""
    case = CASES[name]
    session = _session(case.text, case.names)
    workflow = ValidationWorkflow()
    console = Console(file=io.StringIO(), width=400, color_system=None)
    workflow.review_screen = ReviewScreen(console=console)
    original = workflow.review_screen.display_entity
    shown: list[str] = []

    def record(*args: Any, **kwargs: Any) -> None:
        start = len(cast(io.StringIO, console.file).getvalue())
        original(*args, **kwargs)
        shown.append(cast(io.StringIO, console.file).getvalue()[start:])

    with (
        patch.object(
            workflow_module, "get_user_action", side_effect=list(case.actions)
        ) as action,
        patch.object(
            workflow_module, "get_text_input", side_effect=list(case.typed)
        ) as text_input,
        patch.object(workflow_module, "get_confirmation", return_value=True),
        patch.object(workflow_module, "display_info_message"),
        patch.object(workflow_module, "display_success_message"),
        patch.object(workflow_module, "display_warning_message"),
        patch.object(workflow.review_screen, "display_entity", side_effect=record),
    ):
        try:
            workflow._review_entities_by_type(session, _assigner)
        except StopIteration:
            pytest.fail("PRE: the review asked for more actions or texts than given")
    _pre(
        action.call_count == len(case.actions),
        f"{action.call_count} actions read, not {len(case.actions)}",
    )
    _pre(
        text_input.call_count == len(case.typed),
        f"{text_input.call_count} texts typed, not {len(case.typed)}",
    )
    _pre(len(shown) == case.screens, f"{len(shown)} screens shown, not {case.screens}")
    return [_rows(screen) for screen in shown], session


Sent = tuple[str, str, int, int, str]
# A place: its text and span as detected, its final state, the entity its
# review sends (text, type, start, end, source) and its custom pseudonym
Place = tuple[str, int, int, str, str, str, int, int, str, str | None]


def _places(session: ValidationSession) -> list[Place]:
    places: list[Place] = []
    for review in session._entity_reviews:
        entity = review.entity
        sent = ValidationSession._sent_entity(review)
        places.append(
            (
                entity.text,
                entity.start_pos,
                entity.end_pos,
                review.state.name,
                sent.text,
                sent.entity_type,
                sent.start_pos,
                sent.end_pos,
                sent.source,
                review.custom_pseudonym or None,
            )
        )
    return places


def _sent(session: ValidationSession) -> list[Sent]:
    return [
        (e.text, e.entity_type, e.start_pos, e.end_pos, e.source)
        for e in session.get_validated_entities()
    ]


def _sends(places: Sequence[Place]) -> list[Sent]:
    """The list sent that the places given make: what each place not
    rejected sends, in the order of the places."""
    return [(p[4], p[5], p[6], p[7], p[8]) for p in places if p[3] != "REJECTED"]


def _counts(session: ValidationSession) -> tuple[int, int, int, int, int]:
    """Story 20.1's counts (test_cli_count_each_place_once.py:376-386)."""
    stats = session.get_summary_stats()
    return (
        stats["confirmed"],
        stats["rejected"],
        stats["modified"],
        stats["added"],
        stats["changed_pseudonym"],
    )


def _detected(session: ValidationSession) -> list[bool]:
    """For each place: does its review send its detected entity itself?"""
    return [
        ValidationSession._sent_entity(review) == review.entity
        for review in session._entity_reviews
    ]


def _kept(
    text: str, start: int, state: str = "CONFIRMED", custom: str | None = None
) -> Place:
    """A place that sends its detected entity (a PERSON)."""
    end = start + len(text)
    return (text, start, end, state, text, PERSON, start, end, SPACY, custom)


def _changed(
    text: str,
    start: int,
    state: str,
    sent: Sent,
    custom: str | None = None,
) -> Place:
    """A place detected as a PERSON that sends ``sent``."""
    return (text, start, start + len(text), state, *sent, custom)


def _first(entity: str, pseudonym: str) -> list[str]:
    """A screen with no change and no other form."""
    return [f"Entity: {entity}", f"Type: {PERSON}", f"→ Pseudonym: {pseudonym}"]


def _screen(entity: str, detected: str, kind: str, pseudonym: str) -> list[str]:
    """A screen of a group with a change and no other form."""
    return [
        f"Entity: {entity}",
        f"Changed from: {detected} (PERSON)",
        f"Type: {kind}",
        f"→ Pseudonym: {pseudonym}",
    ]


ZQ_TWO = _kept(ZQ, 0)
VM_TWO = _kept(VM, 19)
VM_EF = _kept(VM, 25)
VM_EF_NO = _kept(VM, 25, "REJECTED")
MEZOR_OK = _kept(MEZOR, 0)

ZQ_FIRST = _first(ZQ, f"PERSON:{ZQ}")
VM_FIRST = _first(VM, f"PERSON:{VM}")
ZQ_LOCATION = _screen(ZQ, ZQ, LOCATION, f"LOCATION:{ZQ}")
ZQT_PERSON = _screen(ZQT, ZQ, PERSON, f"PERSON:{ZQ}")
ZQT_LOCATION = _screen(ZQT, ZQ, LOCATION, f"LOCATION:{ZQT}")
MEZOR_GROUP = [
    f"Entity: {MEZOR} (2 occurrences)",
    f"Also appears as: {MZ}",
    "Type: PERSON",
    f"→ Pseudonym: PERSON:{MEZOR}",
]
MEZOR_ALONE = _first(MEZOR, f"PERSON:{MEZOR}")
OTHER_MZT = f"Other change: {MZ} → {MZT} (PERSON), pseudonym PERSON:{MZ}"


# ---------------------------------------------------------------------------
# [E] after [T] keeps the type
# ---------------------------------------------------------------------------


def _zq_location(state: str, end: int) -> Place:
    """« Zorbal Quentrix » corrected to « Zorbal Quentrix Talbe » as a
    LOCATION (the correction reaches 0-``end``)."""
    return _changed(ZQ, 0, state, (ZQT, LOCATION, 0, end, CORRECTED))


def _join(mezor: str, mezor_state: str, zq_state: str) -> list[Place]:
    """BACK after [T] LOCATION on the joined group « MEZOR »/« Mézor », then
    [E] « Mézor Talbe » (it reaches « Mézor » only)."""
    return [
        _changed(MEZOR, 0, mezor_state, (MEZOR, LOCATION, 0, 5, SPACY)),
        _changed(MZ, 15, mezor, (MZT, LOCATION, 15, 26, CORRECTED)),
        _kept(ZQ, 35, zq_state),
    ]


EDIT_AFTER_TYPE = [
    pytest.param("tPE", [_zq_location("MODIFIED", 15), VM_TWO], {}, id="T-two"),
    pytest.param("efTPE", [_zq_location("MODIFIED", 21), VM_EF], {}, id="T-ef"),
    pytest.param(
        "tPEP",
        [_zq_location("CONFIRMED", 15), VM_TWO],
        {5: ZQT_LOCATION},
        id="T-two-p",
    ),
    pytest.param(
        "efTPEP",
        [_zq_location("CONFIRMED", 21), VM_EF],
        {5: ZQT_LOCATION},
        id="T-ef-p",
    ),
    pytest.param(
        "joinTPE",
        _join("MODIFIED", "CONFIRMED", "CONFIRMED"),
        {},
        id="T-join",
    ),
    pytest.param(
        "joinTPEP",
        _join("CONFIRMED", "CONFIRMED", "CONFIRMED"),
        {
            5: [
                f"Entity: {MEZOR} (2 occurrences)",
                f"Changed from: {MEZOR} (PERSON)",
                f"Also appears as: {MZ}",
                "Type: LOCATION",
                f"→ Pseudonym: LOCATION:{MEZOR}",
                f"Other change: {MZ} → {MZT} (LOCATION), pseudonym LOCATION:{MZT}",
            ]
        },
        id="T-join-p",
    ),
    # « MEZOR » was decided by [T] before Shift, as today
    pytest.param(
        "joinTPEA",
        _join("MODIFIED", "MODIFIED", "CONFIRMED"),
        {},
        id="T-join-a",
    ),
    pytest.param(
        "joinTPER",
        _join("MODIFIED", "MODIFIED", "REJECTED"),
        {},
        id="T-join-shift-r",
    ),
    # [T], [P], [R], [P], [E]: the type of the rejected review's change
    pytest.param(
        "tPRPE",
        [_zq_location("MODIFIED", 15), VM_TWO],
        {},
        id="T-rejected",
    ),
    pytest.param(
        "tPEA",
        [_zq_location("MODIFIED", 15), VM_TWO],
        {},
        id="T-shift-a",
    ),
    # QA TEST-203-01: a second [E], after [T] on a corrected name, keeps the
    # type: the review then holds a correction, not a [T] alone
    pytest.param(
        "tPEPE",
        [_zq_location("CONFIRMED", 21), VM_EF],
        {7: ZQT_LOCATION},
        id="T-edit-twice",
    ),
    pytest.param(
        "ePtPEP",
        [_zq_location("CONFIRMED", 21), VM_EF],
        {7: ZQT_LOCATION},
        id="T-edit-type-edit",
    ),
    # Codex review 1, P3: the type kept is the one chosen with [T], whatever
    # it is (ORG), and from a detected LOCATION too
    pytest.param(
        "efTOrgPE",
        [_changed(ZQ, 0, "MODIFIED", (ZQT, ORG, 0, 21, CORRECTED)), VM_EF],
        {},
        id="T-org",
    ),
    pytest.param(
        "efTOrgPEP",
        [_changed(ZQ, 0, "CONFIRMED", (ZQT, ORG, 0, 21, CORRECTED)), VM_EF],
        {5: _screen(ZQT, ZQ, ORG, f"ORG:{ZQT}")},
        id="T-org-p",
    ),
    pytest.param(
        "locTPE",
        [
            _changed(ZQ, 0, "MODIFIED", (ZQT, PERSON, 0, 21, CORRECTED)),
            (VM, 25, 39, "CONFIRMED", VM, LOCATION, 25, 39, SPACY, None),
        ],
        {},
        id="T-location-person",
    ),
]


class TestEditAfterType:
    """[E] on a name retyped with [T] keeps the type the review sends, as [T]
    keeps a correction (Story 10.11, AC11): the places, the list sent and the
    screens named."""

    @pytest.mark.parametrize(("case", "places", "shown"), EDIT_AFTER_TYPE)
    def test_edit_keeps_type(
        self, case: str, places: list[Place], shown: dict[int, list[str]]
    ) -> None:
        screens, session = _review(case)
        assert _places(session) == places
        assert _sent(session) == _sends(places)
        assert {n: screens[n - 1] for n in shown} == shown


# ---------------------------------------------------------------------------
# [E] with the name as detected undoes a correction
# ---------------------------------------------------------------------------


ZQ_EF_LOCATION = _changed(ZQ, 0, "CONFIRMED", (ZQ, LOCATION, 0, 15, SPACY))
UNDONE = [ZQ_TWO, VM_EF]
UNDONE_COUNTS = (2, 0, 0, 0, 0)
UNDONE_TYPED = [ZQ_EF_LOCATION, VM_EF]
UNDONE_TYPED_COUNTS = (1, 0, 1, 0, 0)

UNDO = [
    pytest.param("ePe", UNDONE, UNDONE_COUNTS, [True, True], {}, id="U-ef"),
    pytest.param(
        "ePeP",
        UNDONE,
        UNDONE_COUNTS,
        [True, True],
        {5: ZQ_FIRST},
        id="U-ef-p",
    ),
    pytest.param(
        "twoEPE",
        [ZQ_TWO, VM_TWO],
        UNDONE_COUNTS,
        [True, True],
        {},
        id="U-two",
    ),
    # The custom pseudonym goes with the correction (Q-E)
    pytest.param("ePcPe", UNDONE, UNDONE_COUNTS, [True, True], {}, id="U-custom"),
    pytest.param(
        "ePcPeP",
        UNDONE,
        UNDONE_COUNTS,
        [True, True],
        {7: ZQ_FIRST},
        id="U-custom-p",
    ),
    # The custom pseudonym the correction removed does not come back (Known
    # limitations 2)
    pytest.param(
        "cPePe",
        UNDONE,
        UNDONE_COUNTS,
        [True, True],
        {},
        id="U-after-custom",
    ),
    # The text undone, the type chosen with [T] kept
    pytest.param(
        "tPePe",
        UNDONE_TYPED,
        UNDONE_TYPED_COUNTS,
        [False, True],
        {},
        id="U-type-edit",
    ),
    pytest.param(
        "tPePeP",
        UNDONE_TYPED,
        UNDONE_TYPED_COUNTS,
        [False, True],
        {7: ZQ_LOCATION},
        id="U-type-edit-p",
    ),
    pytest.param(
        "ePtPe",
        UNDONE_TYPED,
        UNDONE_TYPED_COUNTS,
        [False, True],
        {},
        id="U-edit-type",
    ),
    pytest.param(
        "ePtPeP",
        UNDONE_TYPED,
        UNDONE_TYPED_COUNTS,
        [False, True],
        {7: ZQ_LOCATION},
        id="U-edit-type-p",
    ),
    pytest.param(
        "ePRPe",
        UNDONE,
        UNDONE_COUNTS,
        [True, True],
        {},
        id="U-rejected",
    ),
    pytest.param("ePeA", UNDONE, UNDONE_COUNTS, [True, True], {}, id="U-shift-a"),
    pytest.param(
        "ePeR",
        [ZQ_TWO, VM_EF_NO],
        (1, 1, 0, 0, 0),
        [True, True],
        {},
        id="U-shift-r",
    ),
    # A mixed group whose named place has no change: every text correction
    # of the group is undone, each place from its own state
    pytest.param(
        "partPe",
        [MEZOR_OK, _kept(MZ, 15)],
        UNDONE_COUNTS,
        [True, True],
        {},
        id="U-mixed",
    ),
    pytest.param(
        "partPeP",
        [MEZOR_OK, _kept(MZ, 15)],
        UNDONE_COUNTS,
        [True, True],
        {5: MEZOR_GROUP},
        id="U-mixed-p",
    ),
    pytest.param(
        "part2Pe",
        [_kept(MZ, 0), _kept(MEZOR, 21)],
        UNDONE_COUNTS,
        [True, True],
        {},
        id="U-mixed-first",
    ),
    # « Mézor Talbe » (another group) stays
    pytest.param(
        "backPe",
        [
            MEZOR_OK,
            _changed(MZ, 15, "MODIFIED", (MZT, PERSON, 15, 26, CORRECTED)),
            _kept(ZQ, 35),
        ],
        (2, 0, 1, 0, 0),
        [True, False, True],
        {},
        id="U-back",
    ),
    # Codex review 1, P3: the undo keeps a type other than LOCATION (ORG),
    # and PERSON chosen on a name detected as a place
    pytest.param(
        "tOrgPePe",
        [_changed(ZQ, 0, "CONFIRMED", (ZQ, ORG, 0, 15, SPACY)), VM_EF],
        UNDONE_TYPED_COUNTS,
        [False, True],
        {},
        id="U-type-org",
    ),
    pytest.param(
        "tOrgPePeP",
        [_changed(ZQ, 0, "CONFIRMED", (ZQ, ORG, 0, 15, SPACY)), VM_EF],
        UNDONE_TYPED_COUNTS,
        [False, True],
        {7: _screen(ZQ, ZQ, ORG, f"ORG:{ZQ}")},
        id="U-type-org-p",
    ),
    pytest.param(
        "locTPePe",
        [
            _changed(ZQ, 0, "CONFIRMED", (ZQ, PERSON, 0, 15, SPACY)),
            (VM, 25, 39, "CONFIRMED", VM, LOCATION, 25, 39, SPACY, None),
        ],
        UNDONE_TYPED_COUNTS,
        [False, True],
        {},
        id="U-location-person",
    ),
]


class TestUndo:
    """[E] typing the name as detected sends the detected entity again (its
    text, span and source), with the type a [T] gave it: the places, the
    list sent, the panel's counts, whether each place sends its detected
    entity itself, the custom pseudonyms and the screens named."""

    @pytest.mark.parametrize(("case", "places", "counts", "detected", "shown"), UNDO)
    def test_undo(
        self,
        case: str,
        places: list[Place],
        counts: tuple[int, int, int, int, int],
        detected: list[bool],
        shown: dict[int, list[str]],
    ) -> None:
        screens, session = _review(case)
        assert _places(session) == places
        assert _sent(session) == _sends(places)
        assert _counts(session) == counts
        assert _detected(session) == detected
        assert session.get_custom_pseudonyms() == {}
        assert {n: screens[n - 1] for n in shown} == shown


# ---------------------------------------------------------------------------
# Controls: every other path decides as today
# ---------------------------------------------------------------------------


CONTROLS = [
    # [T], [P], [E] the name as detected: the type kept
    pytest.param(
        "tOnlyE",
        [_changed(ZQ, 0, "CONFIRMED", (ZQ, LOCATION, 0, 15, SPACY)), VM_TWO],
        [ZQ_FIRST, VM_FIRST, ZQ_LOCATION, VM_FIRST],
        id="C-type-only",
    ),
    # [E] the name as detected on a first visit: confirmed
    pytest.param("eFirst", [ZQ_TWO, VM_TWO], [ZQ_FIRST, VM_FIRST], id="C-first"),
    # An empty [E] after a correction keeps it
    pytest.param(
        "eEmptyP",
        [_changed(ZQ, 0, "CONFIRMED", (ZQT, PERSON, 0, 21, CORRECTED)), VM_EF],
        [ZQ_FIRST, VM_FIRST, ZQT_PERSON, VM_FIRST],
        id="C-empty",
    ),
    # [T] back to the detected type
    pytest.param(
        "tPtBack",
        [ZQ_TWO, VM_TWO],
        [ZQ_FIRST, VM_FIRST, ZQ_LOCATION, VM_FIRST, ZQ_FIRST, VM_FIRST],
        id="C-type-back",
    ),
    # A variant typed in a joined group is a new correction (Known
    # limitations 1)
    pytest.param(
        "partPvariant",
        [
            _changed(MEZOR, 0, "CONFIRMED", (MZ, PERSON, 0, 5, CORRECTED)),
            _changed(MZ, 15, "MODIFIED", (MZ, PERSON, 15, 20, CORRECTED)),
        ],
        [
            MEZOR_GROUP,
            MEZOR_ALONE,
            [*MEZOR_GROUP, OTHER_MZT],
            [
                f"Entity: {MZ}",
                f"Changed from: {MEZOR} (PERSON)",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{MEZOR}",
            ],
        ],
        id="C-variant",
    ),
    pytest.param(
        "efEdit",
        [_changed(ZQ, 0, "MODIFIED", (ZQT, PERSON, 0, 21, CORRECTED)), VM_EF],
        [ZQ_FIRST, VM_FIRST],
        id="C-edit",
    ),
    pytest.param(
        "efEditRevisit",
        [_changed(ZQ, 0, "CONFIRMED", (ZQT, PERSON, 0, 21, CORRECTED)), VM_EF],
        [ZQ_FIRST, VM_FIRST, ZQT_PERSON, VM_FIRST],
        id="C-edit-p",
    ),
    # [T] after [E] keeps the correction (Story 10.11, AC11)
    pytest.param(
        "twoEditTypeRevisit",
        [_changed(ZQ, 0, "CONFIRMED", (ZQT, LOCATION, 0, 15, CORRECTED)), VM_TWO],
        [ZQ_FIRST, VM_FIRST, ZQT_PERSON, VM_FIRST, ZQT_LOCATION, VM_FIRST],
        id="C-edit-type",
    ),
    pytest.param(
        "efEditTypeRevisit",
        [_changed(ZQ, 0, "CONFIRMED", (ZQT, LOCATION, 0, 21, CORRECTED)), VM_EF],
        [ZQ_FIRST, VM_FIRST, ZQT_PERSON, VM_FIRST, ZQT_LOCATION, VM_FIRST],
        id="C-edit-type-ef",
    ),
    pytest.param(
        "twoTypeRevisit",
        [_changed(ZQ, 0, "CONFIRMED", (ZQ, LOCATION, 0, 15, SPACY)), VM_TWO],
        [ZQ_FIRST, VM_FIRST, ZQ_LOCATION, VM_FIRST],
        id="C-type-p",
    ),
    pytest.param(
        "twoType",
        [_changed(ZQ, 0, "MODIFIED", (ZQ, LOCATION, 0, 15, SPACY)), VM_TWO],
        [ZQ_FIRST, VM_FIRST],
        id="C-type",
    ),
    pytest.param(
        "twoCustomRevisit",
        [_kept(ZQ, 0, custom=QD), VM_TWO],
        [ZQ_FIRST, VM_FIRST, _first(ZQ, QD), VM_FIRST],
        id="C-custom-p",
    ),
    pytest.param(
        "partPSpace",
        [MEZOR_OK, _changed(MZ, 15, "CONFIRMED", (MZT, PERSON, 15, 26, CORRECTED))],
        [MEZOR_GROUP, MEZOR_ALONE, [*MEZOR_GROUP, OTHER_MZT], MEZOR_ALONE],
        id="C-mixed-p",
    ),
    pytest.param(
        "part2PSpace",
        [
            _changed(MZ, 0, "CONFIRMED", (MZT, PERSON, 0, 11, CORRECTED)),
            _kept(MEZOR, 21),
        ],
        [
            [
                f"Entity: {MZ} (2 occurrences)",
                f"Also appears as: {MEZOR}",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{MZ}",
            ],
            MEZOR_ALONE,
            [
                f"Entity: {MZT} (2 occurrences)",
                f"Changed from: {MZ} (PERSON)",
                f"Also appears as: {MEZOR}",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{MZ}",
            ],
            MEZOR_ALONE,
        ],
        id="C-mixed-first-p",
    ),
    pytest.param("twoPlain", [ZQ_TWO, VM_TWO], [ZQ_FIRST, VM_FIRST], id="C-plain"),
    pytest.param("efPlain", [ZQ_TWO, VM_EF], [ZQ_FIRST, VM_FIRST], id="C-plain-ef"),
    # QA's TEST-202-01 of Story 20.2 (the orchestrator, 2026-12-11): [E] with
    # a title, [P], [C], [P]; the text is found nowhere, so the span is kept
    pytest.param(
        "titleEcP",
        [
            _changed(ZQ, 0, "CONFIRMED", (TITLED, PERSON, 0, 15, CORRECTED), QD),
            VM_TWO,
        ],
        [
            ZQ_FIRST,
            VM_FIRST,
            _screen(TITLED, ZQ, PERSON, f"Mme PERSON:{ZQ}"),
            VM_FIRST,
            _screen(TITLED, ZQ, PERSON, f"Mme {QD}"),
            VM_FIRST,
        ],
        id="C-title-custom",
    ),
    # [C], [P], [E] the name as detected: a place with no text correction is
    # left as it is, so its custom pseudonym stays
    pytest.param(
        "cPe",
        [_kept(ZQ, 0, custom=QD), VM_TWO],
        [ZQ_FIRST, VM_FIRST, _first(ZQ, QD), VM_FIRST],
        id="C-custom-e",
    ),
]


class TestControls:
    """Every other path decides as today, on the base and after the fix: the
    places, the list sent and every screen of the run."""

    @pytest.mark.parametrize(("case", "places", "screens"), CONTROLS)
    def test_control(
        self, case: str, places: list[Place], screens: list[list[str]]
    ) -> None:
        shown, session = _review(case)
        assert _places(session) == places
        assert _sent(session) == _sends(places)
        assert shown == screens


# ---------------------------------------------------------------------------
# A real ``gdpr-pseudo process`` run (Story 20.2's harness,
# test_cli_p_screen_shows_change.py:1053-1300)
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No user or project settings file is read or written."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "gdpr_pseudonymizer.gui.config._config_path",
        lambda: tmp_path / ".gdpr-pseudo.yaml",
    )


@pytest.fixture
def db(tmp_path: Path) -> Path:
    """A new database, made by the real ``init`` command."""
    path = tmp_path / "mappings.db"
    result = CliRunner().invoke(
        app, ["init", "--db", str(path)], env=ENV, catch_exceptions=False
    )
    _pre(result.exit_code == 0 and path.is_file(), "init made the database")
    return path


class FakeDetector:
    """Finds every occurrence of each name given, as a PERSON, drops an
    occurrence that lies inside a longer one it found, and gives them in the
    order of the text, as a real detector does."""

    def __init__(self, names: Sequence[str]) -> None:
        self.names = list(names)

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        found: list[DetectedEntity] = []
        for name in self.names:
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
        return sorted(
            (
                entity
                for entity in found
                if not any(
                    other.start_pos <= entity.start_pos
                    and entity.end_pos <= other.end_pos
                    and other.end_pos - other.start_pos
                    > entity.end_pos - entity.start_pos
                    for other in found
                )
            ),
            key=lambda entity: entity.start_pos,
        )


class Keys:
    """``readchar.readkey``: the keys in order, then Space, counted."""

    def __init__(self, keys: Sequence[str]) -> None:
        self.keys = list(keys)
        self.extra = 0

    def __call__(self) -> str:
        if self.keys:
            return self.keys.pop(0)
        self.extra += 1
        if self.extra > MAX_EXTRA_KEYS:
            raise RuntimeError("more keys read than given")
        return SPACE


class Typed:
    """``Prompt.ask``: the typed texts in order."""

    def __init__(self, texts: Sequence[str]) -> None:
        self.texts = list(texts)

    def __call__(self, prompt: Any, *args: Any, **kwargs: Any) -> str:
        if not self.texts:
            raise RuntimeError("no typed text left")
        return self.texts.pop(0)


class Answers:
    """``Confirm.ask``: no to Story 10.18's question, yes otherwise."""

    def __call__(self, prompt: Any, *args: Any, **kwargs: Any) -> bool:
        return str(prompt) != ADD_MISSED_NAME_QUESTION


@dataclasses.dataclass
class Run:
    screens: list[list[str]]
    written: str
    shown: str


def _process(
    tmp_path: Path,
    db: Path,
    text: str,
    names: Sequence[str],
    keys: Sequence[str],
    typed: Sequence[str],
    screens: int,
    *,
    command: str = "process",
) -> Run:
    """One real ``gdpr-pseudo process`` run on ``text``, Enter at the summary
    then the keys given; the pseudonym library's draws come from
    ``random.Random(SEED)``. ``command`` « batch » runs ``batch --workers 1``
    on a folder holding the one document. Checked: exit code 0, every key
    read and no other, every typed text used, the file written, the screens
    expected; then the rows of each screen shown and the written text."""
    if command == "batch":
        folder, written = tmp_path / "batch_in", tmp_path / "batch_out"
        folder.mkdir()
        source = folder / "in.txt"
        args = ["batch", str(folder), "--db", str(db), "-o", str(written)]
        args += ["--workers", "1"]
    else:
        source, output = tmp_path / "in.txt", tmp_path / "out.txt"
        args = ["process", str(source), "--db", str(db), "-o", str(output)]
    source.write_text(text, encoding="utf-8")
    fake = FakeDetector(names)
    pressed = Keys([ENTER, *keys])
    texts = Typed(typed)
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(DocumentProcessor, "_get_detector", new=lambda self: fake)
        )
        stack.enter_context(
            patch.object(
                DocumentProcessor,
                "_detect_and_filter_entities",
                new=lambda self, text, entity_type_filter=None: (
                    fake.detect_entities(text)
                ),
            )
        )
        stack.enter_context(
            patch.object(secrets, "choice", new=random.Random(SEED).choice)
        )
        stack.enter_context(patch.object(readchar, "readkey", new=pressed))
        stack.enter_context(patch.object(Prompt, "ask", new=texts))
        stack.enter_context(patch.object(Confirm, "ask", new=Answers()))
        size = stack.enter_context(
            patch.object(Console, "size", new_callable=PropertyMock)
        )
        size.return_value = _WIDE
        result = CliRunner().invoke(app, args, env=ENV, catch_exceptions=False)
    if command == "batch":
        output = next(iter(sorted(written.glob("*.txt"))), written / "none")
    shown = _ANSI.sub("", result.output)
    _pre(result.exit_code == 0, f"exit code {result.exit_code}: {shown!r}")
    _pre(not pressed.keys and pressed.extra == 0, "every key read, no other")
    _pre(not texts.texts, "every typed text used")
    _pre(output.is_file(), "the output file is written")
    found = [_rows(screen) for screen in _SCREEN.findall(shown)]
    _pre(len(found) == screens, f"{len(found)} screens read, not {screens}")
    return Run(found, output.read_text(encoding="utf-8"), shown)


def _pseudonym(rows: list[str]) -> str:
    """The value of a screen's « → Pseudonym: » row."""
    values = [
        r[len(PSEUDONYM_ROW) :].strip() for r in rows if r.startswith(PSEUDONYM_ROW)
    ]
    _pre(len(values) == 1, f"one pseudonym row in {rows!r}")
    return values[0]


def _without_pseudonym(rows: list[str]) -> list[str]:
    return [r for r in rows if not r.startswith(PSEUDONYM_ROW)]


def _panel(run: Run) -> tuple[list[str], list[str]]:
    """The panel's rows from « ✓ Confirmed » to « Total entities to
    process », and the « Validation complete » line (Story 20.1's
    ``_lines``: no border, no « ℹ️ », runs of spaces made one)."""
    lines = []
    for line in run.shown.splitlines():
        text = line.strip().strip("│").strip()
        text = re.sub(r"^ℹ️\s+", "", text)
        lines.append(re.sub(r"\s{2,}", " ", text))
    validation = [line for line in lines if line.startswith("Validation complete")]
    _pre(len(validation) == 1, f"one « Validation complete » line: {validation!r}")
    return [line for line in lines if line.startswith(PANEL_ROWS)], validation


def _panel_of(confirmed: int, modified: int, total: int) -> tuple[list[str], list[str]]:
    """The panel of a run with nothing rejected, added or given a custom
    pseudonym, and its « Validation complete » line."""
    return (
        [
            f"✓ Confirmed: {confirmed}",
            "✗ Rejected: 0",
            f"✏️ Modified: {modified}",
            "➕ Added: 0",
            f"Total entities to process: {total}",
        ],
        [f"Validation complete. Processing {total} entities."],
    )


RETYPED_ZQ = [f"Entity: {ZQ}", f"Changed from: {ZQ} (PERSON)", "Type: LOCATION"]
RETYPED_ZQT = [f"Entity: {ZQT}", f"Changed from: {ZQ} (PERSON)", "Type: LOCATION"]


class TestProcessRun:
    """A real ``gdpr-pseudo process`` (or ``batch --workers 1``): the last
    [P] screen shows what is written, and the written text is the one the
    screens' pseudonyms make."""

    def test_r_type(self, tmp_path: Path, db: Path) -> None:
        """R-type (tPEP): [T] LOCATION, [P], [E] « Zorbal Quentrix Talbe »,
        [P], Space, Space."""
        run = _process(
            tmp_path,
            db,
            TWO,
            N2,
            ["t", "p", "e", "p", SPACE, SPACE],
            [LOCATION, ZQT],
            6,
        )
        assert _without_pseudonym(run.screens[4]) == RETYPED_ZQT
        x, y = _pseudonym(run.screens[4]), _pseudonym(run.screens[5])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_type_ef(self, tmp_path: Path, db: Path) -> None:
        """R-type-ef (efTPEP): the same keys on EF, where the correction is
        found (0-21): « Talbe » is covered by the place pseudonym."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["t", "p", "e", "p", SPACE, SPACE],
            [LOCATION, ZQT],
            6,
        )
        assert _without_pseudonym(run.screens[4]) == RETYPED_ZQT
        x, y = _pseudonym(run.screens[4]), _pseudonym(run.screens[5])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_type_edit_twice(self, tmp_path: Path, db: Path) -> None:
        """R-type-edit-twice (QA's tPEPE, TEST-203-01): [T] LOCATION, [P],
        [E] « Zorbal Quentrix Talbe », [P], [E] « Zorbal Quentrix Talbe »
        again, [P], Space, Space: the second correction keeps the type."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["t", "p", "e", "p", "e", "p", SPACE, SPACE],
            [LOCATION, ZQT, ZQT],
            8,
        )
        assert _without_pseudonym(run.screens[6]) == RETYPED_ZQT
        x, y = _pseudonym(run.screens[6]), _pseudonym(run.screens[7])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_join(self, tmp_path: Path, db: Path) -> None:
        """R-join (joinTPEP): [T] LOCATION on the joined group
        « MEZOR »/« Mézor », [P], [E] « Mézor Talbe » (it reaches « Mézor »
        only; « MEZOR » comes back as its own group), [P], Space ×3."""
        run = _process(
            tmp_path,
            db,
            BACK,
            J3,
            ["t", "p", "e", "p", SPACE, SPACE, SPACE],
            [LOCATION, MZT],
            7,
        )
        screen = run.screens[4]
        other = _OTHER_ROW.fullmatch(screen[-1])
        assert other is not None, screen
        x, z = _pseudonym(screen), other.group("pseudonym")
        assert screen == [
            f"Entity: {MEZOR} (2 occurrences)",
            f"Changed from: {MEZOR} (PERSON)",
            f"Also appears as: {MZ}",
            "Type: LOCATION",
            f"→ Pseudonym: {x}",
            f"Other change: {MZ} → {MZT} (LOCATION), pseudonym {z}",
        ]
        w = _pseudonym(run.screens[6])
        assert run.written == f"{x} a signé. {z} valide. {w} aussi."

    def test_r_undo(self, tmp_path: Path, db: Path) -> None:
        """R-undo (ePeP): [E] « Zorbal Quentrix Talbe », [P], [E] « Zorbal
        Quentrix », [P], Space, Space: the place is written as detected."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["e", "p", "e", "p", SPACE, SPACE],
            [ZQT, ZQ],
            6,
        )
        assert _without_pseudonym(run.screens[4]) == [f"Entity: {ZQ}", "Type: PERSON"]
        x, y = _pseudonym(run.screens[4]), _pseudonym(run.screens[5])
        assert run.written == f"{x} Talbe et {y} ont signé."
        assert _panel(run) == _panel_of(2, 0, 2)

    def test_r_undo_custom(self, tmp_path: Path, db: Path) -> None:
        """R-undo-custom (ePcPeP): [E], [P], [C] « Quilla Dorn », [P], [E]
        « Zorbal Quentrix », [P], Space, Space: the custom pseudonym goes
        with the correction."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["e", "p", "c", "p", "e", "p", SPACE, SPACE],
            [ZQT, QD, ZQ],
            8,
        )
        assert _without_pseudonym(run.screens[6]) == [f"Entity: {ZQ}", "Type: PERSON"]
        x, y = _pseudonym(run.screens[6]), _pseudonym(run.screens[7])
        assert x != QD
        assert run.written == f"{x} Talbe et {y} ont signé."

    def test_r_undo_type(self, tmp_path: Path, db: Path) -> None:
        """R-undo-type (tPePeP): [T] LOCATION, [P], [E] « Zorbal Quentrix
        Talbe », [P], [E] « Zorbal Quentrix », [P], Space, Space: the text
        undone, the type kept."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["t", "p", "e", "p", "e", "p", SPACE, SPACE],
            [LOCATION, ZQT, ZQ],
            8,
        )
        assert _without_pseudonym(run.screens[6]) == RETYPED_ZQ
        x, y = _pseudonym(run.screens[6]), _pseudonym(run.screens[7])
        assert run.written == f"{x} Talbe et {y} ont signé."
        assert _panel(run) == _panel_of(1, 1, 2)

    def test_r_widen(self, tmp_path: Path, db: Path) -> None:
        """R-widen (addPe): [A] « Quentrix Talbe » LOCATION, [E] « Zorbal
        Quentrix Talbe », [P], [E] « Zorbal Quentrix », Space, Space. The
        undone place loses its « corrected by hand » mark, so the name added
        with [A] widens over « Zorbal Quentrix Talbe », as with no [E]
        (R-c3)."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["a", "e", "p", "e", SPACE, SPACE],
            [QT, LOCATION, ZQT, ZQ],
            6,
        )
        x, y = _pseudonym(run.screens[5]), _pseudonym(run.screens[4])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_batch_type(self, tmp_path: Path, db: Path) -> None:
        """R-batch-type (tPE through ``batch --workers 1``): [T] LOCATION,
        [P], [E] « Zorbal Quentrix Talbe », Space."""
        run = _process(
            tmp_path,
            db,
            TWO,
            N2,
            ["t", "p", "e", SPACE],
            [LOCATION, ZQT],
            4,
            command="batch",
        )
        assert _without_pseudonym(run.screens[2]) == RETYPED_ZQ
        x, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_batch_undo(self, tmp_path: Path, db: Path) -> None:
        """R-batch-undo (ePe through ``batch --workers 1``): [E] « Zorbal
        Quentrix Talbe », [P], [E] « Zorbal Quentrix », Space."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["e", "p", "e", SPACE],
            [ZQT, ZQ],
            4,
            command="batch",
        )
        x, y = _pseudonym(run.screens[0]), _pseudonym(run.screens[3])
        assert run.written == f"{x} Talbe et {y} ont signé."

    def test_r_c1(self, tmp_path: Path, db: Path) -> None:
        """R-c1 (control, tPtBack): [T] LOCATION, [P], [T] PERSON, [P],
        Space, Space."""
        run = _process(
            tmp_path,
            db,
            TWO,
            N2,
            ["t", "p", "t", "p", SPACE, SPACE],
            [LOCATION, PERSON],
            6,
        )
        assert _without_pseudonym(run.screens[4]) == [f"Entity: {ZQ}", "Type: PERSON"]
        x, y = _pseudonym(run.screens[4]), _pseudonym(run.screens[5])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_c2(self, tmp_path: Path, db: Path) -> None:
        """R-c2 (control, eFirst): [E] « Zorbal Quentrix » on a first visit,
        Space."""
        run = _process(tmp_path, db, TWO, N2, ["e", SPACE], [ZQ], 2)
        x, y = _pseudonym(run.screens[0]), _pseudonym(run.screens[1])
        assert run.written == f"{x} et {y} ont signé."
        assert _panel(run) == _panel_of(2, 0, 2)

    def test_r_c3(self, tmp_path: Path, db: Path) -> None:
        """R-c3 (control, addPlain): [A] « Quentrix Talbe » LOCATION, Space
        ×3: the name added widens over « Zorbal Quentrix Talbe »."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["a", SPACE, SPACE, SPACE],
            [QT, LOCATION],
            4,
        )
        x, y = _pseudonym(run.screens[3]), _pseudonym(run.screens[2])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_c4(self, tmp_path: Path, db: Path) -> None:
        """R-c4 (control, addE): [A] « Quentrix Talbe » LOCATION, [E]
        « Zorbal Quentrix Talbe », Space, Space: the corrected place keeps
        its person pseudonym."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["a", "e", SPACE, SPACE],
            [QT, LOCATION, ZQT],
            4,
        )
        x, y = _pseudonym(run.screens[0]), _pseudonym(run.screens[2])
        assert run.written == f"{x} et {y} ont signé."

    def test_r_c5(self, tmp_path: Path, db: Path) -> None:
        """R-c5 (control, tOnlyE; the PO, 2026-12-11): [T] LOCATION, [P],
        [E] « Zorbal Quentrix », Space: the type kept."""
        run = _process(
            tmp_path,
            db,
            TWO,
            N2,
            ["t", "p", "e", SPACE],
            [LOCATION, ZQ],
            4,
        )
        assert _without_pseudonym(run.screens[2]) == RETYPED_ZQ
        x, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        assert run.written == f"{x} et {y} ont signé."
        assert _panel(run) == _panel_of(1, 1, 2)
