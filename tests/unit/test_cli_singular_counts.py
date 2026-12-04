"""Command-line messages with a count of 1 use the singular (Story 19.2).

Each message of Epic 19's list C (C1 to C19) is produced through the smallest
unit that prints it, with the count forced, and compared whole with its
expected text: at a count of 1 the singular, at every other count the text of
today, character for character. The count-1 cases are the story's marked
cases; the other counts are controls.

Only invented names are fed to the code (Story 10.3a's rule). No child
process, no database file, no Qt, no spaCy model.
"""

from __future__ import annotations

import io
import re
import types
from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock, patch

import pytest
import typer
from rich.console import Console
from rich.progress import Progress
from typer.testing import CliRunner

from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity

XFAIL = pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 19.2 QA REQ-192-01 tests first: the noun is chosen before "
    "names come back to the review",
)

NAME_A = "Zorbal Quentrix"
NAME_B = "Vorlan Mestrix"
PSEUDO_A = "Xantor Brontel"
PSEUDO_B = "Quilla Dorn"
NAMES = [(NAME_A, PSEUDO_A), (NAME_B, PSEUDO_B)]

# A spinner frame (Braille block) and the space after it, as a progress line
# shows it in a captured console.
_SPINNER = re.compile(f"^[{chr(0x2800)}-{chr(0x28FF)}] ")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _pre(condition: bool, what: str) -> None:
    """Fail loudly (not an AssertionError) when the harness did not work."""
    if not condition:
        pytest.fail(f"PRE: {what}")


def _capture() -> Console:
    """A console that writes to a string; no line wraps at width 400."""
    return Console(file=io.StringIO(), width=400, color_system=None)


def _text(console: Console) -> str:
    return cast(io.StringIO, console.file).getvalue()


def _line(text: str, prefix: str) -> str | None:
    """First line starting with prefix, stripped of blanks, panel borders and
    a leading spinner frame; None if there is none."""
    for raw in text.splitlines():
        line = raw.strip().strip("│").strip()
        line = _SPINNER.sub("", line)
        if line.startswith(prefix):
            return line
    return None


def _rows(count: int) -> list[types.SimpleNamespace]:
    """Mapping rows with the fields the list and review functions read."""
    rows = []
    for i in range(count):
        full, pseudo = NAMES[i % 2]
        first, last = full.split()
        pseudo_first, pseudo_last = pseudo.split()
        rows.append(
            types.SimpleNamespace(
                id=f"{i:08d}-0000-4000-8000-000000000000",
                entity_type="PERSON",
                full_name=full,
                pseudonym_full=pseudo,
                first_name=first,
                last_name=last,
                pseudonym_first=pseudo_first,
                pseudonym_last=pseudo_last,
                theme="neutral",
                confidence_score=None,
                is_ambiguous=False,
                first_seen_timestamp=None,
            )
        )
    return rows


def _db_open(open_database: MagicMock) -> None:
    open_database.return_value.__enter__ = MagicMock(return_value=MagicMock())
    open_database.return_value.__exit__ = MagicMock(return_value=False)


def _entities(names: list[str]) -> tuple[list[DetectedEntity], str]:
    """One PERSON entity per name, in a text of the names joined by spaces."""
    entities = []
    offset = 0
    for name in names:
        entities.append(
            DetectedEntity(
                text=name,
                entity_type="PERSON",
                start_pos=offset,
                end_pos=offset + len(name),
                confidence=0.9,
                source="spacy",
            )
        )
        offset += len(name) + 1
    return entities, " ".join(names)


def _export_app() -> typer.Typer:
    from gdpr_pseudonymizer.cli.commands.export import export_command

    app = typer.Typer()

    @app.callback()
    def callback() -> None:
        pass

    app.command(name="export")(export_command)
    return app


