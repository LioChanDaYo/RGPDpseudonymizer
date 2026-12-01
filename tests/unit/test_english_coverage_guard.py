"""Story 16.2: the guard that every text the desktop app asks to translate
has an English translation (G3a, G3b, G4; controls G5, G6, K7, K8).

Written by the BMAD dev agent (Claude), tests first. No Qt, no spaCy, no
database and no product text: every pair is read at run time from the code,
the shortcut registry and the two ``.ts`` files.

* The pairs: every ``tr()`` call under ``gdpr_pseudonymizer/gui/`` (its
  context is the enclosing class) and every
  ``QCoreApplication.translate(<literal context>, ...)`` call, read with
  ``ast``. A string literal gives (context, its run-time value); any other
  argument must be one of ``VARIABLE_CALLS``, which says which registry
  values it receives. The registry is loaded from this checkout's
  ``gui/accessibility/shortcuts.py`` by path, without importing the package.
* G3a: every pair is a finished, non-empty ``en.ts`` message of its context.
* G3b: every non-literal argument is a known variable call, no known
  variable call is stale, and no ``tr()`` stands outside a class.
* G4: ``fr.ts`` holds exactly the keys of ``en.ts``, all ``unfinished``.
* G5: an English equal to its French source only where allowed: a registry
  group key or group title in the two shortcut contexts, a source with no
  letter, or an ``IDENTITY`` entry (context and sha256, never the text).
* G6: the same ``%N`` and ``{name}`` fields in source and translation.
* K7: no class of ``gui/`` that holds a ``tr()`` call is the base of another
  class of ``gui/`` (``self.tr`` and the extraction then agree on the
  context).
* K8: the call reader itself, on invented code snippets.

``GROUP_TITLES`` (the title shown for each shortcut group) is read with
``getattr(..., None)``: where it is missing, the group titles are reported
as unresolved and never indexed. Assertion messages name ``file:line
[context]`` or ``registry [context] ...``, never a text. Every file is
located from this test file's own checkout. Preconditions fail with
``pytest.fail("PRE: ...")``, never with an ``assert``; the first ``assert``
after them is the expected failure on the unfixed code (``# expected
failure``).
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[2]
GUI_DIR = ROOT / "gdpr_pseudonymizer" / "gui"
I18N_DIR = GUI_DIR / "i18n"
SHORTCUTS_PY = GUI_DIR / "accessibility" / "shortcuts.py"

# The two contexts that show the shortcut registry.
SHORTCUT_CONTEXTS = ("ShortcutsHelpDialog", "SettingsScreen")

# (file under gui/, context, the argument's source code) -> the registry
# values that call receives: "titles" (GROUP_TITLES's title of every group
# key of get_all_shortcuts()), "actions" (every action of every group) or
# "navigation" (NAVIGATION_MODE_DESCRIPTION).
VARIABLE_CALLS: dict[tuple[str, str, str], str] = {
    (
        "dialogs/shortcuts_help.py",
        "ShortcutsHelpDialog",
        "GROUP_TITLES[screen_name]",
    ): "titles",
    (
        "dialogs/shortcuts_help.py",
        "ShortcutsHelpDialog",
        "NAVIGATION_MODE_DESCRIPTION",
    ): "navigation",
    ("dialogs/shortcuts_help.py", "ShortcutsHelpDialog", "shortcut.action"): "actions",
    ("screens/settings.py", "SettingsScreen", "GROUP_TITLES[group_name]"): "titles",
    ("screens/settings.py", "SettingsScreen", "shortcut.action"): "actions",
    ("screens/settings.py", "SettingsScreen", "GROUP_TITLES[name]"): "titles",
    ("screens/settings.py", "SettingsScreen", "action"): "actions",
}

# (context, sha256 of the source) of the en.ts messages whose English is
# their French on purpose (Story 16.2, Dev Notes "The guard", G5's table).
IDENTITY: frozenset[tuple[str, str]] = frozenset(
    {
        # I1
        (
            "BatchScreen",
            "b4e929d8bcfe04189801a8ed61496d177d9e30d1b2826f4c9c4d00b3e705fa8b",
        ),
        # I2
        (
            "BatchScreen",
            "2f343666aaa88c44430b12e6ab8a29591a069de76541125e83ff1b5acc367bf2",
        ),
        # I3
        (
            "BatchScreen",
            "b2c64b736dba036fd09cb33fec7d128cece679753bf2cc9f4878d864a137fa42",
        ),
        # I4
        (
            "DatabaseScreen",
            "baaddf70fb5d432b8bd948ef91d6f910124a6d138edae4d5f000c4610ddc8eae",
        ),
        # I5
        (
            "HomeScreen",
            "a22fb3ad4b5871f2fcd16e9339236ebadb67885b5f045a36dbf7d2b43fd2f921",
        ),
        # I6
        (
            "ShortcutsHelpDialog",
            "64cff1319d2fd2cbb7a1e84ccecf22c1cc07b24435cdb522f8c0aa525d6002a6",
        ),
        # I7
        (
            "StepIndicator",
            "68e1ca575295bb5604fea711b5d2eff44006ce4bd985481083a76b71fce0daef",
        ),
    }
)

PLACEHOLDER = re.compile(r"%\d+|\{[A-Za-z_][A-Za-z0-9_]*\}")


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# The call reader
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Call:
    """One tr() or translate() call."""

    file: str  # path under gdpr_pseudonymizer/gui/
    line: int
    kind: str  # "tr" or "translate"
    context: str  # enclosing class (tr) or the literal context (translate)
    in_class: bool
    source: str | None  # run-time value of a string literal, else None
    segment: str  # the argument's source code


class _CallReader(ast.NodeVisitor):
    def __init__(self, file: str, text: str) -> None:
        self.file = file
        self.text = text
        self.classes: list[str] = []
        self.calls: list[Call] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        self.classes.append(node.name)
        self.generic_visit(node)
        self.classes.pop()

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        func = node.func
        kind = ""
        context = ""
        arg: ast.expr | None = None
        if isinstance(func, ast.Attribute) and func.attr == "tr" and node.args:
            kind = "tr"
            context = self.classes[-1] if self.classes else "<module>"
            arg = node.args[0]
        elif (
            isinstance(func, ast.Attribute)
            and func.attr == "translate"
            and len(node.args) >= 2
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            kind = "translate"
            context = node.args[0].value
            arg = node.args[1]
        if arg is not None:
            literal = isinstance(arg, ast.Constant) and isinstance(arg.value, str)
            self.calls.append(
                Call(
                    file=self.file,
                    line=arg.lineno,
                    kind=kind,
                    context=context,
                    in_class=bool(self.classes),
                    source=arg.value if literal else None,
                    segment=ast.get_source_segment(self.text, arg) or "",
                )
            )
        self.generic_visit(node)


def read_calls(text: str, file: str = "<snippet>") -> list[Call]:
    """Every tr()/translate() call of *text*, literal or not."""
    reader = _CallReader(file, text)
    reader.visit(ast.parse(text))
    return reader.calls


def gui_calls() -> list[Call]:
    """Every tr()/translate() call under this checkout's gdpr_pseudonymizer/gui/."""
    files = sorted(GUI_DIR.rglob("*.py"))
    if not files:
        pytest.fail(f"PRE: no .py file under {GUI_DIR}")
    calls: list[Call] = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        calls.extend(read_calls(text, path.relative_to(GUI_DIR).as_posix()))
    n_literals = sum(1 for call in calls if call.source is not None)
    if n_literals < 400:
        pytest.fail(f"PRE: only {n_literals} literal tr() sources found under gui/")
    return calls


