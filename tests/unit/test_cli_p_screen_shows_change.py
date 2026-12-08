"""After [P], the command-line review shows the change already made (Story 20.2).

A name corrected with [E] or retyped with [T], then shown again with [P],
shows the text and type it sends, a « Changed from: » row with the name as
detected, and the pseudonym written for it; each other place of the group
that sends another name gets an « Other change: » row. Space after [P] keeps
what the screen shows, and the file gets the pseudonym shown.

Written by the BMAD dev agent (Claude), before the fix. Four classes:
- ``TestPScreenRows``: the screens of ``_review_entities_by_type`` with a real
  ``ReviewScreen`` on a capture console; the pseudonym assigner returns
  ``<TYPE>:<text>``, so a row shows which entity a pseudonym was drawn for;
- ``TestKeysAfterP``: every key after [P] ends each place in the state of
  today (controls);
- ``TestShownNames``: the names the end receives (``_shown_names``) and the
  proposals it keeps first (``DocumentProcessor._review_proposals``);
- ``TestProcessRun``: a real ``gdpr-pseudo process`` through ``CliRunner``,
  as ``test_cli_capitals_forms.py``; the written text is compared with a text
  built from the pseudonyms read on the screens, never a fixed pseudonym.

Preconditions call ``pytest.fail("PRE: ...")``, never ``assert``, so a broken
harness fails loudly; the first ``assert`` is the compared value. Every assert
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
from gdpr_pseudonymizer.core.document_processor import (
    DocumentProcessor,
    PseudonymProposal,
)
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.validation import workflow as workflow_module
from gdpr_pseudonymizer.validation.models import ValidationSession
from gdpr_pseudonymizer.validation.ui import ReviewScreen
from gdpr_pseudonymizer.validation.workflow import (
    ADD_MISSED_NAME_QUESTION,
    ValidationWorkflow,
)

TESTS_FIRST = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 20.2 tests first: the [P] screen does not read the end's list",
)

PASSPHRASE = "zorbalia_pass_A_123!"
ENV = {"GDPR_PSEUDO_PASSPHRASE": PASSPHRASE}
PERSON = "PERSON"
LOCATION = "LOCATION"

ZQ = "Zorbal Quentrix"
ZQT = "Zorbal Quentrix Talbe"
VM = "Vorlan Mestrix"
QD = "Quilla Dorn"
MZ = "Mézor"
MZT = "Mézor Talbe"
MEZOR = "MEZOR"
TITLED = "Mme Zorbal Quentrix"
# Text typed with [E] that holds square brackets (QA REL-202-01): a closing
# tag, and a lower-case word in brackets
BRACKET_CLOSE = "Zorbal [/b]"
BRACKET_WORDS = "Zorbal [le grand]"

TWO = "Zorbal Quentrix et Vorlan Mestrix ont signé."
EF = "Zorbal Quentrix Talbe et Vorlan Mestrix ont signé."
PART = "MEZOR a signé. Mézor Talbe valide."
PART2 = "Mézor Talbe a signé. MEZOR valide."
SENT = "MEZOR a signé. Mézor valide."
PART4 = "MEZOR a signé. Mézor Talbe valide. Mézor Talbe aussi."
BACK = "MEZOR a signé. Mézor Talbe valide. Zorbal Quentrix aussi."
TWOSAME = "Zorbal Quentrix et Vorlan Mestrix. Zorbal Quentrix aussi."
# Codex review 1: three names, two of them corrected to one; a joined group
# whose returned place gets a custom pseudonym
THREE_NAMES = "Zorbal Quentrix et Vorlan Mestrix ont signé. Mézor Talbe aussi."
PART2_ZQ = "Mézor Talbe a signé. MEZOR valide. Zorbal Quentrix aussi."
# Codex review 2: a surname alone before the full name, one group whose
# representative is the full name
SURNAME_FIRST = "Quentrix a signé. Zorbal Quentrix valide. Vorlan Mestrix aussi."
SURNAME = "Quentrix"
# QA REQ-202-02 and TEST-202-02: names of several types; three names, two
# corrected to one
TALBE = "Talbe"
MULTI = "Zorbal Quentrix et Vorlan Mestrix ont signé à Talbe et à Mézor."
MULTI_ORG = (
    "Zorbal Quentrix et Vorlan Mestrix ont signé chez Talbe à Mézor et à Quilla Dorn."
)
THREE = "Zorbal Quentrix et Vorlan Mestrix ont signé. Quilla Dorn aussi."
THREE_MEZOR = "Zorbal Quentrix et Vorlan Mestrix ont signé. MEZOR aussi."
DQ = "Dorn Quilla"

N2 = [ZQ, VM]
J = [MEZOR, MZ]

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

ENTER = "\r"
SPACE = " "
MAX_EXTRA_KEYS = 20
# The seed of the pseudonym library's draws in the process runs
SEED = 202
# Every console of a command run reads this size, so no row of the screen
# wraps (as ``test_stored_pseudonym_own_word.py``): a real draw can be long
_WIDE = ConsoleDimensions(400, 100)
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_SCREEN = re.compile(r"(Entity \d+/\d+ \(\w+\).*?)Choose action:", re.S)


# ---------------------------------------------------------------------------
# Helpers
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


def _session(text: str, names: Sequence[str]) -> ValidationSession:
    """A session holding, in the order of the text, one PERSON entity per
    occurrence of each name."""
    session = ValidationSession(document_path="a.txt", document_text=text)
    found = []
    for name in names:
        start = text.find(name)
        while start != -1:
            found.append(
                DetectedEntity(
                    text=name,
                    entity_type=PERSON,
                    start_pos=start,
                    end_pos=start + len(name),
                    confidence=0.9,
                    source="spacy",
                )
            )
            start = text.find(name, start + 1)
    for entity in sorted(found, key=lambda e: e.start_pos):
        session.add_entity(entity)
    return session


def _assigner(entity: DetectedEntity) -> str:
    return f"{entity.entity_type}:{entity.text}"


def _review(
    text: str,
    names: Sequence[str],
    actions: Sequence[str],
    typed: Sequence[str],
    screens: int,
) -> tuple[list[list[str]], ValidationSession]:
    """Run ``_review_entities_by_type`` with the actions and typed texts
    given; the rows of each screen shown (each ``display_entity`` call), and
    the session."""
    session = _session(text, names)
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
            workflow_module, "get_user_action", side_effect=list(actions)
        ) as action,
        patch.object(
            workflow_module, "get_text_input", side_effect=list(typed)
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
        action.call_count == len(actions),
        f"{action.call_count} actions read, not {len(actions)}",
    )
    _pre(
        text_input.call_count == len(typed),
        f"{text_input.call_count} texts typed, not {len(typed)}",
    )
    _pre(len(shown) == screens, f"{len(shown)} screens shown, not {screens}")
    return [_rows(screen) for screen in shown], session


Place = tuple[str, int, int, str, str | None, str | None, str | None]


def _places(session: ValidationSession) -> list[Place]:
    """Each place: its text and span as detected, its final state, the text
    and type of its change (None without one) and its custom pseudonym."""
    places: list[Place] = []
    for review in session._entity_reviews:
        entity, changed = review.entity, review.modified_entity
        places.append(
            (
                entity.text,
                entity.start_pos,
                entity.end_pos,
                review.state.name,
                changed.text if changed is not None else None,
                changed.entity_type if changed is not None else None,
                review.custom_pseudonym or None,
            )
        )
    return places


def _sent(session: ValidationSession) -> list[tuple[str, str, int, int]]:
    return [
        (e.text, e.entity_type, e.start_pos, e.end_pos)
        for e in session.get_validated_entities()
    ]


def _proposal(entity_type: str, name: str) -> PseudonymProposal:
    return PseudonymProposal(
        entity_type=entity_type,
        theme="neutral",
        pseudonym_full=f"{entity_type}:{name}",
        pseudonym_first=None,
        pseudonym_last=None,
    )


# ---------------------------------------------------------------------------
# The [P] screen's rows
# ---------------------------------------------------------------------------


def _row_case(
    case_id: str,
    text: str,
    names: Sequence[str],
    actions: Sequence[str],
    typed: Sequence[str],
    screens: int,
    expected: dict[int, list[str]],
) -> Any:
    return pytest.param(
        text,
        names,
        actions,
        typed,
        screens,
        expected,
        id=case_id,
    )


def _first(entity: str, pseudonym: str) -> list[str]:
    """A screen with no change and no other form."""
    return [f"Entity: {entity}", f"Type: {PERSON}", f"→ Pseudonym: {pseudonym}"]


EDITED = [
    f"Entity: {ZQT}",
    f"Changed from: {ZQ} (PERSON)",
    "Type: PERSON",
    f"→ Pseudonym: PERSON:{ZQ}",
]
OTHER_MZT = f"Other change: {MZ} → {MZT} (PERSON), pseudonym PERSON:{MZ}"
R_MEZOR_GROUP = [
    f"Entity: {MEZOR} (2 occurrences)",
    f"Also appears as: {MZ}",
    "Type: PERSON",
    f"→ Pseudonym: PERSON:{MEZOR}",
]

ROW_CASES = [
    _row_case(
        "P-type",
        TWO,
        N2,
        ["change_type", "previous", "confirm", "confirm"],
        [LOCATION],
        4,
        {
            3: [
                f"Entity: {ZQ}",
                f"Changed from: {ZQ} (PERSON)",
                "Type: LOCATION",
                f"→ Pseudonym: LOCATION:{ZQ}",
            ]
        },
    ),
    _row_case(
        "P-edit-found",
        EF,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [ZQT],
        4,
        {3: EDITED},
    ),
    _row_case(
        "P-edit-nowhere",
        TWO,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [ZQT],
        4,
        {3: EDITED},
    ),
    _row_case(
        "P-title",
        TWO,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [TITLED],
        4,
        {
            3: [
                f"Entity: {TITLED}",
                f"Changed from: {ZQ} (PERSON)",
                "Type: PERSON",
                f"→ Pseudonym: Mme PERSON:{ZQ}",
            ]
        },
    ),
    _row_case(
        "P-edit-custom",
        TWO,
        N2,
        ["modify", "previous", "change_pseudonym", "previous", "confirm", "confirm"],
        [ZQT, QD],
        6,
        {5: [*EDITED[:3], f"→ Pseudonym: {QD}"]},
    ),
    _row_case(
        "P-custom-edit",
        TWO,
        N2,
        ["change_pseudonym", "previous", "modify", "previous", "confirm", "confirm"],
        [QD, ZQT],
        6,
        {5: EDITED},
    ),
    _row_case(
        "P-edit-type",
        TWO,
        N2,
        ["modify", "previous", "change_type", "previous", "confirm", "confirm"],
        [ZQT, LOCATION],
        6,
        {
            5: [
                f"Entity: {ZQT}",
                f"Changed from: {ZQ} (PERSON)",
                "Type: LOCATION",
                f"→ Pseudonym: LOCATION:{ZQT}",
            ]
        },
    ),
    _row_case(
        "P-mixed-other",
        PART,
        J,
        ["modify", "previous", "confirm", "confirm"],
        [MZT],
        4,
        {3: [*R_MEZOR_GROUP, OTHER_MZT]},
    ),
    _row_case(
        "P-mixed-first",
        PART2,
        J,
        ["modify", "previous", "confirm", "confirm"],
        [MZT],
        4,
        {
            3: [
                f"Entity: {MZT} (2 occurrences)",
                f"Changed from: {MZ} (PERSON)",
                f"Also appears as: {MEZOR}",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{MZ}",
            ]
        },
    ),
    _row_case(
        "P-back-group",
        BACK,
        [*J, ZQ],
        ["modify", "modify", "previous", "previous", "confirm", "confirm", "confirm"],
        [MZT, VM],
        7,
        {
            4: [
                f"Entity: {VM}",
                f"Changed from: {MEZOR} (PERSON)",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{MEZOR}",
            ]
        },
    ),
    _row_case(
        "P-back-mixed",
        BACK,
        [*J, ZQ],
        ["modify", "modify", "previous", "previous", "confirm", "confirm", "confirm"],
        [MZT, VM],
        7,
        {
            5: [
                f"Entity: {VM} (2 occurrences)",
                f"Changed from: {MEZOR} (PERSON)",
                f"Also appears as: {MZ}",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{MEZOR}",
                OTHER_MZT,
            ]
        },
    ),
    _row_case(
        "P-same-change",
        TWOSAME,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [ZQT],
        4,
        {
            3: [
                f"Entity: {ZQT} (2 occurrences)",
                f"Changed from: {ZQ} (PERSON)",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{ZQ}",
            ]
        },
    ),
    _row_case(
        "P-once",
        PART4,
        J,
        ["modify", "previous", "confirm", "confirm"],
        [MZT],
        4,
        {
            3: [
                f"Entity: {MEZOR} (3 occurrences)",
                f"Also appears as: {MZ}",
                "Type: PERSON",
                f"→ Pseudonym: PERSON:{MEZOR}",
                OTHER_MZT,
            ]
        },
    ),
    _row_case(
        "R-c1",
        TWO,
        N2,
        ["confirm", "confirm"],
        [],
        2,
        {1: _first(ZQ, f"PERSON:{ZQ}"), 2: _first(VM, f"PERSON:{VM}")},
    ),
    _row_case(
        "R-c2",
        TWO,
        N2,
        ["confirm", "previous", "confirm", "confirm"],
        [],
        4,
        {3: _first(ZQ, f"PERSON:{ZQ}")},
    ),
    _row_case(
        "R-c3",
        TWO,
        N2,
        ["change_pseudonym", "previous", "confirm", "confirm"],
        [QD],
        4,
        {3: _first(ZQ, QD)},
    ),
    _row_case(
        "R-c4",
        SENT,
        J,
        ["modify", "previous", "confirm", "confirm", "confirm"],
        [VM],
        5,
        {
            1: R_MEZOR_GROUP,
            2: _first(MEZOR, f"PERSON:{MEZOR}"),
            3: R_MEZOR_GROUP,
            4: _first(MEZOR, f"PERSON:{MEZOR}"),
            5: _first(MZ, f"PERSON:{MZ}"),
        },
    ),
    _row_case(
        "R-c5",
        TWO,
        N2,
        ["change_type", "previous", "change_type", "previous", "confirm", "confirm"],
        [LOCATION, PERSON],
        6,
        {5: _first(ZQ, f"PERSON:{ZQ}")},
    ),
    _row_case(
        "R-c6",
        PART,
        J,
        ["modify", "previous", "confirm", "confirm"],
        [MZT],
        4,
        {1: R_MEZOR_GROUP, 2: _first(MEZOR, f"PERSON:{MEZOR}")},
    ),
    _row_case(
        "R-c7",
        EF,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [ZQT],
        4,
        {
            1: _first(ZQ, f"PERSON:{ZQ}"),
            2: _first(VM, f"PERSON:{VM}"),
            4: _first(VM, f"PERSON:{VM}"),
        },
    ),
    # QA TEST-202-01: a review rejected after a change still shows the change
    # (Space would confirm it again with it); [R] keeps the change
    _row_case(
        "P-type-reject",
        TWO,
        N2,
        ["change_type", "previous", "reject", "previous", "confirm", "confirm"],
        [LOCATION],
        6,
        {
            5: [
                f"Entity: {ZQ}",
                f"Changed from: {ZQ} (PERSON)",
                "Type: LOCATION",
                f"→ Pseudonym: LOCATION:{ZQ}",
            ]
        },
    ),
    # QA TEST-202-01: a custom pseudonym takes the title of the text sent
    _row_case(
        "P-title-custom",
        TWO,
        N2,
        ["modify", "previous", "change_pseudonym", "previous", "confirm", "confirm"],
        [TITLED, QD],
        6,
        {
            5: [
                f"Entity: {TITLED}",
                f"Changed from: {ZQ} (PERSON)",
                "Type: PERSON",
                f"→ Pseudonym: Mme {QD}",
            ]
        },
    ),
]


class TestPScreenRows:
    """The rows of the screens named, compared whole: a group shown again
    after [E] or [T] shows the change; a first visit and a group with no
    change read as today (controls)."""

    @pytest.mark.parametrize(
        ("text", "names", "actions", "typed", "screens", "expected"), ROW_CASES
    )
    def test_rows(
        self,
        text: str,
        names: Sequence[str],
        actions: Sequence[str],
        typed: Sequence[str],
        screens: int,
        expected: dict[int, list[str]],
    ) -> None:
        shown, _ = _review(text, names, actions, typed, screens)
        assert {n: shown[n - 1] for n in expected} == expected


# ---------------------------------------------------------------------------
# Every key after [P] decides as today (table K)
# ---------------------------------------------------------------------------


def _zq(
    state: str, sent: str | None, sent_type: str | None, custom: str | None = None
) -> Place:
    return (ZQ, 0, 15, state, sent, sent_type, custom)


VM_TWO_OK: Place = (VM, 19, 33, "CONFIRMED", None, None, None)
VM_EF_OK: Place = (VM, 25, 39, "CONFIRMED", None, None, None)
VM_EF_NO: Place = (VM, 25, 39, "REJECTED", None, None, None)
SENT_VM_TWO = (VM, PERSON, 19, 33)
SENT_VM_EF = (VM, PERSON, 25, 39)
SENT_ZQT_EF = (ZQT, PERSON, 0, 21)
MEZOR_OK: Place = (MEZOR, 0, 5, "CONFIRMED", None, None, None)
SENT_MEZOR = (MEZOR, PERSON, 0, 5)
SENT_MZT = (MZT, PERSON, 15, 26)

KEY_CASES = [
    pytest.param(
        TWO,
        N2,
        ["change_type", "previous", "confirm", "confirm"],
        [LOCATION],
        4,
        [_zq("CONFIRMED", ZQ, LOCATION), VM_TWO_OK],
        [(ZQ, LOCATION, 0, 15), SENT_VM_TWO],
        id="K-type-space",
    ),
    pytest.param(
        TWO,
        N2,
        ["change_type", "previous", "reject", "confirm"],
        [LOCATION],
        4,
        [_zq("REJECTED", ZQ, LOCATION), VM_TWO_OK],
        [SENT_VM_TWO],
        id="K-type-r",
    ),
    pytest.param(
        TWO,
        N2,
        ["change_type", "previous", "batch_accept"],
        [LOCATION],
        3,
        [_zq("MODIFIED", ZQ, LOCATION), VM_TWO_OK],
        [(ZQ, LOCATION, 0, 15), SENT_VM_TWO],
        id="K-type-a",
    ),
    pytest.param(
        TWO,
        N2,
        ["change_type", "previous", "batch_reject"],
        [LOCATION],
        3,
        [_zq("MODIFIED", ZQ, LOCATION), (VM, 19, 33, "REJECTED", None, None, None)],
        [(ZQ, LOCATION, 0, 15)],
        id="K-type-shift-r",
    ),
    pytest.param(
        TWO,
        N2,
        ["change_type", "previous", "change_pseudonym", "confirm"],
        [LOCATION, QD],
        4,
        [_zq("CONFIRMED", ZQ, LOCATION, QD), VM_TWO_OK],
        [(ZQ, LOCATION, 0, 15), SENT_VM_TWO],
        id="K-type-c",
    ),
    pytest.param(
        TWO,
        N2,
        ["change_type", "previous", "change_type", "previous", "confirm", "confirm"],
        [LOCATION, PERSON],
        6,
        [_zq("CONFIRMED", ZQ, PERSON), VM_TWO_OK],
        [(ZQ, PERSON, 0, 15), SENT_VM_TWO],
        id="K-type-back",
    ),
    pytest.param(
        EF,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [ZQT],
        4,
        [_zq("CONFIRMED", ZQT, PERSON), VM_EF_OK],
        [SENT_ZQT_EF, SENT_VM_EF],
        id="K-edit-space",
    ),
    pytest.param(
        EF,
        N2,
        ["modify", "previous", "reject", "confirm"],
        [ZQT],
        4,
        [_zq("REJECTED", ZQT, PERSON), VM_EF_OK],
        [SENT_VM_EF],
        id="K-edit-r",
    ),
    pytest.param(
        EF,
        N2,
        ["modify", "previous", "batch_accept"],
        [ZQT],
        3,
        [_zq("MODIFIED", ZQT, PERSON), VM_EF_OK],
        [SENT_ZQT_EF, SENT_VM_EF],
        id="K-edit-a",
    ),
    pytest.param(
        EF,
        N2,
        ["modify", "previous", "batch_reject"],
        [ZQT],
        3,
        [_zq("MODIFIED", ZQT, PERSON), VM_EF_NO],
        [SENT_ZQT_EF],
        id="K-edit-shift-r",
    ),
    pytest.param(
        EF,
        N2,
        ["modify", "previous", "next", "confirm"],
        [ZQT],
        4,
        [_zq("MODIFIED", ZQT, PERSON), VM_EF_OK],
        [SENT_ZQT_EF, SENT_VM_EF],
        id="K-edit-n",
    ),
    pytest.param(
        TWO,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [ZQT],
        4,
        [_zq("CONFIRMED", ZQT, PERSON), VM_TWO_OK],
        [(ZQT, PERSON, 0, 15), SENT_VM_TWO],
        id="K-edit-nowhere",
    ),
    pytest.param(
        TWO,
        N2,
        ["modify", "previous", "change_pseudonym", "previous", "confirm", "confirm"],
        [ZQT, QD],
        6,
        [_zq("CONFIRMED", ZQT, PERSON, QD), VM_TWO_OK],
        [(ZQT, PERSON, 0, 15), SENT_VM_TWO],
        id="K-edit-custom",
    ),
    pytest.param(
        TWO,
        N2,
        ["change_pseudonym", "previous", "modify", "previous", "confirm", "confirm"],
        [QD, ZQT],
        6,
        [_zq("CONFIRMED", ZQT, PERSON), VM_TWO_OK],
        [(ZQT, PERSON, 0, 15), SENT_VM_TWO],
        id="K-custom-edit",
    ),
    pytest.param(
        TWO,
        N2,
        ["modify", "previous", "change_type", "previous", "confirm", "confirm"],
        [ZQT, LOCATION],
        6,
        [_zq("CONFIRMED", ZQT, LOCATION), VM_TWO_OK],
        [(ZQT, LOCATION, 0, 15), SENT_VM_TWO],
        id="K-edit-type",
    ),
    pytest.param(
        PART,
        J,
        ["modify", "previous", "confirm", "confirm"],
        [MZT],
        4,
        [MEZOR_OK, (MZ, 15, 20, "CONFIRMED", MZT, PERSON, None)],
        [SENT_MEZOR, SENT_MZT],
        id="K-mixed-space",
    ),
    pytest.param(
        PART,
        J,
        ["modify", "previous", "reject", "confirm"],
        [MZT],
        4,
        [MEZOR_OK, (MZ, 15, 20, "REJECTED", MZT, PERSON, None)],
        [SENT_MEZOR],
        id="K-mixed-r",
    ),
    pytest.param(
        PART,
        J,
        ["modify", "previous", "batch_accept"],
        [MZT],
        3,
        [MEZOR_OK, (MZ, 15, 20, "MODIFIED", MZT, PERSON, None)],
        [SENT_MEZOR, SENT_MZT],
        id="K-mixed-a",
    ),
    pytest.param(
        PART2,
        J,
        ["modify", "previous", "confirm", "confirm"],
        [MZT],
        4,
        [
            (MZ, 0, 5, "CONFIRMED", MZT, PERSON, None),
            (MEZOR, 21, 26, "CONFIRMED", None, None, None),
        ],
        [(MZT, PERSON, 0, 11), (MEZOR, PERSON, 21, 26)],
        id="K-mixed-first",
    ),
    pytest.param(
        BACK,
        [*J, ZQ],
        ["modify", "modify", "previous", "previous", "confirm", "confirm", "confirm"],
        [MZT, VM],
        7,
        [
            (MEZOR, 0, 5, "CONFIRMED", VM, PERSON, None),
            (MZ, 15, 20, "CONFIRMED", MZT, PERSON, None),
            (ZQ, 35, 50, "CONFIRMED", None, None, None),
        ],
        [(VM, PERSON, 0, 5), SENT_MZT, (ZQ, PERSON, 35, 50)],
        id="K-back",
    ),
    pytest.param(
        TWOSAME,
        N2,
        ["modify", "previous", "confirm", "confirm"],
        [ZQT],
        4,
        [
            _zq("CONFIRMED", ZQT, PERSON),
            VM_TWO_OK,
            (ZQ, 35, 50, "CONFIRMED", ZQT, PERSON, None),
        ],
        [(ZQT, PERSON, 0, 15), SENT_VM_TWO, (ZQT, PERSON, 35, 50)],
        id="K-same",
    ),
    pytest.param(
        PART4,
        J,
        ["modify", "previous", "confirm", "confirm"],
        [MZT],
        4,
        [
            MEZOR_OK,
            (MZ, 15, 20, "CONFIRMED", MZT, PERSON, None),
            (MZ, 35, 40, "CONFIRMED", MZT, PERSON, None),
        ],
        [SENT_MEZOR, SENT_MZT, (MZT, PERSON, 35, 46)],
        id="K-once",
    ),
]


class TestKeysAfterP:
    """Every key after [P] ends each place in the state of today, with the
    entities sent of today (controls, on the base and after the fix)."""

    @pytest.mark.parametrize(
        ("text", "names", "actions", "typed", "screens", "places", "sent"),
        KEY_CASES,
    )
    def test_key_after_p(
        self,
        text: str,
        names: Sequence[str],
        actions: Sequence[str],
        typed: Sequence[str],
        screens: int,
        places: list[Place],
        sent: list[tuple[str, str, int, int]],
    ) -> None:
        _, session = _review(text, names, actions, typed, screens)
        assert _places(session) == places
        assert _sent(session) == sent

    def test_k_type_e(self) -> None:
        """K-type-e: [T] LOCATION, [P], then [E] « Zorbal Quentrix Talbe »:
        the correction starts from the name as detected and drops the type
        change, so the place sends a PERSON. It pins
        today's behaviour, changed by Story 20.3
        (Known limitations 3); it does not say that behaviour is right."""
        _, session = _review(
            TWO,
            N2,
            ["change_type", "previous", "modify", "confirm"],
            [LOCATION, ZQT],
            4,
        )
        assert _places(session) == [_zq("MODIFIED", ZQT, PERSON), VM_TWO_OK]
        assert _sent(session) == [(ZQT, PERSON, 0, 15), SENT_VM_TWO]


# ---------------------------------------------------------------------------
# The names the end receives
# ---------------------------------------------------------------------------


P_TYPE = (
    TWO,
    N2,
    ["change_type", "previous", "confirm", "confirm"],
    [LOCATION],
    4,
)


class TestShownNames:
    """``_shown_names``: a retyped name lists itself before the old type's
    entry, so the end keeps the pseudonym its [P] screen showed."""

    def test_n_type(self) -> None:
        """N-type: [T] LOCATION, [P], Space."""
        _, session = _review(*P_TYPE)
        assert ValidationWorkflow._shown_names(session) == {
            (ZQ, LOCATION): [(ZQ, LOCATION), (ZQ, PERSON)],
            (VM, PERSON): [(VM, PERSON)],
        }

    def test_n_edit_type(self) -> None:
        """N-edit-type: [E], [P], [T] LOCATION, [P], Space."""
        _, session = _review(
            TWO,
            N2,
            ["modify", "previous", "change_type", "previous", "confirm", "confirm"],
            [ZQT, LOCATION],
            6,
        )
        assert ValidationWorkflow._shown_names(session) == {
            (ZQT, LOCATION): [(ZQT, LOCATION), (ZQ, PERSON)],
            (VM, PERSON): [(VM, PERSON)],
        }

    def test_n_end_keeps(self) -> None:
        """N-end-keeps: with a pseudonym drawn for the name as a LOCATION
        (its [P] screen) and one as a PERSON (its first screen), the end
        receives the LOCATION one first, and keeps it."""
        _, session = _review(*P_TYPE)
        location = _proposal(LOCATION, ZQ)
        person = _proposal(PERSON, ZQ)
        proposals = DocumentProcessor._review_proposals(
            ValidationWorkflow._shown_names(session),
            {(ZQ, LOCATION): location, (ZQ, PERSON): person},
            {},
        )
        assert proposals == {(ZQ, LOCATION): [location, person]}

    def test_n_edit(self) -> None:
        """N-edit (control): a corrected text keeps the pseudonym drawn for
        the name as detected, as today."""
        _, session = _review(
            EF, N2, ["modify", "previous", "confirm", "confirm"], [ZQT], 4
        )
        assert ValidationWorkflow._shown_names(session) == {
            (ZQT, PERSON): [(ZQ, PERSON)],
            (VM, PERSON): [(VM, PERSON)],
        }

    def test_n_no_p(self) -> None:
        """N-no-p (control): [T] LOCATION and no [P]; only the first screen's
        PERSON pseudonym was drawn, so the end receives today's list."""
        _, session = _review(TWO, N2, ["change_type", "confirm"], [LOCATION], 2)
        person = _proposal(PERSON, ZQ)
        proposals = DocumentProcessor._review_proposals(
            ValidationWorkflow._shown_names(session), {(ZQ, PERSON): person}, {}
        )
        assert proposals == {(ZQ, LOCATION): [person]}

    def test_n_same_type(self) -> None:
        """N-same-type: one [T] retypes both places of a group; the second
        place finds its name already listed, removes it and puts it back
        before the old type's entry."""
        _, session = _review(
            TWOSAME,
            N2,
            ["change_type", "previous", "confirm", "confirm"],
            [LOCATION],
            4,
        )
        assert ValidationWorkflow._shown_names(session) == {
            (ZQ, LOCATION): [(ZQ, LOCATION), (ZQ, PERSON)],
            (VM, PERSON): [(VM, PERSON)],
        }