def _run_import(tmp_path: Path, count: int) -> tuple[int, str]:
    """import-mappings with n source rows, each skipped as a duplicate."""
    from gdpr_pseudonymizer.cli.main import app

    source = tmp_path / "src.db"
    target = tmp_path / "tgt.db"
    source.touch()
    target.touch()
    console = _capture()
    module = "gdpr_pseudonymizer.cli.commands.import_mappings"
    with (
        patch(f"{module}.console", console),
        patch(f"{module}.resolve_passphrase", return_value="p"),
        patch(f"{module}.open_database") as open_database,
        patch(f"{module}.SQLiteMappingRepository") as repo,
    ):
        _db_open(open_database)
        repo.return_value.find_all.return_value = _rows(count)
        repo.return_value.find_by_full_name_and_type.return_value = MagicMock()
        result = CliRunner().invoke(
            app,
            [
                "import-mappings",
                str(source),
                "--db",
                str(target),
                "--source-passphrase",
                "s",
                "--passphrase",
                "t",
            ],
        )
    return result.exit_code, _text(console)


# ---------------------------------------------------------------------------
# C1 to C8: the commands export, list-mappings, list-entities,
# import-mappings and validate-mappings
# ---------------------------------------------------------------------------


class TestCommandMessages:
    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(0, "✓ Exported 0 operations to <OUT>", id="C1-0"),
            pytest.param(1, "✓ Exported 1 operation to <OUT>", id="C1-1"),
            pytest.param(2, "✓ Exported 2 operations to <OUT>", id="C1-2"),
        ],
    )
    def test_c1_export(self, tmp_path: Path, count: int, expected: str) -> None:
        db = tmp_path / "c1.db"
        db.touch()
        dest = tmp_path / "audit.json"
        console = _capture()
        module = "gdpr_pseudonymizer.cli.commands.export"
        with (
            patch(f"{module}.console", console),
            patch(f"{module}.resolve_passphrase", return_value="p"),
            patch(f"{module}.open_database") as open_database,
            patch(f"{module}.AuditRepository") as repo,
        ):
            _db_open(open_database)
            repo.return_value.find_operations.return_value = [
                MagicMock() for _ in range(count)
            ]
            result = CliRunner().invoke(
                _export_app(), ["export", str(dest), "--db", str(db)]
            )
        _pre(result.exit_code == 0, f"export exit code {result.exit_code}")
        line = _line(_text(console), "✓ Exported")
        _pre(line is not None, "no '✓ Exported' line")
        assert line == expected.replace("<OUT>", str(dest))

    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(1, "✓ Exported 1 mapping to <OUT>", id="C2-1"),
            pytest.param(2, "✓ Exported 2 mappings to <OUT>", id="C2-2"),
        ],
    )
    def test_c2_list_mappings_export(
        self, tmp_path: Path, count: int, expected: str
    ) -> None:
        from gdpr_pseudonymizer.cli.main import app

        db = tmp_path / "c1.db"
        db.touch()
        dest = tmp_path / "maps.csv"
        console = _capture()
        module = "gdpr_pseudonymizer.cli.commands.list_mappings"
        with (
            patch(f"{module}.console", console),
            patch(f"{module}.resolve_passphrase", return_value="p"),
            patch(f"{module}.open_database") as open_database,
            patch(f"{module}.SQLiteMappingRepository") as repo,
            patch(f"{module}._export_to_csv"),
        ):
            _db_open(open_database)
            repo.return_value.find_all.return_value = _rows(count)
            result = CliRunner().invoke(
                app, ["list-mappings", "--db", str(db), "--export", str(dest)]
            )
        _pre(result.exit_code == 0, f"list-mappings exit code {result.exit_code}")
        line = _line(_text(console), "✓ Exported")
        _pre(line is not None, "no '✓ Exported' line")
        assert line == expected.replace("<OUT>", str(dest))

    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(0, "Entity Mappings (0 results)", id="C3-0"),
            pytest.param(1, "Entity Mappings (1 result)", id="C3-1"),
            pytest.param(2, "Entity Mappings (2 results)", id="C3-2"),
        ],
    )
    def test_c3_mappings_table(self, count: int, expected: str) -> None:
        from gdpr_pseudonymizer.cli.commands import list_mappings

        console = _capture()
        with patch.object(list_mappings, "console", console):
            list_mappings._display_mappings_table(_rows(count), None, None)
        line = _line(_text(console), "Entity Mappings (")
        _pre(line is not None, "no 'Entity Mappings (' line")
        assert line == expected

    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(0, "Entities (0 results)", id="C4-0"),
            pytest.param(1, "Entities (1 result)", id="C4-1"),
            pytest.param(2, "Entities (2 results)", id="C4-2"),
        ],
    )
    def test_c4_entities_table(self, count: int, expected: str) -> None:
        from gdpr_pseudonymizer.cli.commands import list_entities

        console = _capture()
        with patch.object(list_entities, "console", console):
            list_entities._display_entities_table(_rows(count), None, None)
        line = _line(_text(console), "Entities (")
        _pre(line is not None, "no 'Entities (' line")
        assert line == expected

    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(0, "✓ Found 0 entities in source", id="C5-0"),
            pytest.param(1, "✓ Found 1 entity in source", id="C5-1"),
            pytest.param(2, "✓ Found 2 entities in source", id="C5-2"),
        ],
    )
    def test_c5_import_found(self, tmp_path: Path, count: int, expected: str) -> None:
        exit_code, text = _run_import(tmp_path, count)
        _pre(exit_code == 0, f"import-mappings exit code {exit_code}")
        line = _line(text, "✓ Found")
        _pre(line is not None, "no '✓ Found' line")
        assert line == expected

    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(1, "Importing 1 entity...", id="C6-1"),
            pytest.param(2, "Importing 2 entities...", id="C6-2"),
        ],
    )
    def test_c6_import_importing(
        self, tmp_path: Path, count: int, expected: str
    ) -> None:
        exit_code, text = _run_import(tmp_path, count)
        _pre(exit_code == 0, f"import-mappings exit code {exit_code}")
        line = _line(text, "Importing")
        _pre(line is not None, "no 'Importing' line")
        assert line == expected

    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(0, "Mapping Validation Review (0 mappings)", id="C7-0"),
            pytest.param(1, "Mapping Validation Review (1 mapping)", id="C7-1"),
            pytest.param(2, "Mapping Validation Review (2 mappings)", id="C7-2"),
        ],
    )
    def test_c7_validation_table(self, count: int, expected: str) -> None:
        from gdpr_pseudonymizer.cli.commands import validate_mappings

        console = _capture()
        with patch.object(validate_mappings, "console", console):
            validate_mappings._display_validation_table(_rows(count), {})
        line = _line(_text(console), "Mapping Validation Review (")
        _pre(line is not None, "no 'Mapping Validation Review (' line")
        assert line == expected

    @pytest.mark.parametrize(
        ("count", "expected"),
        [
            pytest.param(1, "Interactive Mapping Review (1 mapping)", id="C8-1"),
            pytest.param(2, "Interactive Mapping Review (2 mappings)", id="C8-2"),
        ],
    )
    def test_c8_interactive_review(self, count: int, expected: str) -> None:
        from gdpr_pseudonymizer.cli.commands import validate_mappings

        console = _capture()
        with (
            patch.object(validate_mappings, "console", console),
            patch.object(validate_mappings.Confirm, "ask", return_value=False),
        ):
            validate_mappings._interactive_review(_rows(count))
        line = _line(_text(console), "Interactive Mapping Review (")
        _pre(line is not None, "no 'Interactive Mapping Review (' line")
        assert line == expected


