"""CLI UI components for validation workflow.

This module contains Rich-based UI components for displaying entities
and capturing user input during the validation workflow.
"""

from __future__ import annotations

import readchar
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from gdpr_pseudonymizer.core.written_spans import NotWritten
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.utils.text_form import composed

# Create Rich console for output
console = Console()


def generate_context_dots(current_index: int, total: int) -> str:
    """Generate dot indicator string for context cycling.

    Args:
        current_index: Current context position (1-based)
        total: Total number of contexts

    Returns:
        Dot indicator string, e.g., "○ ● ○ ○ ○".
        Empty string when total <= 1.
        Truncated format for total > 10.
    """
    if total <= 1:
        return ""

    if total <= 10:
        return " ".join("●" if i == current_index else "○" for i in range(1, total + 1))

    # Truncated format for >10 contexts to avoid line wrapping
    visible_start = [1, 2, 3]
    visible_end = [total - 1, total]

    if current_index in visible_start or current_index in visible_end:
        parts = []
        for i in visible_start:
            parts.append("●" if i == current_index else "○")
        parts.append("…")
        for i in visible_end:
            parts.append("●" if i == current_index else "○")
        return " ".join(parts)

    # Current position is in the middle — show it explicitly
    parts = ["○", "○", "…", "●", "…"]
    for i in visible_end:
        parts.append("●" if i == current_index else "○")
    return " ".join(parts)


def get_user_action() -> str:
    """Capture single keypress for user action.

    Returns:
        Action string: confirm, reject, modify, add, change_pseudonym,
                      next, previous, help, quit, batch_accept, batch_reject,
                      expand_context (X key for cycling group contexts),
                      change_type, invalid
    """
    key = readchar.readkey()

    # Map single-key actions
    # Check batch operations FIRST (Shift+A, Shift+R) before lowercase checks
    if key == " ":
        return "confirm"
    elif key == "A":  # Shift+A (must check uppercase before lowercase)
        return "batch_accept"
    elif key == "R":  # Shift+R (must check uppercase before lowercase)
        return "batch_reject"
    elif key.lower() == "r":
        return "reject"
    elif key.lower() == "e":
        return "modify"
    elif key.lower() == "a":
        return "add"
    elif key.lower() == "t":
        return "change_type"
    elif key.lower() == "c":
        return "change_pseudonym"
    elif key.lower() == "x":
        return "expand_context"
    elif key.lower() == "h" or key == "?":
        return "help"
    elif key.lower() == "n" or key == readchar.key.DOWN or key == readchar.key.RIGHT:
        return "next"
    elif key.lower() == "p" or key == readchar.key.UP or key == readchar.key.LEFT:
        return "previous"
    elif key.lower() == "q":
        return "quit"
    else:
        return "invalid"


def get_text_input(prompt_text: str) -> str:
    """Get text input from user using Rich prompt.

    Story 10.20: the text is read in composed form (Unicode NFC), so a name
    typed or pasted with a separate accent mark is the usual name. Every
    text typed in the review goes through here ([A], [E], [C], [T]).

    Args:
        prompt_text: Prompt message to display

    Returns:
        User input string, composed
    """
    return composed(Prompt.ask(prompt_text))


def get_confirmation(prompt_text: str) -> bool:
    """Get yes/no confirmation from user.

    Args:
        prompt_text: Confirmation message to display

    Returns:
        True if user confirms, False otherwise
    """
    return Confirm.ask(prompt_text)


