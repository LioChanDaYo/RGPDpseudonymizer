"""The command-line review counts each place once (Story 20.1).

After a correction sends places back to the review, after going back with
[P], or after adding a name with [A], every count of the review counts each
place once: the « N unique » of Shift+A and Shift+R, « Accepted all N » and
« Rejected all N », the final panel and « Validation complete. Processing N
entities. ». What is decided and written does not change.

Written by the BMAD dev agent (Claude), before the fix. Four classes:
- ``TestShift``: Shift's question and confirmation, and the decision records
  Shift writes, through ``_review_entities_by_type`` with its keys patched;
- ``TestFinalStates``: every place's final state and the entities sent, as
  today (controls, Epic 20's rule 8);
- ``TestPanel``: ``get_summary_stats()``'s counts, and the panel's total
  against the places written;
- ``TestProcessRun``: a real ``gdpr-pseudo process`` (or ``batch --workers
  1``) through ``CliRunner``, as ``test_cli_p_screen_shows_change.py``: the
  panel's rows, « Validation complete » and the written text, compared with
  the pseudonyms read on the screens, never a fixed pseudonym.

Each case is a list of keys and typed texts, as a user presses them.
Preconditions call ``pytest.fail("PRE: ...")``, never ``assert``, so a broken
harness fails loudly; the first ``assert`` is the compared value. Every assert
compares the whole value. Invented names only (Story 10.3a's rule). No child
process, no Qt, no spaCy model.
"""

from __future__ import annotations

import dataclasses
import random
import re
import secrets
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any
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
from gdpr_pseudonymizer.validation.workflow import (
    ADD_MISSED_NAME_QUESTION,
    ValidationWorkflow,
)

PASSPHRASE = "zorbalia_pass_A_123!"
ENV = {"GDPR_PSEUDO_PASSPHRASE": PASSPHRASE}
PERSON = "PERSON"
LOCATION = "LOCATION"

MEZOR = "MEZOR"
MZ = "Mézor"
MZT = "Mézor Talbe"
ZQ = "Zorbal Quentrix"
ZQT = "Zorbal Quentrix Talbe"
VM = "Vorlan Mestrix"
QD = "Quilla Dorn"
TALBE = "Talbe"

# Epic 20's texts: one name in two forms (one joined group); the same with a
# longer second form; a third name; two names; two names and a place
SENT = "MEZOR a signé. Mézor valide."
PART = "MEZOR a signé. Mézor Talbe valide."
THREE = "MEZOR a signé. Mézor valide. Zorbal Quentrix aussi."
TWO = "Zorbal Quentrix et Vorlan Mestrix ont signé."
ADD = "Zorbal Quentrix et Vorlan Mestrix ont signé à Talbe."

J = (MEZOR, MZ)
N2 = (ZQ, VM)

SPACE = " "
ENTER = "\r"
MAX_EXTRA_KEYS = 20
# The seed of the pseudonym library's draws in the process runs (Story 20.2)
SEED = 202
_WIDE = ConsoleDimensions(400, 100)
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_SCREEN = re.compile(r"(Entity \d+/\d+ \(\w+\).*?)Choose action:", re.S)
PSEUDONYM_ROW = "→ Pseudonym:"
LABELS = (
    "Entity:",
    "Changed from:",
    "Also appears as:",
    "Type:",
    PSEUDONYM_ROW,
    "Other change:",
    "Written instead:",
)
PANEL_ROWS = (
    "✓ Confirmed:",
    "✗ Rejected:",
    "✏️ Modified:",
    "➕ Added:",
    "🔄 Custom Pseudonyms:",
    "Total entities to process:",
)
SHIFT_QUESTIONS = ("Accept all", "Reject all")

# The action ``get_user_action`` returns for each key (``validation/ui.py``)
KEY_ACTIONS = {
    SPACE: "confirm",
    "A": "batch_accept",
    "R": "batch_reject",
    "r": "reject",
    "e": "modify",
    "a": "add",
    "t": "change_type",
    "c": "change_pseudonym",
    "n": "next",
    "p": "previous",
}


@dataclasses.dataclass(frozen=True)
class Case:
    """A review: the text, the names the detector finds (PERSON), the keys
    pressed after the summary, the texts typed, and the « Entity k/N » N of
    each screen shown (the same today and after the fix)."""

    text: str
    names: tuple[str, ...]
    keys: tuple[str, ...]
    typed: tuple[str, ...]
    totals: tuple[int, ...]