# ---------------------------------------------------------------------------
# C9, C10: the review's summary and final screens
# ---------------------------------------------------------------------------


class TestReviewScreens:
    @pytest.mark.parametrize(
        ("names", "expected"),
        [
            pytest.param(9, "Estimated validation time: < 1 minute", id="C9-9"),
            pytest.param(10, "Estimated validation time: ~1 minute", id="C9-10"),
            pytest.param(19, "Estimated validation time: ~1 minute", id="C9-19"),
            pytest.param(20, "Estimated validation time: ~2 minutes", id="C9-20"),
        ],
    )
    def test_c9_estimated_time(self, names: int, expected: str) -> None:
        from gdpr_pseudonymizer.validation.ui import SummaryScreen

        console = _capture()
        SummaryScreen(console=console).display(
            total_entities=names,
            entity_counts={"PERSON": names},
            unique_entities=names,
        )
        line = _line(_text(console), "Estimated validation time:")
        _pre(line is not None, "no 'Estimated validation time:' line")
        assert line == expected

    @pytest.mark.parametrize(
        ("unique", "total", "expected"),
        [
            pytest.param(0, 2, None, id="C10-u0"),
            pytest.param(
                1,
                2,
                "Reviewed 1 unique entity (applied to 2 total occurrences)",
                id="C10-u1",
            ),
            pytest.param(
                2,
                3,
                "Reviewed 2 unique entities (applied to 3 total occurrences)",
                id="C10-u2",
            ),
        ],
    )
    def test_c10_reviewed_unique(
        self, unique: int, total: int, expected: str | None
    ) -> None:
        from gdpr_pseudonymizer.validation.ui import FinalConfirmationScreen

        console = _capture()
        FinalConfirmationScreen(console=console).display(
            {"confirmed": total, "unique": unique, "total": total}
        )
        line = _line(_text(console), "Reviewed")
        if expected is not None:
            _pre(line is not None, "no 'Reviewed' line")
        assert line == expected