# ---------------------------------------------------------------------------
# A real ``gdpr-pseudo process`` run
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
    """Finds every occurrence of each name given, as a PERSON or with the
    type given beside it, and drops an occurrence that lies inside a longer
    one it found."""

    def __init__(self, names: Sequence[str | tuple[str, str]]) -> None:
        self.names = [(n, PERSON) if isinstance(n, str) else n for n in names]

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        found: list[DetectedEntity] = []
        for name, entity_type in self.names:
            start = text.find(name)
            while start != -1:
                found.append(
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
        return [
            entity
            for entity in found
            if not any(
                other.start_pos <= entity.start_pos
                and entity.end_pos <= other.end_pos
                and other.end_pos - other.start_pos > entity.end_pos - entity.start_pos
                for other in found
            )
        ]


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


@dataclasses.dataclass
class Invoked:
    exit_code: int
    shown: str
    pressed: Keys
    texts: Typed
    output: Path


def _invoke_process(
    tmp_path: Path,
    db: Path,
    text: str,
    names: Sequence[str | tuple[str, str]],
    keys: Sequence[str],
    typed: Sequence[str],
    seed: int = SEED,
) -> Invoked:
    """One real ``gdpr-pseudo process`` run on ``text``, Enter at the
    summary then the keys given, nothing checked. The pseudonym library's
    draws come from ``random.Random(seed)`` (the orchestrator, Codex review
    2): a first name or a surname drawn twice makes the end draw again
    (Known limitations 4), so real draws would fail a screen-to-file
    comparison at random."""
    source, output = tmp_path / "in.txt", tmp_path / "out.txt"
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
            patch.object(secrets, "choice", new=random.Random(seed).choice)
        )
        stack.enter_context(patch.object(readchar, "readkey", new=pressed))
        stack.enter_context(patch.object(Prompt, "ask", new=texts))
        stack.enter_context(patch.object(Confirm, "ask", new=Answers()))
        size = stack.enter_context(
            patch.object(Console, "size", new_callable=PropertyMock)
        )
        size.return_value = _WIDE
        result = CliRunner().invoke(
            app,
            ["process", str(source), "--db", str(db), "-o", str(output)],
            env=ENV,
            catch_exceptions=False,
        )
    return Invoked(
        result.exit_code, _ANSI.sub("", result.output), pressed, texts, output
    )