# The SM's cases (``sm201b.py``), keys and typed texts word for word
CASES: dict[str, Case] = {
    # [E] « Vorlan Mestrix » on the joined group: found at neither place, so
    # both places come back to the review as their own names (Story 10.19)
    "sentA": Case(SENT, J, ("e", "A"), (VM,), (1, 3)),
    "sentR": Case(SENT, J, ("e", "R"), (VM,), (1, 3)),
    "sentRA": Case(SENT, J, ("e", "r", "A"), (VM,), (1, 3, 3)),
    "sentRR": Case(SENT, J, ("e", SPACE, "R"), (VM,), (1, 3, 3)),
    "sentSkipA": Case(SENT, J, ("e", "n", "A"), (VM,), (1, 3, 3)),
    "sentSpace": Case(SENT, J, ("e", SPACE, SPACE), (VM,), (1, 3, 3)),
    "sentReject": Case(SENT, J, ("e", "r", "r"), (VM,), (1, 3, 3)),
    "sentPR": Case(SENT, J, ("e", "p", SPACE, "R"), (VM,), (1, 3, 3, 3)),
    "sentPSpace": Case(
        SENT, J, ("e", "p", SPACE, SPACE, SPACE), (VM,), (1, 3, 3, 3, 3)
    ),
    "plainA": Case(SENT, J, ("A",), (), (1,)),
    "plainR": Case(SENT, J, ("R",), (), (1,)),
    "plainSpace": Case(SENT, J, (SPACE,), (), (1,)),
    # [E] « Mézor Talbe »: found at the second place only, so the first
    # comes back
    "partA": Case(PART, J, ("e", "A"), (MZT,), (1, 2)),
    "partR": Case(PART, J, ("e", "R"), (MZT,), (1, 2)),
    "partSpace": Case(PART, J, ("e", SPACE), (MZT,), (1, 2)),
    "partPR": Case(PART, J, ("e", "p", "r", SPACE), (MZT,), (1, 2, 2, 2)),
    "threeA": Case(THREE, (*J, ZQ), ("e", "A"), (VM,), (2, 4)),
    "threeR": Case(THREE, (*J, ZQ), ("e", "R"), (VM,), (2, 4)),
    "twoA": Case(TWO, N2, (SPACE, "A"), (), (2, 2)),
    "twoR": Case(TWO, N2, (SPACE, "R"), (), (2, 2)),
    "twoPA": Case(TWO, N2, (SPACE, "p", "A"), (), (2, 2, 2)),
    "twoPlain": Case(TWO, N2, (SPACE, SPACE), (), (2, 2)),
    "twoSkip": Case(TWO, N2, ("n", SPACE), (), (2, 2)),
    "twoRevisit": Case(TWO, N2, (SPACE, "p", SPACE, SPACE), (), (2, 2, 2, 2)),
    "twoRevisitA": Case(TWO, N2, (SPACE, "p", SPACE, "A"), (), (2, 2, 2, 2)),
    "twoRevisitR": Case(TWO, N2, (SPACE, "p", SPACE, "R"), (), (2, 2, 2, 2)),
    "twoRevisitFlip": Case(TWO, N2, (SPACE, "p", "r", SPACE), (), (2, 2, 2, 2)),
    "twoEdit": Case(TWO, N2, ("e", SPACE), (ZQT,), (2, 2)),
    "twoEditRevisit": Case(TWO, N2, ("e", "p", SPACE, SPACE), (ZQT,), (2, 2, 2, 2)),
    "twoCustom": Case(TWO, N2, ("c", SPACE), (QD,), (2, 2)),
    "twoCustomRevisit": Case(TWO, N2, ("c", "p", SPACE, SPACE), (QD,), (2, 2, 2, 2)),
    "twoEditCustom": Case(TWO, N2, ("e", "p", "c", SPACE), (ZQT, QD), (2, 2, 2, 2)),
    "twoCustomEdit": Case(TWO, N2, ("c", "p", "e", SPACE), (QD, ZQT), (2, 2, 2, 2)),
    "twoType": Case(TWO, N2, ("t", SPACE), (LOCATION,), (2, 2)),
    "twoTypePT": Case(
        TWO, N2, ("t", "p", "t", SPACE), (LOCATION, PERSON), (2, 2, 2, 2)
    ),
    "twoTypeRevisitR": Case(TWO, N2, ("t", "p", "r", SPACE), (LOCATION,), (2, 2, 2, 2)),
    # [A] « Talbe » on the first name: a LOCATION reviewed after the persons
    # (a PERSON added during the persons' review is not reviewed)
    "addLocSpace": Case(
        ADD, N2, ("a", SPACE, SPACE, SPACE), (TALBE, LOCATION), (2, 2, 2, 1)
    ),
    "addLocA": Case(ADD, N2, ("a", SPACE, SPACE, "A"), (TALBE, LOCATION), (2, 2, 2, 1)),
    "addLocR": Case(ADD, N2, ("a", SPACE, SPACE, "R"), (TALBE, LOCATION), (2, 2, 2, 1)),
    "addLocReject": Case(
        ADD, N2, ("a", SPACE, SPACE, "r"), (TALBE, LOCATION), (2, 2, 2, 1)
    ),
    "addLocEdit": Case(
        ADD, N2, ("a", SPACE, SPACE, "e"), (TALBE, LOCATION, MZT), (2, 2, 2, 1)
    ),
    "addPerson": Case(ADD, N2, ("a", SPACE, SPACE), (TALBE, PERSON), (2, 2, 2)),
    # [A] « Talbe », Shift+R on the persons, Space on « Talbe » (QA TEST-201-01)
    "addLocShiftR": Case(ADD, N2, ("a", "R", SPACE), (TALBE, LOCATION), (2, 2, 1)),
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


def _session(text: str, names: Sequence[str]) -> ValidationSession:
    """A session holding, in the order of the text, one PERSON entity per
    occurrence of each name (``test_cli_p_screen_shows_change.py``)."""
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


@dataclasses.dataclass
class Reviewed:
    session: ValidationSession
    questions: list[str]
    done: list[str]
    # (text, action) of each decision record Shift wrote, in the text's order
    shift_records: list[tuple[str, str]]


def _review(case: Case) -> Reviewed:
    """Run ``_review_entities_by_type`` with the case's keys (as the actions
    ``get_user_action`` returns for them) and typed texts; every confirmation
    answered yes. Records Shift's question and confirmation, and the
    decision records written between them."""
    session = _session(case.text, case.names)
    if case.text in (SENT, PART, THREE):
        groups = session.get_entity_groups(PERSON)
        _pre(bool(groups[0].joined_parts), "« MEZOR » and « Mézor » are one group")
    workflow = ValidationWorkflow()
    questions: list[str] = []
    done: list[str] = []
    marks: list[int] = []
    totals: list[int] = []
    warnings: list[str] = []

    def confirm(prompt: str) -> bool:
        if prompt.startswith(SHIFT_QUESTIONS):
            questions.append(prompt)
            marks.append(len(session.user_decisions))
        return True

    def message(text: str) -> None:
        if text.startswith(("Accepted all", "✗ Rejected all")):
            done.append(text)
            marks.append(len(session.user_decisions))

    def shown(*args: Any, **kwargs: Any) -> None:
        totals.append(args[4])

    with (
        patch.object(
            workflow_module,
            "get_user_action",
            side_effect=[KEY_ACTIONS[key] for key in case.keys],
        ) as action,
        patch.object(
            workflow_module, "get_text_input", side_effect=list(case.typed)
        ) as text_input,
        patch.object(workflow_module, "get_confirmation", side_effect=confirm),
        patch.object(workflow_module, "display_info_message", side_effect=message),
        patch.object(workflow_module, "display_success_message", side_effect=message),
        patch.object(
            workflow_module, "display_warning_message", side_effect=warnings.append
        ),
        patch.object(workflow.review_screen, "display_entity", side_effect=shown),
    ):
        try:
            workflow._review_entities_by_type(session, _assigner)
        except StopIteration:
            pytest.fail("PRE: the review asked for more actions or texts than given")
    _pre(
        action.call_count == len(case.keys),
        f"{action.call_count} actions read, not {len(case.keys)}",
    )
    _pre(
        text_input.call_count == len(case.typed),
        f"{text_input.call_count} texts typed, not {len(case.typed)}",
    )
    _pre(not warnings, f"no warning shown, not {warnings!r}")
    _pre(
        tuple(totals) == case.totals,
        f"screens shown out of {totals}, not {list(case.totals)}",
    )
    _pre(len(questions) == len(done) <= 1, f"Shift lines {questions!r} {done!r}")
    records = session.user_decisions[marks[0] : marks[1]] if marks else []
    shift_records = [
        (d.original_entity.text, d.action)
        for d in sorted(
            records,
            key=lambda d: d.original_entity.start_pos if d.original_entity else -1,
        )
        if d.original_entity is not None
    ]
    _pre(len(shift_records) == len(records), "every Shift record has its place")
    return Reviewed(session, questions, done, shift_records)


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


def _place(
    text: str,
    start: int,
    state: str,
    change: tuple[str, str] | None = None,
    custom: str | None = None,
) -> Place:
    return (
        text,
        start,
        start + len(text),
        state,
        change[0] if change else None,
        change[1] if change else None,
        custom,
    )


def _sent(session: ValidationSession) -> list[tuple[str, str, int, int]]:
    return [
        (e.text, e.entity_type, e.start_pos, e.end_pos)
        for e in session.get_validated_entities()
    ]


def _counts(session: ValidationSession) -> tuple[int, int, int, int, int]:
    stats = session.get_summary_stats()
    return (
        stats["confirmed"],
        stats["rejected"],
        stats["modified"],
        stats["added"],
        stats["changed_pseudonym"],
    )


def _places_written(session: ValidationSession) -> int:
    """The places the end writes: the distinct reviews of the entities sent
    (a place added with [A] and then kept is sent twice, Story 15.1)."""
    return len(
        {
            review.entity_id if review is not None else id(entity)
            for entity, review in session.sent_entities()
        }
    )


# ---------------------------------------------------------------------------
# Shift+A and Shift+R
# ---------------------------------------------------------------------------


def _shift(
    case_id: str,
    case: str,
    question: str,
    confirmation: str,
    records: list[tuple[str, str]],
) -> Any:
    return pytest.param(
        case,
        (question, confirmation),
        records,
        id=case_id,
    )


def _accept(unique: int, affected: int, total: int, kind: str = PERSON) -> tuple:
    return (
        f"Accept all {unique} unique {kind} "
        f"{'entity' if unique == 1 else 'entities'} "
        f"({total} total {'occurrence' if total == 1 else 'occurrences'})?",
        f"Accepted all {affected} {kind} "
        f"{'entity' if affected == 1 else 'entities'} "
        f"({total} total {'occurrence' if total == 1 else 'occurrences'})",
    )


def _reject(unique: int, affected: int, total: int, kind: str = PERSON) -> tuple:
    question, done = _accept(unique, affected, total, kind)
    return (
        "Reject" + question[len("Accept") :],
        "✗ Rejected" + done[len("Accepted") :],
    )


def _confirmed(*names: str) -> list[tuple[str, str]]:
    return [(name, "CONFIRM") for name in names]


def _rejected(*names: str) -> list[tuple[str, str]]:
    return [(name, "REJECT") for name in names]


SHIFT_CASES = [
    # Changed by the fix: before it, a place sent back counted under the
    # corrected name and under its new name, and was decided and counted twice
    _shift("S-sentA", "sentA", *_accept(2, 2, 2), _confirmed(MEZOR, MZ)),
    _shift("S-sentR", "sentR", *_reject(2, 2, 2), _rejected(MEZOR, MZ)),
    _shift("S-sentRA", "sentRA", *_accept(2, 1, 2), _confirmed(MZ)),
    _shift("S-sentRR", "sentRR", *_reject(2, 1, 2), _rejected(MZ)),
    _shift("S-sentSkipA", "sentSkipA", *_accept(2, 2, 2), _confirmed(MEZOR, MZ)),
    _shift("S-partA", "partA", *_accept(2, 1, 2), _confirmed(MEZOR)),
    _shift("S-partR", "partR", *_reject(2, 1, 2), _rejected(MEZOR)),
    _shift("S-threeA", "threeA", *_accept(3, 3, 3), _confirmed(MEZOR, MZ, ZQ)),
    _shift("S-threeR", "threeR", *_reject(3, 3, 3), _rejected(MEZOR, MZ, ZQ)),
    _shift("S-sentPR", "sentPR", *_reject(2, 0, 2), []),
    # Controls: as today
    _shift("S-c1", "plainA", *_accept(1, 2, 2), _confirmed(MEZOR, MZ)),
    _shift("S-c2", "plainR", *_reject(1, 2, 2), _rejected(MEZOR, MZ)),
    _shift("S-c3", "twoA", *_accept(2, 1, 2), _confirmed(VM)),
    _shift("S-c4", "twoPA", *_accept(2, 1, 2), _confirmed(VM)),
    _shift("S-c5", "twoR", *_reject(2, 1, 2), _rejected(VM)),
    _shift("S-c6", "twoRevisitA", *_accept(2, 1, 2), _confirmed(VM)),
    _shift("S-c7", "twoRevisitR", *_reject(2, 1, 2), _rejected(VM)),
    _shift("S-c8", "addLocA", *_accept(1, 1, 1, LOCATION), _confirmed(TALBE)),
    _shift("S-c9", "addLocR", *_reject(1, 1, 1, LOCATION), _rejected(TALBE)),
]


class TestShift:
    """Shift's « N unique » counts each name once, and Shift decides and
    counts each place once (Epic 20, rules 1 to 5)."""

    @pytest.mark.parametrize(("case", "expected", "records"), SHIFT_CASES)
    def test_shift(
        self, case: str, expected: tuple[str, str], records: list[tuple[str, str]]
    ) -> None:
        reviewed = _review(CASES[case])
        _pre(
            len(reviewed.questions) == 1 and len(reviewed.done) == 1,
            "Shift's question and confirmation were found",
        )
        assert (reviewed.questions[0], reviewed.done[0]) == expected
        assert reviewed.shift_records == records


# ---------------------------------------------------------------------------
# Every key decides the same places (controls)
# ---------------------------------------------------------------------------

_SENT_MEZOR = (MEZOR, PERSON, 0, 5)
_SENT_MZ = (MZ, PERSON, 15, 20)
_SENT_ZQ = (ZQ, PERSON, 0, 15)
_SENT_VM = (VM, PERSON, 19, 33)
_SENT_TALBE = (TALBE, LOCATION, 46, 51)

FINAL_CASES = [
    pytest.param(
        "sentA",
        [_place(MEZOR, 0, "CONFIRMED"), _place(MZ, 15, "CONFIRMED")],
        [_SENT_MEZOR, _SENT_MZ],
        id="F-sentA",
    ),
    pytest.param(
        "sentR",
        [_place(MEZOR, 0, "REJECTED"), _place(MZ, 15, "REJECTED")],
        [],
        id="F-sentR",
    ),
    pytest.param(
        "sentRA",
        [_place(MEZOR, 0, "REJECTED"), _place(MZ, 15, "CONFIRMED")],
        [_SENT_MZ],
        id="F-sentRA",
    ),
    pytest.param(
        "sentRR",
        [_place(MEZOR, 0, "CONFIRMED"), _place(MZ, 15, "REJECTED")],
        [_SENT_MEZOR],
        id="F-sentRR",
    ),
    pytest.param(
        "sentSkipA",
        [_place(MEZOR, 0, "CONFIRMED"), _place(MZ, 15, "CONFIRMED")],
        [_SENT_MEZOR, _SENT_MZ],
        id="F-sentSkipA",
    ),
    pytest.param(
        "partA",
        [_place(MEZOR, 0, "CONFIRMED"), _place(MZ, 15, "MODIFIED", (MZT, PERSON))],
        [_SENT_MEZOR, (MZT, PERSON, 15, 26)],
        id="F-partA",
    ),
    pytest.param(
        "partR",
        [_place(MEZOR, 0, "REJECTED"), _place(MZ, 15, "MODIFIED", (MZT, PERSON))],
        [(MZT, PERSON, 15, 26)],
        id="F-partR",
    ),
    pytest.param(
        "threeA",
        [
            _place(MEZOR, 0, "CONFIRMED"),
            _place(MZ, 15, "CONFIRMED"),
            _place(ZQ, 29, "CONFIRMED"),
        ],
        [_SENT_MEZOR, _SENT_MZ, (ZQ, PERSON, 29, 44)],
        id="F-threeA",
    ),
    pytest.param(
        "threeR",
        [
            _place(MEZOR, 0, "REJECTED"),
            _place(MZ, 15, "REJECTED"),
            _place(ZQ, 29, "REJECTED"),
        ],
        [],
        id="F-threeR",
    ),
    pytest.param(
        "sentPR",
        [_place(MEZOR, 0, "CONFIRMED"), _place(MZ, 15, "CONFIRMED")],
        [_SENT_MEZOR, _SENT_MZ],
        id="F-sentPR",
    ),
    pytest.param(
        "sentPSpace",
        [_place(MEZOR, 0, "CONFIRMED"), _place(MZ, 15, "CONFIRMED")],
        [_SENT_MEZOR, _SENT_MZ],
        id="F-sentPSpace",
    ),
    pytest.param(
        "twoRevisit",
        [_place(ZQ, 0, "CONFIRMED"), _place(VM, 19, "CONFIRMED")],
        [_SENT_ZQ, _SENT_VM],
        id="F-twoRevisit",
    ),
    pytest.param(
        "twoRevisitFlip",
        [_place(ZQ, 0, "REJECTED"), _place(VM, 19, "CONFIRMED")],
        [_SENT_VM],
        id="F-twoRevisitFlip",
    ),
    pytest.param(
        "twoEditRevisit",
        [_place(ZQ, 0, "CONFIRMED", (ZQT, PERSON)), _place(VM, 19, "CONFIRMED")],
        [(ZQT, PERSON, 0, 15), _SENT_VM],
        id="F-twoEditRevisit",
    ),
    pytest.param(
        "twoCustomRevisit",
        [_place(ZQ, 0, "CONFIRMED", custom=QD), _place(VM, 19, "CONFIRMED")],
        [_SENT_ZQ, _SENT_VM],
        id="F-twoCustomRevisit",
    ),
    pytest.param(
        "twoEditCustom",
        [
            _place(ZQ, 0, "CONFIRMED", (ZQT, PERSON), QD),
            _place(VM, 19, "CONFIRMED"),
        ],
        [(ZQT, PERSON, 0, 15), _SENT_VM],
        id="F-twoEditCustom",
    ),
    pytest.param(
        "partPR",
        [_place(MEZOR, 0, "CONFIRMED"), _place(MZ, 15, "REJECTED", (MZT, PERSON))],
        [_SENT_MEZOR],
        id="F-partPR",
    ),
    pytest.param(
        "addLocSpace",
        [
            _place(ZQ, 0, "CONFIRMED"),
            _place(VM, 19, "CONFIRMED"),
            _place(TALBE, 46, "CONFIRMED"),
        ],
        [_SENT_ZQ, _SENT_VM, _SENT_TALBE, _SENT_TALBE],
        id="F-addLocSpace",
    ),
    pytest.param(
        "addLocR",
        [
            _place(ZQ, 0, "CONFIRMED"),
            _place(VM, 19, "CONFIRMED"),
            _place(TALBE, 46, "REJECTED"),
        ],
        [_SENT_ZQ, _SENT_VM, _SENT_TALBE],
        id="F-addLocR",
    ),
    pytest.param(
        "addLocEdit",
        [
            _place(ZQ, 0, "CONFIRMED"),
            _place(VM, 19, "CONFIRMED"),
            _place(TALBE, 46, "MODIFIED", (MZT, LOCATION)),
        ],
        [_SENT_ZQ, _SENT_VM, (MZT, LOCATION, 46, 51), _SENT_TALBE],
        id="F-addLocEdit",
    ),
]


class TestFinalStates:
    """Every place ends in the state of today, with its change and custom
    pseudonym, and the same entities are sent (Epic 20, rule 8)."""

    @pytest.mark.parametrize(("case", "places", "sent"), FINAL_CASES)
    def test_final_states(
        self,
        case: str,
        places: list[Place],
        sent: list[tuple[str, str, int, int]],
    ) -> None:
        session = _review(CASES[case]).session
        assert (_places(session), _sent(session)) == (places, sent)


# ---------------------------------------------------------------------------
# The final panel
# ---------------------------------------------------------------------------


def _panel(case: str, expected: tuple[int, int, int, int, int]) -> Any:
    return pytest.param(case, expected, id=f"P-{case}")


PANEL_CASES = [
    # Changed by the fix: (Confirmed, Rejected, Modified, Added, Custom
    # Pseudonyms)
    _panel("sentA", (2, 0, 0, 0, 0)),
    _panel("sentSkipA", (2, 0, 0, 0, 0)),
    _panel("sentR", (0, 2, 0, 0, 0)),
    _panel("sentRA", (1, 1, 0, 0, 0)),
    _panel("sentRR", (1, 1, 0, 0, 0)),
    _panel("partA", (1, 0, 1, 0, 0)),
    _panel("partR", (0, 1, 1, 0, 0)),
    _panel("threeA", (3, 0, 0, 0, 0)),
    _panel("threeR", (0, 3, 0, 0, 0)),
    _panel("sentPSpace", (2, 0, 0, 0, 0)),
    _panel("twoRevisit", (2, 0, 0, 0, 0)),
    _panel("twoRevisitA", (2, 0, 0, 0, 0)),
    _panel("twoRevisitR", (1, 1, 0, 0, 0)),
    _panel("twoRevisitFlip", (1, 1, 0, 0, 0)),
    _panel("twoEditRevisit", (1, 0, 1, 0, 0)),
    _panel("twoCustomRevisit", (1, 0, 0, 0, 1)),
    # A correction and a custom pseudonym count as Modified (the
    # orchestrator, 2026-12-08)
    _panel("twoEditCustom", (1, 0, 1, 0, 0)),
    _panel("twoCustomEdit", (1, 0, 1, 0, 0)),
    # [T] LOCATION, [P], [T] PERSON: the type back, no change left
    _panel("twoTypePT", (2, 0, 0, 0, 0)),
    _panel("twoTypeRevisitR", (1, 1, 0, 0, 0)),
    _panel("partPR", (1, 1, 0, 0, 0)),
    # A place added with [A] counts once, as Added, whatever is decided on it
    _panel("addLocSpace", (2, 0, 0, 1, 0)),
    _panel("addLocA", (2, 0, 0, 1, 0)),
    _panel("addLocR", (2, 0, 0, 1, 0)),
    _panel("addLocReject", (2, 0, 0, 1, 0)),
    _panel("addLocEdit", (2, 0, 0, 1, 0)),
    # Controls: as today
    _panel("plainA", (2, 0, 0, 0, 0)),
    _panel("plainSpace", (2, 0, 0, 0, 0)),
    _panel("twoA", (2, 0, 0, 0, 0)),
    _panel("twoPA", (2, 0, 0, 0, 0)),
    _panel("plainR", (0, 2, 0, 0, 0)),
    _panel("sentSpace", (2, 0, 0, 0, 0)),
    _panel("sentReject", (0, 2, 0, 0, 0)),
    _panel("partSpace", (1, 0, 1, 0, 0)),
    _panel("twoPlain", (2, 0, 0, 0, 0)),
    _panel("twoEdit", (1, 0, 1, 0, 0)),
    _panel("twoCustom", (1, 0, 0, 0, 1)),
    _panel("twoType", (1, 0, 1, 0, 0)),
    _panel("addPerson", (2, 0, 0, 1, 0)),
    # A place left pending counts in none
    _panel("twoSkip", (1, 0, 0, 0, 0)),
    _panel("sentPR", (2, 0, 0, 0, 0)),
]


class TestPanel:
    """The panel counts each place once, by where its decisions leave it,
    and its total is the number of places written (Epic 20, rule 6)."""

    @pytest.mark.parametrize(("case", "expected"), PANEL_CASES)
    def test_panel(self, case: str, expected: tuple[int, int, int, int, int]) -> None:
        session = _review(CASES[case]).session
        counts = _counts(session)
        assert counts == expected
        confirmed, _, modified, added, custom = counts
        assert confirmed + modified + added + custom == _places_written(session)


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
    """Finds every occurrence of each name given, as a PERSON, in the order
    of the text."""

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
                        source="spacy",
                    )
                )
                start = text.find(name, start + 1)
        return sorted(found, key=lambda entity: entity.start_pos)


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
    """``Confirm.ask``: no to Story 10.18's question, yes otherwise; every
    question recorded."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def __call__(self, prompt: Any, *args: Any, **kwargs: Any) -> bool:
        self.asked.append(str(prompt))
        return str(prompt) != ADD_MISSED_NAME_QUESTION


@dataclasses.dataclass
class Run:
    screens: list[list[str]]
    written: str
    shown: list[str]
    asked: list[str]


def _rows(screen: str) -> list[str]:
    """The labelled rows of one screen, each stripped, with every run of two
    or more spaces made one."""
    return [
        re.sub(r"\s{2,}", " ", line.strip())
        for line in screen.splitlines()
        if line.strip().startswith(LABELS)
    ]


def _lines(output: str) -> list[str]:
    """Each line of the output without the panel's borders, the « ℹ️ » of an
    information message and runs of spaces."""
    lines = []
    for line in output.splitlines():
        text = line.strip().strip("│").strip()
        text = re.sub(r"^ℹ️\s+", "", text)
        lines.append(re.sub(r"\s{2,}", " ", text))
    return lines


def _process(
    tmp_path: Path, db: Path, case: Case, screens: int, command: str = "process"
) -> Run:
    """One real ``gdpr-pseudo process`` run (or ``batch --workers 1`` on a
    folder holding the one document), Enter at the summary then the case's
    keys; the pseudonym library's draws from ``random.Random(SEED)``.
    Checked: exit code 0, every key read and no other, every typed text
    used, the file written, the screens expected."""
    if command == "batch":
        folder, written = tmp_path / "batch_in", tmp_path / "batch_out"
        folder.mkdir()
        source = folder / "in.txt"
        args = ["batch", str(folder), "--db", str(db), "-o", str(written)]
        args += ["--workers", "1"]
    else:
        source, output = tmp_path / "in.txt", tmp_path / "out.txt"
        args = ["process", str(source), "--db", str(db), "-o", str(output)]
    source.write_text(case.text, encoding="utf-8")
    fake = FakeDetector(case.names)
    pressed = Keys([ENTER, *case.keys])
    texts = Typed(case.typed)
    answers = Answers()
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
        stack.enter_context(patch.object(Confirm, "ask", new=answers))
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
    return Run(found, output.read_text(encoding="utf-8"), _lines(shown), answers.asked)


def _pseudonym(rows: list[str]) -> str:
    """The value of a screen's « → Pseudonym: » row."""
    values = [
        r[len(PSEUDONYM_ROW) :].strip() for r in rows if r.startswith(PSEUDONYM_ROW)
    ]
    _pre(len(values) == 1, f"one pseudonym row in {rows!r}")
    return values[0]