# ---------------------------------------------------------------------------
# C11 to C16: the review workflow
# ---------------------------------------------------------------------------

# The review sets: names, how many occurrences are decided beforehand, and
# how many groups the session holds.
SET_1 = ([NAME_A], 0, 1)  # one name once
SET_2 = ([NAME_A, NAME_A], 0, 1)  # one name twice
SET_3 = ([NAME_A, NAME_B], 0, 2)  # two names once each
SET_4 = ([NAME_A, NAME_A], 1, 1)  # one name twice, the first decided
SET_5 = ([NAME_A], 1, 1)  # one name once, already decided


def _review(
    review_set: tuple[list[str], int, int], action: str
) -> dict[str, str | None]:
    """Run _review_entities_by_type on a set with a batch action, recording
    the heading, the batch prompt and the batch result."""
    import gdpr_pseudonymizer.validation.workflow as workflow_module
    from gdpr_pseudonymizer.validation.models import ValidationSession

    names, decided, groups = review_set
    entities, text = _entities(names)
    session = ValidationSession(document_path="a.txt", document_text=text)
    for entity in entities:
        session.add_entity(entity)
    for entity in session.entities[:decided]:
        session.mark_confirmed(entity)
    _pre(
        len(session.get_entity_groups("PERSON")) == groups,
        f"session holds {len(session.get_entity_groups('PERSON'))} groups",
    )
    workflow = workflow_module.ValidationWorkflow()
    with (
        patch.object(workflow_module, "get_user_action", return_value=action),
        patch.object(
            workflow_module, "get_confirmation", return_value=True
        ) as confirmation,
        patch.object(workflow_module, "display_info_message") as info,
        patch.object(workflow_module, "display_success_message") as success,
        patch.object(workflow.review_screen, "display_entity"),
    ):
        workflow._review_entities_by_type(session, lambda e: PSEUDO_A)
    infos = [c.args[0] for c in info.call_args_list]
    successes = [c.args[0] for c in success.call_args_list]
    prompts = [c.args[0] for c in confirmation.call_args_list]
    return {
        "heading": next((m for m in infos if m.startswith("Reviewing")), None),
        "prompt": next(
            (m for m in prompts if m.startswith(("Accept all", "Reject all"))), None
        ),
        "done": next(
            (
                m
                for m in successes + infos
                if m.startswith(("Accepted all", "✗ Rejected all"))
            ),
            None,
        ),
    }


def _found(message: str | None, what: str) -> str:
    _pre(message is not None, f"no {what} message")
    assert message is not None
    return message