def _checked(run: Invoked, screens: int) -> Run:
    """The preconditions of a run: exit code 0, every key read and no other,
    every typed text used, the file written, the screens expected; then the
    rows of each screen shown and the written text."""
    _pre(run.exit_code == 0, f"exit code {run.exit_code}: {run.shown!r}")
    _pre(not run.pressed.keys and run.pressed.extra == 0, "every key read, no other")
    _pre(not run.texts.texts, "every typed text used")
    _pre(run.output.is_file(), "the output file is written")
    found = [_rows(screen) for screen in _SCREEN.findall(run.shown)]
    _pre(len(found) == screens, f"{len(found)} screens read, not {screens}")
    return Run(found, run.output.read_text(encoding="utf-8"))


def _process(
    tmp_path: Path,
    db: Path,
    text: str,
    names: Sequence[str | tuple[str, str]],
    keys: Sequence[str],
    typed: Sequence[str],
    screens: int,
    seed: int = SEED,
) -> Run:
    """One real ``gdpr-pseudo process`` run, checked: the rows of each
    screen shown and the written text."""
    return _checked(
        _invoke_process(tmp_path, db, text, names, keys, typed, seed), screens
    )


def _pseudonym(rows: list[str]) -> str:
    """The value of a screen's « → Pseudonym: » row."""
    values = [
        r[len(PSEUDONYM_ROW) :].strip() for r in rows if r.startswith(PSEUDONYM_ROW)
    ]
    _pre(len(values) == 1, f"one pseudonym row in {rows!r}")
    return values[0]