def _messages(run: Run) -> tuple[list[str], list[str], list[str], list[str]]:
    """Shift's questions and confirmations, the panel's rows from
    « ✓ Confirmed » to « Total entities to process », and the « Validation
    complete » line."""
    validation = [line for line in run.shown if line.startswith("Validation complete")]
    _pre(len(validation) == 1, f"one « Validation complete » line: {validation!r}")
    panel = [line for line in run.shown if line.startswith(PANEL_ROWS)]
    _pre(len(panel) >= 5, f"the panel's rows were found: {panel!r}")
    return (
        [question for question in run.asked if question.startswith(SHIFT_QUESTIONS)],
        [
            line
            for line in run.shown
            if line.startswith(("✓ Accepted all", "✗ Rejected all"))
        ],
        panel,
        validation,
    )


# The written text's frame for each text, and the names it holds
FRAMES = {
    SENT: (r"(.+?) a signé\. (.+?) valide\.", (MEZOR, MZ)),
    TWO: (r"(.+?) et (.+?) ont signé\.", (ZQ, VM)),
    ADD: (r"(.+?) et (.+?) ont signé à (.+?)\.", (ZQ, VM, TALBE)),
}


def _written(
    run: Run, text: str, shown: Sequence[int | str | None]
) -> tuple[list[Any], list[Any]]:
    """What each place of the written text holds, and what it should hold:
    the pseudonym read on the screen given (an index), the text given (a
    custom pseudonym, or the name kept in clear), or (None: a place never
    shown) a text other than the name (True)."""
    frame, names = FRAMES[text]
    match = re.fullmatch(frame, run.written)
    _pre(match is not None, f"the written text {run.written!r} has the frame")
    assert match is not None
    values = list(match.groups())
    actual = [
        value if screen is not None else value != name
        for value, name, screen in zip(values, names, shown)
    ]
    expected = [
        (
            _pseudonym(run.screens[screen])
            if isinstance(screen, int)
            else True if screen is None else screen
        )
        for screen in shown
    ]
    return actual, expected