class TestReviewWorkflow:
    @pytest.mark.parametrize(
        ("kept", "expected"),
        [
            pytest.param(0, "Validation complete. Processing 0 entities.", id="C11-0"),
            pytest.param(
                1,
                "Validation complete. Processing 1 entity.",
                id="C11-1",
            ),
            pytest.param(2, "Validation complete. Processing 2 entities.", id="C11-2"),
        ],
    )
    def test_c11_validation_complete(self, kept: int, expected: str) -> None:
        import gdpr_pseudonymizer.validation.workflow as workflow_module

        entities, text = _entities([NAME_A, NAME_B])
        workflow = workflow_module.ValidationWorkflow()

        def keep_first(session: Any, *args: Any, **kwargs: Any) -> None:
            for entity in session.entities[:kept]:
                session.mark_confirmed(entity)

        with (
            patch.object(workflow, "_display_summary"),
            patch.object(workflow, "_review_entities_by_type", side_effect=keep_first),
            patch.object(workflow.final_screen, "display"),
            patch.object(workflow_module, "get_confirmation", return_value=True),
            patch.object(workflow_module, "display_info_message") as info,
        ):
            sent = workflow.run(entities, text)
        _pre(len(sent) == kept, f"run returned {len(sent)} entities")
        messages = [c.args[0] for c in info.call_args_list]
        line = next((m for m in messages if m.startswith("Validation complete")), None)
        assert _found(line, "'Validation complete'") == expected

    @pytest.mark.parametrize(
        ("review_set", "expected"),
        [
            pytest.param(
                SET_1,
                "Reviewing PERSON entities (1 occurrence, 1 unique)",
                id="C12-A1",
            ),
            pytest.param(
                SET_2,
                "Reviewing PERSON entities (2 occurrences, 1 unique)",
                id="C12-A2",
            ),
            pytest.param(
                SET_3,
                "Reviewing PERSON entities (2 occurrences, 2 unique)",
                id="C12-A3",
            ),
        ],
    )
    def test_c12_reviewing_heading(
        self, review_set: tuple[list[str], int, int], expected: str
    ) -> None:
        heading = _review(review_set, "batch_accept")["heading"]
        assert _found(heading, "'Reviewing'") == expected

    @pytest.mark.parametrize(
        ("review_set", "expected"),
        [
            pytest.param(
                SET_1,
                "Accept all 1 unique PERSON entity (1 total occurrence)?",
                id="C13-A1",
            ),
            pytest.param(
                SET_2,
                "Accept all 1 unique PERSON entity (2 total occurrences)?",
                id="C13-A2",
            ),
            pytest.param(
                SET_3,
                "Accept all 2 unique PERSON entities (2 total occurrences)?",
                id="C13-A3",
            ),
        ],
    )
    def test_c13_accept_all_prompt(
        self, review_set: tuple[list[str], int, int], expected: str
    ) -> None:
        prompt = _review(review_set, "batch_accept")["prompt"]
        assert _found(prompt, "'Accept all'") == expected

    @pytest.mark.parametrize(
        ("review_set", "expected"),
        [
            pytest.param(
                SET_1,
                "Accepted all 1 PERSON entity (1 total occurrence)",
                id="C14-A1",
            ),
            pytest.param(
                SET_2,
                "Accepted all 2 PERSON entities (2 total occurrences)",
                id="C14-A2",
            ),
            pytest.param(
                SET_3,
                "Accepted all 2 PERSON entities (2 total occurrences)",
                id="C14-A3",
            ),
            pytest.param(
                SET_4,
                "Accepted all 1 PERSON entity (2 total occurrences)",
                id="C14-A4",
            ),
            pytest.param(
                SET_5,
                "Accepted all 0 PERSON entities (1 total occurrence)",
                id="C14-A5",
            ),
        ],
    )
    def test_c14_accepted_all(
        self, review_set: tuple[list[str], int, int], expected: str
    ) -> None:
        done = _review(review_set, "batch_accept")["done"]
        assert _found(done, "'Accepted all'") == expected

    @pytest.mark.parametrize(
        ("review_set", "expected"),
        [
            pytest.param(
                SET_1,
                "Reject all 1 unique PERSON entity (1 total occurrence)?",
                id="C15-R1",
            ),
            pytest.param(
                SET_2,
                "Reject all 1 unique PERSON entity (2 total occurrences)?",
                id="C15-R2",
            ),
            pytest.param(
                SET_3,
                "Reject all 2 unique PERSON entities (2 total occurrences)?",
                id="C15-R3",
            ),
        ],
    )
    def test_c15_reject_all_prompt(
        self, review_set: tuple[list[str], int, int], expected: str
    ) -> None:
        prompt = _review(review_set, "batch_reject")["prompt"]
        assert _found(prompt, "'Reject all'") == expected

    @pytest.mark.parametrize(
        ("review_set", "expected"),
        [
            pytest.param(
                SET_1,
                "✗ Rejected all 1 PERSON entity (1 total occurrence)",
                id="C16-R1",
            ),
            pytest.param(
                SET_2,
                "✗ Rejected all 2 PERSON entities (2 total occurrences)",
                id="C16-R2",
            ),
            pytest.param(
                SET_3,
                "✗ Rejected all 2 PERSON entities (2 total occurrences)",
                id="C16-R3",
            ),
            pytest.param(
                SET_4,
                "✗ Rejected all 1 PERSON entity (2 total occurrences)",
                id="C16-R4",
            ),
            pytest.param(
                SET_5,
                "✗ Rejected all 0 PERSON entities (1 total occurrence)",
                id="C16-R5",
            ),
        ],
    )
    def test_c16_rejected_all(
        self, review_set: tuple[list[str], int, int], expected: str
    ) -> None:
        done = _review(review_set, "batch_reject")["done"]
        assert _found(done, "'✗ Rejected all'") == expected

    @pytest.mark.parametrize(
        ("action", "expected"),
        [
            pytest.param(
                "batch_accept",
                "Accept all 3 unique PERSON entities (2 total occurrences)?",
                marks=XFAIL,
                id="C13-sent-back",
            ),
            pytest.param(
                "batch_reject",
                "Reject all 3 unique PERSON entities (2 total occurrences)?",
                marks=XFAIL,
                id="C15-sent-back",
            ),
        ],
    )
    def test_c13_c15_after_names_come_back(self, action: str, expected: str) -> None:
        """QA's REQ-192-01. One name, written in capitals without its accent
        and in title case with it, is one joined group (Story 10.19's
        « MEZOR » and « Mézor »). [E] with a correction found at neither place
        sends both places back to the review as their own names (Story
        10.19), so the type's list grows from 1 group to 3. Accept all and
        Reject all on the next group count 3 names: the noun is the plural."""
        import gdpr_pseudonymizer.validation.workflow as workflow_module
        from gdpr_pseudonymizer.validation.models import ValidationSession

        entities, text = _entities(["MEZOR", "Mézor"])
        session = ValidationSession(document_path="a.txt", document_text=text)
        for entity in entities:
            session.add_entity(entity)
        groups = session.get_entity_groups("PERSON")
        _pre(len(groups) == 1, f"session holds {len(groups)} groups, not 1")
        _pre(bool(groups[0].joined_parts), "the two forms are not one joined group")
        workflow = workflow_module.ValidationWorkflow()
        with (
            patch.object(
                workflow_module, "get_user_action", side_effect=["modify", action]
            ),
            patch.object(workflow_module, "get_text_input", return_value=NAME_B),
            patch.object(
                workflow_module, "get_confirmation", return_value=True
            ) as confirmation,
            patch.object(workflow_module, "display_info_message"),
            patch.object(workflow_module, "display_success_message"),
            patch.object(workflow.review_screen, "display_entity") as display,
        ):
            workflow._review_entities_by_type(session, lambda e: PSEUDO_A)
        totals = [c.args[4] for c in display.call_args_list]
        _pre(totals == [1, 3], f"groups shown out of {totals}, not [1, 3]")
        prompts = [c.args[0] for c in confirmation.call_args_list]
        prompt = next(
            (p for p in prompts if p.startswith(("Accept all", "Reject all"))), None
        )
        assert _found(prompt, "'Accept all' or 'Reject all'") == expected


