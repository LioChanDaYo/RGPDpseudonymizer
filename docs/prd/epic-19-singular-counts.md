# Epic 19: Counts of 1 Use the Singular - Brownfield Enhancement

**Epic Goal:** Every text of the desktop app and of the command line that writes a count next to a word reads right for a count of 1, in French and in English. Today, among others, the results screen reads « 1 Personnes » and "1 Persons", the detection message « Nous avons trouvé 1 noms de personnes », and the CLI "Exported 1 operations". A count of 0 or of 2 or more reads exactly as today.

**Target Release:** the next release (none is planned). No tag and no PyPI release without Lionel's explicit go.
**Predecessor:** Epic 16 (Story 16.2, merged on main as PR #142, `e2c6838`; Done on main `ce4390e`). Epics 12, 13, 14, 15, 17 and 18 also target the next release.
**Successor:** none planned. Epics 8 (v2.4) and 9 (v3.0) are unchanged.

**Why a new epic (PM, 2026-12-02):** QA found it while reviewing Story 16.2 and recorded it outside that story's scope: `TXT-162-01` in `docs/qa/gates/16.2-texts-with-no-english.yml` l.21-24 and l.82, and in `docs/stories/16.2.texts-with-no-english.story.md` l.929. Story 16.2 gave English to texts that had none; it did not change how a count is written. The PM then read the whole package for the same fault and found it at about 30 places (lists below).

---

## Scope Rule

Two stories:

- **Story 19.1, the desktop app (French and English):** the 16 texts of list D below: 13 with a count (D1 to D13) and 3 database-screen sentences in the plural that concern a number of items without showing it (D14 to D16).
- **Story 19.2, the command line (English only):** the 19 places of list C below.

Nothing else. Out of scope: any other wording; the screen-reader texts; detection, pseudonyms, the database, the audit log and the written files.

Lionel's decisions, by content:

- **2026-12-01, the results screen.** The question asked: "Should the results screen use the singular for a count of 1 (« 1 Personne », « 1 Lieu », « 1 Organisation »)?" The context he was given: today « 1 Personnes », « 1 Lieux », « 1 Organisations » (`results.py:188-196`); English "1 Person", "1 Location", "1 Organization"; 0 and 2 or more unchanged; a small story after 16.2. His answer: "yes". The three French singulars « Personne », « Lieu », « Organisation » are approved word for word.
- **2026-12-03, the scope.** The question asked: should Story 19.1 fix every desktop text with a count of 1, with a second small story for the command-line messages? The context he was given: the table of this epic (the results screen's 3 counts, already approved; its line « %1 nouvelles | %2 réutilisées »; the detection message « Nous avons trouvé %1 noms de personnes… »; about 10 desktop texts on the review, database and batch screens; about 15 English command-line messages); each new French singular comes to him word for word, about 15 to 20 phrases grouped by screen. The two narrower scopes offered were the results screen with the detection message only, and the 3 counts only. **He chose the wide scope: every desktop text in Story 19.1, the command line in Story 19.2.**
- **2026-12-03, three database-screen sentences.** The question asked: "Should these three database-screen sentences also switch to the singular when only one item is concerned, in Story 19.1?" The context he was given: the delete dialog's « Les correspondances suivantes seront supprimées… » (`database.py:946-950`), the replace dialog's « Ces pseudonymes … vont être modifiés : » (`:819-822`) and « Ces correspondances partagent … » (`:836-839`); recommended: add them to 19.1's database group. His answer: "yes". **They are D14 to D16 of Story 19.1, under the same gate.**

(All three answers are in the orchestrator's decision log, word for word.)

What it means:

- **The rule, for every text of both stories: a count equal to 1 takes the singular; every other count, 0 included, keeps today's text character for character.** French grammar puts 0 in the singular too; Lionel's decision of 2026-12-01 keeps « 0 Personnes », and the same rule applies everywhere for one behaviour across the app. The code tests `== 1`; a `< 2` test would change today's « 0 » texts.
- The English is new text where it changes; the PO checks it, not Lionel, as in Story 16.2.

### Gate: the French singulars (Story 19.1)

Every new French form is new product text, and Lionel approves each one word for word before it goes into the code. **Neither this epic, nor the PM, nor the dev writes them.**

- The SM proposes the French forms, grouped by screen: results (D2), detection (D3), review (D4 to D7), database (D8 to D10, D14 to D16), batch (D11 to D13). The three results labels (D1) are already approved and are not asked again.
- Each group goes to Lionel **one group at a time**. For each text he sees:
  - where it appears (screen and moment, with `file:line`);
  - an example as it reads today with a count of 1;
  - the proposed French for a count of 1;
  - the English for a count of 1.
- His answers are recorded in the story word for word. A form he refuses or changes is used only as he wrote it.
- The dev starts the fix only after every group is answered. If the SM finds that the change alters a French text for a count other than 1 (for example to split a text that holds several counts), that change goes to Lionel in the same group, word for word.

---

## Existing System Context

PM checked on origin/main `e2c6838`, 2026-12-02; `ce4390e` (2026-12-03) changes only docs, so every line below holds. Probes: `C:\Users\devea\Documents\GitHub\rgpd-analysis\r191\pm\` (`pm191.bat`, `numerus191.py`; logs in `logs\`), run with the venv's `python.exe -I -B` from `scratch\`, offscreen Qt, no import of the package. The lists were read in the code of `gdpr_pseudonymizer/` (`cli/`, `gui/`, `validation/`, `core/`, `data/`, `nlp/`, `pseudonym/`, `utils/`); the command line's messages are English only (its gettext layer `cli/i18n.py` translates help texts only). The app was not run for the lists.

**The results screen.**

- `gui/screens/results.py:186-197` (`show_results`) writes each label as `f'{person_count} {self.tr("Personnes")}'`, and the same with « Lieux » and « Organisations ».
- `results.py:131-145` (`retranslateUi`) writes the same three labels with a fixed « 0 ». It runs when the screen is built and on every language change. With the rule above, its text does not change.
- `results.py:337-342` (`_create_type_label`) holds no noun. The labels have no screen-reader name of their own.

**The i18n design (Stories 11.5, 16.1, 16.2).**

- French is the source language: `gui/i18n/translator.py:62-65` installs no translator for « fr ». `fr.ts` holds 507 entries, all `unfinished`, and `fr.qm` is empty (16 bytes). Every story since 11.5 rebuilt `fr.qm` byte-identical and did not stage it.
- Translations are looked up by context: « Personne », « Lieu », « Organisation » exist in `en.ts` only under `EntityEditor` (l.979-996) and `EntityPanel` (l.1143-), so each screen needs its own new entries.
- `en.ts` entries are inserted by script (`pyside6-lupdate` is never run); `en.qm` is built with Story 16.1's procedure (`qm_build.bat`, the three file filters left out) and checked with `qm_compare.py`.
- The guards: Story 16.1's (no `\u` escape in `tr()` literals, no broken run in the `.ts` files) and Story 16.2's (`tests/unit/test_english_coverage_guard.py`, `tests/unit/gui/test_english_coverage.py`: every literal `self.tr` source, by context, has a finished `en.ts` key that `en.qm` gives back). They pin no message count. A new key with no entry fails them.
- The project already writes a singular by choosing between two keys: `gui/screens/batch.py:1197-1212` and `gui/screens/validation.py:1212-1225` (Story 11.5) with `if count == 1:`; the CLI in `cli/formatters.py:291-303`, `cli/commands/replace_pseudonym.py:164-167`, `cli/commands/delete_mapping.py:211-218` and `core/saved_own_words.py:544-547`.

**The method: an explicit choice between two keys,** for example `self.tr("Personne") if n == 1 else self.tr("Personnes")`; each key stays a literal `self.tr("…")` call so the guards and the `.ts` scripts see it. Why, measured by the PM (`logs\numerus191.log`):

- Qt's plural forms (`tr()` with `n`, `numerus` entries) do nothing for French as the app runs today. With no translator installed, `translate("ResultsScreen", "%n Personnes", n)` gives `['0 Personnes', '1 Personnes', '2 Personnes']` for n = 0, 1, 2 (probe A). French would need a French translator, a change to `translator.py`, finished numerus entries in `fr.ts`, and a `fr.qm` that is no longer empty.
- Qt's French plural rule puts 0 in the singular. A French translator with numerus entries, built by `pyside6-lrelease` from a scratch `.ts`, gives `['0 Personne', '1 Personne', '2 Personnes']`, `['0 Lieu', '1 Lieu', '2 Lieux']`, `['0 Organisation', '1 Organisation', '2 Organisations']` (probe B). That changes the « 0 » texts, which Lionel kept. English gives `['0 Persons', '1 Person', '2 Persons']` (probe C).
- The explicit choice needs no French translator, leaves `fr.qm` unchanged, keeps today's keys for counts other than 1, and follows Story 11.5's pattern.
- **Texts with several counts** (D2, D3, D6, D7, D9) cannot have one key per combination of counts. The SM chooses how (for example one key per count, joined in the text) and shows, with a test, that for every count other than 1 the French and the English read character for character as today; any French change for those counts goes to Lionel (Gate).
- The command line (Story 19.2) has no translation layer for these messages; the same `== 1` choice between two English strings, as in `cli/formatters.py:291-303`.

### List D: desktop texts that read wrong for a count of 1 (Story 19.1)

| # | Place | Today (French) | English for a count of 1 |
|---|---|---|---|
| D1 | `gui/screens/results.py:186-197` | « %n Personnes », « %n Lieux », « %n Organisations » | wrong ("1 Persons"…); **French approved** |
| D2 | `gui/screens/results.py:199-206` | « %1 nouvelles \| %2 réutilisées \| %3s » | "%1 new \| %2 reused" reads right |
| D3 | `gui/screens/processing.py:327-337` | « Nous avons trouvé %1 noms de personnes, %2 lieux et %3 organisations dans votre document. » | uses "(s)" ("person name(s)") |
| D4 | `gui/screens/validation.py:684` | « %1 entités acceptées » (toast) | wrong |
| D5 | `gui/screens/validation.py:690` | « %1 entités rejetées » (toast) | wrong |
| D6 | `gui/screens/validation.py:742-753` | « %1/%2 entités traitées \| %3 acceptées, %4 rejetées, %5 modifiées » | wrong when the total is 1 |
| D7 | `gui/screens/validation.py:1099-1110` | « Vous avez accepté %1 entités, rejeté %2, ajouté %3 manuellement et modifié %4 pseudonymes. » | wrong |
| D8 | `gui/screens/database.py:552-558` | « Créée le %1 — %2 entités — Dernière opération : %3 » | wrong |
| D9 | `gui/screens/database.py:720-727` | « %1 correspondances — %2 sélectionnées » | wrong when the total is 1 |
| D10 | `gui/screens/database.py:944` | « Supprimer %1 correspondances ? » | wrong |
| D11 | `gui/screens/batch.py:865` | « ~%1 secondes » (time left) | wrong |
| D12 | `gui/screens/batch.py:867` | « ~%1 minutes » (time left) | wrong |
| D13 | `gui/screens/batch.py:1329-1335` | « %1: %2 \| %3 entités \| %4s » (one line per document) | wrong |
| D14 | `gui/screens/database.py:946-950` (delete dialog, under D10's title) | « Les correspondances suivantes seront supprimées de façon irréversible (Article 17 RGPD) : » | "The following mappings will be permanently deleted (GDPR Article 17):" wrong |
| D15 | `gui/screens/database.py:819-822` (replace dialog) | « Ces pseudonymes contiennent un mot du nom qu'ils remplacent et vont être modifiés : » | "These pseudonyms contain a word of the name they replace and will be changed:" wrong |
| D16 | `gui/screens/database.py:836-839` (replace dialog, only when there are such rows) | « Ces correspondances partagent leur prénom ou leur nom de famille avec les précédentes et changeront aussi, pour qu'un même nom garde un seul pseudonyme : » | "These mappings share their first or last name with the ones above and will change too, so that one name keeps one pseudonym:" wrong |

The English column says how the English reads today; where it reads right, the SM says whether it changes (the PO checks).

**D14 to D16 show no count. The rule for them: when the number of items the sentence concerns is exactly 1, the sentence uses the singular; otherwise it reads as today.** That number comes from the list the dialog shows under the sentence. It is the whole list, even when `_confirm_lines` (`database.py:775`) shows only its first 10 lines (`_CONFIRM_LIST_LINES`, `:63`) and « … et %1 autre(s) »:

- **D14:** `count = len(selected_entities)` (`database.py:939`). It holds the selected rows (`:934`), one line each (`:935-938`), and is the same count as D10's title.
- **D15:** `len(plan.leaking)`. The lines are built from `plan.leaking` (`database.py:808-817`), which holds one row per mapping (`core/saved_own_words.py:285`, keyed by `entity_id`).
- **D16:** `len(plan.others)`. The lines are built from `plan.others` (`database.py:825-833`, `core/saved_own_words.py:286`). The sentence is shown only when that list is not empty (`database.py:825`).
- **The two counts of the replace dialog differ from its title**, « Remplacer %1 pseudonyme(s) ? », whose count is `len(plan.changed_ids)` (`:851`, `saved_own_words.py:115`: D15's rows plus D16's).
- **D16 also refers back to D15.** « les précédentes » / "the ones above" stand for D15's rows. The SM shows Lionel the case where D15 holds one row and D16 holds two or more, and asks him about it in the same group.

No desktop text reads wrong only in a rare case: the two rare cases found are in the command line (C18, only through its function; C19).

### List C: command-line messages that read wrong for a count of 1 (Story 19.2, English only)

| # | Place | Today, for a count of 1 |
|---|---|---|
| C1 | `cli/commands/export.py:202` | "Exported 1 operations" |
| C2 | `cli/commands/list_mappings.py:164` | "Exported 1 mappings" |
| C3 | `cli/commands/list_mappings.py:232` | "(1 results)" |
| C4 | `cli/commands/list_entities.py:188` | "(1 results)" |
| C5 | `cli/commands/import_mappings.py:142` | "Found 1 entities in source" |
| C6 | `cli/commands/import_mappings.py:157` | "Importing 1 entities..." |
| C7 | `cli/commands/validate_mappings.py:200` | "(1 mappings)" |
| C8 | `cli/commands/validate_mappings.py:321` | "(1 mappings)" |
| C9 | `validation/ui.py:197` | "~1 minutes" (10 to 19 names to review) |
| C10 | `validation/ui.py:443` | "Reviewed 1 unique entities" |
| C11 | `validation/workflow.py:325` | "Processing 1 entities." |
| C12 | `validation/workflow.py:416-417` | "(1 occurrences, 1 unique)" |
| C13 | `validation/workflow.py:625-626` | "Accept all 1 unique PERSON entities (1 total occurrences)?" |
| C14 | `validation/workflow.py:639-640` | "Accepted all 1 PERSON entities (1 total occurrences)" |
| C15 | `validation/workflow.py:651-652` | "Reject all 1 unique … entities (1 total occurrences)?" |
| C16 | `validation/workflow.py:665-666` | "Rejected all 1 … entities (1 total occurrences)" |
| C17 | `core/document_processor.py:591-594` | "Auto-accepted 1 known entities (1 unique)", printed by `process` and `batch` |
| C18 | `cli/commands/batch.py:239` | "(1 workers)", cannot show through `gdpr-pseudo batch`: `batch_command` takes the parallel path only when `max(1, min(cpu_count(), workers, 8)) > 1` (`:479-482`), and `_process_batch_parallel` recomputes the same number (`:182-185`). Stays in scope, tested through its function |
| C19 | `cli/commands/batch.py:821` | "and 1 more errors", only with exactly 11 errors |

### Already right (no change in either story)

- The six `== 1` branches above.
- The « (s) » forms: `gui/screens/database.py:781`, `:856`, `:916`, `:977`, `gui/screens/batch.py:652`, `cli/commands/batch.py:458`, `cli/commands/process.py:224`.
- Never 1, or no plural: `gui/screens/home.py:374` and `gui/workers/database_worker.py:167` (1 day shows « Hier », « hier »); `home.py:366`, `:369` (« min », « h »); `gui/widgets/entity_panel.py:340` and `validation/ui.py:237` (the total is at least 2); `validation/ui.py:315` (only above 1); `validation/workflow.py:234-235` (100 names or more); `cli/commands/batch.py:829` (partial success needs 2 files or more); `cli/validators.py:180` (12 to 15 characters).
- Headings with the count in brackets: `gui/widgets/entity_panel.py:261` (« PERSONNES (1) »), `:278` (« Entités (%1) »).

**Technology stack:** Python 3.11-3.13, PySide6 (Qt 6.8), Typer and Rich, pytest with offscreen Qt. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12) (`docs/ci-cd.md` l.326-333).

---

## Test Strings and the Blind Check (the Story 10.3a rule, both stories)

**Recommended design: the tests read every word at run time** from the code (the literal `tr()` keys and the CLI's strings) and from `en.ts`/`en.qm`, as Story 16.2's tests do. Then no real string is written in a test, and **Lionel has no test-string approval to give.** The exact French is checked at story time instead, by a script outside the repo that compares the code with Lionel's recorded answers byte for byte (as Story 16.2's AC3 did), and QA re-runs it. The trade-off is Story 16.2's `TEST-162-01`: CI then does not catch a French word changed to another one.

If the SM writes words as literals in a test instead, each literal goes through the blind check, and the refused ones need Lionel's yes as test strings, asked before the tests-first commit. His yes to a word as app text is not a yes as a test string (Story 16.1's lesson).

PM's blind check (`pm191.bat`, `scripts\accuracy_heldout_blind_check.py --file`, one word per line; the refused words are not repeated here):

- « Personne », « Lieu », « Organisation », "Person", "Location", "Organization": `checked=6 not_in_main_corpus=4` (`logs\blind191_singular.log`);
- the six plurals: `checked=6 not_in_main_corpus=5` (`logs\blind191_plural.log`).

The other new forms do not exist yet; each story's SM re-runs the check on its final test strings and pastes the summary lines only.

---

## Stories

### Story 19.1: The Desktop App Uses the Singular for a Count of 1

**Problem** (QA of Story 16.2, `TXT-162-01`; PM, 2026-12-02, `e2c6838`): the 16 texts of list D read the plural for a count of 1 (D14 to D16: when one item is concerned), in French and, for most, in English: « 1 Personnes » and "1 Persons" on the results screen, « Nous avons trouvé 1 noms de personnes » after detection, « 1 entités acceptées » in the review, « 1 correspondances » in the database screen, « ~1 minutes » in a batch.

**Scope (the SM writes the detailed story):**

- For each text of list D, the singular when its count equals 1, by an explicit choice between literal `self.tr()` keys; every other count unchanged, character for character, in French and in English.
- The French singulars: D1's as approved; every other one only after Lionel's answer for its group (Gate).
- `en.ts`: the new messages inserted by script, the English checked by the PO; `fr.ts`: the same messages, `unfinished`; `en.qm` rebuilt with Story 16.1's procedure, `qm_compare.py` showing only the new and removed messages; `fr.qm` rebuilt byte-identical (`fc /b`), not staged.
- `retranslateUi` of each screen keeps its « 0 » texts as today.
- CHANGELOG `[Unreleased]` entry.
- Out of scope: list C; the Observations; any other wording.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix; the new tests fail on the base for every count of 1 and pass after the fix.
2. **Every count of 0, 1 and 2 that a user can reach, shown correctly, in French (no translator) and in English (the shipped `en.qm`)**, for each count of each text of list D (for D14 to D16, the number of items of its list), in the widget or dialog that shows it; for a text with several counts, each count at 1 with the others at 0 and at 2 where a user can reach them. A count a user cannot reach need not be tested at that value; the SM names each such case with the `file:line` that rules it out. D14 to D16 cannot be 0 (D14: no deletion without a selected row, `database.py:930-931`; D16: shown only when its list is not empty, `:825`); D15 is built from the ticked rows that hold a word of their own name (`core/saved_own_words.py:285`), and the SM confirms in the code that it cannot be empty. D1 reads « 1 Personne », « 1 Lieu », « 1 Organisation » and "1 Person", "1 Location", "1 Organization"; the other texts read, for a count of 1, Lionel's recorded French and the PO's English.
3. For every count other than 1, every text of list D reads as on the base, character for character, in both languages (a test).
4. **`fr.qm` unchanged:** rebuilt byte-identical, not staged. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only the screens of list D (`results.py`, `processing.py`, `validation.py`, `database.py`, `batch.py`) and `en.ts`, `fr.ts`, `en.qm`. Stories 16.1's and 16.2's guards stay green with no change to their files.
5. The story-time script shows the code's French equal, byte for byte, to Lionel's recorded answers.
6. Detection is untouched: no change under `gdpr_pseudonymizer/nlp/`, `pseudonym/` or `core/`; no accuracy run.
7. Full CI green; QA review; **Codex reviews the final head read-only, under the stopping rule written in the story.**
8. CHANGELOG `[Unreleased]` entry.
9. **Before the release, Lionel's hand check** in the desktop app, French then English, with steps the SM writes: at least one document whose results and detection message show a count of 1 next to a count of 2 or 0 (for example one person and two places), one review where he accepts a single entity, the database screen holding one mapping, and the delete dialog with one mapping selected.

### Story 19.2: The Command Line Uses the Singular for a Count of 1

**Problem** (PM, 2026-12-02, `e2c6838`): the 19 messages of list C read the plural for a count of 1 ("Exported 1 operations", "(1 results)", "Importing 1 entities..."); C18 only when its function is called with one worker, C19 only with exactly 11 errors.

**Scope (the SM writes the detailed story):**

- For each message of list C, the singular when its count equals 1, by an explicit choice between two strings, as `cli/formatters.py:291-303` does; every other count unchanged, character for character.
- English only: no French, so Lionel approves no text; the PO checks the English.
- CHANGELOG `[Unreleased]` entry.
- Out of scope: list D; the Observations; any other wording; Story 18.1's output mechanism.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix; the new tests fail on the base for every count of 1 and pass after the fix.
2. Every count of 0, 1 and 2 that a user can reach, for each message of list C (C18 and C19 through their functions, with the condition forced), read as the PO checked for 1 and as on the base, character for character, for 0 and 2. A count a user cannot reach need not be tested at that value. At 0, the command exits before the message for C2 (`list_mappings.py:152-158`), C3 (the same exit), C4 (`list_entities.py:121-127`), C6 (`import_mappings.py:154-156`), C7 and C8 (`validate_mappings.py:128-130`); C8's function also crashes on an empty list on the base (`idx` is unbound at `validate_mappings.py:355`).
3. Existing tests keep their expectations, except the asserts of the old count-of-1 text, which change to the singular in the fix commit and nowhere else. There are six, all "1 results" (C3, C4): `tests/unit/cli/commands/test_list_entities.py:121`, `:169`, `:208`; `tests/unit/cli/commands/test_list_mappings.py:190`; `tests/integration/test_erasure_workflow.py:116`, `:146`.
4. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only the files of list C. In `core/document_processor.py` only the message of C17 changes; no change under `nlp/` or `pseudonym/`; no accuracy run.
5. Full CI green; QA review; **Codex reviews the final head read-only, under the stopping rule written in the story.**
6. CHANGELOG `[Unreleased]` entry.
7. Before the release, Lionel's hand check: `gdpr-pseudo export` on a database holding one operation shows "Exported 1 operation" (the PO's final English). Story 18.1's open hand check (its AC10, steps 6-7, `docs/stories/18.1.cli-output-to-file-windows.story.md:516-517`) expects « ✓ Exported 1 operations to … »; after Story 19.2 it reads "1 operation", so both hand checks can be done in one sitting with that change in mind.

---

## Process for Every Story

- Tests first on CI: a tests-first commit and a draft PR before the fix.
- QA review.
- Codex reviews the final head read-only, under the stopping rule. Codex only reviews. Claude BMAD agents write the code.

---

## Order

- **The two stories are independent:** 19.1 touches `gui/screens/*` and the `.ts`/`.qm` files; 19.2 touches `cli/`, `validation/` and one message of `core/document_processor.py`. The only shared file is `CHANGELOG.md` `[Unreleased]`: whichever lands second puts its entry next to the other.
- **PM's recommendation: Story 19.2 first, or both at once.** 19.2 needs no French approval and can land while 19.1's French groups go to Lionel one at a time; 19.1's dev waits for those answers anyway.
- Both run after Story 16.2, merged and Done on main.
- If another story changes `en.ts` before 19.1 lands, `en.qm` is rebuilt after the rebase, never merged (Stories 11.5, 16.1 and 14.1).

---

## Release

Both stories land on main with their CHANGELOG `[Unreleased]` entries and ship with the next release, none planned. Before that release, Lionel checks them by hand (Story 19.1 Acceptance 9, Story 19.2 Acceptance 7). No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] Every count other than 1 reads as today, character for character, in French and in English, in the desktop app and in the command line.
- [ ] `fr.qm` unchanged; the French app still runs with no translator.
- [ ] No French text changes without Lionel's word-for-word answer.
- [ ] No change to detection, the database, the audit log, the written files, or the command line's exit codes and output encoding (Story 18.1).

## Risk Mitigation

- **Primary risks:**
  - A dev writes the French grammar rule (`n < 2`, or Qt's plural forms) and today's « 0 » texts change.
  - A French singular reaches the code without Lionel's answer, or differs from it.
  - Splitting a text with several counts changes its French or English for counts other than 1.
  - The new keys are missing from `en.ts` or `en.qm`, and the English app shows French.
  - `fr.qm` is rebuilt and staged with a change.
- **Mitigation:**
  - The rule `== 1` is written in both stories; Acceptance 2 and 3 pin 0, 1 and 2 in both languages.
  - The Gate; the story-time script (19.1 Acceptance 5), re-run by QA.
  - Stories 16.1's and 16.2's guards cover every literal `self.tr` source by context.
  - `fc /b` on `fr.qm` and the file lists of Acceptance 4.
- **Rollback plan:** revert a story's merge commit; nothing is stored differently, and nothing is released until Lionel's go.

## Observations (outside this epic, for Lionel to decide if he wants)

- **Language switch.** `retranslateUi` (`results.py:131-145`) writes « 0 » in the three results labels on every language change. This is already on the backlog as `TD-013` (`docs/BACKLOG.md`, Lionel 2026-12-02: "yes, backlog"); Epic 19 does not change it.

## Definition of Done

- [x] Story 19.1 merged: the 16 desktop texts read the singular for a count of 1 in French (Lionel's words) and in English, every other count unchanged; `fr.qm` unchanged; CHANGELOG `[Unreleased]` entry. Merged 2026-12-07 as PR #145, squash `3978f59` (tests first `ad6769c`: 32 xfailed, 0 XPASS on each CI leg; QA's real-path driver and `cmp191`: 0 differences in the 138 cases with no count of 1; `fr.qm` byte-identical to the base, QA's own `en.qm` rebuild byte-equal to the committed one; the entry under `### Fixed`, after Story 19.2's)
- [x] Story 19.2 merged: the 19 command-line messages read the singular for a count of 1, every other count unchanged; CHANGELOG `[Unreleased]` entry. Merged 2026-12-04 as PR #144, squash `6910a4b` (tests first `dcafb00`: 26 xfailed, 0 XPASS on each CI leg; QA's run of the tests on the base: 26 failed, exactly the count-1 cases, every control passed)
- [x] Each story: tests-first commit and draft PR, QA review, read-only Codex review of the final head under the stopping rule (Story 19.2: tests first `dcafb00`, draft PR #144; QA gate FAIL on REQ-192-01, fixed tests first in `a5a5d60` and `02e99fb`, then PASS at `df80618`; Codex review 1 of `e2c6838...df80618`: no findings. Story 19.1: tests first `ad6769c`, draft PR #145; QA gate PASS at `b1e16eb`; Codex review 1 of `6910a4b...0f6e26e`: no production defect, its one P3 test gap fixed in `3b92e43` on Lionel's "yes" of 2026-12-06, with no second review)
- [x] No regression in existing features (full CI green) (Story 19.2: main's CI on `6910a4b` green, Test Matrix 47432743532: 4,012 passed, 19 skipped on each of ubuntu 3.11, ubuntu 3.13 and macOS; Windows 3,874 passed, 4 skipped; Performance & Stability, Code Quality, Documentation and CodeQL green. Story 19.1: main's CI on `3978f59` green, Test Matrix 47752394330: 4,087 passed, 19 skipped on each of ubuntu 3.11, ubuntu 3.13 and macOS; Windows 3,949 passed, 4 skipped; Code Quality, Documentation and CodeQL green; no Performance & Stability run on this commit. Neither story ran `accuracy.yaml`: no detection code changed)
- [ ] Before the next release: Lionel's hand checks of both stories pass

---

## Story Manager Handoff

"Please write Stories 19.2 and 19.1 for this epic (Lionel, 2026-12-01: the three results singulars approved; 2026-12-03: every desktop text in 19.1, the command line in 19.2). Key considerations:

- The rule for every text: a count equal to 1 takes the singular, every other count, 0 included, reads as today character for character. Write `== 1`.
- The method: an explicit choice between literal keys, as Story 11.5 did (`batch.py:1197-1212`, `validation.py:1212-1225`, `cli/formatters.py:291-303`). Not Qt's plural forms: with no French translator they give « 1 Personnes », and Qt's French rule would turn « 0 Personnes » into « 0 Personne » (PM probe `r191\pm\logs\numerus191.log`).
- Story 19.1 (desktop): list D. Propose the French singulars grouped by screen (results, detection, review, database with D14 to D16, batch) and send them to Lionel one group at a time, each text with where it appears, today's text at 1, the proposed French and the English. Record his answers word for word. No French in the code before his answer. Texts with several counts: show that every other count reads as today; any French change for those counts goes to Lionel in the same group.
- Story 19.1 files: `gui/screens/results.py`, `processing.py`, `validation.py`, `database.py`, `batch.py`; `en.ts`, `fr.ts` by script; `en.qm` with Story 16.1's procedure; `fr.qm` byte-identical, not staged; Stories 16.1's and 16.2's guards green and unchanged.
- Story 19.2 (command line): list C, English only, no approval from Lionel; the PO checks the English. Only C17's message changes in `core/document_processor.py`.
- Tests: read the words at run time from the code, `en.ts` and `en.qm`, so no test string needs Lionel's approval; a script outside the repo compares 19.1's French with Lionel's answers. If you pin literals, run the blind check and ask Lionel for the refused ones before the tests-first commit.
- Order: 19.2 first, or both at once; they share only `CHANGELOG.md`.
- Next release; tests first; QA; read-only Codex review under the stopping rule; Lionel's hand checks before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave every count of 1 in the app and the command line reading right, and every other count reading as it does today."
