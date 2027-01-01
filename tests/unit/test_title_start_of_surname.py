"""Story 23.4: a surname that starts like a title is pseudonymised whole.

A name starting with a title word followed directly by an apostrophe or a
hyphen (« M'Bavéla », « Maître-Valorge », the initials « M.-C. Vaupré »)
lost that start as if it were a title: the letter or the title word stayed in
clear, glued to the pseudonym (« MIsaline Verne »), and the row was saved in
the cut form (« 'Bavéla »). With the fix the whole name is keyed, written and
saved, with only the real title the review shows in front; a row an earlier
version saved in a cut form is still reused, erased and listed from the name
as written.

Written by the BMAD dev agent (Claude), tests first (the story's Test Plan). At
the tests-first commit (ba2c4a2) the 84 cases of F-, C- and O- were marked
``xfail(strict=True, raises=AssertionError)``, each failing at its compare;
the fix removed the marks.
Seven classes:
- ``TestForms`` (F-) and ``TestFormControls`` (FK-): each form through
  the real ``mapping_key``, ``CompositionalPseudonymEngine.strip_titles`` (the
  replacement prefix), both command-line previews and ``name_words``; the
  values are the SM's measured ones (``r234\\sm\\work\\fx_table`` for F-,
  ``bx_table`` for FK-, Context 1);
- ``TestCli`` (C-) and ``TestCliControls`` (CK-): a real
  ``gdpr-pseudo process`` (Typer's runner), the stand-in detector finding the
  case's names, the keys and typed answers of the SM's probe (``sm234.py``,
  phases ``cli`` and ``more``);
- ``TestOldRows`` (O-) and ``TestOldRowControls`` (OK-): a row saved
  in the cut form an earlier version wrote (``SQLiteMappingRepository.save``
  with the full name, first and last name of the SM's seeds), then a later
  document, ``delete-mapping``, the searches and the custom check;
- ``TestDetection`` (D-, ``spacy``): QA's 52 sentences, « Zorbaville » for
  the one real place, through the real detector: the SM's spans
  (``r234\\sm\\work\\d2_base``).

The written text and the review are compared with the pseudonym read from the
saved row at run time; on the unfixed code the row holds the cut name, so the
row is found by type, never by the whole name. Preconditions call
``pytest.fail("PRE: ...")``, never ``assert``. The seeded pseudonyms are
invented (the SM's seeds hold library pseudonyms, among them a real town).
Invented names only (Story 10.3a's rule). No Qt, no child process; only D-
loads the spaCy model.
"""

from __future__ import annotations

import dataclasses
import random
import secrets
import unicodedata
from collections.abc import Iterator, Sequence
from contextlib import ExitStack, contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock, PropertyMock, patch

import pytest
import readchar
from rich.console import Console
from rich.prompt import Confirm
from typer.testing import CliRunner

from gdpr_pseudonymizer.cli.main import app
from gdpr_pseudonymizer.core.custom_pseudonym import (
    CUSTOM_THEME,
    CustomPseudonymRefusal,
    check_custom_pseudonym,
    normalize_custom_pseudonym,
)
from gdpr_pseudonymizer.core.document_processor import DocumentProcessor
from gdpr_pseudonymizer.core.legacy_names import matches_search
from gdpr_pseudonymizer.core.mapping_key import former_keys, mapping_key
from gdpr_pseudonymizer.data.database import init_database, open_database
from gdpr_pseudonymizer.data.models import Entity
from gdpr_pseudonymizer.data.repositories.mapping_repository import (
    SQLiteMappingRepository,
)
from gdpr_pseudonymizer.nlp.entity_detector import DetectedEntity
from gdpr_pseudonymizer.pseudonym.assignment_engine import (
    CompositionalPseudonymEngine,
)
from gdpr_pseudonymizer.utils.french_patterns import FRENCH_TITLE_PATTERN
from gdpr_pseudonymizer.utils.text_form import composed
from gdpr_pseudonymizer.validation.models import name_words
from gdpr_pseudonymizer.validation.workflow import ValidationWorkflow
from tests.unit.test_check_output_first import (  # noqa: F401 - _settings: autouse
    _ANSI,
    _WIDE,
    ENV,
    PASSPHRASE,
    Answers,
    Keys,
    _settings,
)

PERSON = "PERSON"
LOCATION = "LOCATION"
ORG = "ORG"
SEED = 234
# QA's example pseudonym for the forms
PSEUDO = "Isaline Verne"
# Story 10.20's pattern, as it is on the base (OK-pin: detection and the
# replay of old keys read it, unchanged)
TITLE_PATTERN_TODAY = (
    r"\b(?:Docteur|Professeur|Madame|Monsieur|Mademoiselle|Maître|Dr\.?|Pr\.?"
    r"|Prof\.?|M\.?|Mme\.?|Mlle\.?|Me\.?)(?!\w)\s*"
)
YES = ["y"] * 6


def _pre(condition: bool, what: str) -> None:
    """A precondition: a red failure on every leg, never an AssertionError."""
    if not condition:
        pytest.fail(f"PRE: {what}")


# ---------------------------------------------------------------------------
# F-, FK-: the forms (Context 1)
# ---------------------------------------------------------------------------

# Each form and its design values: (key as PERSON, as LOCATION, as ORG, the
# replacement prefix + PSEUDO, _get_pseudonym, _with_title, name_words as
# PERSON); the SM's fx_table, the 42 forms that change
FORMS_CHANGED: list[tuple[str, tuple[Any, ...]]] = [
    (
        "M'Bavéla",
        (
            "M'Bavéla",
            "M'Bavéla",
            "M'Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M'Bavéla"],
        ),
    ),
    (
        "M\u2019Bavéla",
        (
            "M\u2019Bavéla",
            "M\u2019Bavéla",
            "M\u2019Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2019Bavéla"],
        ),
    ),
    (
        "m'Bavéla",
        (
            "m'Bavéla",
            "m'Bavéla",
            "m'Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["m'Bavéla"],
        ),
    ),
    (
        "M. M'Bavéla",
        (
            "M'Bavéla",
            "M'Bavéla",
            "M'Bavéla",
            "M. Isaline Verne",
            "M. Isaline Verne",
            "M. Isaline Verne",
            ["M'Bavéla"],
        ),
    ),
    (
        "Mme M'Bavéla",
        (
            "M'Bavéla",
            "M'Bavéla",
            "M'Bavéla",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            ["M'Bavéla"],
        ),
    ),
    (
        "Monsieur M'Bavéla",
        (
            "M'Bavéla",
            "M'Bavéla",
            "M'Bavéla",
            "Monsieur Isaline Verne",
            "Monsieur Isaline Verne",
            "Monsieur Isaline Verne",
            ["M'Bavéla"],
        ),
    ),
    (
        "Awa M'Bavéla",
        (
            "Awa M'Bavéla",
            "Awa M'Bavéla",
            "Awa M'Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Awa", "M'Bavéla"],
        ),
    ),
    (
        "M'Bavéla Awa",
        (
            "M'Bavéla Awa",
            "M'Bavéla Awa",
            "M'Bavéla Awa",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M'Bavéla", "Awa"],
        ),
    ),
    (
        "M.-C. Vaupré",
        (
            "M.-C. Vaupré",
            "M.-C. Vaupré",
            "M.-C. Vaupré",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M.-C.", "Vaupré"],
        ),
    ),
    (
        "M-C Vaupré",
        (
            "M-C Vaupré",
            "M-C Vaupré",
            "M-C Vaupré",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M-C", "Vaupré"],
        ),
    ),
    (
        "Maître-Valorge",
        (
            "Maître-Valorge",
            "Maître-Valorge",
            "Maître-Valorge",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Maître-Valorge"],
        ),
    ),
    (
        "Dr-Ostrane",
        (
            "Dr-Ostrane",
            "Dr-Ostrane",
            "Dr-Ostrane",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Dr-Ostrane"],
        ),
    ),
    (
        "Mme-Corvaline",
        (
            "Mme-Corvaline",
            "Mme-Corvaline",
            "Mme-Corvaline",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Mme-Corvaline"],
        ),
    ),
    (
        "Me'Ludor",
        (
            "Me'Ludor",
            "Me'Ludor",
            "Me'Ludor",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Me'Ludor"],
        ),
    ),
    (
        "Pr-Halvane",
        (
            "Pr-Halvane",
            "Pr-Halvane",
            "Pr-Halvane",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Pr-Halvane"],
        ),
    ),
    (
        "Mlle-Sorbin",
        (
            "Mlle-Sorbin",
            "Mlle-Sorbin",
            "Mlle-Sorbin",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Mlle-Sorbin"],
        ),
    ),
    (
        "Me-Ludor",
        (
            "Me-Ludor",
            "Me-Ludor",
            "Me-Ludor",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Me-Ludor"],
        ),
    ),
    (
        "Prof-Halvane",
        (
            "Prof-Halvane",
            "Prof-Halvane",
            "Prof-Halvane",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Prof-Halvane"],
        ),
    ),
    (
        "M\u2018Bavéla",
        (
            "M\u2018Bavéla",
            "M\u2018Bavéla",
            "M\u2018Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2018Bavéla"],
        ),
    ),
    (
        "M\u00b4Bavéla",
        (
            "M\u00b4Bavéla",
            "M\u00b4Bavéla",
            "M\u00b4Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u00b4Bavéla"],
        ),
    ),
    (
        "M`Bavéla",
        (
            "M`Bavéla",
            "M`Bavéla",
            "M`Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M`Bavéla"],
        ),
    ),
    (
        "M\u2010Bavéla",
        (
            "M\u2010Bavéla",
            "M\u2010Bavéla",
            "M\u2010Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2010Bavéla"],
        ),
    ),
    (
        "M\u2011Bavéla",
        (
            "M\u2011Bavéla",
            "M\u2011Bavéla",
            "M\u2011Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2011Bavéla"],
        ),
    ),
    (
        "M\u2013Bavéla",
        (
            "M\u2013Bavéla",
            "M\u2013Bavéla",
            "M\u2013Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2013Bavéla"],
        ),
    ),
    (
        "M\u2012Bavéla",
        (
            "M\u2012Bavéla",
            "M\u2012Bavéla",
            "M\u2012Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2012Bavéla"],
        ),
    ),
    (
        "M\u2014Bavéla",
        (
            "M\u2014Bavéla",
            "M\u2014Bavéla",
            "M\u2014Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2014Bavéla"],
        ),
    ),
    (
        "M\u2015Bavéla",
        (
            "M\u2015Bavéla",
            "M\u2015Bavéla",
            "M\u2015Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2015Bavéla"],
        ),
    ),
    (
        "M\u2212Bavéla",
        (
            "M\u2212Bavéla",
            "M\u2212Bavéla",
            "M\u2212Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M\u2212Bavéla"],
        ),
    ),
    (
        "M.'Bavéla",
        (
            "M.'Bavéla",
            "M.'Bavéla",
            "M.'Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M.'Bavéla"],
        ),
    ),
    (
        "Mme.-Corvaline",
        (
            "Mme.-Corvaline",
            "Mme.-Corvaline",
            "Mme.-Corvaline",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Mme.-Corvaline"],
        ),
    ),
    (
        "Awa Vaupré-M'Bavéla",
        (
            "Awa Vaupré-M'Bavéla",
            "Awa Vaupré-M'Bavéla",
            "Awa Vaupré-M'Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Awa", "Vaupré-M'Bavéla"],
        ),
    ),
    (
        "Awa-M'Bavéla",
        (
            "Awa-M'Bavéla",
            "Awa-M'Bavéla",
            "Awa-M'Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Awa-M'Bavéla"],
        ),
    ),
    (
        "M.-M. Vaupré",
        (
            "M.-Vaupré",
            "M.-Vaupré",
            "M.-Vaupré",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M.-Vaupré"],
        ),
    ),
    (
        "J.-M.-C. Vaupré",
        (
            "J.-M.-C. Vaupré",
            "J.-M.-C. Vaupré",
            "J.-M.-C. Vaupré",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["J.-M.-C.", "Vaupré"],
        ),
    ),
    (
        "Dr.-Ing. Ostrane",
        (
            "Dr.-Ing. Ostrane",
            "Dr.-Ing. Ostrane",
            "Dr.-Ing. Ostrane",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Dr.-Ing.", "Ostrane"],
        ),
    ),
    (
        "M. M'Doubrané",
        (
            "M'Doubrané",
            "M'Doubrané",
            "M'Doubrané",
            "M. Isaline Verne",
            "M. Isaline Verne",
            "M. Isaline Verne",
            ["M'Doubrané"],
        ),
    ),
    (
        "Monsieur M\u2019Kessilo",
        (
            "M\u2019Kessilo",
            "M\u2019Kessilo",
            "M\u2019Kessilo",
            "Monsieur Isaline Verne",
            "Monsieur Isaline Verne",
            "Monsieur Isaline Verne",
            ["M\u2019Kessilo"],
        ),
    ),
    (
        "Mme Awa M\u2019Bavéla",
        (
            "Awa M\u2019Bavéla",
            "Awa M\u2019Bavéla",
            "Awa M\u2019Bavéla",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            ["Awa", "M\u2019Bavéla"],
        ),
    ),
    (
        "M'Bavéla-Vaupré",
        (
            "M'Bavéla-Vaupré",
            "M'Bavéla-Vaupré",
            "M'Bavéla-Vaupré",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M'Bavéla-Vaupré"],
        ),
    ),
    (
        "Docteur-Ostrane",
        (
            "Docteur-Ostrane",
            "Docteur-Ostrane",
            "Docteur-Ostrane",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["Docteur-Ostrane"],
        ),
    ),
    (
        "MAÎTRE-VALORGE",
        (
            "MAÎTRE-VALORGE",
            "MAÎTRE-VALORGE",
            "MAÎTRE-VALORGE",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["MAÎTRE-VALORGE"],
        ),
    ),
    (
        "M'BAVÉLA",
        (
            "M'BAVÉLA",
            "M'BAVÉLA",
            "M'BAVÉLA",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["M'BAVÉLA"],
        ),
    ),
]