# ---------------------------------------------------------------------------
# C17: the names accepted because they already have a mapping
# ---------------------------------------------------------------------------


class TestAutoAccepted:
    @pytest.mark.parametrize(
        ("names", "known", "expected"),
        [
            pytest.param([NAME_A], set(), None, id="C17-0"),
            pytest.param(
                [NAME_A],
                {NAME_A},
                "Auto-accepted 1 known entity (1 unique) with existing mappings",
                id="C17-1",
            ),
            pytest.param(
                [NAME_A, NAME_A],
                {NAME_A},
                "Auto-accepted 2 known entities (1 unique) with existing mappings",
                id="C17-2u1",
            ),
            pytest.param(
                [NAME_A, NAME_B],
                {NAME_A, NAME_B},
                "Auto-accepted 2 known entities (2 unique) with existing mappings",
                id="C17-2u2",
            ),
        ],
    )
    def test_c17_auto_accepted(
        self, names: list[str], known: set[str], expected: str | None
    ) -> None:
        import gdpr_pseudonymizer.core.document_processor as document_processor

        entities, text = _entities(names)
        processor = document_processor.DocumentProcessor(db_path="t.db", passphrase="p")
        messages: list[str] = []
        processor._notifier = messages.append
        ctx = MagicMock()
        ctx.compositional_engine.strip_titles.side_effect = lambda t: t
        ctx.compositional_engine.strip_prepositions.side_effect = lambda t: t
        ctx.mapping_repo.find_by_full_name_and_type.side_effect = lambda name, _type: (
            MagicMock() if name in known else None
        )
        unknown = [e for e in entities if e.text not in known]
        with (
            patch.object(document_processor, "ask_for_missed_names", return_value=[]),
            patch.object(
                document_processor, "run_validation_workflow", return_value=unknown
            ),
        ):
            processor._run_validation(
                ctx=ctx,
                detected_entities=entities,
                document_text=text,
                input_path="a.txt",
                skip_validation=False,
                pseudonym_assigner=MagicMock(),
            )
        line = next((m for m in messages if m.startswith("Auto-accepted")), None)
        if expected is not None:
            _pre(line is not None, "no 'Auto-accepted' message")
        assert line == expected


