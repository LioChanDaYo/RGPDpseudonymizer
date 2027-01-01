"""Centralized French language patterns for entity normalization.

Single canonical definitions of title and preposition patterns used across
the NLP, pseudonym, and validation layers. Eliminates duplication from
hybrid_detector.py, assignment_engine.py, and entity_grouping.py.

See Story 4.6.1 (R2) for rationale and R2b for preposition pattern analysis.
"""

from __future__ import annotations

import re

# French title pattern for entity normalization
# Matches common French honorifics and professional titles
# (?!\w) ensures title is not followed by a word character (prevents "Dr" matching in "Drapeau")
# \s* consumes optional trailing whitespace
FRENCH_TITLE_PATTERN = r"\b(?:Docteur|Professeur|Madame|Monsieur|Mademoiselle|Maître|Dr\.?|Pr\.?|Prof\.?|M\.?|Mme\.?|Mlle\.?|Me\.?)(?!\w)\s*"

# Story 23.4: the characters that join a title word to the rest of a name:
# apostrophes (straight; right and left quotation marks; the acute and grave
# accents typed as one) and hyphens and dashes (hyphen-minus, hyphen,
# non-breaking hyphen, figure dash, en dash, em dash, horizontal bar, minus)
NAME_JOINERS = "'\u2019\u2018\u00b4\u0060-\u2010\u2011\u2012\u2013\u2014\u2015\u2212"

# Story 23.4: the title pattern of the mapping key, the replacement prefix,
# both review previews and the forms rule: FRENCH_TITLE_PATTERN, except that
# a title word followed directly by a NAME_JOINERS character, with or without
# its « . », is part of the name (« M'Bavéla », « Maître-Valorge »,
# « M.-C. Vaupré »). The « \.? » keeps the pattern from going back to « M »
# of « M.-C. ». FRENCH_TITLE_PATTERN stays as it is, for detection and for
# the replay of keys earlier versions saved (Story 10.20).
NAME_TITLE_PATTERN = FRENCH_TITLE_PATTERN.replace(
    r"(?!\w)", r"(?!\w)(?!\.?[" + re.escape(NAME_JOINERS) + "])", 1
)

# French preposition pattern for location preprocessing
# Matches common French prepositions that precede location names
# NOTE: Does NOT include la/le/les — these are articles that form part of city names
# (e.g., "La Rochelle", "Le Mans", "Les Ulis"). See R2b investigation (Story 4.6.1).
# Longer alternatives listed first to prevent greedy partial matching (e.g., "des" before "de").
# ^[\s]* matches optional leading whitespace
# Two groups: (1) d'/l' elisions (no trailing space needed) (2) word prepositions (\s+ required)
FRENCH_PREPOSITION_PATTERN = r"^[\s]*(?:(?:d'|l')|(?:aux|au|des|du|de|à|en)\s+)"


def strip_french_titles(text: str) -> str:
    """Remove French titles/honorifics from entity text.

    Strips titles iteratively to handle multiple stacked titles
    (e.g., "Dr. Pr. Marie Dubois" → "Marie Dubois").

    Args:
        text: Entity text potentially containing titles

    Returns:
        Text with all leading titles removed
    """
    normalized = text
    while True:
        stripped = re.sub(
            FRENCH_TITLE_PATTERN, "", normalized, flags=re.IGNORECASE
        ).strip()
        if stripped == normalized:
            break
        normalized = stripped
    return normalized


def strip_name_titles(text: str) -> str:
    """Remove titles from a name's text as ``strip_french_titles`` does, with
    ``NAME_TITLE_PATTERN`` (Story 23.4): a title word followed directly by
    an apostrophe or a hyphen stays, as part of the name.

    Args:
        text: Entity text potentially containing titles

    Returns:
        Text with every title taken off, as ``strip_french_titles`` does
    """
    normalized = text
    while True:
        stripped = re.sub(
            NAME_TITLE_PATTERN, "", normalized, flags=re.IGNORECASE
        ).strip()
        if stripped == normalized:
            break
        normalized = stripped
    return normalized


def match_name_title(text: str) -> re.Match[str] | None:
    """The title at the start of a name's text, by ``NAME_TITLE_PATTERN``
    (Story 23.4), or None: the title the review previews put in front of
    the pseudonym."""
    return re.match(NAME_TITLE_PATTERN, text, re.IGNORECASE)


def joiner_signs(text: str) -> int:
    """How many NAME_JOINERS characters of ``text`` start a word or follow
    another one (Story 23.4): the sign the old title step left where it took
    a title word off in front of one (« 'Bavéla », « Vaupré-'Bavéla »,
    « J.--C. Vaupré »). No correct name has one."""
    return sum(
        1
        for at, char in enumerate(text)
        if char in NAME_JOINERS
        and (at == 0 or text[at - 1].isspace() or text[at - 1] in NAME_JOINERS)
    )


def strip_french_prepositions(text: str) -> str:
    """Remove leading French prepositions from location entity text.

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
    stripped = re.sub(FRENCH_PREPOSITION_PATTERN, "", text, flags=re.IGNORECASE).strip()
    return stripped