def _rows_of(
    confirmed: int,
    added: int,
    total: int,
    rejected: int = 0,
    custom: int = 0,
    modified: int = 0,
) -> list[str]:
    """The panel's rows; « 🔄 Custom Pseudonyms » is printed only above 0."""
    return [
        f"✓ Confirmed: {confirmed}",
        f"✗ Rejected: {rejected}",
        f"✏️ Modified: {modified}",
        f"➕ Added: {added}",
        *([f"🔄 Custom Pseudonyms: {custom}"] if custom else []),
        f"Total entities to process: {total}",
    ]


def _validation(places: int) -> list[str]:
    return [
        f"Validation complete. Processing {places} "
        f"{'entity' if places == 1 else 'entities'}."
    ]


def _run_case(
    case_id: str,
    case: str,
    command: str,
    screens: int,
    expected: tuple[list[str], list[str], list[str], list[str]],
    shown: tuple[int | str | None, ...],
) -> Any:
    return pytest.param(
        case,
        command,
        screens,
        expected,
        shown,
        id=case_id,
    )


_SENT_A_LINES = (
    ["Accept all 2 unique PERSON entities (2 total occurrences)?"],
    ["✓ Accepted all 2 PERSON entities (2 total occurrences)"],
    _rows_of(2, 0, 2),
    _validation(2),
)