# ---------------------------------------------------------------------------
# The shortcut registry, loaded by path (no Qt, no package import)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Registry:
    keys: list[str]  # every group key of get_all_shortcuts(), empty or not
    actions: list[str]  # every action of every group, each once
    navigation: str  # NAVIGATION_MODE_DESCRIPTION
    titles: dict[str, str] | None  # GROUP_TITLES, None where it is missing


def load_registry() -> Registry:
    if not SHORTCUTS_PY.is_file():
        pytest.fail(f"PRE: {SHORTCUTS_PY} not found")
    name = "_story_16_2_shortcut_registry"
    spec = importlib.util.spec_from_file_location(name, SHORTCUTS_PY)
    if spec is None or spec.loader is None:
        pytest.fail(f"PRE: {SHORTCUTS_PY} cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # the dataclass looks its module up here
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(name, None)
    groups = module.get_all_shortcuts()
    keys = list(groups)
    actions: list[str] = []
    for shortcuts in groups.values():
        for shortcut in shortcuts:
            if shortcut.action not in actions:
                actions.append(shortcut.action)
    if not keys or not actions:
        pytest.fail("PRE: the shortcut registry holds no group or no action")
    titles = getattr(module, "GROUP_TITLES", None)
    return Registry(
        keys=keys,
        actions=actions,
        navigation=module.NAVIGATION_MODE_DESCRIPTION,
        titles=titles if isinstance(titles, dict) else None,
    )


def resolve(kind: str, registry: Registry) -> tuple[list[tuple[str, str]], list[str]]:
    """((label, value) of each value a variable call receives, the unresolved)."""
    if kind == "actions":
        return [(f"action #{i}", a) for i, a in enumerate(registry.actions, 1)], []
    if kind == "navigation":
        return [("navigation description", registry.navigation)], []
    if registry.titles is None:
        return [], ["group titles unresolved: GROUP_TITLES is missing"]
    values: list[tuple[str, str]] = []
    unresolved: list[str] = []
    for key in registry.keys:
        title = registry.titles.get(key)
        if isinstance(title, str):
            values.append((f"title of group {key}", title))
        else:
            unresolved.append(f"group {key} unresolved: no GROUP_TITLES entry")
    return values, unresolved


@dataclass(frozen=True)
class Pair:
    context: str
    source: str
    where: str  # "file:line [context]" or "registry [context] <label>"


def code_pairs(calls: list[Call], registry: Registry) -> tuple[list[Pair], list[str]]:
    """Every (context, source) pair the code asks for, and what is unresolved.

    A non-literal argument outside VARIABLE_CALLS gives no pair (G3b names it).
    """
    pairs: list[Pair] = []
    unresolved: list[str] = []
    for call in calls:
        if call.source is not None:
            where = f"{call.file}:{call.line} [{call.context}]"
            pairs.append(Pair(call.context, call.source, where))
            continue
        kind = VARIABLE_CALLS.get((call.file, call.context, call.segment))
        if kind is None:
            continue
        values, missing = resolve(kind, registry)
        for label, value in values:
            where = f"registry [{call.context}] {label}"
            pairs.append(Pair(call.context, value, where))
        unresolved.extend(
            f"{call.file}:{call.line} [{call.context}] {m}" for m in missing
        )
    if registry.titles is None and not unresolved:
        # No call reads GROUP_TITLES either: the titles shown are still unknown.
        unresolved.append("registry: group titles unresolved, GROUP_TITLES is missing")
    return pairs, unresolved


# ---------------------------------------------------------------------------
# The .ts files
# ---------------------------------------------------------------------------


def load_ts(lang: str) -> dict[tuple[str, str], tuple[str, str | None]]:
    """(context, source) -> (translation text, its type attribute or None)."""
    path = I18N_DIR / f"{lang}.ts"
    if not path.is_file():
        pytest.fail(f"PRE: {path} not found")
    try:
        root = ElementTree.parse(path).getroot()
    except ElementTree.ParseError as exc:
        pytest.fail(f"PRE: {path} does not parse: {exc}")
    messages: dict[tuple[str, str], tuple[str, str | None]] = {}
    for context in root.findall("context"):
        name = context.findtext("name") or ""
        for message in context.findall("message"):
            source = message.findtext("source") or ""
            translation = message.find("translation")
            if translation is None:
                messages[(name, source)] = ("", "missing")
            else:
                messages[(name, source)] = (
                    translation.text or "",
                    translation.get("type"),
                )
    if len(messages) < 300:
        pytest.fail(f"PRE: only {len(messages)} messages in {lang}.ts")
    return messages


def is_finished(entry: tuple[str, str | None]) -> bool:
    text, kind = entry
    return kind is None and bool(text)


# ---------------------------------------------------------------------------
# G3: every pair has English in en.ts
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_g3a_every_pair_has_a_finished_english() -> None:
    pairs, unresolved = code_pairs(gui_calls(), load_registry())
    en = load_ts("en")
    offenders = sorted(
        {
            pair.where
            for pair in pairs
            if not is_finished(en.get((pair.context, pair.source), ("", "missing")))
        }
    )
    # expected failure
    assert not offenders and not unresolved, (
        f"{len(offenders)} pair(s) asked by the code with no finished, "
        f"non-empty en.ts translation in their context, and {len(unresolved)} "
        "unresolved variable value(s):\n" + "\n".join(offenders + unresolved)
    )


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_g3b_every_variable_call_is_known() -> None:
    calls = gui_calls()
    seen: set[tuple[str, str, str]] = set()
    unknown: list[str] = []
    outside: list[str] = []
    for call in calls:
        if call.kind == "tr" and not call.in_class:
            outside.append(f"{call.file}:{call.line}")
        if call.source is not None:
            continue
        key = (call.file, call.context, call.segment)
        if key in VARIABLE_CALLS:
            seen.add(key)
        else:
            unknown.append(f"{call.file}:{call.line} [{call.context}] {call.segment}")
    stale = sorted(
        f"{f} [{c}] {s}" for (f, c, s) in VARIABLE_CALLS if (f, c, s) not in seen
    )
    # expected failure
    assert not unknown and not stale and not outside, (
        f"{len(unknown)} non-literal tr()/translate() argument(s) not in "
        f"VARIABLE_CALLS: {unknown}\n{len(stale)} VARIABLE_CALLS entr(y/ies) "
        f"matching no call: {stale}\n{len(outside)} tr() call(s) outside a "
        f"class: {outside}"
    )


# ---------------------------------------------------------------------------
# G4: fr.ts follows en.ts
# ---------------------------------------------------------------------------


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Story 16.2 tests first: a text has no English",
)
def test_g4_fr_ts_holds_the_keys_of_en_ts_unfinished() -> None:
    en = load_ts("en")
    fr = load_ts("fr")
    only_en = Counter(context for (context, _) in en.keys() - fr.keys())
    only_fr = Counter(context for (context, _) in fr.keys() - en.keys())
    finished_fr = Counter(
        context for (context, _), (_, kind) in fr.items() if kind != "unfinished"
    )
    # expected failure
    assert not only_en and not only_fr and not finished_fr, (
        f"keys of en.ts missing from fr.ts, by context: {dict(only_en)}; "
        f"keys of fr.ts missing from en.ts: {dict(only_fr)}; "
        f"fr.ts translations not unfinished: {dict(finished_fr)}"
    )