# The 21 forms that do not change: the same tuple, then former_keys as PERSON
# (bx_table; the same on fx_table)
FORMS_SAME: list[tuple[str, tuple[Any, ...], list[str]]] = [
    (
        "J.-M. Vaupré",
        (
            "J.-Vaupré",
            "J.-Vaupré",
            "J.-Vaupré",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["J.-Vaupré"],
        ),
        [
            "J.-Vaupre\u0301",
            "Mai\u0302tre J.-Vaupre\u0301",
            "J.-Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre J.-Vaupre\u0301",
            "J.-Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE J.-Vaupre\u0301",
            "J.-Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre J.-Vaupré",
            "J.-Vaupré Mai\u0302tre",
            "mai\u0302tre J.-Vaupré",
            "J.-Vaupré mai\u0302tre",
            "MAI\u0302TRE J.-Vaupré",
            "J.-Vaupré MAI\u0302TRE",
        ],
    ),
    (
        "N'Bavéla",
        (
            "N'Bavéla",
            "N'Bavéla",
            "N'Bavéla",
            "Isaline Verne",
            "Isaline Verne",
            "Isaline Verne",
            ["N'Bavéla"],
        ),
        [
            "N'Bave\u0301la",
            "Mai\u0302tre N'Bave\u0301la",
            "N'Bave\u0301la Mai\u0302tre",
            "mai\u0302tre N'Bave\u0301la",
            "N'Bave\u0301la mai\u0302tre",
            "MAI\u0302TRE N'Bave\u0301la",
            "N'Bave\u0301la MAI\u0302TRE",
            "Mai\u0302tre N'Bavéla",
            "N'Bavéla Mai\u0302tre",
            "mai\u0302tre N'Bavéla",
            "N'Bavéla mai\u0302tre",
            "MAI\u0302TRE N'Bavéla",
            "N'Bavéla MAI\u0302TRE",
        ],
    ),
    (
        "M. Vaupré",
        (
            "Vaupré",
            "Vaupré",
            "Vaupré",
            "M. Isaline Verne",
            "M. Isaline Verne",
            "M. Isaline Verne",
            ["Vaupré"],
        ),
        [
            "Vaupre\u0301",
            "Mai\u0302tre Vaupre\u0301",
            "Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre Vaupre\u0301",
            "Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE Vaupre\u0301",
            "Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre Vaupré",
            "Vaupré Mai\u0302tre",
            "mai\u0302tre Vaupré",
            "Vaupré mai\u0302tre",
            "MAI\u0302TRE Vaupré",
            "Vaupré MAI\u0302TRE",
        ],
    ),
    (
        "Maître Valorge",
        (
            "Valorge",
            "Valorge",
            "Valorge",
            "Maître Isaline Verne",
            "Maître Isaline Verne",
            "Maître Isaline Verne",
            ["Valorge"],
        ),
        [
            "Mai\u0302tre Valorge",
            "Valorge Mai\u0302tre",
            "mai\u0302tre Valorge",
            "Valorge mai\u0302tre",
            "MAI\u0302TRE Valorge",
            "Valorge MAI\u0302TRE",
        ],
    ),
    (
        "Dr Ostrane",
        (
            "Ostrane",
            "Ostrane",
            "Ostrane",
            "Dr Isaline Verne",
            "Dr Isaline Verne",
            "Dr Isaline Verne",
            ["Ostrane"],
        ),
        [
            "Mai\u0302tre Ostrane",
            "Ostrane Mai\u0302tre",
            "mai\u0302tre Ostrane",
            "Ostrane mai\u0302tre",
            "MAI\u0302TRE Ostrane",
            "Ostrane MAI\u0302TRE",
        ],
    ),
    (
        "Dr.Ostrane",
        (
            ".Ostrane",
            ".Ostrane",
            ".Ostrane",
            "DrIsaline Verne",
            "Dr Isaline Verne",
            "Dr Isaline Verne",
            [".Ostrane"],
        ),
        [
            "Mai\u0302tre .Ostrane",
            ".Ostrane Mai\u0302tre",
            "mai\u0302tre .Ostrane",
            ".Ostrane mai\u0302tre",
            "MAI\u0302TRE .Ostrane",
            ".Ostrane MAI\u0302TRE",
        ],
    ),
    (
        "M./Mme Vaupré",
        (
            "/Vaupré",
            "/Vaupré",
            "/Vaupré",
            "Isaline Verne",
            "M. Isaline Verne",
            "M. Isaline Verne",
            ["/Vaupré"],
        ),
        [
            "/Vaupre\u0301",
            "Mai\u0302tre /Vaupre\u0301",
            "/Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre /Vaupre\u0301",
            "/Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE /Vaupre\u0301",
            "/Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre /Vaupré",
            "/Vaupré Mai\u0302tre",
            "mai\u0302tre /Vaupré",
            "/Vaupré mai\u0302tre",
            "MAI\u0302TRE /Vaupré",
            "/Vaupré MAI\u0302TRE",
        ],
    ),
    (
        "M. Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "M. Isaline Verne",
            "M. Isaline Verne",
            "M. Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Mme Céliane Vaupré",
        (
            "Céliane Vaupré",
            "Céliane Vaupré",
            "Céliane Vaupré",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            ["Céliane", "Vaupré"],
        ),
        [
            "Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Vaupré",
            "Céliane Vaupre\u0301",
            "Mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane MAI\u0302TRE Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre Céliane Vaupré",
            "Céliane Mai\u0302tre Vaupré",
            "Céliane Vaupré Mai\u0302tre",
            "mai\u0302tre Céliane Vaupré",
            "Céliane mai\u0302tre Vaupré",
            "Céliane Vaupré mai\u0302tre",
            "MAI\u0302TRE Céliane Vaupré",
            "Céliane MAI\u0302TRE Vaupré",
            "Céliane Vaupré MAI\u0302TRE",
        ],
    ),
    (
        "Maître Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Maître Isaline Verne",
            "Maître Isaline Verne",
            "Maître Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Me Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Me Isaline Verne",
            "Me Isaline Verne",
            "Me Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Dr Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Dr Isaline Verne",
            "Dr Isaline Verne",
            "Dr Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Dr. Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Dr. Isaline Verne",
            "Dr. Isaline Verne",
            "Dr. Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Docteur Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Docteur Isaline Verne",
            "Docteur Isaline Verne",
            "Docteur Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Pr Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Pr Isaline Verne",
            "Pr Isaline Verne",
            "Pr Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Mlle Céliane Vaupré",
        (
            "Céliane Vaupré",
            "Céliane Vaupré",
            "Céliane Vaupré",
            "Mlle Isaline Verne",
            "Mlle Isaline Verne",
            "Mlle Isaline Verne",
            ["Céliane", "Vaupré"],
        ),
        [
            "Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Vaupré",
            "Céliane Vaupre\u0301",
            "Mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane MAI\u0302TRE Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre Céliane Vaupré",
            "Céliane Mai\u0302tre Vaupré",
            "Céliane Vaupré Mai\u0302tre",
            "mai\u0302tre Céliane Vaupré",
            "Céliane mai\u0302tre Vaupré",
            "Céliane Vaupré mai\u0302tre",
            "MAI\u0302TRE Céliane Vaupré",
            "Céliane MAI\u0302TRE Vaupré",
            "Céliane Vaupré MAI\u0302TRE",
        ],
    ),
    (
        "Madame Céliane Vaupré",
        (
            "Céliane Vaupré",
            "Céliane Vaupré",
            "Céliane Vaupré",
            "Madame Isaline Verne",
            "Madame Isaline Verne",
            "Madame Isaline Verne",
            ["Céliane", "Vaupré"],
        ),
        [
            "Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Vaupré",
            "Céliane Vaupre\u0301",
            "Mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane MAI\u0302TRE Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre Céliane Vaupré",
            "Céliane Mai\u0302tre Vaupré",
            "Céliane Vaupré Mai\u0302tre",
            "mai\u0302tre Céliane Vaupré",
            "Céliane mai\u0302tre Vaupré",
            "Céliane Vaupré mai\u0302tre",
            "MAI\u0302TRE Céliane Vaupré",
            "Céliane MAI\u0302TRE Vaupré",
            "Céliane Vaupré MAI\u0302TRE",
        ],
    ),
    (
        "Monsieur Orlane Quistrel",
        (
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Orlane Quistrel",
            "Monsieur Isaline Verne",
            "Monsieur Isaline Verne",
            "Monsieur Isaline Verne",
            ["Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre Orlane Quistrel",
            "Orlane Mai\u0302tre Quistrel",
            "Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre Orlane Quistrel",
            "Orlane mai\u0302tre Quistrel",
            "Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE Orlane Quistrel",
            "Orlane MAI\u0302TRE Quistrel",
            "Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "M. le Dr Orlane Quistrel",
        (
            "le Orlane Quistrel",
            "le Orlane Quistrel",
            "le Orlane Quistrel",
            "Isaline Verne",
            "M. Isaline Verne",
            "M. Isaline Verne",
            ["le", "Orlane", "Quistrel"],
        ),
        [
            "Mai\u0302tre le Orlane Quistrel",
            "le Mai\u0302tre Orlane Quistrel",
            "le Orlane Mai\u0302tre Quistrel",
            "le Orlane Quistrel Mai\u0302tre",
            "mai\u0302tre le Orlane Quistrel",
            "le mai\u0302tre Orlane Quistrel",
            "le Orlane mai\u0302tre Quistrel",
            "le Orlane Quistrel mai\u0302tre",
            "MAI\u0302TRE le Orlane Quistrel",
            "le MAI\u0302TRE Orlane Quistrel",
            "le Orlane MAI\u0302TRE Quistrel",
            "le Orlane Quistrel MAI\u0302TRE",
        ],
    ),
    (
        "Mme la Présidente Céliane Vaupré",
        (
            "la Présidente Céliane Vaupré",
            "la Présidente Céliane Vaupré",
            "la Présidente Céliane Vaupré",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            "Mme Isaline Verne",
            ["la", "Présidente", "Céliane", "Vaupré"],
        ),
        [
            "la Pre\u0301sidente Ce\u0301liane Vaupre\u0301",
            "la Pre\u0301sidente Ce\u0301liane Vaupré",
            "la Pre\u0301sidente Céliane Vaupre\u0301",
            "la Pre\u0301sidente Céliane Vaupré",
            "la Présidente Ce\u0301liane Vaupre\u0301",
            "la Présidente Ce\u0301liane Vaupré",
            "la Présidente Céliane Vaupre\u0301",
            "Mai\u0302tre la Pre\u0301sidente Ce\u0301liane Vaupre\u0301",
            "la Mai\u0302tre Pre\u0301sidente Ce\u0301liane Vaupre\u0301",
            "la Pre\u0301sidente Mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "la Pre\u0301sidente Ce\u0301liane Mai\u0302tre Vaupre\u0301",
            "la Pre\u0301sidente Ce\u0301liane Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre la Pre\u0301sidente Ce\u0301liane Vaupre\u0301",
            "la mai\u0302tre Pre\u0301sidente Ce\u0301liane Vaupre\u0301",
            "la Pre\u0301sidente mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "la Pre\u0301sidente Ce\u0301liane mai\u0302tre Vaupre\u0301",
            "la Pre\u0301sidente Ce\u0301liane Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE la Pre\u0301sidente Ce\u0301liane Vaupre\u0301",
            "la MAI\u0302TRE Pre\u0301sidente Ce\u0301liane Vaupre\u0301",
            "la Pre\u0301sidente MAI\u0302TRE Ce\u0301liane Vaupre\u0301",
            "la Pre\u0301sidente Ce\u0301liane MAI\u0302TRE Vaupre\u0301",
            "la Pre\u0301sidente Ce\u0301liane Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre la Présidente Céliane Vaupré",
            "la Mai\u0302tre Présidente Céliane Vaupré",
            "la Présidente Mai\u0302tre Céliane Vaupré",
            "la Présidente Céliane Mai\u0302tre Vaupré",
            "la Présidente Céliane Vaupré Mai\u0302tre",
            "mai\u0302tre la Présidente Céliane Vaupré",
            "la mai\u0302tre Présidente Céliane Vaupré",
            "la Présidente mai\u0302tre Céliane Vaupré",
            "la Présidente Céliane mai\u0302tre Vaupré",
            "la Présidente Céliane Vaupré mai\u0302tre",
            "MAI\u0302TRE la Présidente Céliane Vaupré",
            "la MAI\u0302TRE Présidente Céliane Vaupré",
            "la Présidente MAI\u0302TRE Céliane Vaupré",
            "la Présidente Céliane MAI\u0302TRE Vaupré",
            "la Présidente Céliane Vaupré MAI\u0302TRE",
        ],
    ),
    (
        "MME Céliane Vaupré",
        (
            "Céliane Vaupré",
            "Céliane Vaupré",
            "Céliane Vaupré",
            "MME Isaline Verne",
            "MME Isaline Verne",
            "MME Isaline Verne",
            ["Céliane", "Vaupré"],
        ),
        [
            "Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Vaupré",
            "Céliane Vaupre\u0301",
            "Mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane Mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 Mai\u0302tre",
            "mai\u0302tre Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane mai\u0302tre Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 mai\u0302tre",
            "MAI\u0302TRE Ce\u0301liane Vaupre\u0301",
            "Ce\u0301liane MAI\u0302TRE Vaupre\u0301",
            "Ce\u0301liane Vaupre\u0301 MAI\u0302TRE",
            "Mai\u0302tre Céliane Vaupré",
            "Céliane Mai\u0302tre Vaupré",
            "Céliane Vaupré Mai\u0302tre",
            "mai\u0302tre Céliane Vaupré",
            "Céliane mai\u0302tre Vaupré",
            "Céliane Vaupré mai\u0302tre",
            "MAI\u0302TRE Céliane Vaupré",
            "Céliane MAI\u0302TRE Vaupré",
            "Céliane Vaupré MAI\u0302TRE",
        ],
    ),
]


def _form_values(form: str) -> tuple[Any, ...]:
    """A form through the real key, prefix, previews and forms rule."""
    entity = DetectedEntity(
        text=form,
        entity_type=PERSON,
        start_pos=0,
        end_pos=len(form),
        confidence=0.9,
        source="manual",
    )
    engine = CompositionalPseudonymEngine(MagicMock(), MagicMock())
    ctx = SimpleNamespace(compositional_engine=engine)
    prefix = DocumentProcessor._compute_replacement_prefix(
        cast(Any, None), cast(Any, ctx), entity
    )
    return (
        mapping_key(form, PERSON),
        mapping_key(form, LOCATION),
        mapping_key(form, ORG),
        prefix + PSEUDO,
        ValidationWorkflow._get_pseudonym(
            cast(Any, None), entity, lambda _entity: PSEUDO
        ),
        ValidationWorkflow._with_title(entity, PSEUDO),
        name_words(form, PERSON),
    )


class TestForms:
    """F-: each form that changes is keyed whole, as every type, and shows
    only its real title in front of the pseudonym (AC10)."""

    @pytest.mark.parametrize(
        ("form", "expected"),
        [
            pytest.param(form, expected, id=f"F{i:02d}")
            for i, (form, expected) in enumerate(FORMS_CHANGED, 1)
        ],
    )
    def test_form(self, form: str, expected: tuple[Any, ...]) -> None:
        assert _form_values(form) == expected


class TestFormControls:
    """FK-: Story 11.5's 14 title shapes, QA's five controls, « Dr.Ostrane »
    and « M./Mme Vaupré »: every value as on the base, old keys included."""

    @pytest.mark.parametrize(
        ("form", "expected", "old_keys"),
        [
            pytest.param(form, expected, old_keys, id=f"FK{i:02d}")
            for i, (form, expected, old_keys) in enumerate(FORMS_SAME, 1)
        ],
    )
    def test_form_control(
        self, form: str, expected: tuple[Any, ...], old_keys: list[str]
    ) -> None:
        assert (_form_values(form), list(former_keys(form, PERSON))) == (
            expected,
            old_keys,
        )


# ---------------------------------------------------------------------------
# The command line (C-, CK-, O-, OK-)
# ---------------------------------------------------------------------------

Row = tuple[str, str, Any, Any, str, Any, Any]


class FakeDetector:
    """Finds every occurrence of each (text, type) given, in the order of the
    text; ``found`` counts the entities it returned."""

    def __init__(self, names: Sequence[tuple[str, str]]) -> None:
        self.names = list(names)
        self.found = 0

    def detect_entities(self, text: str) -> list[DetectedEntity]:
        entities: list[DetectedEntity] = []
        for name, entity_type in self.names:
            start = text.find(name)
            while start != -1:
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
        self.found += len(entities)
        return sorted(entities, key=lambda entity: entity.start_pos)


def _rows(db: Path) -> list[Row]:
    """Every saved row: type, full name, first and last name, the pseudonyms."""
    if not db.exists():
        return []
    with open_database(str(db), PASSPHRASE) as session:
        return sorted(
            (
                row.entity_type,
                row.full_name,
                row.first_name,
                row.last_name,
                row.pseudonym_full,
                row.pseudonym_first,
                row.pseudonym_last,
            )
            for row in SQLiteMappingRepository(session).find_all()
        )


@dataclasses.dataclass
class Run:
    shown: str
    exit_code: int
    # the type of an error that escaped the command (None: none escaped)
    exception: str | None
    written: str | None
    rows: list[Row]
    found: int


def _process(
    folder: Path,
    text: str,
    found: Sequence[tuple[str, str]],
    *,
    keys: Sequence[str] = (),
    typed: Sequence[str] = (),
    answer_add: bool = False,
    db: Path | None = None,
) -> Run:
    """One real ``gdpr-pseudo process`` of ``text``: the stand-in finds
    ``found``; the keys given, then Space; ``typed`` are the lines typed
    (then « y »). Story 10.18's question is answered no, unless
    ``answer_add`` (then every question reads the typed lines, as in the
    SM's [A] script). Seeded draws, a 400-column console."""
    folder.mkdir(parents=True, exist_ok=True)
    source = folder / "lettre.txt"
    source.write_text(text, encoding="utf-8")
    output = folder / "lettre_sortie.txt"
    db = db if db is not None else folder / "mappings.db"
    detector = FakeDetector(found)
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(DocumentProcessor, "_get_detector", new=lambda self: detector)
        )
        stack.enter_context(
            patch.object(
                DocumentProcessor,
                "_detect_and_filter_entities",
                new=lambda self, text, entity_type_filter=None: (
                    detector.detect_entities(text)
                ),
            )
        )
        stack.enter_context(
            patch.object(secrets, "choice", new=random.Random(SEED).choice)
        )
        stack.enter_context(patch.object(readchar, "readkey", new=Keys(keys)))
        if not answer_add:
            stack.enter_context(patch.object(Confirm, "ask", new=Answers()))
        size = stack.enter_context(
            patch.object(Console, "size", new_callable=PropertyMock)
        )
        size.return_value = _WIDE
        result = CliRunner().invoke(
            app,
            ["process", str(source), "-o", str(output), "--db", str(db)],
            input="".join(line + "\n" for line in [*typed, *YES]),
            env=ENV,
        )
    escaped = result.exception
    return Run(
        _ANSI.sub("", result.output),
        result.exit_code,
        (
            None
            if escaped is None or isinstance(escaped, SystemExit)
            else type(escaped).__name__
        ),
        output.read_text(encoding="utf-8") if output.exists() else None,
        _rows(db),
        detector.found,
    )


def _command(argv: Sequence[str]) -> tuple[int, str]:
    """Another real command (``delete-mapping``, ``list-mappings``): its exit
    code and what it showed, a 400-column console."""
    with patch.object(Console, "size", new_callable=PropertyMock) as size:
        size.return_value = _WIDE
        result = CliRunner().invoke(app, list(argv), env=ENV)
    return result.exit_code, _ANSI.sub("", result.output)


def _shown_pseudonyms(run: Run) -> tuple[str, ...]:
    """The values of the review's « → Pseudonym: » lines, without repeats."""
    values: list[str] = []
    for line in run.shown.splitlines():
        if "→ Pseudonym:" in line:
            value = line.split("→ Pseudonym:", 1)[1].strip().strip("│").strip()
            if value not in values:
                values.append(value)
    return tuple(values)


def _one_row(run: Run, entity_type: str = PERSON) -> Row:
    """The one row of ``entity_type`` the run saved (by type: on the unfixed
    code it holds the cut name)."""
    _pre(run.exception is None, f"no error escaped the command: {run.exception}")
    _pre(run.written is not None, f"the run wrote a file: {run.shown[-600:]!r}")
    rows = [row for row in run.rows if row[0] == entity_type]
    _pre(len(rows) == 1, f"one {entity_type} row saved: {run.rows!r}")
    return rows[0]


@dataclasses.dataclass(frozen=True)
class CliCase:
    label: str
    text: str
    # the names the stand-in finds (none for [A])
    found: tuple[tuple[str, str], ...]
    # the text the file replaces, and the real title kept in front ("" none)
    replaced: str
    title: str
    # the whole name the row holds
    whole: str
    keys: tuple[str, ...] = ()
    typed: tuple[str, ...] = ()
    answer_add: bool = False
    # whether the review shows a « → Pseudonym: » line for the name
    shows: bool = True


ALONE = "Le dossier a été transmis par M'Bavéla le 3 mars 2025.\n"
M_DOT = "M. M'Doubrané a appelé hier pour son dossier.\n"
LETTER = (
    "Bonjour,\n\nJe vous écris au sujet du dossier de M'Doubrané.\n"
    "M'Doubrané a signé le contrat le 12 mai.\n\nCordialement,\nLa direction\n"
)
MME_CURLY = "Mme Awa M\u2019Bavéla est absente cette semaine.\n"
MONSIEUR_CURLY = "Monsieur M\u2019Kessilo a appelé hier pour son dossier.\n"
CURLY_ALONE = "Le dossier a été transmis par M\u2019Bavéla le 3 mars 2025.\n"
INITIALS = "Le dossier a été transmis à M.-C. Vaupré le 3 mars 2025.\n"

CLI_CASES = [
    CliCase("accept_alone", ALONE, (("M'Bavéla", PERSON),), "M'Bavéla", "", "M'Bavéla"),
    CliCase(
        "accept_m_dot",
        M_DOT,
        (("M. M'Doubrané", PERSON),),
        "M. M'Doubrané",
        "M.",
        "M'Doubrané",
    ),
    CliCase(
        "accept_letter",
        LETTER,
        (("M'Doubrané", PERSON),),
        "M'Doubrané",
        "",
        "M'Doubrané",
    ),
    CliCase(
        "accept_maitre_hyphen",
        "Contact : Maître-Valorge signe.\n",
        (("Maître-Valorge", PERSON),),
        "Maître-Valorge",
        "",
        "Maître-Valorge",
    ),
    CliCase(
        "accept_dr_hyphen",
        "Contact : Dr-Ostrane signe.\n",
        (("Dr-Ostrane", PERSON),),
        "Dr-Ostrane",
        "",
        "Dr-Ostrane",
    ),
    CliCase(
        "accept_me_apos",
        "Contact : Me'Ludor signe.\n",
        (("Me'Ludor", PERSON),),
        "Me'Ludor",
        "",
        "Me'Ludor",
    ),
    CliCase(
        "accept_mme_first_last_curly",
        MME_CURLY,
        (("Mme Awa M\u2019Bavéla", PERSON),),
        "Mme Awa M\u2019Bavéla",
        "Mme",
        "Awa M\u2019Bavéla",
    ),
    CliCase(
        "add_when_nothing_found",
        "Contact : M'Bavéla signe.\n",
        (),
        "M'Bavéla",
        "",
        "M'Bavéla",
        typed=("y", "M'Bavéla", "PERSON", "n"),
        answer_add=True,
        shows=False,
    ),
    CliCase(
        "add_curly_monsieur",
        MONSIEUR_CURLY,
        (),
        "M\u2019Kessilo",
        "",
        "M\u2019Kessilo",
        typed=("y", "M\u2019Kessilo", "PERSON", "n"),
        answer_add=True,
        shows=False,
    ),
    CliCase(
        "correct_partial",
        "Contact : M'Doubrané signe.\n",
        (("Doubrané", PERSON),),
        "M'Doubrané",
        "",
        "M'Doubrané",
        keys=(" ", "e"),
        typed=("M'Doubrané",),
    ),
    # [T]: its only « → Pseudonym: » line is printed before the type change
    # and shows a place pseudonym (the SM's si_type_change), so not compared
    CliCase(
        "curly_location_to_person",
        CURLY_ALONE,
        (("M\u2019Bavéla", LOCATION),),
        "M\u2019Bavéla",
        "",
        "M\u2019Bavéla",
        keys=(" ", "t"),
        typed=("PERSON",),
        shows=False,
    ),
    CliCase(
        "accept_initials",
        INITIALS,
        (("M.-C. Vaupré", PERSON),),
        "M.-C. Vaupré",
        "",
        "M.-C. Vaupré",
    ),
]

CLI_CONTROLS = [
    CliCase(
        "control_m_dot",
        "Contact : M. Vaupré signe.\n",
        (("M. Vaupré", PERSON),),
        "M. Vaupré",
        "M.",
        "Vaupré",
    ),
    CliCase(
        "control_maitre",
        "Contact : Maître Valorge signe.\n",
        (("Maître Valorge", PERSON),),
        "Maître Valorge",
        "Maître",
        "Valorge",
    ),
]


def _cli_outcome(case: CliCase, tmp_path: Path) -> tuple[Any, Any]:
    """(the outcome, the expected outcome): the written text, the review's
    value (where it shows one) and the saved row's full name, against the
    text with the name replaced by the real title and the saved pseudonym,
    that same value, and the whole name."""
    run = _process(
        tmp_path / case.label,
        case.text,
        case.found,
        keys=case.keys,
        typed=case.typed,
        answer_add=case.answer_add,
    )
    if case.found:
        _pre(run.found > 0, f"the stand-in found {case.found!r}")
    row = _one_row(run)
    pseudonym = row[4]
    shown = f"{case.title} {pseudonym}".strip()
    expected_text = case.text.replace(case.replaced, shown)
    if case.shows:
        return (run.written, _shown_pseudonyms(run), row[1]), (
            expected_text,
            (shown,),
            case.whole,
        )
    return (run.written, row[1]), (expected_text, case.whole)


class TestCli:
    """C-: the real command line writes the whole name replaced, with only
    the real title the review shows, and saves the whole name (AC10)."""

    @pytest.mark.parametrize(
        "case",
        [pytest.param(case, id=f"C-{case.label}") for case in CLI_CASES],
    )
    def test_cli(self, case: CliCase, tmp_path: Path) -> None:
        outcome, expected = _cli_outcome(case, tmp_path)
        assert outcome == expected


class TestCliControls:
    """CK-: a title before a space is kept, as on the base."""

    @pytest.mark.parametrize(
        "case", [pytest.param(case, id=f"CK-{case.label}") for case in CLI_CONTROLS]
    )
    def test_cli_control(self, case: CliCase, tmp_path: Path) -> None:
        outcome, expected = _cli_outcome(case, tmp_path)
        assert outcome == expected


# ---------------------------------------------------------------------------
# Rows saved in the cut form (O-, OK-)
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Seed:
    """A row as an earlier version saved it (the SM's seeds: full name,
    first and last name), with an invented pseudonym; the name as written,
    in capitals, and a later document naming it."""

    label: str
    entity_type: str
    full: str
    first: str | None
    last: str | None
    pseudonym: tuple[str, str | None, str | None]
    name: str
    caps: str
    later: str


ONE = ("Tessaly Quorvane", "Tessaly", "Quorvane")
TWO = ("Brindel Quorvane", "Brindel", "Quorvane")
PLACE = ("Zelvorac", None, None)
COMPANY = ("Quentrix Vornalia", None, None)


def _seed(
    label: str,
    full: str,
    first: str | None,
    last: str | None,
    name: str,
    *,
    entity_type: str = PERSON,
    pseudonym: tuple[str, str | None, str | None] = ONE,
    later: str | None = None,
) -> Seed:
    return Seed(
        label,
        entity_type,
        full,
        first,
        last,
        pseudonym,
        name,
        name.upper(),
        later if later is not None else f"Contact : {name} signe.\n",
    )


SEEDS = {
    seed.label: seed
    for seed in (
        _seed("s_alone", "'Bavéla", "'Bavéla", None, "M'Bavéla"),
        _seed("s_curly", "\u2019Kessilo", "\u2019Kessilo", None, "M\u2019Kessilo"),
        _seed(
            "s_first_last",
            "Awa 'Bavéla",
            "Awa",
            "'Bavéla",
            "Awa M'Bavéla",
            pseudonym=TWO,
        ),
        _seed("s_maitre", "-Valorge", "-Valorge", None, "Maître-Valorge"),
        _seed("s_dr", "-Ostrane", "-Ostrane", None, "Dr-Ostrane"),
        _seed("s_me", "'Ludor", "'Ludor", None, "Me'Ludor"),
        _seed("s_initials", "-C. Vaupré", "-C.", "Vaupré", "M.-C. Vaupré"),
        _seed("s_mme", "-Corvaline", "-Corvaline", None, "Mme-Corvaline"),
        _seed(
            "s_compound",
            "Awa Vaupré-'Bavéla",
            "Awa",
            "Vaupré-'Bavéla",
            "Awa Vaupré-M'Bavéla",
            pseudonym=TWO,
        ),
        _seed(
            "s_place",
            "'Zorbaville",
            None,
            None,
            "M'Zorbaville",
            entity_type=LOCATION,
            pseudonym=PLACE,
            later="Le colis part de M'Zorbaville demain.\n",
        ),
        _seed(
            "s_org",
            "'Ludor Conseil",
            None,
            None,
            "Me'Ludor Conseil",
            entity_type=ORG,
            pseudonym=COMPANY,
            later="Le contrat avec Me'Ludor Conseil est signé.\n",
        ),
        # rows of other people (OK-other)
        _seed("s_plain", "Bavéla", "Bavéla", None, "Bavéla"),
        _seed("s_ctrl_n", "N'Bavéla", "N'Bavéla", None, "N'Bavéla"),
        # the cut row saved with separate accents (a decomposed document)
        _seed(
            "s_nfd",
            unicodedata.normalize("NFD", "'Bavéla"),
            unicodedata.normalize("NFD", "'Bavéla"),
            None,
            "M'Bavéla",
        ),
        # Codex review 2: the rows the old steps saved for « Éméline
        # M'Bavéla », « Méline M'Bavéla » and « Éline M'Bavéla » read from a
        # decomposed document (« me » of « Éméline », « Mé » of « Méline »
        # cut as a title too, beside the cut « M' »), and for « Éline
        # M'Bavéla » composed; a name cut twice
        _seed(
            "s_cut_accent",
            unicodedata.normalize("NFD", "É") + "\u0301line 'Bave\u0301la",
            unicodedata.normalize("NFD", "É") + "\u0301line",
            "'Bave\u0301la",
            "Emeline M'Bavela",
        ),
        _seed(
            "s_cut_accent_m",
            "\u0301line 'Bave\u0301la",
            "\u0301line",
            "'Bave\u0301la",
            "Meline M'Bavela",
        ),
        _seed("s_eline", "Éline 'Bavéla", "Éline", "'Bavéla", "Éline M'Bavéla"),
        _seed(
            "s_eline_nfd",
            unicodedata.normalize("NFD", "Éline 'Bavéla"),
            unicodedata.normalize("NFD", "Éline"),
            unicodedata.normalize("NFD", "'Bavéla"),
            "Éline M'Bavéla",
        ),
        _seed(
            "s_double",
            "'Bavéla-'Kessilo",
            "'Bavéla-'Kessilo",
            None,
            "M'Bavéla-M'Kessilo",
        ),
        # QA round 2 (REQ-234-R2-01): a first and last name, the last cut (composed
        # and decomposed), and a control with no cut; « Brindel Quorvane »
        _seed(
            "s_first_last_nfd",
            "Awa 'Bave\u0301la",
            "Awa",
            "'Bave\u0301la",
            "Awa M'Bavéla",
            pseudonym=TWO,
        ),
        _seed(
            "s_awa_maitre",
            "Awa -Valorge",
            "Awa",
            "-Valorge",
            "Awa Maître-Valorge",
            pseudonym=TWO,
        ),
        _seed(
            "s_awa_plain", "Awa Vaupré", "Awa", "Vaupré", "Awa Vaupré", pseudonym=TWO
        ),
        # QA round 3 (TEST-234-R3-02): a first name saved cut
        _seed(
            "s_cut_first",
            "'Bavéla Vaupré",
            "'Bavéla",
            "Vaupré",
            "M'Bavéla Vaupré",
            pseudonym=TWO,
        ),
        _seed(
            "s_cut_first_maitre",
            "-Valorge Vaupré",
            "-Valorge",
            "Vaupré",
            "Maître-Valorge Vaupré",
            pseudonym=TWO,
        ),
    )
}
# The 11 damaged rows of Context 4
DAMAGED = [
    "s_alone",
    "s_curly",
    "s_first_last",
    "s_maitre",
    "s_dr",
    "s_me",
    "s_initials",
    "s_mme",
    "s_compound",
    "s_place",
    "s_org",
]
# The 7 whose later document leaks today, and the 4 written whole today
REUSE_LEAKS = ["s_alone", "s_curly", "s_maitre", "s_dr", "s_me", "s_initials", "s_mme"]
REUSE_WHOLE = ["s_first_last", "s_compound", "s_place", "s_org"]


def _seed_row(seed: Seed) -> Row:
    pseudonym_full, pseudonym_first, pseudonym_last = seed.pseudonym
    return (
        seed.entity_type,
        seed.full,
        seed.first,
        seed.last,
        pseudonym_full,
        pseudonym_first,
        pseudonym_last,
    )


def _seeded_db(folder: Path, seed: Seed) -> Path:
    """A new database holding the seed's row, as an earlier version saved it."""
    folder.mkdir(parents=True, exist_ok=True)
    db = folder / "mappings.db"
    init_database(str(db), PASSPHRASE)
    pseudonym_full, pseudonym_first, pseudonym_last = seed.pseudonym
    with open_database(str(db), PASSPHRASE) as session:
        SQLiteMappingRepository(session).save(
            Entity(
                entity_type=seed.entity_type,
                first_name=seed.first,
                last_name=seed.last,
                full_name=seed.full,
                pseudonym_first=pseudonym_first,
                pseudonym_last=pseudonym_last,
                pseudonym_full=pseudonym_full,
                theme="neutral",
            )
        )
    _pre(_rows(db) == [_seed_row(seed)], f"the seeded row is saved: {_rows(db)!r}")
    return db


def _reuse(seed: Seed, tmp_path: Path) -> tuple[tuple[Any, Any], tuple[Any, Any]]:
    """A later document naming the seed as written: (written text, new
    rows), against (the document with the seeded pseudonym alone, [])."""
    db = _seeded_db(tmp_path / "db", seed)
    run = _process(
        tmp_path / "later", seed.later, ((seed.name, seed.entity_type),), db=db
    )
    _pre(run.found > 0, f"the stand-in found {seed.name!r}")
    _pre(run.exception is None, f"no error escaped the command: {run.exception}")
    _pre(run.written is not None, f"the run wrote a file: {run.shown[-600:]!r}")
    new_rows = [row for row in run.rows if row != _seed_row(seed)]
    return (run.written, new_rows), (
        seed.later.replace(seed.name, seed.pseudonym[0]),
        [],
    )


def _delete(seed: Seed, tmp_path: Path, argv_name: Sequence[str]) -> tuple[int, int]:
    """``delete-mapping`` on a fresh copy of the seed: (exit code, rows left)."""
    db = _seeded_db(tmp_path / "db", seed)
    code, _shown = _command(["delete-mapping", "--db", str(db), "--force", *argv_name])
    return code, len(_rows(db))


def _search(seed: Seed, tmp_path: Path) -> tuple[list[str], bool, bool]:
    """The searches for the name as written: the repository's search, the
    desktop filter (``matches_search``) and whether ``list-mappings
    --search`` lists the row (a table line with its type and saved name)."""
    db = _seeded_db(tmp_path / "db", seed)
    with open_database(str(db), PASSPHRASE) as session:
        repo = SQLiteMappingRepository(session)
        listed = [row.full_name for row in repo.search_entities(seed.name)]
        rows = repo.find_all()
        _pre(len(rows) == 1, "one row saved")
        screen = matches_search(
            composed(seed.name).lower(), rows[0].full_name, rows[0].entity_type
        )
    _code, shown = _command(["list-mappings", "--db", str(db), "--search", seed.name])
    by_list = any(
        seed.full in line and seed.entity_type in line for line in shown.splitlines()
    )
    return listed, screen, by_list


def _o_params() -> list[Any]:
    params = [
        pytest.param("reuse", "s_nfd", id="O-reuse-nfd"),
    ]
    params += [
        pytest.param("reuse", label, id=f"O-reuse-{label}") for label in REUSE_LEAKS
    ]
    params += [pytest.param("del", label, id=f"O-del-{label}") for label in DAMAGED]
    params += [
        pytest.param("search", label, id=f"O-search-{label}") for label in DAMAGED
    ]
    return params


class TestOldRows:
    """O-: a row saved in the cut form is reused by the name as written (its
    pseudonym alone, no new row), erased by ``delete-mapping`` with the name
    as written, and listed by the searches (AC10)."""

    @pytest.mark.parametrize(("kind", "label"), _o_params())
    def test_old_row(self, kind: str, label: str, tmp_path: Path) -> None:
        seed = SEEDS[label]
        if kind == "reuse":
            outcome, expected = _reuse(seed, tmp_path)
            assert outcome == expected
        elif kind == "del":
            assert _delete(seed, tmp_path, [seed.name]) == (0, 0)
        else:
            assert _search(seed, tmp_path) == ([seed.full], True, True)

    def test_search_nfd(self, tmp_path: Path) -> None:
        """O-search-nfd (QA's TEST-234-03, added after the fix): the cut row
        saved with separate accents (« 'Bave » + U+0301 + « la ») is listed
        by the searches for the name as written, « M'Bavéla »: the
        repository's search, the desktop filter and ``list-mappings
        --search``, compared composed (the row keeps its separate accents)."""
        seed = SEEDS["s_nfd"]
        db = _seeded_db(tmp_path / "db", seed)
        with open_database(str(db), PASSPHRASE) as session:
            repo = SQLiteMappingRepository(session)
            listed = [
                composed(row.full_name) for row in repo.search_entities(seed.name)
            ]
            rows = repo.find_all()
            _pre(len(rows) == 1, "one row saved")
            screen = matches_search(
                composed(seed.name).lower(), rows[0].full_name, rows[0].entity_type
            )
        _code, shown = _command(
            ["list-mappings", "--db", str(db), "--search", seed.name]
        )
        by_list = any(
            composed(seed.full) in composed(line) and seed.entity_type in line
            for line in shown.splitlines()
        )
        assert (listed, screen, by_list) == ([composed(seed.full)], True, True)


@contextmanager
def _seeded_rows(folder: Path, label: str) -> Iterator[list[Entity]]:
    """The seed's rows read back from its own database, its session open."""
    db = _seeded_db(folder / label, SEEDS[label])
    with open_database(str(db), PASSPHRASE) as session:
        yield list(SQLiteMappingRepository(session).find_all())


def _custom_reason(rows: list[Entity], pseudonym: str) -> Any:
    """Why ``pseudonym`` is refused as « Orlane Quistrel »'s custom
    pseudonym beside ``rows`` (None: accepted)."""
    refusal = check_custom_pseudonym(
        rows,
        mapping_key("Orlane Quistrel", PERSON),
        PERSON,
        normalize_custom_pseudonym(pseudonym, PERSON),
        "",
        {},
    )
    return None if refusal is None else refusal.reason


# (seed, the pseudonym chosen, refused on the base): a cut row's name as
# written with an accent left out or changed, refused by the base (marked
# at the tests-first commit 17b1d4d: accepted at 0c355f0); a different name sharing only letters, accepted
# (measured on both with the dev's probe cust.py, logs\cu_base.log and
# logs\cu_head.log)
CUSTOM_ACCENTS = [
    pytest.param(label, pseudonym, True, id=f"OK-custom-accent-{i}")
    for i, (label, pseudonym) in enumerate(
        [
            ("s_alone", "M'Bavela"),
            ("s_alone", "M'Bavèla"),
            ("s_alone", "M'BAVELA"),
            ("s_nfd", "M'Bavela"),
            ("s_first_last", "Awa M'Bavela"),
            ("s_curly", "M\u2019Késsilo"),
            ("s_maitre", "Maître-Valörge"),
            ("s_initials", "M.-C. Vaupre"),
            ("s_compound", "Awa Vaupre-M'Bavela"),
            ("s_org", "Me'Lùdor Conseil"),
        ],
        1,
    )
] + [
    pytest.param(label, pseudonym, False, id=f"OK-custom-other-{i}")
    for i, (label, pseudonym) in enumerate(
        [
            ("s_alone", "M'Bavelo"),
            ("s_alone", "N'Bavela"),
            ("s_alone", "Bavela"),
            ("s_maitre", "Maitre-Valorge"),
        ],
        1,
    )
]


# (seed, the pseudonym chosen, refused on the base) for the rows of Codex
# review 2 (measured on the base and the head with the dev's probe cust2.py,
# logs\c2_base.log and logs\c2_head.log; re-read with the rows saved as the
# base saves them, first and last name apart): a row cut beside an accent cut,
# refused by the base and accepted at 19e023c (marked at the tests-first commit
# 0365d6d); « Éméline » beside
# « Éline », accepted by the base and refused at 19e023c (marked); the same
# rows' other verdicts and a name cut twice, the same on both (unmarked)
CUSTOM_AS_BASE = [
    pytest.param(label, pseudonym, refused, id=f"OK-custom-base-{i}")
    for i, (label, pseudonym, refused) in enumerate(
        [
            ("s_cut_accent", "Emeline M'Bavela", True),
            ("s_cut_accent_m", "Meline M'Bavela", True),
            ("s_eline", "Éméline M'Bavéla", False),
            ("s_eline_nfd", "Éméline M'Bavéla", False),
        ],
        1,
    )
] + [
    pytest.param(label, pseudonym, refused, id=f"OK-custom-same-{i}")
    for i, (label, pseudonym, refused) in enumerate(
        [
            ("s_cut_accent", "Éméline M'Bavéla", True),
            ("s_eline", "Éline M'Bavéla", True),
            ("s_eline", "Eline M'Bavela", True),
            ("s_eline", "Meline M'Bavela", False),
            ("s_double", "M'Bavéla-M'Kessilo", True),
            ("s_double", "M'Bavela-M'Kessilo", True),
            # QA round 2 (TEST-234-R2-04): a first name « Mé » + « awa » beside
            # « Awa 'Bavéla », accepted on the base and the head
            ("s_first_last", "Méawa M'Bavéla", False),
            ("s_first_last_nfd", "Méawa M'Bavéla", False),
        ],
        1,
    )
]


# (seed, the person the custom pseudonym is for, the pseudonym chosen, the
# refusal on the base, the part it requires): QA round 2's REQ-234-R2-01. A
# renamed person whose last name an earlier version saved cut keeps that
# last name's pseudonym, as on the base (marked at the tests-first commit
# ef7460b: at ce8a30b « Isaline Verne »
# is accepted and « Isaline Quorvane » refused as taken); a last name never
# cut, the same on both (unmarked)
CUSTOM_BOUND = [
    pytest.param(*case, id=f"OK-custom-bound-{i}")
    for i, case in enumerate(
        [
            (
                "s_first_last",
                "Binta M'Bavéla",
                "Isaline Verne",
                "PART_BOUND",
                "Quorvane",
            ),
            ("s_first_last", "Binta M'Bavéla", "Isaline Quorvane", None, None),
            (
                "s_first_last_nfd",
                "Binta M'Bavéla",
                "Isaline Verne",
                "PART_BOUND",
                "Quorvane",
            ),
            ("s_first_last_nfd", "Binta M'Bavéla", "Isaline Quorvane", None, None),
            (
                "s_awa_maitre",
                "Binta Maître-Valorge",
                "Isaline Verne",
                "PART_BOUND",
                "Quorvane",
            ),
            ("s_awa_maitre", "Binta Maître-Valorge", "Isaline Quorvane", None, None),
        ],
        1,
    )
] + [
    pytest.param(*case, id=f"OK-custom-bound-same-{i}")
    for i, case in enumerate(
        [
            ("s_awa_plain", "Binta Vaupré", "Isaline Verne", "PART_BOUND", "Quorvane"),
            ("s_awa_plain", "Binta Vaupré", "Isaline Quorvane", None, None),
            # QA round 3 (TEST-234-R3-02): a first name an earlier version saved cut
            # binds its pseudonym « Brindel », as on the base (added after the fix)
            (
                "s_cut_first",
                "M'Bavéla Ostrane",
                "Isaline Verne",
                "PART_BOUND",
                "Brindel",
            ),
            (
                "s_cut_first",
                "M'Bavéla Ostrane",
                "Isaline Quorvane",
                "PART_BOUND",
                "Brindel",
            ),
            (
                "s_cut_first_maitre",
                "Maître-Valorge Ostrane",
                "Isaline Verne",
                "PART_BOUND",
                "Brindel",
            ),
            (
                "s_cut_first_maitre",
                "Maître-Valorge Ostrane",
                "Isaline Quorvane",
                "PART_BOUND",
                "Brindel",
            ),
        ],
        1,
    )
]


# QA round 3 (TEST-234-R3-01): another person's custom pseudonym the base
# stored cut (the base's key of « M'Bavéla », « Isaline Maître-Valorge »),
# and the pseudonyms the base refuses as taken beside it (added after the
# fix; the same on the base and the head)
CUSTOM_TAKEN = [
    pytest.param(stored, pseudonym, id=f"OK-custom-taken-{i}")
    for i, (stored, pseudonym) in enumerate(
        [
            (("'Bavéla", None, None), "M'Bavéla"),
            (("'Bavéla", None, None), "Me'Bavéla"),
            (("'Bavéla", None, None), "Isaline M'Bavéla"),
            (("Isaline -Valorge", "Isaline", "-Valorge"), "Maître-Valorge"),
        ],
        1,
    )
]


def _bound_cli(
    tmp_path: Path, db: Path, name: str, custom: str
) -> tuple[str | None, list[str]]:
    """The real review workflow (``process_document``, as
    ``test_custom_pseudonym_cli.py`` drives it): « Contact : <name> signe le
    contrat. », [C] with ``custom`` typed, then every row confirmed. The
    written text (None if it failed) and the warning lines shown."""
    text = f"Contact : {name} signe le contrat.\n"
    source = tmp_path / "lettre.txt"
    source.write_text(text, encoding="utf-8")
    output = tmp_path / "sortie.txt"
    start = text.find(name)
    entity = DetectedEntity(
        text=name,
        entity_type=PERSON,
        start_pos=start,
        end_pos=start + len(name),
        confidence=0.9,
        source="spacy",
    )
    warnings: list[str] = []
    with (
        patch.object(
            DocumentProcessor,
            "_detect_and_filter_entities",
            side_effect=lambda *a, **k: [DetectedEntity(**vars(entity))],
        ),
        patch("gdpr_pseudonymizer.validation.ui.readchar.readkey", return_value="\r"),
        patch(
            "gdpr_pseudonymizer.validation.workflow.get_user_action",
            side_effect=["change_pseudonym", "confirm", "confirm", "confirm"],
        ),
        patch(
            "gdpr_pseudonymizer.validation.workflow.get_text_input",
            side_effect=[custom, "", "", ""],
        ),
        patch(
            "gdpr_pseudonymizer.validation.workflow.get_confirmation", return_value=True
        ),
        patch(
            "gdpr_pseudonymizer.validation.workflow.display_warning_message",
            side_effect=lambda message: warnings.append(str(message)),
        ),
        patch.object(secrets, "choice", new=random.Random(SEED).choice),
    ):
        result = DocumentProcessor(
            db_path=str(db), passphrase=PASSPHRASE
        ).process_document(str(source), str(output))
    if not result.success:
        return None, warnings
    return output.read_text(encoding="utf-8"), warnings


class TestOldRowControls:
    """OK-: what stays as on the base around the cut rows."""

    def test_del_nfd(self, tmp_path: Path) -> None:
        """OK-del-nfd: the row saved with separate accents is erased by the
        name as written (Story 10.19's capitals scan), on the base too."""
        assert _delete(SEEDS["s_nfd"], tmp_path, ["M'Bavéla"]) == (0, 0)

    @pytest.mark.parametrize("label", REUSE_WHOLE, ids=lambda x: f"OK-reuse-{x}")
    def test_reuse_whole(self, label: str, tmp_path: Path) -> None:
        """OK-reuse: the damaged rows whose later document is written whole
        on the base too."""
        outcome, expected = _reuse(SEEDS[label], tmp_path)
        assert outcome == expected

    @pytest.mark.parametrize(
        ("label", "later_name"),
        [
            pytest.param("s_first_last", "Binta M'Bavéla", id="OK-last-first_last"),
            pytest.param("s_compound", "Binta Vaupré-M'Bavéla", id="OK-last-compound"),
        ],
    )
    def test_saved_last_name(self, label: str, later_name: str, tmp_path: Path) -> None:
        """OK-last: a later « Binta <the saved last name as written> » keeps
        the saved last name's pseudonym."""
        seed = SEEDS[label]
        db = _seeded_db(tmp_path / "db", seed)
        text = f"Contact : {later_name} signe.\n"
        run = _process(tmp_path / "later", text, ((later_name, PERSON),), db=db)
        _pre(run.found > 0, f"the stand-in found {later_name!r}")
        _pre(run.written is not None, "the run wrote a file")
        new_rows = [row for row in run.rows if row != _seed_row(seed)]
        _pre(len(new_rows) == 1, f"one new row: {run.rows!r}")
        new = new_rows[0]
        assert (new[6], run.written == f"Contact : {new[4]} signe.\n") == (
            seed.pseudonym[2],
            True,
        )

    @pytest.mark.parametrize("label", DAMAGED, ids=lambda x: f"OK-custom-{x}")
    def test_custom_refused(self, label: str, tmp_path: Path) -> None:
        """OK-custom: while the cut row is saved, the name as written (and in
        capitals) is refused as another person's custom pseudonym."""
        seed = SEEDS[label]
        reasons = []
        with _seeded_rows(tmp_path, label) as rows:
            for pseudonym in (seed.name, seed.caps):
                refusal = check_custom_pseudonym(
                    rows,
                    mapping_key("Orlane Quistrel", PERSON),
                    PERSON,
                    normalize_custom_pseudonym(pseudonym, PERSON),
                    "",
                    {},
                )
                reasons.append(None if refusal is None else refusal.reason)
        assert reasons == [CustomPseudonymRefusal.REAL_NAME] * 2

    @pytest.mark.parametrize(("label", "pseudonym", "refused"), CUSTOM_ACCENTS)
    def test_custom_refused_accents(
        self, label: str, pseudonym: str, refused: bool, tmp_path: Path
    ) -> None:
        """OK-custom-accent (Codex review 1's P1, after the fix of
        ``7ae6dd3``): while the cut row is saved, the name as written with an
        accent left out or changed is refused as another person's custom
        pseudonym, as the base refuses it; a different name that shares only
        letters is still accepted, as on the base."""
        seed = SEEDS[label]
        with _seeded_rows(tmp_path, label) as rows:
            _pre(
                _custom_reason(rows, seed.name) is CustomPseudonymRefusal.REAL_NAME,
                f"the name as written, {seed.name!r}, is refused",
            )
            reason = _custom_reason(rows, pseudonym)
        assert reason == (CustomPseudonymRefusal.REAL_NAME if refused else None)

    @pytest.mark.parametrize(("label", "pseudonym", "refused"), CUSTOM_AS_BASE)
    def test_custom_as_base(
        self, label: str, pseudonym: str, refused: bool, tmp_path: Path
    ) -> None:
        """OK-custom-base and OK-custom-same (Codex review 2, after the fix of
        ``19e023c``): beside a row cut twice (« M' » and an accent cut, or two
        « M' »), the custom check gives the base's verdict: « Emeline
        M'Bavela » is refused beside the row saved for a decomposed « Éméline
        M'Bavéla », and « Éméline M'Bavéla » is accepted beside « Éline
        'Bavéla », whose first name differs in letters."""
        with _seeded_rows(tmp_path, label) as rows:
            _pre(len(rows) == 1, f"one row saved: {rows!r}")
            reason = _custom_reason(rows, pseudonym)
        assert reason == (CustomPseudonymRefusal.REAL_NAME if refused else None)

    @pytest.mark.parametrize(
        ("label", "person", "pseudonym", "reason", "required"), CUSTOM_BOUND
    )
    def test_custom_bound(
        self,
        label: str,
        person: str,
        pseudonym: str,
        reason: str | None,
        required: str | None,
        tmp_path: Path,
    ) -> None:
        """OK-custom-bound (QA round 2's REQ-234-R2-01, after ``ce8a30b``):
        a person renamed in a later document (« Binta M'Bavéla ») whose last
        name an earlier version saved cut (« Awa 'Bavéla », its last name
        « 'Bavéla » with the pseudonym « Quorvane ») keeps that last name's
        pseudonym, as on the base: « Isaline Verne » is refused, the part
        « Quorvane » required, and « Isaline Quorvane » is accepted."""
        with _seeded_rows(tmp_path, label) as rows:
            _pre(len(rows) == 1, f"one row saved: {rows!r}")
            refusal = check_custom_pseudonym(
                rows,
                mapping_key(person, PERSON),
                PERSON,
                normalize_custom_pseudonym(pseudonym, PERSON),
                "",
                {},
            )
        outcome = (
            (None, None)
            if refusal is None
            else (refusal.reason.name, getattr(refusal, "required", None))
        )
        assert outcome == (reason, required)

    @pytest.mark.parametrize(
        ("label", "person", "custom"),
        [
            pytest.param(
                "s_first_last",
                "Binta M'Bavéla",
                "Isaline Verne",
                id="OK-custom-bound-cli-refused",
            ),
            pytest.param(
                "s_first_last",
                "Binta M'Bavéla",
                "Isaline Quorvane",
                id="OK-custom-bound-cli-written",
            ),
            pytest.param(
                "s_awa_plain",
                "Binta Vaupré",
                "Isaline Verne",
                id="OK-custom-bound-cli-same-1",
            ),
            pytest.param(
                "s_awa_plain",
                "Binta Vaupré",
                "Isaline Quorvane",
                id="OK-custom-bound-cli-same-2",
            ),
        ],
    )
    def test_custom_bound_cli(
        self, label: str, person: str, custom: str, tmp_path: Path
    ) -> None:
        """OK-custom-bound-cli (REQ-234-R2-01 through the real review
        workflow, QA's ``test_qa234_bound_cli.py``): with « Awa 'Bavéla »
        saved as « Brindel Quorvane », [C] « Isaline Verne » for « Binta
        M'Bavéla » is refused with one warning and the last name keeps
        « Quorvane » in the file; [C] « Isaline Quorvane » is written, as on
        the base. The same for « Binta Vaupré » beside « Awa Vaupré »."""
        db = _seeded_db(tmp_path / "db", SEEDS[label])
        written, warnings = _bound_cli(tmp_path, db, person, custom)
        _pre(written is not None, f"the run wrote a file: {warnings!r}")
        refused = custom == "Isaline Verne"
        assert (custom in written, "Quorvane" in written, len(warnings)) == (
            not refused,
            True,
            1 if refused else 0,
        )

    @pytest.mark.parametrize(("stored", "pseudonym"), CUSTOM_TAKEN)
    def test_custom_taken_cut(
        self,
        stored: tuple[str, str | None, str | None],
        pseudonym: str,
        tmp_path: Path,
    ) -> None:
        """OK-custom-taken (QA round 3's TEST-234-R3-01; REQ-234-R2-02 pinned):
        with another person's (« Orsane Pivel ») custom pseudonym stored cut
        by the base (« 'Bavéla », « Isaline -Valorge »), « M'Bavéla »,
        « Me'Bavéla », « Isaline M'Bavéla » or « Maître-Valorge » chosen for
        « Orlane Quistrel » is refused as taken, as on the base."""
        db = tmp_path / "mappings.db"
        init_database(str(db), PASSPHRASE)
        pseudonym_full, pseudonym_first, pseudonym_last = stored
        with open_database(str(db), PASSPHRASE) as session:
            SQLiteMappingRepository(session).save(
                Entity(
                    entity_type=PERSON,
                    first_name="Orsane",
                    last_name="Pivel",
                    full_name="Orsane Pivel",
                    pseudonym_first=pseudonym_first,
                    pseudonym_last=pseudonym_last,
                    pseudonym_full=pseudonym_full,
                    theme=CUSTOM_THEME,
                )
            )
        with open_database(str(db), PASSPHRASE) as session:
            rows = list(SQLiteMappingRepository(session).find_all())
            _pre(
                [(r.full_name, r.pseudonym_full, r.theme) for r in rows]
                == [("Orsane Pivel", pseudonym_full, CUSTOM_THEME)],
                f"the custom row is saved: {rows!r}",
            )
            reason = _custom_reason(rows, pseudonym)
        assert reason == CustomPseudonymRefusal.PSEUDONYM_TAKEN

    @pytest.mark.parametrize(
        ("label", "other"),
        [
            pytest.param("s_alone", "N'Bavéla", id="OK-other-N_apos"),
            pytest.param("s_alone", "Bavéla", id="OK-other-plain"),
            pytest.param("s_alone", "Awa M'Bavéla", id="OK-other-first_last"),
            pytest.param("s_plain", "M'Bavéla", id="OK-other-to_plain"),
            pytest.param("s_ctrl_n", "M'Bavéla", id="OK-other-to_N_apos"),
        ],
    )
    def test_other_people(self, label: str, other: str, tmp_path: Path) -> None:
        """OK-other: another person's name never reaches the row."""
        db = _seeded_db(tmp_path / "db", SEEDS[label])
        with open_database(str(db), PASSPHRASE) as session:
            found = SQLiteMappingRepository(session).find_by_full_name_and_type(
                mapping_key(other, PERSON), PERSON
            )
        assert (None if found is None else found.full_name) is None

    @pytest.mark.parametrize(
        ("search", "labels"),
        [
            pytest.param("m'", DAMAGED, id="OK-short-m_apos"),
            pytest.param("m", ["s_alone"], id="OK-short-m"),
        ],
    )
    def test_short_search(self, search: str, labels: list[str], tmp_path: Path) -> None:
        """OK-short: « m' » lists no damaged row, « m » does not list
        « 'Bavéla » (the part put back does not count alone)."""
        listed = []
        for label in labels:
            with _seeded_rows(tmp_path, label) as rows:
                listed += [
                    row.full_name
                    for row in rows
                    if matches_search(search, row.full_name, row.entity_type)
                ]
        assert listed == []

    def test_dashdash(self, tmp_path: Path) -> None:
        """OK-dashdash: ``delete-mapping -- "-Valorge"`` erases the row."""
        assert _delete(SEEDS["s_maitre"], tmp_path, ["--", "-Valorge"]) == (0, 0)

    def test_pin(self) -> None:
        """OK-pin: the pattern detection and the replays read is unchanged."""
        assert FRENCH_TITLE_PATTERN == TITLE_PATTERN_TODAY

    def test_nosign(self, tmp_path: Path) -> None:
        """OK-nosign: a cut that left no sign gives no composed old key, and
        ``delete-mapping`` with the name as written does not reach such a row
        (Lionel's rule, Story 10.20; Known limitation 7). A later document
        cannot show it: the unfixed code keys « Dr.M'Bavéla » as the cut row
        itself."""
        held = []
        deleted = []
        for index, (text, cut) in enumerate(
            (("Dr.M'Bavéla", ".'Bavéla"), ("(M'Bavéla)", "('Bavéla)"))
        ):
            held += [key for key in former_keys(text, PERSON) if key == cut]
            seed = _seed(f"s_nosign_{index}", cut, cut, None, text)
            deleted.append(_delete(seed, tmp_path / seed.label, [text]))
        assert (held, deleted) == ([], [(1, 1), (1, 1)])

    def test_place_preposition(self, tmp_path: Path) -> None:
        """OK-place-preposition: with the old row « 'Zorbaville » (the place
        « M'Zorbaville ») saved, a later place « à de M'Zorbaville » does not
        get its pseudonym."""
        seed = SEEDS["s_place"]
        db = _seeded_db(tmp_path / "db", seed)
        name = "à de M'Zorbaville"
        text = f"Le colis part {name} demain.\n"
        run = _process(tmp_path / "later", text, ((name, LOCATION),), db=db)
        _pre(run.found > 0, f"the stand-in found {name!r}")
        _pre(run.exception is None, f"no error escaped the command: {run.exception}")
        _pre(run.written is not None, "the run wrote a file")
        new_rows = [row for row in run.rows if row != _seed_row(seed)]
        assert (seed.pseudonym[0] in run.written, len(new_rows)) == (False, 1)


# ---------------------------------------------------------------------------
# D-: detection, unchanged (Context 3)
# ---------------------------------------------------------------------------

# QA's 52 sentences, « Zorbaville » for « Lyon », and the SM's spans
# (d2_base; the same on d2_fix): (text, type, start, end, source)
DETECTION = [
    ("alone_contact", "Contact : M'Bavéla signe.", []),
    (
        "alone_sentence",
        "Le dossier a été transmis par M'Bavéla le 3 mars 2025.",
        [("M'Bavéla", "PERSON", 30, 38, "spacy")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Awa M'Bavéla le 3 mars 2025.",
        [
            ("à Awa", "LOCATION", 26, 31, "regex"),
            ("Awa M'Bavéla", "PERSON", 28, 40, "spacy"),
        ],
    ),
    (
        "first_last_start",
        "Awa M'Bavéla, née à Zorbaville, demande un rendez-vous.",
        [
            ("Awa", "PERSON", 0, 3, "regex"),
            ("à Zorbaville", "LOCATION", 18, 30, "regex"),
            ("Zorbaville", "PERSON", 20, 30, "spacy"),
        ],
    ),
    (
        "monsieur",
        "Monsieur M'Bavéla a appelé hier pour son dossier.",
        [("Monsieur M'Bavéla", "LOCATION", 0, 17, "spacy")],
    ),
    (
        "m_dot",
        "M. M'Bavéla a appelé hier pour son dossier.",
        [("M. M'Bavéla", "PERSON", 0, 11, "spacy")],
    ),
    (
        "mme_first_last",
        "Mme Awa M'Bavéla est absente cette semaine.",
        [("Mme Awa M'Bavéla", "PERSON", 0, 16, "spacy")],
    ),
    (
        "letter",
        "Bonjour,\n\nJe vous écris au sujet du dossier de M'Bavéla.\nM'Bavéla a signé le contrat le 12 mai.\n\nCordialement,\nLa direction",
        [
            ("M'Bavéla", "LOCATION", 47, 55, "spacy"),
            ("M'Bavéla", "LOCATION", 57, 65, "spacy"),
        ],
    ),
    (
        "alone_contact",
        "Contact : M\u2019Bavéla signe.",
        [("M\u2019Bavéla", "LOCATION", 10, 18, "spacy")],
    ),
    (
        "alone_sentence",
        "Le dossier a été transmis par M\u2019Bavéla le 3 mars 2025.",
        [("M\u2019Bavéla", "LOCATION", 30, 38, "spacy")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Awa M\u2019Bavéla le 3 mars 2025.",
        [
            ("à Awa", "LOCATION", 26, 31, "regex"),
            ("Awa M\u2019Bavéla", "PERSON", 28, 40, "spacy"),
        ],
    ),
    (
        "first_last_start",
        "Awa M\u2019Bavéla, née à Zorbaville, demande un rendez-vous.",
        [
            ("Awa M\u2019Bavéla", "PERSON", 0, 12, "spacy"),
            ("à Zorbaville", "LOCATION", 18, 30, "regex"),
            ("Zorbaville", "PERSON", 20, 30, "spacy"),
        ],
    ),
    (
        "monsieur",
        "Monsieur M\u2019Bavéla a appelé hier pour son dossier.",
        [("Monsieur M\u2019Bavéla", "LOCATION", 0, 17, "spacy")],
    ),
    ("m_dot", "M. M\u2019Bavéla a appelé hier pour son dossier.", []),
    (
        "mme_first_last",
        "Mme Awa M\u2019Bavéla est absente cette semaine.",
        [("Mme Awa M\u2019Bavéla", "PERSON", 0, 16, "spacy")],
    ),
    (
        "letter",
        "Bonjour,\n\nJe vous écris au sujet du dossier de M\u2019Bavéla.\nM\u2019Bavéla a signé le contrat le 12 mai.\n\nCordialement,\nLa direction",
        [
            ("M\u2019Bavéla", "LOCATION", 47, 55, "spacy"),
            ("M\u2019Bavéla", "LOCATION", 57, 65, "spacy"),
        ],
    ),
    (
        "alone_contact",
        "Contact : M'Doubrané signe.",
        [("Doubrané", "PERSON", 12, 20, "spacy")],
    ),
    (
        "alone_sentence",
        "Le dossier a été transmis par M'Doubrané le 3 mars 2025.",
        [("M'Doubrané", "PERSON", 30, 40, "spacy")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Awa M'Doubrané le 3 mars 2025.",
        [
            ("à Awa", "LOCATION", 26, 31, "regex"),
            ("Awa M'Doubrané", "PERSON", 28, 42, "spacy"),
        ],
    ),
    (
        "first_last_start",
        "Awa M'Doubrané, née à Zorbaville, demande un rendez-vous.",
        [
            ("Awa M'Doubrané", "PERSON", 0, 14, "spacy"),
            ("à Zorbaville", "LOCATION", 20, 32, "regex"),
            ("Zorbaville", "PERSON", 22, 32, "spacy"),
        ],
    ),
    (
        "monsieur",
        "Monsieur M'Doubrané a appelé hier pour son dossier.",
        [("Monsieur M'Doubrané", "PERSON", 0, 19, "spacy")],
    ),
    (
        "m_dot",
        "M. M'Doubrané a appelé hier pour son dossier.",
        [("M. M'Doubrané", "PERSON", 0, 13, "spacy")],
    ),
    (
        "mme_first_last",
        "Mme Awa M'Doubrané est absente cette semaine.",
        [("Mme Awa M'Doubrané", "PERSON", 0, 18, "spacy")],
    ),
    (
        "letter",
        "Bonjour,\n\nJe vous écris au sujet du dossier de M'Doubrané.\nM'Doubrané a signé le contrat le 12 mai.\n\nCordialement,\nLa direction",
        [
            ("M'Doubrané", "PERSON", 47, 57, "spacy"),
            ("M'Doubrané", "PERSON", 59, 69, "spacy"),
        ],
    ),
    (
        "alone_contact",
        "Contact : M\u2019Kessilo signe.",
        [("M\u2019Kessilo", "LOCATION", 10, 19, "spacy")],
    ),
    (
        "alone_sentence",
        "Le dossier a été transmis par M\u2019Kessilo le 3 mars 2025.",
        [("M\u2019Kessilo", "LOCATION", 30, 39, "spacy")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Awa M\u2019Kessilo le 3 mars 2025.",
        [
            ("à Awa", "LOCATION", 26, 31, "regex"),
            ("Awa M\u2019Kessilo", "PERSON", 28, 41, "spacy"),
        ],
    ),
    (
        "first_last_start",
        "Awa M\u2019Kessilo, née à Zorbaville, demande un rendez-vous.",
        [
            ("Awa M\u2019Kessilo", "PERSON", 0, 13, "spacy"),
            ("à Zorbaville", "LOCATION", 19, 31, "regex"),
            ("Zorbaville", "PERSON", 21, 31, "spacy"),
        ],
    ),
    ("monsieur", "Monsieur M\u2019Kessilo a appelé hier pour son dossier.", []),
    ("m_dot", "M. M\u2019Kessilo a appelé hier pour son dossier.", []),
    (
        "mme_first_last",
        "Mme Awa M\u2019Kessilo est absente cette semaine.",
        [("Mme Awa M\u2019Kessilo", "PERSON", 0, 17, "spacy")],
    ),
    (
        "letter",
        "Bonjour,\n\nJe vous écris au sujet du dossier de M\u2019Kessilo.\nM\u2019Kessilo a signé le contrat le 12 mai.\n\nCordialement,\nLa direction",
        [
            ("M\u2019Kessilo", "LOCATION", 47, 56, "spacy"),
            ("M\u2019Kessilo", "LOCATION", 58, 67, "spacy"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Maître-Valorge signe.",
        [("Maître-Valorge", "PERSON", 10, 24, "regex")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Maître-Valorge le 3 mars 2025.",
        [
            ("à Claire Maître", "LOCATION", 26, 41, "regex"),
            ("Claire Maître", "PERSON", 28, 41, "spacy"),
            ("Maître-Valorge", "PERSON", 35, 49, "regex"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Dr-Ostrane signe.",
        [("Dr-Ostrane", "PERSON", 10, 20, "regex")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Dr-Ostrane le 3 mars 2025.",
        [
            ("à Claire Dr", "LOCATION", 26, 37, "regex"),
            ("Claire Dr", "PERSON", 28, 37, "spacy"),
            ("Dr-Ostrane", "PERSON", 35, 45, "regex"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Mme-Corvaline signe.",
        [("Mme-Corvaline", "PERSON", 10, 23, "spacy")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Mme-Corvaline le 3 mars 2025.",
        [
            ("à Claire Mme", "LOCATION", 26, 38, "regex"),
            ("Claire Mme-Corvaline", "PERSON", 28, 48, "spacy"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Me'Ludor signe.",
        [("Me'Ludor", "PERSON", 10, 18, "spacy")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Me'Ludor le 3 mars 2025.",
        [
            ("à Claire Me", "LOCATION", 26, 37, "regex"),
            ("Claire", "PERSON", 28, 34, "spacy"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Pr-Halvane signe.",
        [("Pr-Halvane", "PERSON", 10, 20, "regex")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Pr-Halvane le 3 mars 2025.",
        [
            ("à Claire Pr", "LOCATION", 26, 37, "regex"),
            ("Claire Pr", "PERSON", 28, 37, "spacy"),
            ("Pr-Halvane", "PERSON", 35, 45, "regex"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Mlle-Sorbin signe.",
        [("Mlle-Sorbin", "PERSON", 10, 21, "regex")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Mlle-Sorbin le 3 mars 2025.",
        [
            ("à Claire Mlle", "LOCATION", 26, 39, "regex"),
            ("Claire Mlle", "PERSON", 28, 39, "spacy"),
            ("Mlle-Sorbin", "PERSON", 35, 46, "regex"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Me-Ludor signe.",
        [("Me-Ludor", "PERSON", 10, 18, "regex")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Me-Ludor le 3 mars 2025.",
        [
            ("à Claire Me", "LOCATION", 26, 37, "regex"),
            ("Claire Me", "PERSON", 28, 37, "spacy"),
            ("Me-Ludor", "PERSON", 35, 43, "regex"),
        ],
    ),
    (
        "alone_contact",
        "Contact : Prof-Halvane signe.",
        [("Prof-Halvane", "PERSON", 10, 22, "regex")],
    ),
    (
        "first_last",
        "Le dossier a été transmis à Claire Prof-Halvane le 3 mars 2025.",
        [
            ("à Claire Prof", "LOCATION", 26, 39, "regex"),
            ("Claire Prof", "PERSON", 28, 39, "spacy"),
            ("Prof-Halvane", "PERSON", 35, 47, "regex"),
        ],
    ),
    ("control_n", "Contact : N'Bavéla signe.", [("Bavéla", "ORG", 12, 18, "spacy")]),
    (
        "control_m_dot",
        "Contact : M. Vaupré signe.",
        [("M. Vaupré", "PERSON", 10, 19, "regex")],
    ),
    (
        "initials",
        "Le dossier a été transmis à M.-C. Vaupré le 3 mars 2025.",
        [("M.-C. Vaupré", "PERSON", 28, 40, "spacy")],
    ),
    ("initials_nodot", "Le dossier a été transmis à M-C Vaupré le 3 mars 2025.", []),
]


@pytest.fixture(scope="module")
def detector_processor(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[DocumentProcessor]:
    """One processor with the real detector for the class (one model load),
    its home folder and current folder in its own temporary folder."""
    folder = tmp_path_factory.mktemp("detection")
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("HOME", str(folder))
        monkeypatch.setenv("USERPROFILE", str(folder))
        monkeypatch.chdir(folder)
        db = folder / "mappings.db"
        init_database(str(db), PASSPHRASE)
        yield DocumentProcessor(db_path=str(db), passphrase=PASSPHRASE)


@pytest.mark.spacy
class TestDetection:
    """D-: QA's sentences give the same entities as on the base."""

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            pytest.param(text, expected, id=f"D{i:02d}-{label}")
            for i, (label, text, expected) in enumerate(DETECTION)
        ],
    )
    def test_detection(
        self,
        text: str,
        expected: list[tuple[str, str, int, int, str]],
        detector_processor: DocumentProcessor,
    ) -> None:
        found = [
            (e.text, e.entity_type, e.start_pos, e.end_pos, e.source)
            for e in detector_processor._detect_and_filter_entities(text)
        ]
        assert found == expected
