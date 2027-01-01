"""Pseudonym assignment engine interface and stub implementation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from gdpr_pseudonymizer.pseudonym.gender_detector import GenderDetector
from gdpr_pseudonymizer.utils.french_patterns import (
    strip_french_prepositions,
    strip_name_titles,
)
from gdpr_pseudonymizer.utils.logger import get_logger

if TYPE_CHECKING:
    from gdpr_pseudonymizer.data.repositories.mapping_repository import (
        MappingRepository,
    )

logger = get_logger(__name__)


@dataclass
class PseudonymAssignment:
    """Result of pseudonym assignment operation.

    Attributes:
        pseudonym_full: Complete pseudonym string
        pseudonym_first: First name component (PERSON only)
        pseudonym_last: Last name component (PERSON only)
        theme: Library used for assignment (neutral/star_wars/lotr)
        exhaustion_percentage: Library usage percentage (0.0-1.0)
        is_ambiguous: Whether entity is flagged as ambiguous
        ambiguity_reason: Reason for ambiguity flag (if any)
    """

    pseudonym_full: str
    pseudonym_first: str | None
    pseudonym_last: str | None
    theme: str
    exhaustion_percentage: float
    is_ambiguous: bool = False
    ambiguity_reason: str | None = None


class PseudonymManager(ABC):
    """Abstract interface for pseudonym assignment.

    Implementations must handle compositional logic (reusing first/last names)
    and library exhaustion tracking.
    """

    @abstractmethod
    def load_library(self, theme: str) -> None:
        """Load pseudonym library from JSON file.

        Args:
            theme: Library theme name (neutral, star_wars, lotr)

        Raises:
            FileNotFoundError: If library file not found
            ValueError: If library format is invalid
        """
        pass

    @abstractmethod
    def assign_pseudonym(
        self,
        entity_type: str,
        first_name: str | None = None,
        last_name: str | None = None,
        gender: str | None = None,
        existing_first: str | None = None,
        existing_last: str | None = None,
        place_word: str | None = None,
        real_place: str | None = None,
    ) -> PseudonymAssignment:
        """Assign pseudonym using compositional logic.

        For PERSON entities with split names, this method will attempt to reuse
        existing pseudonym components to maintain consistency.

        Args:
            entity_type: Entity type (PERSON, LOCATION, ORG)
            first_name: First name component (PERSON only)
            last_name: Last name component (PERSON only)
            gender: Gender hint for name selection (male/female/neutral/unknown)
            existing_first: Existing first name pseudonym to reuse
            existing_last: Existing last name pseudonym to reuse
            place_word: LOCATION only: the word before the place, one of
                ``place_names``' words; None is no such word (Story 13.1)
            real_place: LOCATION only: the real place's text, whose first
                letter orders the names (Story 13.1)

        Returns:
            PseudonymAssignment with selected pseudonym and metadata

        Raises:
            ValueError: If entity_type is invalid
            RuntimeError: If library is exhausted
        """
        pass

    @abstractmethod
    def check_exhaustion(self) -> float:
        """Get library exhaustion percentage.

        Returns:
            Float between 0.0 (unused) and 1.0 (fully exhausted)
        """
        pass

    @abstractmethod
    def reset_preview_state(self) -> None:
        """Reset internal state accumulated during validation preview.

        Clears used pseudonyms and component mappings generated during
        preview/validation so they don't cause false collision positives
        during actual processing.
        """
        pass

    @abstractmethod
    def get_component_mapping(self, component: str, component_type: str) -> str | None:
        """Look up an in-memory component mapping.

        Args:
            component: Real component value (e.g., "Dubois")
            component_type: Component type ("first_name" or "last_name")

        Returns:
            Pseudonym component if found, None otherwise
        """
        pass

    @abstractmethod
    def set_real_name_check(self, check: Callable[[str], bool] | None) -> None:
        """The real-name check of the document being written (Story 11.6): a
        drawn value it accepts is drawn again. None removes it.

        Args:
            check: Takes a drawn first name, last name, place or
                organisation; True when it is a real name of the document
        """
        pass

    @abstractmethod
    def accepts_value(
        self,
        value: str,
        kind: str,
        real_component: str | None = None,
        place_word: str | None = None,
    ) -> bool:
        """Whether a draw would accept this value now (Story 11.5): the
        real-name check (Story 11.6), and the value not taken. ``kind`` is
        "first_name", "last_name", "LOCATION" or "ORG".

        Args:
            value: A first name, last name, place or organisation
            kind: What the value is drawn as
            real_component: The real first or last name the part is for
                (persons only), None for a lone word's other part
            place_word: LOCATION only: the word the value must fit (Story
                13.1); None is no such word

        Returns:
            True when a draw for ``kind`` would keep the value
        """
        pass

    @abstractmethod
    def is_used(self, pseudonym_full: str) -> bool:
        """Whether a full pseudonym is already given (stored rows, custom
        pseudonyms, pseudonyms of this run; Story 11.5)."""
        pass


class CompositionalPseudonymEngine:
    """Assigns pseudonyms using compositional strict matching logic.

    This engine implements the compositional pseudonymization logic where:
    - Full names are parsed into first and last name components
    - Existing component mappings are reused for consistency
    - Standalone components are flagged as potentially ambiguous
    - Shared components maintain consistent pseudonym mapping

    Example:
        "Marie Dubois" -> "Leia Organa"
        "Marie Dupont" -> "Leia Skywalker" (reuses "Leia" for "Marie")
        "Marie" (standalone) -> "Leia" (flagged as ambiguous)

    Attributes:
        pseudonym_manager: LibraryBasedPseudonymManager for pseudonym selection
        mapping_repository: MappingRepository for component query/persistence
    """

    def __init__(
        self,
        pseudonym_manager: PseudonymManager,
        mapping_repository: MappingRepository,
        gender_detector: GenderDetector | None = None,
    ):
        """Initialize compositional pseudonym engine.

        Args:
            pseudonym_manager: Pseudonym manager for library-based selection
            mapping_repository: Repository for querying existing component mappings
            gender_detector: Optional gender detector for auto-detecting gender
                from entity text when gender=None is passed
        """
        self.pseudonym_manager = pseudonym_manager
        self.mapping_repository = mapping_repository
        self.gender_detector = gender_detector

    def strip_titles(self, text: str) -> str:
        """Remove French honorific titles from entity text.

        Handles titles with/without periods, case-insensitive.
        Multiple titles are stripped iteratively.

        Examples:
            "Dr. Marie Dubois" → "Marie Dubois"
            "M Jean-Pierre" → "Jean-Pierre"
            "DR MARIE DUBOIS" → "MARIE DUBOIS"
            "Dr. Pr. Marie Dubois" → "Marie Dubois"

        Args:
            text: Entity text potentially containing titles

        Returns:
            Text with titles removed (Story 23.4: a title word followed by an
            apostrophe or a hyphen is part of the name)
        """
        return strip_name_titles(text)

    def strip_prepositions(self, text: str) -> str:
        """Remove French prepositions from location entity text.

        Handles common prepositions that precede location names in French.
        Only strips from the beginning of the text.

        Examples:
            "à Paris" → "Paris"
            "en France" → "France"
            "du Nord" → "Nord"
            "l'Europe" → "Europe"
            "au Brésil" → "Brésil"

        Args:
            text: Entity text potentially containing prepositions

        Returns:
            Text with leading prepositions removed
        """
        return strip_french_prepositions(text)

    def assign_compositional_pseudonym(
        self,
        entity_text: str,
        entity_type: str,
        gender: str | None = None,
        place_word: str | None = None,
    ) -> PseudonymAssignment:
        """Assign pseudonym using compositional logic.

        For PERSON entities with full names:
        1. Parse first and last name components
        2. Check for existing component mappings
        3. Reuse existing pseudonym components if found
        4. Assign new components for unmatched parts
        5. Flag ambiguous cases (standalone components, etc.)

        Args:
            entity_text: Entity text to pseudonymize (e.g., "Marie Dubois")
            entity_type: Entity type (PERSON, LOCATION, ORG)
            gender: Gender hint for name selection (male/female/neutral/unknown)
            place_word: LOCATION only: the word before the place (Story
                13.1); None is no such word

        Returns:
            PseudonymAssignment with full pseudonym and components
        """
        # Auto-detect gender when not provided and detector is available
        if gender is None and self.gender_detector is not None:
            gender = self.gender_detector.detect_gender_from_full_name(
                entity_text, entity_type
            )

        # Non-PERSON entities: use simple assignment (no compositional logic)
        if entity_type == "LOCATION":
            # Story 13.1: the place is drawn for its word, the real place's
            # first letter first
            return self.pseudonym_manager.assign_pseudonym(
                entity_type=entity_type,
                gender=gender,
                place_word=place_word,
                real_place=entity_text,
            )
        if entity_type != "PERSON":
            assignment = self.pseudonym_manager.assign_pseudonym(
                entity_type=entity_type, gender=gender
            )
            return assignment

        # PERSON entity: apply compositional logic
        first_name, last_name, is_ambiguous = self.parse_full_name(entity_text)

        # Handle standalone component (single word)
        if is_ambiguous and first_name and not last_name:
            return self._handle_standalone_component(first_name, gender)

        # Full name: check for existing component mappings
        existing_first_pseudonym = None
        existing_last_pseudonym = None

        if first_name:
            existing_first_pseudonym = self.find_standalone_components(
                first_name, "first_name"
            )

        if last_name:
            existing_last_pseudonym = self.find_standalone_components(
                last_name, "last_name"
            )

        # Assign pseudonym with compositional logic
        assignment = self.pseudonym_manager.assign_pseudonym(
            entity_type=entity_type,
            first_name=first_name,
            last_name=last_name,
            gender=gender,
            existing_first=existing_first_pseudonym,
            existing_last=existing_last_pseudonym,
        )

        # Flag multi-word names as potentially ambiguous (Story requirement)
        if is_ambiguous:
            assignment.is_ambiguous = True
            assignment.ambiguity_reason = "Multiple word name - parsing uncertain"
            logger.info(
                "ambiguous_name_parsing",
                entity_type=entity_type,
                word_count=len(entity_text.split()),
            )

        return assignment

    def parse_full_name(self, entity_text: str) -> tuple[str | None, str | None, bool]:
        """Parse PERSON entity text into first and last name components.

        NEW: Handles titles and compound names (first or last).

        Steps:
        1. Strip titles (Dr., M., Mme., etc.)
        2. Split on whitespace
        3. Detect compound names (hyphenated first or last names)
        4. Parse into first_name, last_name

        Parsing logic:
        - Single word: first_name only, flagged as ambiguous
        - Two words: first_name + last_name, not ambiguous
        - Three+ words: first words as first_name, last word as last_name, flagged as ambiguous

        Examples:
            "Dr. Marie Dubois" → ("Marie", "Dubois", False)
            "Jean-Pierre Martin" → ("Jean-Pierre", "Martin", False)
            "Marie Paluel-Marmont" → ("Marie", "Paluel-Marmont", False)
            "Dr. Jean-Pierre" → ("Jean-Pierre", None, True)

        Args:
            entity_text: Entity text to parse (e.g., "Marie Dubois")

        Returns:
            Tuple of (first_name, last_name, is_ambiguous)
        """
        # Step 1: Strip titles
        text = self.strip_titles(entity_text)

        # Step 2: Split words
        words = text.strip().split()

        if len(words) == 0:
            return None, None, True

        if len(words) == 1:
            # Standalone component - ambiguous
            return words[0], None, True

        if len(words) == 2:
            # Standard case: first + last
            return words[0], words[1], False

        # Three+ words: treat as compound first name + last name
        # Example: "Marie Anne Dubois" -> first="Marie Anne", last="Dubois"
        first_name = " ".join(words[:-1])
        last_name = words[-1]
        return first_name, last_name, True

    def find_standalone_components(
        self, component: str, component_type: str
    ) -> str | None:
        """Find existing pseudonym for standalone component.

        Checks both database (persisted mappings) AND in-memory component mappings
        (validation preview mappings that haven't been saved yet).

        Args:
            component: Name component to search for (e.g., "Marie")
            component_type: Type of component ("first_name" or "last_name")

        Returns:
            Pseudonym component if found, None otherwise
        """
        # FIRST: Check in-memory component mappings (validation preview)
        # This ensures consistent pseudonym component reuse during validation
        # Example: "Claire Fontaine" preview generates ("Fontaine", "last_name") -> "Martin"
        #          Later "Fontaine" standalone should reuse "Martin"
        in_memory = self.pseudonym_manager.get_component_mapping(
            component, component_type
        )
        if in_memory is not None:
            return in_memory

        # SECOND: Query repository for existing component mappings (persisted)
        existing_entities = self.mapping_repository.find_by_component(
            component, component_type
        )

        if not existing_entities:
            return None

        # Use first match to maintain consistency
        first_match = existing_entities[0]

        if component_type == "first_name":
            pseudonym: str | None = first_match.pseudonym_first
            return pseudonym
        else:  # last_name
            pseudonym_last: str | None = first_match.pseudonym_last
            return pseudonym_last

    def _handle_standalone_component(
        self, component: str, gender: str | None
    ) -> PseudonymAssignment:
        """Handle standalone component pseudonymization with ambiguity flagging.

        CRITICAL FIX: Check BOTH first_name and last_name for existing mappings.
        Single words like "Dubois" could be either a first or last name.

        Args:
            component: Standalone component text (e.g., "Marie" or "Dubois")
            gender: Gender hint for name selection

        Returns:
            PseudonymAssignment with ambiguity flag set
        """
        # Check if component already mapped as FIRST name
        existing_first_pseudonym = self.find_standalone_components(
            component, "first_name"
        )

        # CRITICAL FIX: Also check if component already mapped as LAST name
        # Example: "Dr. Marie Dubois" stored as first="Marie", last="Dubois"
        # Later "Dr. Dubois" should match the existing last_name="Dubois"
        existing_last_pseudonym = self.find_standalone_components(
            component, "last_name"
        )

        if existing_first_pseudonym:
            # Use existing first_name mapping, but flag as ambiguous
            assignment = PseudonymAssignment(
                pseudonym_full=existing_first_pseudonym,
                pseudonym_first=existing_first_pseudonym,
                pseudonym_last=None,
                theme=getattr(self.pseudonym_manager, "theme", "unknown"),
                exhaustion_percentage=self.pseudonym_manager.check_exhaustion(),
                is_ambiguous=True,
                ambiguity_reason="Standalone component without full name context",
            )
            logger.info("standalone_component_matched_first_name")
        elif existing_last_pseudonym:
            # Use existing last_name mapping, but flag as ambiguous
            assignment = PseudonymAssignment(
                pseudonym_full=existing_last_pseudonym,
                pseudonym_first=None,
                pseudonym_last=existing_last_pseudonym,
                theme=getattr(self.pseudonym_manager, "theme", "unknown"),
                exhaustion_percentage=self.pseudonym_manager.check_exhaustion(),
                is_ambiguous=True,
                ambiguity_reason="Standalone component without full name context",
            )
            logger.info("standalone_component_matched_last_name")
        else:
            # Assign new pseudonym for standalone component
            assignment = self.pseudonym_manager.assign_pseudonym(
                entity_type="PERSON",
                first_name=component,
                last_name=None,
                gender=gender,
            )
            assignment.is_ambiguous = True
            assignment.ambiguity_reason = (
                "Standalone component without full name context"
            )
            logger.info("standalone_component_new_pseudonym")

        return assignment