# ---------------------------------------------------------------------------
# G5: no French left as its own English
# ---------------------------------------------------------------------------


def test_g5_english_equal_to_its_french_only_where_allowed() -> None:
    en = load_ts("en")
    registry = load_registry()
    registry_names = set(registry.keys) | set((registry.titles or {}).values())
    seen: set[tuple[str, str]] = set()
    offenders: list[str] = []
    for (context, source), (text, kind) in sorted(en.items()):
        if kind is not None or text != source:
            continue
        if context in SHORTCUT_CONTEXTS and source in registry_names:
            continue
        if not any(ch.isalpha() for ch in source):
            continue
        entry = (context, sha256(source))
        if entry in IDENTITY:
            seen.add(entry)
            continue
        offenders.append(f"[{context}] sha256 {entry[1][:12]}")
    stale = sorted(f"[{c}] sha256 {h[:12]}" for (c, h) in IDENTITY - seen)
    assert not offenders and not stale, (
        f"{len(offenders)} en.ts translation(s) equal to their French source "
        f"and not allowed: {offenders}; IDENTITY entries matching no message: "
        f"{stale}"
    )


# ---------------------------------------------------------------------------
# G6: the same placeholders in source and translation
# ---------------------------------------------------------------------------


def test_g6_same_placeholders_in_source_and_translation() -> None:
    en = load_ts("en")
    offenders = [
        f"[{context}] sha256 {sha256(source)[:12]}"
        for (context, source), entry in sorted(en.items())
        if is_finished(entry)
        and sorted(PLACEHOLDER.findall(source)) != sorted(PLACEHOLDER.findall(entry[0]))
    ]
    assert not offenders, (
        f"{len(offenders)} en.ts message(s) whose %N or {{name}} fields "
        f"differ between source and translation: {offenders}"
    )