def _without_pseudonym(rows: list[str]) -> list[str]:
    return [r for r in rows if not r.startswith(PSEUDONYM_ROW)]


def _label(row: str) -> str:
    return next(label for label in LABELS if row.startswith(label))


CHANGED_ZQT = [f"Entity: {ZQT}", f"Changed from: {ZQ} (PERSON)", "Type: PERSON"]
_OTHER_ROW = re.compile(
    rf"Other change: {MZ} → {MZT} \(PERSON\), pseudonym (?P<pseudonym>.+)"
)


class TestProcessRun:
    """A real ``gdpr-pseudo process``: the [P] screen shows the change, and
    the written text is the one the screens' pseudonyms make."""

    def test_p_run_type(self, tmp_path: Path, db: Path) -> None:
        """P-run-type: [T] LOCATION, [P], Space, Space."""
        run = _process(tmp_path, db, TWO, N2, ["t", "p", SPACE, SPACE], [LOCATION], 4)
        assert _without_pseudonym(run.screens[2]) == [
            f"Entity: {ZQ}",
            f"Changed from: {ZQ} (PERSON)",
            "Type: LOCATION",
        ]
        x, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        assert run.written == f"{x} et {y} ont signé."

    def test_p_run_edit(self, tmp_path: Path, db: Path) -> None:
        """P-run-edit: [E] « Zorbal Quentrix Talbe » (found), [P], Space,
        Space; « Talbe » is replaced with the name."""
        run = _process(tmp_path, db, EF, N2, ["e", "p", SPACE, SPACE], [ZQT], 4)
        assert _without_pseudonym(run.screens[2]) == CHANGED_ZQT
        x, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        assert run.written == f"{x} et {y} ont signé."

    def test_p_run_edit_custom(self, tmp_path: Path, db: Path) -> None:
        """P-run-edit-custom: [E], [P], [C] « Quilla Dorn », [P], Space,
        Space (the epic's "[E], [P] then [C]")."""
        run = _process(
            tmp_path,
            db,
            EF,
            N2,
            ["e", "p", "c", "p", SPACE, SPACE],
            [ZQT, QD],
            6,
        )
        assert _without_pseudonym(run.screens[4]) == CHANGED_ZQT
        assert _pseudonym(run.screens[4]) == QD
        y = _pseudonym(run.screens[5])
        assert run.written == f"{QD} et {y} ont signé."

    def test_p_run_custom_edit(self, tmp_path: Path, db: Path) -> None:
        """P-run-custom-edit: [C] « Quilla Dorn », [P], [E], [P], Space,
        Space (the epic's "[C], [P] then [E]"): the correction removed the
        custom pseudonym."""
        run = _process(
            tmp_path,
            db,
            TWO,
            N2,
            ["c", "p", "e", "p", SPACE, SPACE],
            [QD, ZQT],
            6,
        )
        assert _without_pseudonym(run.screens[4]) == CHANGED_ZQT
        x, y = _pseudonym(run.screens[4]), _pseudonym(run.screens[5])
        assert run.written == f"{x} et {y} ont signé."

    def test_p_run_mixed(self, tmp_path: Path, db: Path) -> None:
        """P-run-mixed: a group whose places differ after [E] « Mézor
        Talbe » (it reaches « Mézor » only), then [P], Space, Space: the
        « Other change » row shows the pseudonym the corrected place gets."""
        run = _process(tmp_path, db, PART, J, ["e", "p", SPACE, SPACE], [MZT], 4)
        screen = run.screens[2]
        assert [_label(row) for row in screen] == [
            "Entity:",
            "Also appears as:",
            "Type:",
            "→ Pseudonym:",
            "Other change:",
        ]
        other = _OTHER_ROW.fullmatch(screen[4])
        assert other is not None, screen[4]
        x, z = _pseudonym(screen), other.group("pseudonym")
        assert run.written == f"{x} a signé. {z} valide."

    def test_p_c1(self, tmp_path: Path, db: Path) -> None:
        """P-c1 (control): [C] « Quilla Dorn », [P], Space, Space."""
        run = _process(tmp_path, db, TWO, N2, ["c", "p", SPACE, SPACE], [QD], 4)
        assert run.screens[2] == _first(ZQ, QD)
        y = _pseudonym(run.screens[3])
        assert run.written == f"{QD} et {y} ont signé."

    def test_p_c2(self, tmp_path: Path, db: Path) -> None:
        """P-c2 (control): Space, Space."""
        run = _process(tmp_path, db, TWO, N2, [SPACE, SPACE], [], 2)
        x, y = _pseudonym(run.screens[0]), _pseudonym(run.screens[1])
        assert run.written == f"{x} et {y} ont signé."

    @pytest.mark.parametrize(
        "typed", [BRACKET_CLOSE, BRACKET_WORDS], ids=["close-tag", "bracket-words"]
    )
    def test_p_run_bracket_text(self, tmp_path: Path, db: Path, typed: str) -> None:
        """QA REL-202-01: a text typed with [E] that holds square brackets,
        then [P], Space, Space. The run ends and writes the file, and the [P]
        screen shows the text as typed (not read as Rich markup)."""
        invoked = _invoke_process(
            tmp_path, db, TWO, N2, ["e", "p", SPACE, SPACE], [typed]
        )
        assert (invoked.exit_code, invoked.output.is_file()) == (0, True)
        run = _checked(invoked, 4)
        assert _without_pseudonym(run.screens[2]) == [
            f"Entity: {typed}",
            f"Changed from: {ZQ} (PERSON)",
            "Type: PERSON",
        ]
        x, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        assert run.written == f"{x} et {y} ont signé."

    def test_p_run_two_groups_one_name(self, tmp_path: Path, db: Path) -> None:
        """Codex review 1, P1 #1: two groups corrected with [E] to the same
        name, « Quilla Dorn », then [P] back to the second, Space, Space. The
        end writes one pseudonym for the name at both places: the one the
        [P] screen shows."""
        run = _process(
            tmp_path,
            db,
            THREE_NAMES,
            [ZQ, VM, MZT],
            ["e", "e", "p", SPACE, SPACE],
            [QD, QD],
            5,
        )
        assert _without_pseudonym(run.screens[3]) == [
            f"Entity: {QD}",
            f"Changed from: {VM} (PERSON)",
            "Type: PERSON",
        ]
        x, z = _pseudonym(run.screens[3]), _pseudonym(run.screens[4])
        assert run.written == f"{x} et {x} ont signé. {z} aussi."

    def test_p_run_custom_on_other_place(self, tmp_path: Path, db: Path) -> None:
        """Codex review 1, P1 #2: [E] « Mézor Talbe » on a joined group
        (it reaches « Mézor » only), [C] « Quilla Dorn » on « MEZOR » sent
        back, then [P], [P], Space ×3. The custom pseudonym is written at
        « MEZOR » only; the [P] screen of the corrected group shows the
        pseudonym written for « Mézor Talbe »."""
        run = _process(
            tmp_path,
            db,
            PART2_ZQ,
            [MZ, MEZOR, ZQ],
            ["e", "c", "p", "p", SPACE, SPACE, SPACE],
            [MZT, QD],
            7,
        )
        assert _without_pseudonym(run.screens[4]) == [
            f"Entity: {MZT} (2 occurrences)",
            f"Changed from: {MZ} (PERSON)",
            f"Also appears as: {MEZOR}",
            "Type: PERSON",
        ]
        x, z = _pseudonym(run.screens[4]), _pseudonym(run.screens[6])
        assert run.written == f"{x} a signé. {QD} valide. {z} aussi."

    def _surname_first(self, tmp_path: Path, db: Path) -> Run:
        """Codex review 2: « Quentrix » then « Zorbal Quentrix », one group
        shown as « Zorbal Quentrix » (the detector gives the places in the
        order of the text, as a real one does); [E] « Quilla Dorn » on it,
        [P] from « Vorlan Mestrix », Space, Space."""
        run = _process(
            tmp_path,
            db,
            SURNAME_FIRST,
            [SURNAME, ZQ, VM],
            ["e", "p", SPACE, SPACE],
            [QD],
            4,
        )
        _pre(
            _without_pseudonym(run.screens[0])
            == [
                f"Entity: {ZQ} (2 occurrences)",
                f"Also appears as: {SURNAME}",
                "Type: PERSON",
            ],
            f"one group shown as the full name: {run.screens[0]!r}",
        )
        return run

    def test_p_run_surname_first(self, tmp_path: Path, db: Path) -> None:
        """Codex review 2: the [P] screen shows the pseudonym the end writes
        at both places of the corrected group."""
        run = self._surname_first(tmp_path, db)
        assert _without_pseudonym(run.screens[2]) == [
            f"Entity: {QD} (2 occurrences)",
            f"Changed from: {ZQ} (PERSON)",
            f"Also appears as: {SURNAME}",
            "Type: PERSON",
        ]
        x, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        assert run.written == f"{x} a signé. {x} valide. {y} aussi."

    def test_p_run_surname_first_file(self, tmp_path: Path, db: Path) -> None:
        """Codex review 2, control of the written file: as before this story,
        both corrected places get the pseudonym the first screen showed for
        « Zorbal Quentrix » (a correction keeps the pseudonym shown, Story
        11.5); passes on the base package."""
        run = self._surname_first(tmp_path, db)
        x, y = _pseudonym(run.screens[0]), _pseudonym(run.screens[1])
        assert run.written == f"{x} a signé. {x} valide. {y} aussi."

    @TESTS_FIRST
    def test_p_run_retyped_then_corrected(self, tmp_path: Path, db: Path) -> None:
        """QA REQ-202-02 (xtype): [T] LOCATION on « Zorbal Quentrix » in the
        PERSON list, Space; in the LOCATION list [E] « Zorbal Quentrix » on
        « Talbe », [P], Space, Space. One name at two places: the [P] screen
        shows the pseudonym the end writes there."""
        run = _process(
            tmp_path,
            db,
            MULTI,
            [ZQ, VM, (TALBE, LOCATION), (MZ, LOCATION)],
            ["t", SPACE, "e", "p", SPACE, SPACE],
            [LOCATION, ZQ],
            6,
        )
        assert _without_pseudonym(run.screens[4]) == [
            f"Entity: {ZQ}",
            f"Changed from: {TALBE} (LOCATION)",
            "Type: LOCATION",
        ]
        x, y = _pseudonym(run.screens[4]), _pseudonym(run.screens[1])
        m = _pseudonym(run.screens[5])
        assert run.written == f"{x} et {y} ont signé à {x} et à {m}."

    @TESTS_FIRST
    def test_p_run_retyped_shown_then_corrected(self, tmp_path: Path, db: Path) -> None:
        """QA REQ-202-02 (xtypeP): as the case above, with [P] after the
        [T] in the PERSON list too. Two [P] screens for one name, one per
        place: each shows the pseudonym the end writes at its place."""
        run = _process(
            tmp_path,
            db,
            MULTI,
            [ZQ, VM, (TALBE, LOCATION), (MZ, LOCATION)],
            ["t", "p", SPACE, SPACE, "e", "p", SPACE, SPACE],
            [LOCATION, ZQ],
            8,
        )
        assert _without_pseudonym(run.screens[6]) == [
            f"Entity: {ZQ}",
            f"Changed from: {TALBE} (LOCATION)",
            "Type: LOCATION",
        ]
        first, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        x, m = _pseudonym(run.screens[6]), _pseudonym(run.screens[7])
        assert run.written == f"{first} et {y} ont signé à {x} et à {m}."

    @TESTS_FIRST
    def test_p_run_retyped_org_then_corrected(self, tmp_path: Path, db: Path) -> None:
        """QA REQ-202-02 (xtypeOrg): Space, Space in the PERSON list; [T]
        LOCATION on « Talbe » in the ORG list; in the LOCATION list [E]
        « Talbe » on « Mézor », [P], Space, Space."""
        run = _process(
            tmp_path,
            db,
            MULTI_ORG,
            [ZQ, VM, (TALBE, "ORG"), (MZ, LOCATION), (QD, LOCATION)],
            [SPACE, SPACE, "t", "e", "p", SPACE, SPACE],
            [LOCATION, TALBE],
            7,
        )
        assert _without_pseudonym(run.screens[5]) == [
            f"Entity: {TALBE}",
            f"Changed from: {MZ} (LOCATION)",
            "Type: LOCATION",
        ]
        z, y = _pseudonym(run.screens[0]), _pseudonym(run.screens[1])
        x, q = _pseudonym(run.screens[5]), _pseudonym(run.screens[6])
        assert run.written == f"{z} et {y} ont signé chez {x} à {x} et à {q}."

    def test_p_run_rejected_group_among_senders(self, tmp_path: Path, db: Path) -> None:
        """QA TEST-202-02 (control): two groups corrected with [E] to
        « Mézor Talbe »; [P], [P] back to the first, [R], [P] back to it
        again, Space ×3. The rejected group on screen still counts: its [P]
        screen shows the pseudonym the end writes at both places."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["e", "e", "p", "p", "r", "p", SPACE, SPACE, SPACE],
            [MZT, MZT],
            9,
        )
        assert _without_pseudonym(run.screens[6]) == [
            f"Entity: {MZT}",
            f"Changed from: {ZQ} (PERSON)",
            "Type: PERSON",
        ]
        x, q = _pseudonym(run.screens[6]), _pseudonym(run.screens[8])
        assert run.written == f"{x} et {x} ont signé. {q} aussi."

    def test_p_run_two_customs_one_name(self, tmp_path: Path, db: Path) -> None:
        """QA TEST-202-02 (control): two groups corrected with [E] to
        « Mézor Talbe », each given its own [C] (« Quilla Dorn », then
        « Dorn Quilla » on the first): the end keeps the first in the order
        of the text, and both [P] screens show it."""
        run = _process(
            tmp_path,
            db,
            THREE_MEZOR,
            [ZQ, VM, MEZOR],
            ["e", "e", "p", "c", "p", "p", "c", "p", SPACE, SPACE, SPACE],
            [MZT, MZT, QD, DQ],
            11,
        )
        assert _without_pseudonym(run.screens[8]) == [
            f"Entity: {MZT}",
            f"Changed from: {ZQ} (PERSON)",
            "Type: PERSON",
        ]
        first, second = _pseudonym(run.screens[8]), _pseudonym(run.screens[9])
        m = _pseudonym(run.screens[10])
        assert run.written == f"{first} et {second} ont signé. {m} aussi."
