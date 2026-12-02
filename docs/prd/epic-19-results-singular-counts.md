# Epic 19: The Results Screen Uses the Singular for a Count of 1 - Brownfield Enhancement

**Epic Goal:** In the desktop app, the results screen shown after one document reads « 1 Personne », « 1 Lieu », « 1 Organisation » in French and "1 Person", "1 Location", "1 Organization" in English when a count is 1. Today it reads « 1 Personnes », « 1 Lieux », « 1 Organisations » and "1 Persons", "1 Locations", "1 Organizations". A count of 0 or of 2 or more reads as today.

**Target Release:** the next release (none is planned). No tag and no PyPI release without Lionel's explicit go.
**Predecessor:** Epic 16 (Story 16.2, merged on main as PR #142, `e2c6838`). Epics 12, 13, 14, 15, 17 and 18 also target the next release.
**Successor:** none planned. Epics 8 (v2.4) and 9 (v3.0) are unchanged.

**Why a new epic (PM, 2026-12-02):** QA found it while reviewing Story 16.2 and recorded it outside that story's scope: `TXT-162-01` in `docs/qa/gates/16.2-texts-with-no-english.yml` l.21-24 and l.82, and in `docs/stories/16.2.texts-with-no-english.story.md` l.929. Story 16.2 gave English to texts that had none; it did not change how a count is written.

---

## Scope Rule

One story, Story 19.1: the three count labels of the results screen use the singular for a count of 1, in French and in English. Nothing else. Out of scope: every other place that writes a count next to a plural word (listed below for a decision; none is in scope unless Lionel adds it); any other text of the results screen; the screen-reader texts; the command line.

Lionel's decision, word for word:

- Lionel, 2026-12-01. The question asked: "Should the results screen use the singular for a count of 1 (« 1 Personne », « 1 Lieu », « 1 Organisation »)?" The context he was given: today « 1 Personnes », « 1 Lieux », « 1 Organisations » (`results.py:188-196`); English "1 Person", "1 Location", "1 Organization"; 0 and 2 or more unchanged; a small story after 16.2. His answer: "yes". (Recorded in the orchestrator's decision log under "Results screen counts of 1 (QA TXT-162-01)".)

What it means:

- The three French singulars are approved word for word: « Personne », « Lieu », « Organisation ».
- The English singulars are "Person", "Location", "Organization". The English is checked by the PO, not by Lionel, as in Story 16.2.
- The rule is **a count equal to 1 takes the singular; every other count, 0 included, keeps today's plural**. French grammar puts 0 in the singular too; Lionel's decision keeps « 0 Personnes », so the code tests `== 1`; a `< 2` test would change the « 0 » labels.

---

## Existing System Context

PM checked on origin/main `e2c6838`, 2026-12-02, worktree `rgpd-wt-19`. Probes: `C:\Users\devea\Documents\GitHub\rgpd-analysis\r191\pm\` (`pm191.bat`, `numerus191.py`; logs in `logs\`), run with the venv's `python.exe -I -B` from `scratch\`, offscreen Qt, no import of the package.

**The code.**

- `gui/screens/results.py:186-197` (`show_results`) writes each label as `f'{person_count} {self.tr("Personnes")}'`, and the same with « Lieux » and « Organisations ». The noun is always the plural, whatever the count.
- `results.py:131-145` (`retranslateUi`) writes the same three labels with a fixed « 0 »: `f'0 {self.tr("Personnes")}'`. It runs when the screen is built and on every language change. With the rule above, 0 keeps the plural, so these lines show the same text after the story.
- `results.py:337-342` (`_create_type_label`) builds each label with a coloured dot and « 0 »; it holds no noun. The labels have no screen-reader name of their own.
- The translations are looked up by context. `en.ts` has `ResultsScreen` entries for « Personnes », « Lieux », « Organisations » (l.1656-1670: "Persons", "Locations", "Organizations"). « Personne », « Lieu », « Organisation » exist only in the `EntityEditor` (l.979-996) and `EntityPanel` (l.1143-) contexts, so `ResultsScreen` needs three new entries of its own in `en.ts` and in `fr.ts`.

**The i18n design (Stories 11.5, 16.1, 16.2).**

- French is the source language: `gui/i18n/translator.py:62-65` installs no translator for « fr ». `fr.ts` holds 507 entries, all `unfinished`, and `fr.qm` is empty (16 bytes). Every story since 11.5 rebuilt `fr.qm` byte-identical and did not stage it.
- `en.ts` entries are inserted by script (`pyside6-lupdate` is never run); `en.qm` is built with Story 16.1's procedure (`qm_build.bat`, the three file filters left out) and checked with `qm_compare.py`.
- The guards: Story 16.1's (no `\u` escape in `tr()` literals, no broken run in the `.ts` files) and Story 16.2's (`tests/unit/test_english_coverage_guard.py` and `tests/unit/gui/test_english_coverage.py`: every literal `self.tr` source, by context, has a finished `en.ts` key that `en.qm` gives back). A new `self.tr("Personne")` in `ResultsScreen` with no entry fails them.
- The project already writes a singular this way: `gui/screens/batch.py:1197-1212` and `gui/screens/validation.py:1212-1225` (Story 11.5) choose between two `tr()` keys with `if count == 1:`; the CLI does the same in `cli/formatters.py:291-303`, `cli/commands/replace_pseudonym.py:164-167`, `cli/commands/delete_mapping.py:211-218` and `core/saved_own_words.py:544-547`.

**The method: an explicit choice between two keys.** `self.tr("Personne") if n == 1 else self.tr("Personnes")`, and the same for the two others; each key stays a literal `self.tr("…")` call so the guards and the `.ts` scripts see it. Why, measured by the PM (`logs\numerus191.log`):

- Qt's plural forms (`tr()` with `n`, `numerus` entries) do nothing for French as the app runs today. With no translator installed, `translate("ResultsScreen", "%n Personnes", n)` gives `['0 Personnes', '1 Personnes', '2 Personnes']` for n = 0, 1, 2 (probe A). French would need a French translator, a change to `translator.py`, finished numerus entries in `fr.ts`, and a `fr.qm` that is no longer empty.
- Qt's French plural rule puts 0 in the singular. A French translator with numerus entries, built by `pyside6-lrelease` from a scratch `.ts`, gives `['0 Personne', '1 Personne', '2 Personnes']`, `['0 Lieu', '1 Lieu', '2 Lieux']`, `['0 Organisation', '1 Organisation', '2 Organisations']` (probe B). That changes the « 0 » labels, which Lionel kept. English gives `['0 Persons', '1 Person', '2 Persons']` (probe C).
- The explicit choice needs no translator for French, leaves `fr.qm` unchanged, keeps the existing plural keys and their English, adds three `ResultsScreen` keys, and follows Story 11.5's pattern.

**Other places that write a count next to a plural word** (PM, read in the code of `gdpr_pseudonymizer/` (`cli/`, `gui/`, `validation/`, `core/`, `data/`, `nlp/`, `pseudonym/`, `utils/`), 2026-12-02; the command line's messages are English only, its gettext layer `cli/i18n.py` translates help texts only; listed for a decision; none is in scope unless Lionel adds it):

Wrong for a count of 1, desktop app (French, and English where named):

| Place | Text | English |
|---|---|---|
| `gui/screens/results.py:199-206` (same screen) | « %1 nouvelles \| %2 réutilisées \| %3s » | "%1 new \| %2 reused" reads right |
| `gui/screens/processing.py:327-337` | « Nous avons trouvé %1 noms de personnes, %2 lieux et %3 organisations dans votre document. » | uses "(s)", reads right |
| `gui/screens/validation.py:684`, `:690` | « %1 entités acceptées », « %1 entités rejetées » (toast) | "%1 entities accepted / rejected": wrong too |
| `gui/screens/validation.py:742-753` | « %1/%2 entités traitées \| %3 acceptées, %4 rejetées, %5 modifiées » | "entities reviewed" wrong when the total is 1 |
| `gui/screens/validation.py:1099-1110` | « Vous avez accepté %1 entités, … et modifié %4 pseudonymes. » | wrong too |
| `gui/screens/database.py:552-558` | « Créée le %1 — %2 entités — … » | wrong too |
| `gui/screens/database.py:720-727` | « %1 correspondances — %2 sélectionnées » | "%1 mappings" wrong when the total is 1 |
| `gui/screens/database.py:944` | « Supprimer %1 correspondances ? » | wrong too |
| `gui/screens/batch.py:865`, `:867` | « ~%1 secondes », « ~%1 minutes » (time left) | wrong too |
| `gui/screens/batch.py:1329-1335` | « %1: %2 \| %3 entités \| %4s » (per-document line) | wrong too |

Wrong for a count of 1, command line (English only): `cli/commands/export.py:202` ("Exported 1 operations"); `cli/commands/list_mappings.py:164` ("Exported 1 mappings"), `:232` ("(1 results)"); `cli/commands/list_entities.py:188` ("(1 results)"); `cli/commands/import_mappings.py:142`, `:157` ("1 entities"); `cli/commands/validate_mappings.py:200`, `:321` ("(1 mappings)"); `validation/ui.py:197` ("~1 minutes", 10 to 19 names to review), `:443` ("Reviewed 1 unique entities"); `validation/workflow.py:325` ("Processing 1 entities."), `:416-417` ("(1 occurrences, 1 unique)"), `:625-626`, `:639-640`, `:651-652`, `:665-666` ("all 1 unique PERSON entities (1 total occurrences)"); `core/document_processor.py:591-594` ("Auto-accepted 1 known entities", printed by `process` and `batch`).

Only in a rare case: `cli/commands/batch.py:239` ("(1 workers)", only on a machine with one processor, `:182-185`); `cli/commands/batch.py:821` ("and 1 more errors", only with exactly 11 errors).

Already right (no change): the six `== 1` branches above; the « (s) » forms `gui/screens/database.py:781`, `:856`, `:916`, `:977`, `gui/screens/batch.py:652`, `cli/commands/batch.py:458`, `cli/commands/process.py:224`; never 1 or no plural: `gui/screens/home.py:374` and `gui/workers/database_worker.py:167` (1 day shows « Hier », « hier »), `home.py:366`, `:369` (« min », « h »), `gui/widgets/entity_panel.py:340` and `validation/ui.py:237` (the total is at least 2), `validation/ui.py:315` (only above 1), `validation/workflow.py:234-235` (100 names or more), `cli/commands/batch.py:829` (partial success needs 2 files or more), `cli/validators.py:180` (12 to 15 characters); headings with the count in brackets: `gui/widgets/entity_panel.py:261` (« PERSONNES (1) »), `:278` (« Entités (%1) »).

**Technology stack:** Python 3.11-3.13, PySide6 (Qt 6.8), pytest with offscreen Qt. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12) (`docs/ci-cd.md` l.326-333).

---

## Stories

### Story 19.1: The Results Screen Uses the Singular for a Count of 1

**Problem** (QA of Story 16.2, `TXT-162-01`; PM, 2026-12-02, origin/main `e2c6838`):

- After one document, the results screen reads « 1 Personnes », « 1 Lieux », « 1 Organisations » in French and "1 Persons", "1 Locations", "1 Organizations" in English, every time a count is 1 (`results.py:186-197`).

**Scope (the SM writes the detailed story):**

- **`results.py` `show_results`:** for each of the three counts, `self.tr("Personne")` when the count equals 1, else `self.tr("Personnes")`; the same with « Lieu »/« Lieux » and « Organisation »/« Organisations ». Each key stays a literal `self.tr` call. The SM may put the choice in one small helper used for the three labels.
- **`results.py` `retranslateUi` (l.131-145):** keeps « 0 » with the plural. The SM says in the story whether it goes through the same helper; its text does not change.
- **`en.ts`:** three new `ResultsScreen` messages, « Personne » → "Person", « Lieu » → "Location", « Organisation » → "Organization", inserted by script as in Stories 11.5, 16.1 and 16.2; the existing plural entries unchanged.
- **`fr.ts`:** the same three `ResultsScreen` messages, `unfinished` like the other 507.
- **`en.qm`:** rebuilt with Story 16.1's procedure (`qm_build.bat` with this story's paths); `qm_compare.py`: 3 new messages, every other message unchanged.
- **`fr.qm`:** rebuilt, byte-identical to main's (`fc /b`), not staged.
- **CHANGELOG `[Unreleased]`** entry in the project's usual style.
- Out of scope: every place of the list above; any other wording; the command line.

**Open questions:** none for this story. The other places are questions for Lionel, asked by the orchestrator, outside this story.

**Test strings and the blind check (the Story 10.3a rule).** PM, through `pm191.bat` (`scripts\accuracy_heldout_blind_check.py --file`, one word per line), on « Personne », « Lieu », « Organisation », "Person", "Location", "Organization": `checked=6 not_in_main_corpus=4` (`logs\blind191_singular.log`; the refused words are not repeated here). For the record, the six plurals the tests also compare: `checked=6 not_in_main_corpus=5` (`logs\blind191_plural.log`).

- If the tests read the words at run time from the code and from `en.ts`/`en.qm`, as Story 16.2's do, no string needs Lionel's approval as a test string.
- If the SM pins the words as literals in a test, the refused words need Lionel's yes as test strings, asked before the tests-first commit. His "yes" of 2026-12-01 approved them as app text, not as test strings (Story 16.1's lesson).
- The SM re-runs the check on the story's final test strings and pastes the summary lines only.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix; the new tests fail on `e2c6838` for every count of 1 and pass after the fix.
2. **Every count of 0, 1 and 2, in French and in English**, for each of the three labels, after `show_results` (18 cases):
   - French: « 0 Personnes », « 1 Personne », « 2 Personnes »; « 0 Lieux », « 1 Lieu », « 2 Lieux »; « 0 Organisations », « 1 Organisation », « 2 Organisations »;
   - English (the shipped `en.qm` installed): "0 Persons", "1 Person", "2 Persons"; "0 Locations", "1 Location", "2 Locations"; "0 Organizations", "1 Organization", "2 Organizations";
   - and the « 0 » labels of `retranslateUi`, in both languages, as today.
   The coloured dot before each count is unchanged.
3. **`fr.qm` unchanged:** rebuilt byte-identical, not staged; `git diff --name-only e2c6838...HEAD -- gdpr_pseudonymizer` lists only `results.py`, `en.ts`, `fr.ts` and `en.qm`. Stories 16.1's and 16.2's guards stay green with no change to their files.
4. **No other text changes:** the diff adds the three French singulars exactly as Lionel approved them, and the three English singulars the PO checked; no other `tr()` source or translation changes.
5. Detection is untouched: no change under `gdpr_pseudonymizer/nlp/`, `pseudonym/` or `core/`; no accuracy run.
6. Full CI green; QA review; **Codex reviews the final head read-only, under the stopping rule written in the story.**
7. CHANGELOG `[Unreleased]` entry.
8. **Before the release, Lionel's hand check** in the desktop app, French then English: one document whose results show a count of 1 and a count of 2 or 0 (for example one person and two places), and the labels read « 1 Personne » and « 2 Lieux », then "1 Person" and "2 Locations".

---

## Process for Every Story

- Tests first on CI: a tests-first commit and a draft PR before the fix.
- QA review.
- Codex reviews the final head read-only, under the stopping rule. Codex only reviews. Claude BMAD agents write the code.

---

## Order

- **Independent.** It runs after Story 16.2, merged on main (`e2c6838`), on which it is based.
- It touches `results.py`, `en.ts`, `fr.ts` and `en.qm`. If another story changes `en.ts` before this one lands, `en.qm` is rebuilt after the rebase, never merged (Stories 11.5, 16.1 and 14.1). `CHANGELOG.md` `[Unreleased]`: whichever lands second puts its entry next to the other.

---

## Release

Story 19.1 lands on main with its CHANGELOG `[Unreleased]` entry and ships with the next release, none planned. Before that release, Lionel checks the labels by hand (Acceptance 8). No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] A count of 0 or of 2 or more reads as today, in French and in English.
- [ ] `fr.qm` unchanged; the French app still runs with no translator.
- [ ] No other text of the app changes; the command line is unchanged.
- [ ] No change to detection, the database, the audit log or the written files.

## Risk Mitigation

- **Primary risks:**
  - A dev writes the French grammar rule (`n < 2`, or Qt's plural forms) and « 0 Personnes » becomes « 0 Personne ».
  - The new keys are missing from `en.ts` or `en.qm`, and the English app shows « Personne ».
  - `fr.qm` is rebuilt and staged with a change.
- **Mitigation:**
  - Acceptance 2 pins 0, 1 and 2 in both languages, with the shipped `en.qm`.
  - Stories 16.1's and 16.2's guards cover every literal `self.tr` source by context.
  - `fc /b` on `fr.qm` and the file list of Acceptance 3.
- **Rollback plan:** revert the story's merge commit; nothing is stored differently, and nothing is released until Lionel's go.

## Observations (outside this epic, for Lionel to decide if he wants)

- Read in the code, not run: `retranslateUi` (`results.py:131-145`) writes « 0 » in the three labels on every language change, and `show_results` does not keep the counts, so after a language switch the three labels would read « 0 » until the next document. Not checked: whether the results screen of that document can be shown again after Settings. The statistics line (`:199-206`) is not re-translated either. It is the same family as `UX-162-01` (texts that stay in the old language after a switch, put on the backlog by Lionel on 2026-12-02). Story 19.1 does not change it.

## Definition of Done

- [ ] Story 19.1 merged: the three results labels read the singular for a count of 1 in French and in English, 0 and 2 or more unchanged; `fr.qm` unchanged; CHANGELOG `[Unreleased]` entry
- [ ] Tests-first commit and draft PR, QA review, read-only Codex review of the final head under the stopping rule
- [ ] No regression in existing features (full CI green)
- [ ] Before the next release: Lionel's hand check of the results labels in French and in English passes

---

## Story Manager Handoff

"Please write Story 19.1 for this epic (Lionel, 2026-12-01: "yes"; the three French singulars approved word for word). Key considerations:

- This changes three count labels of the desktop app's results screen. Nothing else: no other text, no command line, no detection.
- The rule: a count equal to 1 takes the singular, every other count, 0 included, keeps today's plural. Write `== 1`.
- The method: an explicit choice between two literal `self.tr()` keys, as Story 11.5 did (`batch.py:1197-1212`, `validation.py:1212-1225`). Not Qt's plural forms: with no French translator they give « 1 Personnes », and Qt's French rule would turn « 0 Personnes » into « 0 Personne » (PM probe `r191\pm\logs\numerus191.log`).
- Integration points: `gui/screens/results.py` `show_results` (l.186-197) and `retranslateUi` (l.131-145); `gui/i18n/en.ts` and `fr.ts` (three new `ResultsScreen` messages); `en.qm` rebuilt with Story 16.1's procedure; `fr.qm` rebuilt byte-identical and not staged.
- Stories 16.1's and 16.2's guards must stay green with no change to their files.
- Tests: 0, 1 and 2 for each label in French and in English with the shipped `en.qm`. Prefer reading the words at run time, as Story 16.2 did; literals need Lionel's yes as test strings (blind check: `checked=6 not_in_main_corpus=4`). Re-run the blind check on your final test strings.
- The other places with a count next to a plural word are listed in the epic; they stay out unless Lionel adds them.
- Next release; tests first; QA; read-only Codex review under the stopping rule; Lionel's hand check in French and English before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave the results screen reading « 1 Personne » and "1 Person" where it reads « 1 Personnes » and "1 Persons" today."