# ---------------------------------------------------------------------------
# K7: the class names are the run-time contexts
# ---------------------------------------------------------------------------


def test_k7_no_class_holding_tr_is_subclassed_in_gui() -> None:
    tr_classes = {call.context for call in gui_calls() if call.kind == "tr"}
    subclasses: dict[str, list[str]] = {}
    for path in sorted(GUI_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            for base in node.bases:
                if isinstance(base, ast.Name):
                    base_name = base.id
                elif isinstance(base, ast.Attribute):
                    base_name = base.attr
                else:
                    continue
                where = f"{path.relative_to(GUI_DIR).as_posix()}:{node.lineno}"
                subclasses.setdefault(base_name, []).append(f"{node.name} ({where})")
    offenders = sorted(
        f"{cls} is the base of {sub}"
        for cls in tr_classes
        for sub in subclasses.get(cls, [])
    )
    assert not offenders, offenders


# ---------------------------------------------------------------------------
# K8: the call reader itself (invented code snippets, not product text)
# ---------------------------------------------------------------------------

VARIABLE_SNIPPETS: list[tuple[str, str | None]] = [
    ("self.tr(x)", None),
    ('self.tr(f"a{x}")', None),
    ('self.tr("a" + x)', None),
    ("self.tr(T[x])", None),
    ('QCoreApplication.translate("C", x)', None),
]
LITERAL_SNIPPETS: list[tuple[str, str | None]] = [
    ('self.tr("a" "b")', "ab"),
    ('self.tr("a")', "a"),
]


def _in_a_class(snippet: str) -> str:
    return f"class C:\n    def f(self):\n        {snippet}\n"


@pytest.mark.parametrize("kind", ["variable", "literal"])
def test_k8_call_reader(kind: str) -> None:
    cases = VARIABLE_SNIPPETS if kind == "variable" else LITERAL_SNIPPETS
    read: list[tuple[str, bool, str | None]] = []
    for snippet, _ in cases:
        calls = read_calls(_in_a_class(snippet))
        if len(calls) != 1:
            pytest.fail(f"PRE: {snippet!r} is not read as one call")
        read.append((calls[0].context, calls[0].in_class, calls[0].source))
    expected = [("C", True, value) for _, value in cases]
    assert read == expected, list(zip([s for s, _ in cases], read))
