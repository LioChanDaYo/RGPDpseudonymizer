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

import csv
import dataclasses
import io
import json
import logging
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
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.exceptions import CustomPseudonymError
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.validation import workflow as workflow_module
from gdpr_pseudonymizer.validation.models import ValidationSession
from gdpr_pseudonymizer.validation.ui import ReviewScreen
from gdpr_pseudonymizer.validation.workflow import (
    ADD_MISSED_NAME_QUESTION,
    ValidationWorkflow,
)

CODEX_A1_FIRST = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "Story 20.2 tests first: Codex amendment review 1, a pin that moves a"
        " counter or a component left unpinned"
    ),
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
# Story 20.2, Amendment v1.4 (QA REQ-202-04): names sharing a part, a lone
# surname, a detected span too long, a name found as a person and a place
VQ = "Vorlan Quentrix"
MIRROR_DET = "Mézor a signé. Vorlan Mestrix valide. Quilla Dorn aussi."
MIRROR_SUR = "Quentrix a signé. Vorlan Mestrix valide. Quilla Dorn aussi."
OVER_SPAN = "Zorbal Quentrix a signé. Quentrix valide. Vorlan Mestrix aussi."
SPAN = "Quentrix valide"
SAME_TWO_TYPES = "Zorbal Quentrix et Vorlan Mestrix ont signé à Zorbal Quentrix."
STORE_ZQT = "Zorbal Quentrix Talbe signe."
# Codex amendment review 1: a lone surname taken from a name retyped and never
# shown again; two names retyped to ORG beside a third
MESTRIX = "Mestrix"
ZORBAVILLE = "Zorbaville"
LONE_PART = "Vorlan Mestrix a signé. Mestrix valide. Zorbaville aussi."
TWO_ORG = "Zorbal Quentrix et Vorlan Mestrix ont signé à Talbe."
REJECTED_THEN_RETYPED = (
    "Vorlan Mestrix et Zorbal Quentrix ont signé. Quilla Dorn à Talbe."
)
_SENTENCES = re.compile(
    r"(?P<first>.+) a signé\. (?P<second>.+) valide\. (?P<third>.+) aussi\."
)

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
# A name the fake detector finds: its text, with its type, with the rank
# of its one occurrence
Names = Sequence[str | tuple[str, str] | tuple[str, str, int]]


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
    type given beside it (and, given a third item, its occurrence of that
    rank only), drops an occurrence that lies inside a longer one it found,
    and gives them in the order of the text, as a real detector does."""

    def __init__(self, names: Names) -> None:
        self.names = [
            (n, PERSON, None) if isinstance(n, str) else (*n, None)[:3] for n in names
        ]

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        found: list[DetectedEntity] = []
        for name, entity_type, rank in self.names:
            start, seen = text.find(name), -1
            while start != -1:
                seen += 1
                if rank is not None and seen != rank:
                    start = text.find(name, start + 1)
                    continue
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
    shown: str = ""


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
    names: Names,
    keys: Sequence[str],
    typed: Sequence[str],
    seed: int = SEED,
    *,
    command: str = "process",
    source_name: str = "in.txt",
    output_name: str = "out.txt",
    patches: Sequence[Any] = (),
    theme: str | None = None,
) -> Invoked:
    """One real ``gdpr-pseudo process`` run on ``text``, Enter at the
    summary then the keys given, nothing checked. The pseudonym library's
    draws come from ``random.Random(seed)`` (the orchestrator, Codex review
    2): a first name or a surname drawn twice makes the end draw again
    (Known limitations 4), so real draws would fail a screen-to-file
    comparison at random.

    ``command`` « batch » runs ``batch --workers 1`` on a folder holding the
    one document; ``patches`` are entered around the run. ``theme``: the
    ``--theme`` given, if any."""
    if command == "batch":
        folder, written = tmp_path / "batch_in", tmp_path / "batch_out"
        folder.mkdir()
        source = folder / source_name
        args = ["batch", str(folder), "--db", str(db), "-o", str(written)]
        args += ["--workers", "1"]
    else:
        source, output = tmp_path / source_name, tmp_path / output_name
        args = ["process", str(source), "--db", str(db), "-o", str(output)]
    if theme is not None:
        args += ["--theme", theme]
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
        for extra in patches:
            stack.enter_context(extra)
        result = CliRunner().invoke(app, args, env=ENV, catch_exceptions=False)
    if command == "batch":
        output = next(iter(sorted(written.glob(f"*{source.suffix}"))), written / "none")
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
    return Run(found, run.output.read_text(encoding="utf-8"), run.shown)


def _process(
    tmp_path: Path,
    db: Path,
    text: str,
    names: Names,
    keys: Sequence[str],
    typed: Sequence[str],
    screens: int,
    seed: int = SEED,
    **options: Any,
) -> Run:
    """One real ``gdpr-pseudo process`` run (``options``: those of
    ``_invoke_process``), checked: the rows of each screen shown and the
    written text."""
    return _checked(
        _invoke_process(tmp_path, db, text, names, keys, typed, seed, **options),
        screens,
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


# ---------------------------------------------------------------------------
# Amendment v1.4 (QA REQ-202-04): the [P] screen asks the end's dry run
# ---------------------------------------------------------------------------


def _detected(rows: list[str]) -> str:
    """The text a screen's place was detected as: its « Changed from » text,
    else its « Entity » text, without the type or the count."""
    for row in rows:
        if row.startswith("Changed from: "):
            return re.sub(r" \(\w+\)$", "", row[len("Changed from: ") :])
    entity = next((row for row in rows if row.startswith("Entity: ")), None)
    _pre(entity is not None, f"an « Entity » row in {rows!r}")
    assert entity is not None
    return re.sub(r" \(\d+ occurrences\)$", "", entity[len("Entity: ") :])


def _last(run: Run, name: str) -> str:
    """The pseudonym of the last screen naming a place detected as ``name``
    (QA's ``S.L``)."""
    hits = [rows for rows in run.screens if _detected(rows) == name]
    _pre(bool(hits), f"a screen of {name!r}")
    return _pseudonym(hits[-1])


def _log_events(caplog: pytest.LogCaptureFixture, event: str) -> list[dict[str, Any]]:
    """The structured log lines named ``event``, in order."""
    events = []
    for record in caplog.records:
        try:
            line = json.loads(record.getMessage())
        except ValueError:
            continue
        if isinstance(line, dict) and line.get("event") == event:
            events.append(line)
    return events


def _counting(owner: type, method: str, calls: list[Any]) -> Any:
    """A patch of ``owner.method`` that records the type of each object it is
    called on, then calls the method."""
    original = getattr(owner, method)

    def counted(self: Any, *args: Any, **kwargs: Any) -> Any:
        calls.append(self)
        return original(self, *args, **kwargs)

    return patch.object(owner, method, new=counted)


def _in_dry_run(ctx: Any) -> bool:
    """Whether ``ctx`` is the dry run's context (its repository saves
    nothing)."""
    return type(ctx.mapping_repo).__name__ == "_DryMappingRepository"


class _Unreadable:
    """A result whose every field raises when read."""

    def __getattr__(self, name: str) -> Any:
        raise RuntimeError("unreadable")


def _dry_run_patch(make: Any) -> Any:
    """A patch of ``_resolve_pseudonyms`` that, in the dry run only, returns
    ``make(original result)`` or raises what ``make`` raises."""
    original = DocumentProcessor._resolve_pseudonyms

    def resolve(self: Any, ctx: Any, *args: Any, **kwargs: Any) -> Any:
        if _in_dry_run(ctx):
            return make(original(self, ctx, *args, **kwargs))
        return original(self, ctx, *args, **kwargs)

    return patch.object(DocumentProcessor, "_resolve_pseudonyms", new=resolve)


def _failing_dry_run() -> Any:
    """A patch of ``_resolve_pseudonyms`` that raises in the dry run only,
    before it draws anything: the [P] screen falls back to its own rule."""
    original = DocumentProcessor._resolve_pseudonyms

    def resolve(self: Any, ctx: Any, *args: Any, **kwargs: Any) -> Any:
        if _in_dry_run(ctx):
            raise CustomPseudonymError("refused in the dry run")
        return original(self, ctx, *args, **kwargs)

    return patch.object(DocumentProcessor, "_resolve_pseudonyms", new=resolve)


def _raise_custom(result: Any) -> Any:
    raise CustomPseudonymError("refused in the dry run")


def _unreadable(result: Any) -> Any:
    return _Unreadable()


MIRROR_DET_N = [MZ, VM, QD]
MIRROR_DET_KEYS = [SPACE, "e", "p", SPACE, SPACE]


class TestDryRun:
    """Amendment v1.4 (QA REQ-202-04): a [P] screen of a changed group shows
    what the end's dry run writes, its rules included (a shared first name or
    surname, a lone name, a stored name). Seeded real ``process`` runs; each
    compares the whole written text with the text its screens make, as QA's
    oracle does."""

    def test_d_mirror_det(self, tmp_path: Path, db: Path) -> None:
        """D-mirror-det: a lone « Mézor », and « Vorlan Mestrix » corrected
        to « Mézor Talbe », then [P], Space, Space."""
        run = _process(
            tmp_path, db, MIRROR_DET, MIRROR_DET_N, MIRROR_DET_KEYS, [MZT], 5
        )
        assert run.written == (
            f"{_last(run, MZ)} a signé. {_last(run, VM)} valide."
            f" {_last(run, QD)} aussi."
        )

    def test_d_shared_sur(self, tmp_path: Path, db: Path) -> None:
        """D-shared-sur: two names corrected to « Mézor Talbe » and « Zorbal
        Quentrix Talbe » (one surname), [P], [P], Space ×3."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["e", "e", "p", "p", SPACE, SPACE, SPACE],
            [MZT, ZQT],
            7,
        )
        assert run.written == (
            f"{_last(run, ZQ)} et {_last(run, VM)} ont signé. {_last(run, QD)} aussi."
        )

    def test_d_retype_lone(self, tmp_path: Path, db: Path) -> None:
        """D-retype-lone: « Vorlan Mestrix » corrected to « Mézor Talbe »;
        in the LOCATION list [T] PERSON on « Talbe », [P], Space, Space."""
        run = _process(
            tmp_path,
            db,
            MULTI,
            [ZQ, VM, (TALBE, LOCATION), (MZ, LOCATION)],
            [SPACE, "e", "t", "p", SPACE, SPACE],
            [MZT, PERSON],
            6,
        )
        assert run.written == (
            f"{_last(run, ZQ)} et {_last(run, VM)} ont signé à {_last(run, TALBE)}"
            f" et à {_last(run, MZ)}."
        )

    def test_d_mirror_e(self, tmp_path: Path, db: Path) -> None:
        """D-mirror-e: « Zorbal Quentrix » corrected to « Mézor » and
        « Vorlan Mestrix » to « Mézor Talbe », [P], Space, Space."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["e", "e", "p", SPACE, SPACE],
            [MZ, MZT],
            5,
        )
        assert run.written == (
            f"{_last(run, ZQ)} et {_last(run, VM)} ont signé. {_last(run, QD)} aussi."
        )

    def test_d_lone_sur(self, tmp_path: Path, db: Path) -> None:
        """D-lone-sur (Known limitations 6): Space on « Zorbal Quentrix »,
        « Vorlan Mestrix » corrected to « Quentrix », [P], Space, Space."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            [SPACE, "e", "p", SPACE, SPACE],
            [SURNAME],
            5,
        )
        assert run.written == (
            f"{_last(run, ZQ)} et {_last(run, VM)} ont signé. {_last(run, QD)} aussi."
        )

    def test_d_lone_first(self, tmp_path: Path, db: Path) -> None:
        """D-lone-first (Known limitations 6): as D-lone-sur, corrected to
        « Zorbal »."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            [SPACE, "e", "p", SPACE, SPACE],
            ["Zorbal"],
            5,
        )
        assert run.written == (
            f"{_last(run, ZQ)} et {_last(run, VM)} ont signé. {_last(run, QD)} aussi."
        )

    def test_d_over_span(self, tmp_path: Path, db: Path) -> None:
        """D-over-span (Known limitations 6): « Quentrix valide » detected,
        corrected to « Quentrix » after Space on « Zorbal Quentrix »."""
        run = _process(
            tmp_path,
            db,
            OVER_SPAN,
            [ZQ, SPAN, VM],
            [SPACE, "e", "p", SPACE, SPACE],
            [SURNAME],
            5,
        )
        assert run.written == (
            f"{_last(run, ZQ)} a signé. {_last(run, SPAN)} valide."
            f" {_last(run, VM)} aussi."
        )

    def test_d_stored(self, tmp_path: Path, db: Path) -> None:
        """D-stored (Known limitations 1): a first run stores « Zorbal
        Quentrix Talbe »; then « Zorbal Quentrix » corrected to it, [P],
        Space, Space: the [P] screen shows the stored pseudonym written."""
        _process(
            tmp_path,
            db,
            STORE_ZQT,
            [ZQT],
            [SPACE],
            [],
            1,
            source_name="first.txt",
            output_name="first_out.txt",
        )
        run = _process(tmp_path, db, EF, N2, ["e", "p", SPACE, SPACE], [ZQT], 4)
        assert run.written == (
            f"{_pseudonym(run.screens[2])} et {_pseudonym(run.screens[3])} ont signé."
        )

    def test_d_batch(self, tmp_path: Path, db: Path) -> None:
        """D-batch: D-shared-sur through ``batch --workers 1``."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["e", "e", "p", "p", SPACE, SPACE, SPACE],
            [MZT, ZQT],
            7,
            command="batch",
            source_name="doc.txt",
        )
        assert run.written == (
            f"{_last(run, ZQ)} et {_last(run, VM)} ont signé. {_last(run, QD)} aussi."
        )

    def test_d_read_once(self, tmp_path: Path, db: Path) -> None:
        """D-read-once: three [P] screens of a changed group, then Shift+A.
        The stored rows are read three times in the run: the review's
        context, the dry run's once for the document, the end (two before
        the dry run)."""
        reads: list[Any] = []
        run = _process(
            tmp_path,
            db,
            TWO,
            N2,
            ["e", "p", "n", "p", "n", "p", "A"],
            [ZQT],
            7,
            patches=[_counting(SQLiteMappingRepository, "find_all", reads)],
        )
        _pre(bool(run.written), "the file is written")
        assert len(reads) == 3

    def test_d_error(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """D-error: the dry run raises (a custom pseudonym refused): the
        review goes on, the [P] screen keeps the rule without the dry run (the
        pseudonym drawn for « Vorlan Mestrix »), the run ends and the failure
        is logged with the exception type only."""
        assert hasattr(DocumentProcessor, "_build_written_preview_hook")
        caplog.set_level(logging.INFO)
        invoked = _invoke_process(
            tmp_path,
            db,
            MIRROR_DET,
            MIRROR_DET_N,
            MIRROR_DET_KEYS,
            [MZT],
            patches=[_dry_run_patch(_raise_custom)],
        )
        assert invoked.exit_code == 0
        run = _checked(invoked, 5)
        assert _pseudonym(run.screens[3]) == _pseudonym(run.screens[1])
        failed = _log_events(caplog, "cli_dry_run_failed")
        assert [line.get("exc_type") for line in failed] == ["CustomPseudonymError"]

    def test_d_error_answer(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """D-error, the answer (the orchestrator, from the PO's notes): the
        dry run ends but reading its result raises: the hook's guard covers
        finding the answer and the pin too, so the review goes on with the
        rule without the dry run."""
        assert hasattr(DocumentProcessor, "_build_written_preview_hook")
        caplog.set_level(logging.INFO)
        invoked = _invoke_process(
            tmp_path,
            db,
            MIRROR_DET,
            MIRROR_DET_N,
            MIRROR_DET_KEYS,
            [MZT],
            patches=[_dry_run_patch(_unreadable)],
        )
        assert invoked.exit_code == 0
        run = _checked(invoked, 5)
        assert _pseudonym(run.screens[3]) == _pseudonym(run.screens[1])
        failed = _log_events(caplog, "cli_dry_run_failed")
        assert [line.get("exc_type") for line in failed] == ["RuntimeError"]

    def test_d_dry_run_marked(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The dry run's log lines carry ``dry_run`` (the orchestrator, from
        the PO's notes): its « entities_saved_batch » counts rows it never
        saved; the end's own line carries no mark."""
        caplog.set_level(logging.INFO)
        run = _process(
            tmp_path, db, MIRROR_DET, MIRROR_DET_N, MIRROR_DET_KEYS, [MZT], 5
        )
        _pre(bool(run.written), "the file is written")
        saved = _log_events(caplog, "entities_saved_batch")
        assert [line.get("dry_run") for line in saved] == [True, None]

    def test_d_pend_back(self, tmp_path: Path, db: Path) -> None:
        """D-pend-back: [N] past « Zorbal Quentrix », « Vorlan Mestrix »
        corrected to « Vorlan Quentrix » (one surname), [P], Space, then [P]
        [P] back to « Zorbal Quentrix » and Space on every name: the pending
        place counted as kept is the case of the rule."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["n", "e", "p", SPACE, "p", "p", SPACE, SPACE, SPACE],
            [VQ],
            9,
        )
        assert run.written == (
            f"{_last(run, ZQ)} et {_last(run, VM)} ont signé. {_last(run, QD)} aussi."
        )

    def test_d_tabular(self, tmp_path: Path, db: Path) -> None:
        """D-tabular: D-mirror-det on a ``.csv``, one sentence a cell, a
        second column « x » keeping the comma as delimiter."""
        cells = MIRROR_DET.replace(". ", ".\n").splitlines()
        text = "".join(f'"{cell}",x\n' for cell in cells)
        run = _process(
            tmp_path,
            db,
            text,
            MIRROR_DET_N,
            MIRROR_DET_KEYS,
            [MZT],
            5,
            source_name="in.csv",
            output_name="out.csv",
        )
        written = [row[0] for row in csv.reader(io.StringIO(run.written)) if row]
        assert written == [
            f"{_last(run, MZ)} a signé.",
            f"{_last(run, VM)} valide.",
            f"{_last(run, QD)} aussi.",
        ]

    def test_d_c_boundary(self, tmp_path: Path, db: Path) -> None:
        """D-c-boundary (control): a lone « Quentrix », and « Vorlan
        Mestrix » corrected to « Zorbal Quentrix »."""
        run = _process(
            tmp_path,
            db,
            MIRROR_SUR,
            [SURNAME, VM, QD],
            [SPACE, "e", "p", SPACE, SPACE],
            [ZQ],
            5,
        )
        assert run.written == (
            f"{_last(run, SURNAME)} a signé. {_last(run, VM)} valide."
            f" {_last(run, QD)} aussi."
        )

    def test_d_c_pend_skip(self, tmp_path: Path, db: Path) -> None:
        """D-c-pend-skip (control): [N] past « Zorbal Quentrix », left
        pending and so in clear; « Vorlan Mestrix » corrected to « Vorlan
        Quentrix », [P], Space, Space."""
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["n", "e", "p", SPACE, SPACE],
            [VQ],
            5,
        )
        assert run.written == (
            f"{ZQ} et {_last(run, VM)} ont signé. {_last(run, QD)} aussi."
        )

    def test_d_c_plain(self, tmp_path: Path, db: Path) -> None:
        """D-c-plain (control): Space, Space."""
        run = _process(tmp_path, db, TWO, N2, [SPACE, SPACE], [], 2)
        assert run.written == (
            f"{_pseudonym(run.screens[0])} et {_pseudonym(run.screens[1])} ont signé."
        )

    def test_d_c_same(self, tmp_path: Path, db: Path) -> None:
        """D-c-same (control): « Zorbal Quentrix » found as a person and, at
        its second place, as a place; [T] LOCATION on the person, [P], Space
        ×3: the two screens of the name and the file agree. Seed 7, not 202: at
        202 the first visit's own draw happens to equal the pinned value
        (« Toulon » both), which hid mutant DM2 (the assigner ignoring the
        pin)."""
        run = _process(
            tmp_path,
            db,
            SAME_TWO_TYPES,
            [(ZQ, PERSON, 0), VM, (ZQ, LOCATION, 1)],
            ["t", "p", SPACE, SPACE, SPACE],
            [LOCATION],
            5,
            seed=7,
        )
        assert run.written == (
            f"{_pseudonym(run.screens[2])} et {_pseudonym(run.screens[3])}"
            f" ont signé à {_pseudonym(run.screens[4])}."
        )

    def test_d_c_no_p(self, tmp_path: Path, db: Path) -> None:
        """D-c-no-p (control): D-shared-sur's corrections without [P]: the
        end runs once, no dry run without a [P] screen of a changed group."""
        runs: list[Any] = []
        run = _process(
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["e", "e", SPACE],
            [MZT, ZQT],
            3,
            patches=[_counting(DocumentProcessor, "_resolve_pseudonyms", runs)],
        )
        _pre(bool(run.written), "the file is written")
        assert len(runs) == 1

    def test_d_pend_accept(self, tmp_path: Path, db: Path) -> None:
        """D-pend-accept: [N] past « Zorbal Quentrix », « Vorlan Mestrix »
        corrected to « Vorlan Quentrix » (one surname), [P], then Shift+A,
        which keeps the place left pending: the [P] screen, shown while it
        was pending, counted it as kept."""
        run = _process(tmp_path, db, THREE, [ZQ, VM, QD], ["n", "e", "p", "A"], [VQ], 4)
        assert run.written == (
            f"{_pseudonym(run.screens[0])} et {_pseudonym(run.screens[3])} ont"
            f" signé. {_pseudonym(run.screens[2])} aussi."
        )


def _fallback_run(
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
    db: Path,
    text: str,
    names: Names,
    keys: Sequence[str],
    typed: Sequence[str],
    screens: int,
) -> Run:
    """A run whose dry run fails each time: the [P] screens show the rule
    without it (the fallback). Checked first: the hook exists, and the
    failures are logged."""
    assert hasattr(DocumentProcessor, "_build_written_preview_hook")
    caplog.set_level(logging.INFO)
    run = _process(
        tmp_path, db, text, names, keys, typed, screens, patches=[_failing_dry_run()]
    )
    failed = _log_events(caplog, "cli_dry_run_failed")
    assert failed and {line.get("exc_type") for line in failed} == {
        "CustomPseudonymError"
    }
    return run


class TestFallback:
    """The rule a [P] screen keeps when the dry run fails (Amendment v1.4,
    the hook's guard): the earlier cases that saw it, run with the dry run
    made to raise, so that its order (the end's list, the drawn entry, the
    places on screen) is still seen in ``process`` runs."""

    def test_f_retyped_then_corrected(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """QA REQ-202-02 (xtype) with the dry run failing."""
        run = _fallback_run(
            caplog,
            tmp_path,
            db,
            MULTI,
            [ZQ, VM, (TALBE, LOCATION), (MZ, LOCATION)],
            ["t", SPACE, "e", "p", SPACE, SPACE],
            [LOCATION, ZQ],
            6,
        )
        x, y = _pseudonym(run.screens[4]), _pseudonym(run.screens[1])
        m = _pseudonym(run.screens[5])
        assert run.written == f"{x} et {y} ont signé à {x} et à {m}."

    def test_f_two_groups_one_name(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Codex review 1, P1 #1 (two groups corrected to one name) with the
        dry run failing."""
        run = _fallback_run(
            caplog,
            tmp_path,
            db,
            THREE_NAMES,
            [ZQ, VM, MZT],
            ["e", "e", "p", SPACE, SPACE],
            [QD, QD],
            5,
        )
        x, z = _pseudonym(run.screens[3]), _pseudonym(run.screens[4])
        assert run.written == f"{x} et {x} ont signé. {z} aussi."

    def test_f_surname_first(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Codex review 2 (a surname before its full name) with the dry run
        failing."""
        run = _fallback_run(
            caplog,
            tmp_path,
            db,
            SURNAME_FIRST,
            [SURNAME, ZQ, VM],
            ["e", "p", SPACE, SPACE],
            [QD],
            4,
        )
        x, y = _pseudonym(run.screens[2]), _pseudonym(run.screens[3])
        assert run.written == f"{x} a signé. {x} valide. {y} aussi."

    def test_f_rejected_group_among_senders(
        self, tmp_path: Path, db: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        """QA TEST-202-02 (a rejected group on screen among two senders) with
        the dry run failing."""
        run = _fallback_run(
            caplog,
            tmp_path,
            db,
            THREE,
            [ZQ, VM, QD],
            ["e", "e", "p", "p", "r", "p", SPACE, SPACE, SPACE],
            [MZT, MZT],
            9,
        )
        x, q = _pseudonym(run.screens[6]), _pseudonym(run.screens[8])
        assert run.written == f"{x} et {x} ont signé. {q} aussi."


def _sentences(written: str) -> dict[str, str]:
    """The three names written in ``LONE_PART``'s sentences."""
    match = _SENTENCES.fullmatch(written)
    _pre(match is not None, f"three sentences in {written!r}")
    assert match is not None
    return match.groupdict()


LONE_PART_N = [(VM, LOCATION), (MESTRIX, LOCATION), (ZORBAVILLE, LOCATION)]


class TestCodexAmendment:
    """Codex amendment review 1: a pseudonym the end writes from a part of
    another name (a lone surname) is the one its [P] screen showed, whatever
    the theme; a pin does not move the value of a name no screen shows."""

    @CODEX_A1_FIRST
    def test_c_component_neutral_id(self, tmp_path: Path, db: Path) -> None:
        """P1 #1 with ``--theme neutral_id``: « Vorlan Mestrix » and
        « Mestrix », found as places, retyped to PERSON; [P], [N], [P],
        Space, Space. « Mestrix » is written with a part of « Vorlan
        Mestrix »'s value: its last [P] screen shows what is written."""
        run = _process(
            tmp_path,
            db,
            LONE_PART,
            LONE_PART_N,
            ["t", "t", "p", "n", "p", SPACE, SPACE],
            [PERSON, PERSON],
            7,
            theme="neutral_id",
        )
        written = _sentences(run.written)
        assert (written["second"], written["third"]) == (
            _last(run, MESTRIX),
            _last(run, ZORBAVILLE),
        )

    @CODEX_A1_FIRST
    def test_c_component_one_p(self, tmp_path: Path, db: Path) -> None:
        """P1 #1 with the default theme, one [P]: the same retypes, [P],
        Space, Space. The name the part comes from is drawn at the end; the
        [P] screen of « Mestrix » shows the part written."""
        run = _process(
            tmp_path,
            db,
            LONE_PART,
            LONE_PART_N,
            ["t", "t", "p", SPACE, SPACE],
            [PERSON, PERSON],
            5,
        )
        written = _sentences(run.written)
        assert (written["second"], written["third"]) == (
            _last(run, MESTRIX),
            _last(run, ZORBAVILLE),
        )

    @CODEX_A1_FIRST
    def test_c_unrelated_counter(self, tmp_path: Path, db: Path) -> None:
        """P1 #2 with ``--theme neutral_id``: « Zorbal Quentrix » and
        « Vorlan Mestrix », found as places, retyped to ORG; [P] back to the
        second, Space, Space. « Zorbal Quentrix », shown on no [P] screen,
        keeps the first ORG number, as the base writes it; the second gets
        what its screen showed."""
        run = _process(
            tmp_path,
            db,
            TWO_ORG,
            [(ZQ, LOCATION), (VM, LOCATION), (TALBE, LOCATION)],
            ["t", "t", "p", SPACE, SPACE],
            ["ORG", "ORG"],
            5,
            theme="neutral_id",
        )
        assert run.written == (
            f"ORG-001 et {_last(run, VM)} ont signé à {_last(run, TALBE)}."
        )

    @CODEX_A1_FIRST
    def test_c_counter_order(self, tmp_path: Path, db: Path) -> None:
        """Codex amendment review 1, the counters, with ``--theme neutral_id``:
        Space on « Vorlan Mestrix » (`PER-001`), [R] on « Zorbal Quentrix »
        (its `PER-002`, shown on its first screen, is never written); in the
        place list « Quilla Dorn » retyped to PERSON, [P], Space, Space. Its
        [P] screen shows what is written, numbered as the base numbers it,
        after the review's own previews: `PER-003`."""
        run = _process(
            tmp_path,
            db,
            REJECTED_THEN_RETYPED,
            [VM, ZQ, (QD, LOCATION), (TALBE, LOCATION)],
            [SPACE, "r", "t", "p", SPACE, SPACE],
            [PERSON],
            6,
            theme="neutral_id",
        )
        expected = (
            f"{_pseudonym(run.screens[0])} et {ZQ} ont signé."
            f" {_last(run, QD)} à {_last(run, TALBE)}."
        )
        assert (run.written, _last(run, QD)) == (expected, "PER-003")