class SummaryScreen:
    """Summary screen showing entity detection statistics."""

    def __init__(self, console: Console | None = None) -> None:
        """Initialize summary screen.

        Args:
            console: Rich Console instance (creates new if None)
        """
        self.console = console or Console()

    def display(
        self,
        total_entities: int,
        entity_counts: dict[str, int],
        unique_entities: int | None = None,
    ) -> None:
        """Display summary of detected entities.

        Args:
            total_entities: Total number of entities detected
            entity_counts: Dictionary mapping entity type to count
            unique_entities: Number of unique entities (optional, for deduplication)
        """
        self.console.clear()
        self.console.print()

        # Create summary panel
        summary_lines = []

        # Show unique vs total if deduplication is in use
        if unique_entities is not None and unique_entities != total_entities:
            summary_lines.append(
                f"[bold cyan]Total entities detected:[/bold cyan] {total_entities} "
                f"[dim]({unique_entities} unique)[/dim]"
            )
        else:
            summary_lines.append(
                f"[bold cyan]Total entities detected:[/bold cyan] {total_entities}"
            )

        summary_lines.append("")

        for entity_type, count in sorted(entity_counts.items()):
            if entity_type == "PERSON":
                icon = "👤"
            elif entity_type == "LOCATION":
                icon = "📍"
            elif entity_type == "ORG":
                icon = "🏢"
            else:
                icon = "❓"
            summary_lines.append(f"{icon} [magenta]{entity_type}:[/magenta] {count}")

        summary_lines.append("")

        # Estimate validation time (6 seconds per unique entity)
        validation_count = (
            unique_entities if unique_entities is not None else total_entities
        )
        estimated_minutes = (validation_count * 6) // 60
        if estimated_minutes < 1:
            time_str = "< 1 minute"
        elif estimated_minutes == 1:
            time_str = "~1 minute"
        else:
            time_str = f"~{estimated_minutes} minutes"

        summary_lines.append(f"[yellow]Estimated validation time:[/yellow] {time_str}")
        summary_lines.append("")
        summary_lines.append(
            "[dim]Press [bold]Enter[/bold] to begin validation review...[/dim]"
        )

        panel = Panel(
            "\n".join(summary_lines),
            title="📋 Entity Detection Summary",
            border_style="cyan",
        )

        self.console.print(panel)

    def wait_for_enter(self) -> None:
        """Wait for user to press Enter to continue."""
        readchar.readkey()


def not_written_lines(not_written: NotWritten) -> tuple[str, str] | None:
    """The two lines a review group gets when the end would write another
    group's pseudonym at some of its places (Story 15.1, C1 and C2): what is
    written instead, naming every group that wins (a known name marked
    « known »), then the condition. None when no group is named.
    """
    by = list(not_written.by)
    if not by:
        return None
    known = list(not_written.by_known) + [False] * (len(by) - len(not_written.by_known))
    names = [
        f"{text} ({entity_type}, known)" if is_known else f"{text} ({entity_type})"
        for (text, entity_type), is_known in zip(by, known)
    ]
    if len(names) == 1:
        written = f"the pseudonym of {names[0]},"
    else:
        written = f"the pseudonyms of {', '.join(names[:-1])} and {names[-1]},"
    if not_written.lost < not_written.places:
        written = f"at {not_written.lost} of {not_written.places} places, {written}"
    if not any(known):
        condition = (
            "unless that group is rejected"
            if len(by) == 1
            else "unless one of those groups is rejected"
        )
    elif all(known):
        condition = (
            "written without review: you cannot reject it here"
            if len(by) == 1
            else "written without review: you cannot reject them here"
        )
    else:
        condition = "unless one of those not marked known is rejected"
    return written, condition