RUN_CASES = [
    _run_case("R-sentA", "sentA", "process", 2, _SENT_A_LINES, (1, None)),
    _run_case(
        "R-twoRevisit",
        "twoRevisit",
        "process",
        4,
        ([], [], _rows_of(2, 0, 2), _validation(2)),
        (2, 3),
    ),
    _run_case(
        "R-addLocSpace",
        "addLocSpace",
        "process",
        4,
        ([], [], _rows_of(2, 1, 3), _validation(3)),
        (1, 2, 3),
    ),
    _run_case(
        "R-addLocR",
        "addLocR",
        "process",
        4,
        (
            ["Reject all 1 unique LOCATION entity (1 total occurrence)?"],
            ["✗ Rejected all 1 LOCATION entity (1 total occurrence)"],
            _rows_of(2, 1, 3),
            _validation(3),
        ),
        (1, 2, 3),
    ),
    # One place sends two different entities (its correction and its ADD
    # record): the written file as today
    _run_case(
        "R-addLocEdit",
        "addLocEdit",
        "process",
        4,
        ([], [], _rows_of(2, 1, 3), _validation(3)),
        (1, 2, 3),
    ),
    _run_case("R-batch", "sentA", "batch", 2, _SENT_A_LINES, (1, None)),
    # Controls: as today
    _run_case(
        "R-c1",
        "plainSpace",
        "process",
        1,
        ([], [], _rows_of(2, 0, 2), _validation(2)),
        (0, None),
    ),
    _run_case(
        "R-c2",
        "twoPlain",
        "process",
        2,
        ([], [], _rows_of(2, 0, 2), _validation(2)),
        (0, 1),
    ),
    # Added after QA (TEST-201-01): « Processing N » counts a place with a
    # custom pseudonym (QA's mutant Q5), and its noun follows the places when
    # an added place is the only one kept (QA's mutant Q9; before the fix that
    # place counted twice there)
    _run_case(
        "R-c3",
        "twoCustom",
        "process",
        2,
        ([], [], _rows_of(1, 0, 2, custom=1), _validation(2)),
        (QD, 1),
    ),
    _run_case(
        "R-c4",
        "addLocShiftR",
        "process",
        3,
        (
            ["Reject all 2 unique PERSON entities (2 total occurrences)?"],
            ["✗ Rejected all 2 PERSON entities (2 total occurrences)"],
            _rows_of(0, 1, 1, rejected=2),
            _validation(1),
        ),
        (ZQ, VM, 2),
    ),
    # Added after Codex review 1 (P3): « Processing N » counts a corrected place
    _run_case(
        "R-c5",
        "twoEdit",
        "process",
        2,
        ([], [], _rows_of(1, 0, 2, modified=1), _validation(2)),
        (0, 1),
    ),
]


class TestProcessRun:
    """A real ``gdpr-pseudo process``: Shift's lines, the panel's rows and
    « Processing N » count each place once, and agree with the places
    written (Epic 20, rule 7)."""

    @pytest.mark.parametrize(
        ("case", "command", "screens", "expected", "shown"), RUN_CASES
    )
    def test_process_run(
        self,
        tmp_path: Path,
        db: Path,
        case: str,
        command: str,
        screens: int,
        expected: tuple[list[str], list[str], list[str], list[str]],
        shown: tuple[int | str | None, ...],
    ) -> None:
        run = _process(tmp_path, db, CASES[case], screens, command)
        assert _messages(run) == expected
        actual, written = _written(run, CASES[case].text, shown)
        assert actual == written