# ---------------------------------------------------------------------------
# C18, C19: the batch command
# ---------------------------------------------------------------------------


class _FakePool:
    """Stands in for multiprocessing.Pool: no process is spawned."""

    def __init__(self, processes: int) -> None:
        self.processes = processes

    def __enter__(self) -> _FakePool:
        return self

    def __exit__(self, *args: Any) -> bool:
        return False

    def imap_unordered(self, fn: Any, args: Any) -> Any:
        for arg in args:
            yield {
                "success": True,
                "file": arg[0],
                "entities_detected": 0,
                "entities_new": 0,
                "entities_reused": 0,
            }


class TestBatchMessages:
    @pytest.mark.parametrize(
        ("workers", "expected"),
        [
            pytest.param(1, "Processing (1 worker)...", id="C18-1"),
            pytest.param(2, "Processing (2 workers)...", id="C18-2"),
        ],
    )
    def test_c18_processing_workers(
        self, tmp_path: Path, workers: int, expected: str
    ) -> None:
        import gdpr_pseudonymizer.cli.commands.batch as batch

        descriptions: list[str] = []

        class RecordingProgress(Progress):
            def add_task(self, description: Any, *args: Any, **kwargs: Any) -> Any:
                descriptions.append(str(description))
                return super().add_task(description, *args, **kwargs)

        with (
            patch.object(batch, "Pool", _FakePool),
            patch.object(batch, "cpu_count", return_value=8),
            patch.object(batch, "Progress", RecordingProgress),
            patch.object(batch, "console", _capture()),
        ):
            batch._process_batch_parallel(
                files=[tmp_path / "a.txt"],
                output_dir=None,
                db_path="t.db",
                passphrase="p",
                theme="neutral",
                model="spacy",
                num_workers=workers,
            )
        line = next((d for d in descriptions if d.startswith("Processing (")), None)
        assert _found(line, "'Processing ('") == expected

    @pytest.mark.parametrize(
        ("errors", "expected"),
        [
            pytest.param(10, None, id="C19-10"),
            pytest.param(11, "... and 1 more error", id="C19-11"),
            pytest.param(12, "... and 2 more errors", id="C19-12"),
        ],
    )
    def test_c19_more_errors(self, errors: int, expected: str | None) -> None:
        import gdpr_pseudonymizer.cli.commands.batch as batch

        result = batch.BatchResult(
            total_files=errors,
            failed_files=errors,
            errors=[f"f{i}.txt: x" for i in range(errors)],
        )
        console = _capture()
        with patch.object(batch, "console", console):
            batch._display_batch_summary(result)
        line = _line(_text(console), "... and")
        if expected is not None:
            _pre(line is not None, "no '... and' line")
        assert line == expected