class ReviewScreen:
    """Entity review screen for single entity validation."""

    def __init__(self, console: Console | None = None) -> None:
        """Initialize review screen.

        Args:
            console: Rich Console instance (creates new if None)
        """
        self.console = console or Console()

    def display_entity(
        self,
        entity: DetectedEntity,
        context: str,
        pseudonym: str,
        entity_number: int,
        total_entities: int,
        entity_type_filter: str | None = None,
        occurrence_count: int = 1,
        context_index: int = 1,
        variant_texts: list[str] | None = None,
        not_written: NotWritten | None = None,
        changed_from: DetectedEntity | None = None,
        other_changes: list[tuple[DetectedEntity, DetectedEntity, str]] | None = None,
    ) -> None:
        """Display single entity for review.

        Args:
            entity: Entity to display
            context: Context snippet showing entity in document
            pseudonym: Suggested pseudonym
            entity_number: Current entity number (1-indexed)
            total_entities: Total number of entities
            entity_type_filter: Current entity type being reviewed (optional)
            occurrence_count: Number of occurrences (default 1 for single entities)
            context_index: Current context being displayed (1-based, for cycling)
            variant_texts: Non-canonical variant text forms (optional, for grouped entities)
            not_written: The places where the end would write another
                group's pseudonym (Story 15.1, B.5); None when it writes this
                one at every place. Shown as two rows (C1, C2) after the
                pseudonym, from ``not_written_lines``.
            changed_from: The entity as detected, when ``entity`` is the change
                already made to it with [E] or [T] (Story 20.2); shown as a
                « Changed from: » row after the entity.
            other_changes: Each other place of the group that carries a change
                (Story 20.2): the entity as detected, the entity it sends and
                the pseudonym written for it; one « Other change: » row each,
                after the pseudonym.
        """
        self.console.clear()
        self.console.print()

        # Progress indicator
        progress_text = f"Entity {entity_number}/{total_entities}"
        if entity_type_filter:
            progress_text += f" ({entity_type_filter})"

        self.console.print(f"[dim]{progress_text}[/dim]")
        self.console.print()

        # Create entity display table
        table = Table(show_header=False, box=None, padding=(0, 1))
        table.add_column("Label", style="cyan", no_wrap=True)
        table.add_column("Value", style="white")

        # Entity text with occurrence count for groups
        # Story 20.2 (QA REL-202-01): the text is shown as typed or found, never
        # read as Rich markup
        entity_display = f"[bold cyan]{escape(entity.text)}[/bold cyan]"
        if occurrence_count > 1:
            entity_display += f" [dim]({occurrence_count} occurrences)[/dim]"
        if entity.is_ambiguous:
            entity_display = f"⚠️  {entity_display} [yellow](ambiguous)[/yellow]"

        table.add_row("Entity:", entity_display)
        # Story 20.2: the name and type as detected, before the change made
        if changed_from is not None:
            table.add_row(
                "Changed from:",
                f"[yellow]{escape(changed_from.text)} "
                f"({changed_from.entity_type})[/yellow]",
            )

        # Show variant forms if entity has variants
        if variant_texts:
            variants_str = ", ".join(f"[italic]{v}[/italic]" for v in variant_texts)
            table.add_row("Also appears as:", f"[dim]{variants_str}[/dim]")

        table.add_row("Type:", f"[magenta]{entity.entity_type}[/magenta]")

        # Confidence score with color coding
        if entity.confidence is not None:
            conf_percent = int(entity.confidence * 100)
            if conf_percent >= 80:
                conf_color = "green"
            elif conf_percent >= 60:
                conf_color = "yellow"
            else:
                conf_color = "red"
            confidence_bar = "█" * (conf_percent // 5)
            table.add_row(
                "Confidence:",
                f"[{conf_color}]{conf_percent}%[/{conf_color}] [{conf_color}]{confidence_bar}[/{conf_color}]",
            )

        table.add_row("→ Pseudonym:", f"[green]{pseudonym}[/green]")
        # Story 20.2: each other place of the group that carries a change
        for detected, sent, written in other_changes or []:
            table.add_row(
                "Other change:",
                f"[yellow]{escape(detected.text)} → {escape(sent.text)} "
                f"({sent.entity_type}), pseudonym {escape(written)}[/yellow]",
            )
        # Story 15.1 (C1, C2): what is written instead, then the condition
        lines = not_written_lines(not_written) if not_written is not None else None
        if lines is not None:
            table.add_row("Written instead:", escape(lines[0]))
            table.add_row("", escape(lines[1]))
        table.add_row("", "")

        # Context with cycling indicator for groups
        context_label = "Context:"
        if occurrence_count > 1:
            dots = generate_context_dots(context_index, occurrence_count)
            context_label = f"Context ({context_index}/{occurrence_count}): {dots}"
        table.add_row(context_label, f"[dim]{context}[/dim]")

        self.console.print(table)
        self.console.print()

        # Context cycling hint for groups
        if occurrence_count > 1:
            self.console.print("[dim]\\[Press X to cycle][/dim]")
            self.console.print()

        # Action hints
        self.console.print("[bold]Actions:[/bold]")
        self.console.print(
            "  [Space] Confirm  [R] Reject  [E] Modify  [T] Change Type"
            "  [C] Change Pseudonym"
        )
        self.console.print(
            "  [N/→] Next  [P/←] Previous  [A] Add Entity  [H] Help  [Q] Quit"
        )
        self.console.print()
        self.console.print("[dim]Choose action:[/dim] ", end="")

    def display_ambiguous_warning(self, entity: DetectedEntity, reason: str) -> None:
        """Display warning for ambiguous entity.

        Args:
            entity: Ambiguous entity
            reason: Reason for ambiguity
        """
        warning_panel = Panel(
            f"⚠️  [yellow]Ambiguous entity detected[/yellow]\n\n"
            f"Entity: [bold]{entity.text}[/bold]\n"
            f"Reason: {reason}\n\n"
            f"[dim]Please review carefully and confirm or modify.[/dim]",
            title="Ambiguity Warning",
            border_style="yellow",
        )
        self.console.print(warning_panel)
        self.console.print()


# Story 10.13: wording approved by Lionel on 2026-10-16.
STILL_TO_REVIEW_LINE = "⚠ Still to review: %1 (left in plain text)"


class FinalConfirmationScreen:
    """Final confirmation screen showing validation summary."""

    def __init__(self, console: Console | None = None) -> None:
        """Initialize final confirmation screen.

        Args:
            console: Rich Console instance (creates new if None)
        """
        self.console = console or Console()

    def display(self, summary_stats: dict[str, int], still_to_review: int = 0) -> None:
        """Display validation summary, including the Story 10.13 warning.

        Warning wording follows Lionel's approval of 2026-10-16.

        Args:
            summary_stats: Dictionary with counts (confirmed, rejected, modified, added, unique, total)
            still_to_review: Number of pending names left in plain text.
        """
        self.console.clear()
        self.console.print()

        # Calculate total decisions and occurrences
        total_decisions = (
            summary_stats.get("confirmed", 0)
            + summary_stats.get("modified", 0)
            + summary_stats.get("added", 0)
            + summary_stats.get("changed_pseudonym", 0)
        )

        # Create summary lines
        summary_lines = [
            "[bold cyan]Validation Complete![/bold cyan]",
            "",
        ]

        # Show unique vs total if deduplication occurred
        total_entities = summary_stats.get("total", 0)
        unique_entities = summary_stats.get("unique", 0)
        if unique_entities and unique_entities != total_entities:
            noun = "entity" if unique_entities == 1 else "entities"
            summary_lines.append(
                f"[dim]Reviewed {unique_entities} unique {noun} "
                f"(applied to {total_entities} total occurrences)[/dim]"
            )
            summary_lines.append("")

        summary_lines.extend(
            [
                f"✓ Confirmed: [green]{summary_stats.get('confirmed', 0)}[/green]",
                f"✗ Rejected: [red]{summary_stats.get('rejected', 0)}[/red]",
                f"✏️  Modified: [yellow]{summary_stats.get('modified', 0)}[/yellow]",
                f"➕ Added: [cyan]{summary_stats.get('added', 0)}[/cyan]",
            ]
        )

        if summary_stats.get("changed_pseudonym", 0) > 0:
            summary_lines.append(
                f"🔄 Custom Pseudonyms: [magenta]{summary_stats.get('changed_pseudonym', 0)}[/magenta]"
            )

        summary_lines.extend(
            ["", f"[bold]Total entities to process:[/bold] {total_decisions}"]
        )

        if still_to_review > 0:
            warning = STILL_TO_REVIEW_LINE.replace("%1", str(still_to_review))
            summary_lines.extend(["", f"[yellow]{warning}[/yellow]"])

        panel = Panel(
            "\n".join(summary_lines),
            title="📊 Validation Summary",
            border_style="green",
        )

        self.console.print(panel)
        self.console.print()


class HelpOverlay:
    """Help overlay displaying keyboard shortcuts."""

    def __init__(self, console: Console | None = None) -> None:
        """Initialize help overlay.

        Args:
            console: Rich Console instance (creates new if None)
        """
        self.console = console or Console()

    def display(self) -> None:
        """Display help overlay with keyboard shortcuts."""
        help_text = """[bold cyan]Keyboard Shortcuts[/bold cyan]

[bold]Core Actions:[/bold]
  [Space]     Confirm entity and pseudonym
  [R]         Reject entity (mark as false positive)
  [E]         Edit entity text
  [A]         Add missed entity manually
  [C]         Change suggested pseudonym
  [T]         Change entity type (PERSON / LOCATION / ORG)

[bold]Navigation:[/bold]
  [N] / [→]   Next entity
  [P] / [←]   Previous entity
  [X]         Cycle contexts (for entities with multiple occurrences)
  [Q]         Quit validation (with confirmation)

[bold]Batch Operations:[/bold]
  [Shift+A]   Accept all entities of current type
  [Shift+R]   Reject all entities of current type

[bold]Help & Utility:[/bold]
  [H] / [?]   Show this help overlay

[dim]Press any key to close help...[/dim]
"""
        self.console.clear()
        self.console.print()

        panel = Panel(help_text, title="❓ Help", border_style="cyan")
        self.console.print(panel)

        # Wait for any key
        readchar.readkey()


def display_error_message(title: str, message: str) -> None:
    """Display error message to user.

    Args:
        title: Error title
        message: Error message details
    """
    console.print()
    error_panel = Panel(
        f"[red]{message}[/red]", title=f"❌ {title}", border_style="red"
    )
    console.print(error_panel)
    console.print()


def display_info_message(message: str) -> None:
    """Display info message to user.

    Args:
        message: Info message to display
    """
    console.print(f"[cyan]ℹ️  {message}[/cyan]")


def display_warning_message(message: str) -> None:
    """Display warning message to user.

    Args:
        message: Warning message to display
    """
    console.print(f"[yellow]⚠️  {message}[/yellow]")


def display_success_message(message: str) -> None:
    """Display success message to user.

    Args:
        message: Success message to display
    """
    console.print(f"[green]✓ {message}[/green]")
