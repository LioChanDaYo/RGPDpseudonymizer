# Epic 20: The Command-Line Review Counts Right After Names Come Back - Brownfield Enhancement

**Epic Goal:** In the command-line review (`process`, `batch --workers 1`), every count shown counts each place once. After a correction with [E] sends places back to the review as their own names, Shift+A and Shift+R ask about the right number of names, report the right number of places decided, and record one decision per place. The final summary panel counts each place once, by where its decisions leave it, on every path, including a name decided again after going back with [P], so it agrees with « Validation complete. Processing N entities ». Today, with one name written « MEZOR » and « Mézor » and a correction found at neither place, Shift+A asks « Accept all 3 unique PERSON entities (2 total occurrences)? », confirms « ✓ Accepted all 4 PERSON entities (2 total occurrences) », and the panel reads « ✓ Confirmed: 4 » and « Total entities to process: 4 » before « Processing 2 entities ». With two names, Space, [P], Space, Space, the panel reads « ✓ Confirmed: 3 » before « Processing 2 entities », and « Processing N » itself counts a name added with [A] twice when it is decided again (« Processing 4 » for 3 places). On those paths what is decided and written is already right; only the counts are wrong (Story 20.1). Story 20.2 comes first: after [E] or [T], going back with [P] today shows the original name, type and pseudonym, while Space keeps the hidden change, so the file gets what was never shown; the [P] screen will show the change already made, so Space accepts what is shown (Lionel, 2026-12-08: "yes, a").

**Target Release:** the next release (none is planned). No tag and no PyPI release without Lionel's explicit go.
**Predecessor:** Epic 19 (Stories 19.1 and 19.2, Done on main `dfada07`). Epics 12, 13, 14, 15, 17, 18 and 19 also target the next release.
**Successor:** none planned. Epics 8 (v2.4) and 9 (v3.0) are unchanged.

**Why a new epic (PM, 2026-12-07):** QA found it while reviewing Story 19.2 and recorded it outside that story's scope: `docs/stories/19.2.cli-singular-counts.story.md` l.1078-1080 (« Observation (outside this story, for Lionel) ») and the re-review l.1123-1125. Story 19.2 changed the nouns next to a count; it did not change the counts.

---

## Scope Rule

Two stories, **Story 20.2 first, then Story 20.1** (Order):

- **Story 20.2:** after [E] or [T], going back with [P] shows the change already made (the corrected text, the new type, the pseudonym that will be written), so Space accepts what is shown. Every key's end state and the written files stay as today.
- **Story 20.1:**
  - on the path where a correction sends places back to the review, Shift+A and Shift+R count each place once and decide each place once;
  - the final summary panel counts each place once, by where its decisions leave it, on every path, including a name decided again after [P] and a name added with [A];
  - « Validation complete. Processing N entities » counts each place once.

Nothing else. Out of scope: any wording in Story 20.1 (only numbers change); the review counter « Entity 2/3 »; the panel's « Reviewed N unique » line; the desktop app; detection, pseudonyms, the database, the audit log and the written files.

Decisions, by content:

- **Lionel, 2026-12-07.** The question asked: "Should this go into its own small story (first check whether more than the numbers is wrong, then fix), rather than onto the backlog?" The context he was given: on the CLI review, a correction not found in the text sends places back; Shift+A/R then asks « Accept all 3 unique PERSON entities (2 total occurrences)? » and confirms « ✓ Accepted all 4 PERSON entities (2 total occurrences) »; every time on that path; predates 19.1/19.2. His answer: "yes small story". (Orchestrator's decision log, word for word.)
- **The orchestrator, 2026-12-07, under Lionel's standing rule that an old bug is never deferred because it is old.** The PM's probe found that the final panel also counts a name twice when it is decided again after [P], on any path. The orchestrator added that case to Story 20.1, because it has the same cause as the sent-back panel: the panel counts decision records, not places. A panel that counts each place once, by where its decisions leave it, fixes both. This case did not go to Lionel.
- **Lionel, 2026-12-08 (Story 20.2).** The question asked: "After [E] or [T], should going back with [P] show your change so that Space accepts what you see (option a, own story 20.2)?" The context he was given: today, after [E] or [T], [P] shows the original name, type and pseudonym while Space keeps the hidden change, so the file gets what was never shown (for example a place pseudonym for a name shown as PERSON); option b was that Space after [P] cancels the earlier change. His answer: "yes, a". So the [P] screen shows the change and Space keeps it; Space after [P] never cancels a change. (Orchestrator's decision log, word for word.)
- **The orchestrator, 2026-12-08, on the SM's four points for Story 20.1:**
  - a place added with [A] counts once, under « ➕ Added », whatever is decided on it afterwards, because the end always writes it (Story 15.1, `models.py:653-657`);
  - « Total entities to process » equals « Processing N entities », and « Processing N » counts each place once: the message (`workflow.py:324-327`) counts distinct places, while `get_validated_entities` and `sent_entities` stay untouched (the end already writes each place once, and Story 15.1 relies on the ADD record);
  - the confirmation « ✗ Rejected all 1 LOCATION entity » on a name added with [A] stays as it is today;
  - a place holding both a correction and a custom pseudonym counts under « ✏️ Modified » (the SM's finding, confirmed here).

What it means: the PM first checked whether more than the numbers is wrong (next section). The decisions and the written files are right; the numbers are wrong in three places (the Shift question, the Shift confirmation, the final panel), from one cause: a place counted once per group or decision record that holds it, where it should count once. Story 20.1 fixes the numbers. It changes no decision: every key decides the same places as today. The SM of Story 20.1 then found one place where what is written is not what was shown, the [P] screen after [E] or [T]; Story 20.2 makes that screen show the truth, again without changing any decision.

---

## Existing System Context

PM checked on origin/main `dfada07`, 2026-12-07. The probe ran a copy of the package taken with `git archive dfada07` into `C:\Users\devea\Documents\GitHub\rgpd-analysis\r201\pm\pkg\` (LF), with the venv's `python.exe -I -B` from `r201\pm\scratch\`, a scratch home and a scratch database per run. It drives the real `gdpr-pseudo process` (and `batch --workers 1`) through Typer's runner, as QA's `r192\qa\qa_stale.py` did: the detector is replaced so that it finds the invented names given, the keys go through `readchar.readkey`, the typed text through `Prompt.ask`, every confirmation is answered yes. A wrapper around `_review_entities_by_type` keeps the session, so the probe lists every place with its final state, every decision recorded, and the written file. Script `pm201.py`, runners `pm201.bat`, `pm201b.bat` and `pm201c.bat`, one log per case in `logs\` (`p_<case>.log`, `b_<case>.log`); 28 runs, all exit 0, every key used, no extra key read.

**Blind check** (`pm201c.bat`, `scripts\accuracy_heldout_blind_check.py --file`, one string per line):

- the invented strings of this epic (« MEZOR », « Mézor », « Vorlan Mestrix », « Zorbal Quentrix », « Talbe », « Mézor Talbe », « Zorbal Quentrix Talbe », « Quilla Dorn »): `checked=8 not_in_main_corpus=8` (`logs\blind201_invented.log`);
- the two pseudonyms the app drew that this epic quotes (sentA's written file): `checked=2 not_in_main_corpus=2` (`logs\blind201_pseudonyms.log`).

The SM re-runs the check on the story's final test strings.

**The path (Story 10.19).**

- The review shows the names of one type as a list of groups, `entity_groups` (`validation/workflow.py:409`). A joined group holds one name written in several forms, for example « MEZOR » and « Mézor ».
- [E] on a joined group calls `_apply_correction` (`:507`). A place where the correction is found is corrected (`mark_modified`, `:928`). A place where it is not found is left undecided and comes back to the review as its own name: `_apply_correction` returns new groups made of those places (`:910-916`, `:929-937`), and `:508` inserts them into `entity_groups` right after the corrected group.
- The corrected group stays in the list with every one of its places: `_apply_correction` never removes a place from `group.occurrences`. So each place sent back is listed twice: in the corrected group and in its new group. [P] can return to the corrected group (probe `sentPSpace`: « group 1 of 3 »).

**Where each number comes from.**

| Number | Source | Today |
|---|---|---|
| « N unique » in the Shift+A / Shift+R question | `len(entity_groups)`, `workflow.py:628` (Accept), `:656` (Reject) | on the sent-back path, counts the corrected group and each group sent back, so a place sent back counts under two names |
| « M total occurrences » in the question and in the confirmation | `total_occurrences`, computed once when the type's review starts, `:415`, printed at `:629`, `:644`, `:657`, `:672` | the places of the type; **right** |
| « Accepted all N » / « Rejected all N » | `affected`, `:635-640` (Accept), `:663-668` (Reject) | the loop walks every group and decides every listed place not in `decided`, a list taken once before the loop (`:632-634`, `:660-662`). A place listed in two groups is decided and counted twice |
| The final panel's « ✓ Confirmed », « ✗ Rejected », « ✏️ Modified », « ➕ Added », « 🔄 Custom Pseudonyms », « Total entities to process » | `get_summary_stats`, `validation/models.py:834-839`, counts decision records by action. Every `mark_confirmed`, `mark_rejected`, `mark_modified`, `add_manual_entity` and `change_pseudonym` call adds one record (`models.py:529`, `:546`, `:569`, `:587`, `:627`) and never removes one. The panel prints them and sums all but Rejected into the total (`validation/ui.py:427-432`, `:453-463`, `:466`) | a place decided twice counts twice: after Shift on the sent-back path, and after [P] then a second decision on any path |
| « Validation complete. Processing N entities » | `len(validated_entities)`, `workflow.py:324-327`, from `sent_entities` (`models.py:650-677`): each kept review, then each ADD record | right, except a place added with [A] and then confirmed or corrected, which `sent_entities` lists twice (its review and its ADD record, `models.py:653-657`): « Processing 4 » for 3 places (`base_addLocSpace`, below). The end writes it once (`entities_saved_batch` `count: 3`) |

**What the probe measured on the sent-back path** (summary lines only; « … » is the same text as the line above it):

| Case (`p_<case>.log`) | Text and keys | Question today | Confirmation today | Panel today | Processing |
|---|---|---|---|---|---|
| sentA | « MEZOR a signé. Mézor valide. », [E] « Vorlan Mestrix » (found at neither place), Shift+A | « Accept all 3 unique PERSON entities (2 total occurrences)? » | « ✓ Accepted all 4 PERSON entities (2 total occurrences) » | Confirmed 4, Total 4 | 2 |
| sentR | as sentA, Shift+R | « Reject all 3 unique PERSON entities (2 total occurrences)? » | « ✗ Rejected all 4 PERSON entities (2 total occurrences) » | Rejected 4, Total 0 | 0 |
| sentRA | as sentA, [R] on « MEZOR », Shift+A on « Mézor » | « Accept all 3 unique … » | « ✓ Accepted all 2 PERSON entities (2 total occurrences) » | Confirmed 2, Rejected 1, Total 2 | 1 |
| partA | « MEZOR a signé. Mézor Talbe valide. », [E] « Mézor Talbe » (found at « Mézor » only), Shift+A | « Accept all 2 unique PERSON entities (2 total occurrences)? » | « ✓ Accepted all 2 PERSON entities (2 total occurrences) » | Confirmed 2, Modified 1, Total 3 | 2 |
| partR | as partA, Shift+R | « Reject all 2 unique … » | « ✗ Rejected all 2 PERSON entities (2 total occurrences) » | Rejected 2, Modified 1, Total 1 | 1 |
| threeA | « MEZOR a signé. Mézor valide. Zorbal Quentrix aussi. », [E] « Vorlan Mestrix », Shift+A | « Accept all 4 unique PERSON entities (3 total occurrences)? » | « ✓ Accepted all 5 PERSON entities (3 total occurrences) » | Confirmed 5, Total 5 | 3 |
| threeR | as threeA, Shift+R | « Reject all 4 unique … » | « ✗ Rejected all 5 PERSON entities (3 total occurrences) » | Rejected 5, Total 0 | 0 |
| sentPR | as sentA, [P] back to the corrected name, Space, Shift+R | « Reject all 3 unique PERSON entities (2 total occurrences)? » | « ✗ Rejected all 0 PERSON entities (2 total occurrences) » | Confirmed 2, Total 2 | 2 |
| sentPSpace | as sentA, [P] back to the corrected name, Space, then Space on each name that came back | none | none | Confirmed 4, Total 4 | 2 |
| `b_sentA`, `b_sentR` | sentA and sentR through `batch --workers 1` | as sentA, sentR | as sentA, sentR | as sentA, sentR | 2, 0 |

**What the probe measured after [P]**, with no place sent back (« Zorbal Quentrix et Vorlan Mestrix ont signé. », two names; the [P] key is `workflow.py:603-608`; each decision key calls one `mark_*` per place of its group, Space and [R] at `:481-491`, [E], [C] and [T] at `:493-590`):

| Case | Keys | Decision records | Panel today | Processing |
|---|---|---|---|---|
| twoRevisit | Space, [P], Space, Space | CONFIRM, CONFIRM on « Zorbal Quentrix »; CONFIRM on « Vorlan Mestrix » | Confirmed 3, Total 3 | 2 |
| twoRevisitA | Space, [P], Space, Shift+A | as twoRevisit; the Shift lines are right (« Accept all 2 unique PERSON entities (2 total occurrences)? », « ✓ Accepted all 1 PERSON entity (2 total occurrences) ») | Confirmed 3, Total 3 | 2 |
| twoRevisitR | Space, [P], Space, Shift+R | CONFIRM ×2, then REJECT on « Vorlan Mestrix » | Confirmed 2, Rejected 1, Total 2 | 1 |
| twoRevisitFlip | Space, [P], [R], Space | CONFIRM then REJECT on « Zorbal Quentrix » (it ends rejected and stays in clear) | Confirmed 2, Rejected 1, Total 2 | 1 |
| twoEditRevisit | [E] « Zorbal Quentrix Talbe », [P], Space, Space | MODIFY then CONFIRM on « Zorbal Quentrix » (it ends confirmed and still sends its correction) | Confirmed 2, Modified 1, Total 3 | 2 |
| twoCustomRevisit | [C] « Quilla Dorn », [P], Space, Space | CHANGE_PSEUDONYM then CONFIRM on « Zorbal Quentrix » (it ends confirmed and keeps « Quilla Dorn », written in the file) | Confirmed 2, Custom Pseudonyms 1, Total 3 | 2 |

**What the SM of Story 20.1 measured** (2026-12-08, the same harness: `C:\Users\devea\Documents\GitHub\rgpd-analysis\r201\sm\sm201.py`, logs `r201\sm\logs\base_<case>.log`, on `dfada07`).

Names added with [A] (« Zorbal Quentrix et Vorlan Mestrix ont signé à Talbe. »; [A] « Talbe », LOCATION, on the first PERSON name, Space on both PERSON names, then a key on « Talbe » under LOCATION):

| Case | Key on « Talbe » | Question and confirmation today | Panel today | Processing | Written |
|---|---|---|---|---|---|
| addLocSpace | Space | none | Confirmed 3, Added 1, Total 4 | **4** (3 places; `entities_saved_batch` `count: 3`) | all three replaced |
| addLocA | Shift+A | « Accept all 1 unique LOCATION entity (1 total occurrence)? », « ✓ Accepted all 1 LOCATION entity (1 total occurrence) » | Confirmed 3, Added 1, Total 4 | **4** | all three replaced |
| addLocR | Shift+R | « Reject all 1 unique LOCATION entity (1 total occurrence)? », « ✗ Rejected all 1 LOCATION entity (1 total occurrence) » | Confirmed 2, Rejected 1, Added 1, Total 3 | 3 | all three replaced: the added name is written from its ADD record although rejected (Story 15.1) |
| addLocReject | [R] | none | as addLocR | 3 | as addLocR |

A correction and a custom pseudonym on one place (two names, as above):

| Case | Keys | Panel today | Processing | Written |
|---|---|---|---|---|
| twoEditCustom | [E] « Zorbal Quentrix Talbe », [P], [C] « Quilla Dorn », Space | Confirmed 1, Modified 1, Custom Pseudonyms 1, Total 3 | 2 | « Quilla Dorn » for the corrected name |
| twoCustomEdit | [C] « Quilla Dorn », [P], [E] « Zorbal Quentrix Talbe », Space | Confirmed 1, Modified 1, Custom Pseudonyms 1, Total 3 | 2 | the drawn pseudonym: the correction removed the custom pseudonym (`models.py:566-568`, Story 10.11) |

**The [P] screen after [E] or [T] (Story 20.2).**

- After [E] or [T], going back with [P] shows the name as detected: its text, its type and a pseudonym drawn for it. The screen is built from the group's detected entity only (`workflow.py:430-445`: `current_entity = group.get_representative_entity()`, the pseudonym from `_get_pseudonym(current_entity, …)` unless the group has a custom pseudonym), and `display_entity` has no row for a correction or a type change (`validation/ui.py:315-358`: « Entity: », « Also appears as: », « Type: », « → Pseudonym: », « Written instead: », the context).
- Space then calls `mark_confirmed` for each place (`workflow.py:481-485`), which sets the state and leaves `modified_entity` in place (`models.py:526-535`). The end sends `modified_entity` whenever there is one (`_sent_entity`, `models.py:685-686`).
- So the file gets what was never shown on that screen:
  - `base_twoTypeRevisit`: [T] LOCATION on « Zorbal Quentrix », [P], Space, Space. The [P] screen reads « Type: PERSON », « → Pseudonym: Isaac Labbe »; the file reads « Versailles et … ont signé. », a place pseudonym.
  - `base_efEditRevisit` (« Zorbal Quentrix Talbe et Vorlan Mestrix ont signé. », [E] « Zorbal Quentrix Talbe », [P], Space, Space): the [P] screen reads « Entity: Zorbal Quentrix »; the widened correction (0-21) is replaced, « Talbe » included.
  - `base_twoEditRevisit`: the same with a correction found nowhere.
- [C] is right today: the [P] screen shows the custom pseudonym (`:440-443`; `base_twoCustomRevisit`, « → Pseudonym: Quilla Dorn »).

Controls, where today's numbers are right:

| Case | Keys | Today |
|---|---|---|
| plainA, plainR | the sent-back text, no correction, Shift+A or Shift+R | « Accept all 1 unique PERSON entity (2 total occurrences)? », « ✓ Accepted all 2 PERSON entities (2 total occurrences) », Confirmed 2; the same for Reject |
| plainSpace | Space | Confirmed 2 |
| twoA | « Zorbal Quentrix et Vorlan Mestrix ont signé. », Space, Shift+A | « Accept all 2 unique PERSON entities (2 total occurrences)? », « ✓ Accepted all 1 PERSON entity (2 total occurrences) », Confirmed 2 |
| twoPA | Space, [P], Shift+A (the name visited again is not decided again) | « ✓ Accepted all 1 PERSON entity (2 total occurrences) », Confirmed 2 |
| sentSpace, sentReject | as sentA, then Space twice, or [R] twice (no Shift) | Confirmed 2 or Rejected 2, Total 2 or 0; one decision per place |
| partSpace | as partA, then Space | Confirmed 1, Modified 1, Total 2 |

**Decisions and written files: right in every case above, measured against the keys pressed** (what the [P] screen showed before Space is Story 20.2's finding, above).

- Each place ends in the state its keys give it: in sentA both places are confirmed and both are replaced in the file; in sentR both are rejected and the file is unchanged (« MEZOR a signé. Mézor valide. »); in sentRA « MEZOR » stays rejected and only « Mézor » is replaced; in partA « Mézor » keeps its correction (« Mézor Talbe », 15-26, replaced whole) and « MEZOR » is confirmed; in twoRevisitFlip the last decision wins (« Zorbal Quentrix » stays in clear). The equivalent cases with ordinary keys end in the same states (sentSpace, sentReject, partSpace).
- No place is missed. On the sent-back path, no place gets two different decisions from Shift: a place decided before Shift keeps its decision (sentRA, partA, sentPR), because `decided` is read before the loop and the second pass repeats the same action.
- What is wrong besides the printed counts: a place decided twice holds two decision records, and the panel counts both.
- **Who reads the decision records** (`user_decisions`), in `gdpr_pseudonymizer/`:
  - `workflow.py:633`, `:661`: Shift's `decided`;
  - `models.py:513`: `get_pending_entities`, which nothing in `gdpr_pseudonymizer/` calls (only `tests/unit/test_validation_models.py`);
  - `models.py:667-671`: the ADD records in `sent_entities`, which the end reads (a name added with [A] is sent from its record);
  - `models.py:834-839`: `get_summary_stats`.
  `get_summary_stats` is read only at `workflow.py:292`, for the panel (`ui.py:414`). So no mapping row, audit entry or written file depends on the doubled records (the log line `entities_saved_batch` reads `count: 2` in sentA); only the panel shows them.
- Tests that read them: `tests/unit/test_validation_models.py` l.109-223 (one record per `mark_*` call), l.266-300 and l.589-605 (`get_summary_stats` with one decision per place, so their numbers hold under the rule below); `tests/unit/test_pending_names_cli.py:185` (the panel's « Total entities to process » line, by its start only).
- The two pseudonyms for « MEZOR » and « Mézor » in the written file (sentA: « Reine Paiva a signé. Ernest Laine valide. ») also occur in every control with no correction (plainA, plainSpace). That is the known "one pseudonym per spelling" (Story 10.19, Lionel's Q1, Follow-ups (a)), unrelated to this path.

**Other paths.**

- Ordinary keys (Space, [R], [E], [C], [T]) on a group sent back decide that group's own places, once each: the numbers and the panel are right (sentSpace, sentReject, partSpace) unless a name is decided again after [P].
- `batch --workers 1` reaches the same code (`cli/commands/batch.py:621` → `core/document_processor.py:604` → `run_validation_workflow`) and prints the same numbers (`b_sentA`, `b_sentR`). `batch` without a review (`batch.py:129`, `skip_validation=True`) shows no review.
- The desktop app does not run `_review_entities_by_type` and has no such panel; it calls only static helpers of `ValidationWorkflow` (`gui/models/validation_state.py`). Not reached.
- Places come back only from a joined group: a group with no `joined_parts` keeps the old span when the correction is not found (`:918-919`) and sends nothing back.

**Checked, and out of scope:**

- **The review counter « Entity 2/3 »** (`display_entity` gets `group_index + 1` and `len(entity_groups)`, `:459-460`): a position in the list that [N] and [P] walk, which still holds the corrected name's own screen. It stays as it is, and Story 19.2's test keeps its `_pre(totals == [1, 3])`.
- **The panel's « Reviewed 1 unique entity (applied to 2 total occurrences) »** (`get_summary_stats` `:843`, `ui.py:441-449`): it counts the names as the detector found them, like the summary screen's « Total entities detected: 2 (1 unique) » at the start. It does not change.

**The right numbers, in plain terms.** In sentA the document holds 2 places of one person, written two ways. After the correction found at neither place, the review holds 2 names, « MEZOR » and « Mézor », of 1 place each. Shift+A should ask « Accept all 2 unique PERSON entities (2 total occurrences)? », confirm « ✓ Accepted all 2 PERSON entities (2 total occurrences) », and the panel should read « ✓ Confirmed: 2 » and « Total entities to process: 2 », as « Processing 2 entities » says. In twoRevisit two names are each confirmed, one of them twice: the panel should read « ✓ Confirmed: 2 », as « Processing 2 entities » says.

**The rule (proposed by the PM):**

1. Every place is counted once, however many groups of the review list it and however many times it was decided.
2. A place sent back counts under the name it came back as and no longer under the corrected name; a corrected name with no place left of its own is not counted.
3. The question's « N unique » is the number of names of the type, counted by 1 and 2, decided or not (today's meaning). « M total occurrences » is the number of places of the type (today's number). A name added with [A] is a name and a place of its type like any other, when its type's review starts after the [A] (`get_entity_groups` lists it there, `base_addLocA`: « Accept all 1 unique LOCATION entity (1 total occurrence)? »); that is today's count and it stays.
4. « Accepted all N » and « Rejected all N » count the places that this key decides now, each once. A place already decided is neither counted nor changed (today's meaning). A place added with [A] that Shift reaches is counted as today (its ADD record names no detected entity, so it is not in `decided`): « ✓ Accepted all 1 LOCATION entity (1 total occurrence) » and « ✗ Rejected all 1 LOCATION entity (1 total occurrence) » stay as they are.
5. Shift+A and Shift+R record one decision per place they decide.
6. **The final panel counts each place of the review once, by where its decisions leave it** (its review's final state, the state `sent_entities` reads):
   - a place added with [A]: « ➕ Added », once, whatever is decided on it afterwards, because the end always writes it (Story 15.1, `models.py:653-657`);
   - any other place: « ✗ Rejected » if it ends rejected; if it is kept, « ✏️ Modified » when it sends a correction or a type change, a custom pseudonym too or not; else « 🔄 Custom Pseudonyms » when it carries a custom pseudonym; else « ✓ Confirmed »;
   - « Total entities to process » is the places written: every kept place and every added place;
   - a place still to review is counted in none of them (the « Still to review » line covers it, Story 10.13).
   The decision records may stay in the session for their readers above (the ADD records must), but no count of the panel depends on how many there are.
7. **« Validation complete. Processing N entities » counts each place once**: the message (`workflow.py:324-327`) counts the distinct places of `validated_entities`; `get_validated_entities` and `sent_entities` stay as they are. « Total entities to process » always equals it.
8. Every key decides the same places as today.

With this rule:

| Case | Question | Confirmation | Panel |
|---|---|---|---|
| sentA | « Accept all 2 unique PERSON entities (2 total occurrences)? » | « ✓ Accepted all 2 PERSON entities (2 total occurrences) » | Confirmed 2, Total 2 |
| sentR | « Reject all 2 unique PERSON entities (2 total occurrences)? » | « ✗ Rejected all 2 PERSON entities (2 total occurrences) » | Rejected 2, Total 0 |
| sentRA | « Accept all 2 unique … » | « ✓ Accepted all 1 PERSON entity (2 total occurrences) » | Confirmed 1, Rejected 1, Total 1 |
| partA | as today (2 unique) | « ✓ Accepted all 1 PERSON entity (2 total occurrences) » | Confirmed 1, Modified 1, Total 2 |
| partR | as today | « ✗ Rejected all 1 PERSON entity (2 total occurrences) » | Rejected 1, Modified 1, Total 1 |
| threeA | « Accept all 3 unique PERSON entities (3 total occurrences)? » | « ✓ Accepted all 3 PERSON entities (3 total occurrences) » | Confirmed 3, Total 3 |
| threeR | « Reject all 3 unique … » | « ✗ Rejected all 3 PERSON entities (3 total occurrences) » | Rejected 3, Total 0 |
| sentPR | « Reject all 2 unique PERSON entities (2 total occurrences)? » | as today (0) | as today |
| sentPSpace | none | none | Confirmed 2, Total 2 |
| twoRevisit, twoRevisitA | none, or as today | none, or as today | Confirmed 2, Total 2 |
| twoRevisitR, twoRevisitFlip | none, or as today | none, or as today | Confirmed 1, Rejected 1, Total 1 |
| twoEditRevisit | none | none | Confirmed 1, Modified 1, Total 2 |
| twoCustomRevisit | none | none | Confirmed 1, Custom Pseudonyms 1, Total 2 |
| twoEditCustom, twoCustomEdit | none | none | Confirmed 1, Modified 1, Total 2 |
| addLocSpace | none | none | Confirmed 2, Added 1, Total 3; « Processing 3 entities » |
| addLocA | as today | as today | Confirmed 2, Added 1, Total 3; « Processing 3 entities » |
| addLocR, addLocReject | as today | as today (addLocR) | Confirmed 2, Added 1, Total 3 (no « Rejected »: the added name is written); « Processing 3 entities », as today |
| every control | as today | as today | as today |

In every row, « Total entities to process » equals « Processing N entities », and both equal the places written. The nouns follow Story 19.2's `== 1` rule (« 1 PERSON entity »); no wording changes.

**Technology stack:** Python 3.11-3.13, Poetry, Typer, Rich, readchar, pytest. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12).

---

## Stories

### Story 20.1: The Command-Line Review Counts Right After Names Come Back

**Problem** (QA of Story 19.2, Observation; PM, 2026-12-07, `dfada07`, `r201\pm\logs\`): after [E] sends places back to the review (Story 10.19), Shift+A and Shift+R count each place sent back under two names and decide it twice. The question overstates the names (« 3 unique » for 2), and the confirmation overstates the places decided (« 4 » for 2, « 2 » for 1). The final panel counts decision records, so a place decided twice counts twice, after Shift on that path and after [P] then a second decision on any path; « Confirmed », « Rejected », « Modified », « Custom Pseudonyms » and « Total entities to process » then disagree with « Processing N entities ». « Processing N » itself counts a name added with [A] twice once it is confirmed or corrected (« Processing 4 » for 3 places, SM 2026-12-08, `base_addLocSpace`), although the end writes it once. What is decided and written is right.

**Scope (the SM writes the detailed story):**

- Rules 1 to 5 for Shift+A and Shift+R, in `validation/workflow.py`. The SM and the dev choose how (for example counting and deciding distinct places, or a `decided` set that grows inside the loop) and say why.
- Rule 6 for the panel, in `get_summary_stats` (`validation/models.py:827-853`) or where the SM shows it belongs; the panel's lines and wording in `ui.py` stay as they are. The decision records stay for their readers.
- Rule 7 for « Processing N », at the message (`workflow.py:324-327`); `get_validated_entities` and `sent_entities` unchanged.
- Runs after Story 20.2 (Order): the [P] cases after [E] or [T] (what the screen shows, and that Space keeps the change) are Story 20.2's tests; Story 20.1 counts those places in the panel (rule 6) and does not pin their screen.
- Every key decides the same places as today, on every path, including [P] back to the corrected name followed by Space, which today confirms the places sent back too (`p_sentPSpace`).
- No wording changes. English only: Lionel approves no text; the PO checks that only numbers changed.
- CHANGELOG `[Unreleased]` entry, shown to Lionel at STOP B.
- Out of scope: the counter « Entity k/N »; the panel's « Reviewed N unique » line; the desktop app; detection.

**Open questions:** none for Lionel. The method is the SM's and the dev's technical choice, recorded in the story.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix. The new tests are `xfail(strict=True, raises=AssertionError)` on the base, and pass after the fix (0 XPASS on the base). A broken harness fails with `pytest.fail("PRE: …")`, never an `AssertionError`, as in Story 19.2. At least:
   - through `_review_entities_by_type` and `_apply_correction`, as Story 19.2's `test_c13_c15_after_names_come_back` does: sentA, sentR, sentRA, partA, partR, threeA and sentPR, each asserting the whole question and the whole confirmation as in the rule's table, **one decision record per place** after Shift, and each place's final state;
   - the panel's numbers (`get_summary_stats`, or the panel's text) for every row of the rule's table with a panel, the [P] cases included (twoRevisit, twoRevisitA, twoRevisitR, twoRevisitFlip, twoEditRevisit, twoCustomRevisit, twoEditCustom, twoCustomEdit, sentPSpace), each with « Total entities to process » equal to « Processing N » and to the places written;
   - **names added with [A]**: [A] a name under a later type (« Talbe », LOCATION, as the SM's cases), then on it Space, Shift+A, [R] and Shift+R (addLocSpace, addLocA, addLocReject, addLocR): the Shift question and confirmation as today, the panel as the rule's table (« ➕ Added » once, no « Rejected » for it), and « Processing 3 entities »;
   - one run through `gdpr-pseudo process` (Typer's runner, detector replaced, real keys), for sentA, twoRevisit and addLocSpace: the Shift lines where there are any, the panel's « Total entities to process » and « Processing N entities », and the written file;
   - **controls** that pass on the base and after the fix: plainA, plainR, plainSpace, twoA, twoPA, sentSpace, sentReject, partSpace (their lines, panel and final states as today); each place's final state in every [P] case without [E] or [T] (the last decision wins, as today; [P] then Space still confirms the places sent back); the places written in every [A] case (all three, rejected or not, as today).
2. **Output:** pseudonyms change from run to run, so "the same written file" means the same places replaced and the same left in clear (or a fixed pseudonym assigner), never a byte-for-byte comparison.
3. **Existing tests** keep their expectations, except Story 19.2's two sent-back cases (`tests/unit/test_cli_singular_counts.py:669`, `:674`), whose expected question changes from « 3 unique PERSON entities » to « 2 unique PERSON entities » in the fix commit and nowhere else, by design. Their `_pre(totals == [1, 3])` stays. `tests/unit/test_validation_models.py` (one record per call; the summary tests) and `tests/unit/test_pending_names_cli.py:185` keep theirs.
4. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only `validation/workflow.py` and `validation/models.py` (another file of `validation/` only if the SM shows why in the story; `ui.py`'s texts unchanged). No change under `nlp/`, `pseudonym/` or `core/`; no accuracy run.
5. Full CI green; QA review; **Codex reviews the final head read-only, under the stopping rule written in the story** (below).
6. CHANGELOG `[Unreleased]` entry, shown to Lionel at STOP B.
7. **Before the release, Lionel's hand check** with `gdpr-pseudo process` in a terminal, steps the SM writes:
   - The SM first finds, with the real detector, a short invented text where one name is found in two forms shown as one name (« Entity 1/1 », « Also appears as: … »). Lionel presses [E], types a name that is in neither place, then Shift+A on the next name, and sees: the question counts 2 names and 2 occurrences, the confirmation 2, the panel « ✓ Confirmed: 2 » and « Total entities to process: 2 », then « Processing 2 entities »; the written file replaces both places.
   - On a text with two names, Lionel presses Space, [P], Space, Space, and sees « ✓ Confirmed: 2 » and « Total entities to process: 2 », then « Processing 2 entities ».
   - On the same text, Lionel adds with [A] a word of the text as a place, then confirms everything, and sees « ➕ Added: 1 », a « Total entities to process » equal to « Processing N entities », both equal to the names written.

**Codex stopping rule (the SM copies it into the story before the first review, as in Stories 15.1 to 19.2):**

1. **One** read-only `codex exec` review of the final head, after QA's PASS. Codex never writes code.
2. A **P0 or P1** finding gets one fix only if:
   - it shows one of these:
     - a count of the rule's table that does not read as the table;
     - a panel count that counts a place twice or misses a kept one, on any path;
     - « Processing N entities » that differs from the number of places written, or from « Total entities to process », on any path;
     - a message or count on any other path that differs from the base;
     - a decision, a final state or a written file that differs from the base, on any path;
     - a change outside the files of Acceptance 4;
   - and it passes the Overfitting Check: real user steps reach it.

   Then one fix, tests first if it changes behaviour, and **one** re-review of the new head.
3. **Every other finding** goes to the orchestrator, who tells Lionel. With his word it goes to `docs/BACKLOG.md` with its realism and a pull trigger, and the story ships.
4. **At most two Codex reviews.** After the second, the work stops and the orchestrator tells Lionel.
5. **Out of scope:** the counter « Entity k/N » and the « Reviewed N unique » line.

### Story 20.2: After [P], the Review Shows the Change Already Made

**Problem** (SM of Story 20.1, 2026-12-08, `dfada07`, `r201\sm\logs\base_*.log`): in the command-line review, after [E] or [T] on a name, going back with [P] shows the name as detected (its text, its type, a pseudonym drawn for it), while the review keeps the change. Space then keeps the hidden change, so the file gets what that screen never showed: after [T] LOCATION, the screen reads « Type: PERSON » and « → Pseudonym: Isaac Labbe », and the file gets a place pseudonym (`base_twoTypeRevisit`); after a correction that widens the name, the screen reads the old name, and the wider span is replaced (`base_efEditRevisit`). Cause: the screen is built from the detected entity only (`workflow.py:430-445`), `display_entity` has no row for a correction or a type change (`ui.py:315-358`), Space calls `mark_confirmed` (`workflow.py:481-485`), which leaves `modified_entity` in place (`models.py:526-535`), and the end sends it (`_sent_entity`, `models.py:685-686`). [C] is right today: the [P] screen shows the custom pseudonym (`workflow.py:440-443`).

**Lionel's decision** (2026-12-08, "yes, a"): the [P] screen shows the change, and Space accepts what is shown. Space after [P] does not cancel a change (option b, not chosen).

**Scope (the SM writes the detailed story):**

- When a place of the group shown already carries a correction or a type change, the screen shows:
  - the corrected text;
  - the new type;
  - the pseudonym that will actually be written for it.
- Story 11.5's rule holds on this screen too: the pseudonym shown is the one written.
- A group whose places differ (some corrected, some not, as in partA after [P], or a joined group whose places came back) shows each place's truth; the SM shows how, with a probe of that case.
- Every key's end state and every written file stay as today, on every path. Only the screen changes, so that Space accepts exactly what is shown. [C], [R], Shift+A and Shift+R decide as today.
- Any new English text on that screen (a row label, for example) is checked by the PO. Lionel approves no text, as the command line is English only.
- CHANGELOG `[Unreleased]` entry, shown to Lionel at STOP B.
- Out of scope: the counts (Story 20.1); the desktop app; detection; what a first visit shows.

**Open questions:** none for Lionel. How the screen shows the change, and the English, are the SM's and the PO's.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix; the new tests are `xfail(strict=True, raises=AssertionError)` on the base and pass after the fix, with PRE guards. At least, through the real review (`_review_entities_by_type`, and one run through `gdpr-pseudo process`):
   - after [T] then [P] (`base_twoTypeRevisit`): the screen shows the new type and the pseudonym that the file holds;
   - after [E] then [P], a correction found at the place (`base_efEditRevisit`) and one found nowhere (`base_twoEditRevisit`): the screen shows the corrected text and the pseudonym that the file holds;
   - after [E], [P] then [C], and [C], [P] then [E] (`base_twoEditCustom`, `base_twoCustomEdit`): the screen and the file agree;
   - a group with places in different states after [P] (the SM's case).
2. **Controls**, passing on the base and after the fix: the SM's cases' end states, places written and pseudonyms, for every key after [P]; [C] then [P] (`base_twoCustomRevisit`), whose screen already shows « → Pseudonym: Quilla Dorn »; a first visit of every group, whose screen is unchanged.
3. Output compared as places replaced and left in clear and as the pseudonym on screen equal to the one in the file, never byte for byte across runs.
4. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only `validation/workflow.py` and `validation/ui.py` (another file of `validation/` only if the SM shows why). No change under `nlp/`, `pseudonym/` or `core/`; no accuracy run.
5. Full CI green; QA review; **Codex reviews the final head read-only, under the stopping rule written in the story**, built as Story 20.1's: a P0 or P1 finding gets one fix only if it shows a [P] screen that differs from what is written, an end state or written file that differs from the base, or a change outside the files of Acceptance 4, and passes the Overfitting Check; at most two reviews.
6. CHANGELOG `[Unreleased]` entry, shown to Lionel at STOP B.
7. **Before the release, Lionel's hand check** with `gdpr-pseudo process` in a terminal, steps the SM writes: on a text with two names, [T] LOCATION on the first, [P], and the screen shows LOCATION and a place pseudonym; Space, Space; the file holds that same pseudonym. Then the same with [E] and a longer name.

---

## Process for Every Story

- Tests first on CI: a tests-first commit and a draft PR before the fix.
- QA review.
- Codex reviews the final head read-only, under the stopping rule. Codex only reviews. Claude BMAD agents write the code. If Codex cannot run, the work stops and Lionel is told.

---

## Order

- Nothing in flight touches `validation/`: the last changes there are Story 19.2 (`6910a4b`) and Story 15.1 (`4c40dc2`), both merged (`git log origin/main -- gdpr_pseudonymizer/validation/`, 2026-12-07). Epic 19 is Done.
- **Story 20.2 first, then Story 20.1** (the orchestrator, 2026-12-08). Story 20.1's [P] cases would otherwise be written against the screen Story 20.2 changes and pin the defect; after 20.2, Story 20.1's SM re-measures the [P] cases on 20.2's head.
- Both change `validation/workflow.py`; 20.1 rebases on 20.2 and re-runs 20.2's tests.
- The only other shared file is `CHANGELOG.md` `[Unreleased]`: the second story puts its entry next to the first.

---

## Release

Stories 20.2 and 20.1 land on main, in that order, each with its CHANGELOG `[Unreleased]` entry, and ship with the next release, none planned. Before that release, Lionel checks both by hand (each story's Acceptance 7). No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] Every key decides the same places as today; each place ends in the same state; the written files replace the same places.
- [ ] Story 20.1: no wording changes; only the numbers of the rule's table change. Story 20.2: only the [P] screen after [E] or [T] changes, its new English checked by the PO.
- [ ] Every count of the controls reads as today; a panel where each place was decided once and none was added with [A] reads as today.
- [ ] The decision records the end reads (the ADD records) are kept.
- [ ] No change to detection, pseudonyms, the database, the audit log, the desktop app, or the command line's exit codes and output encoding (Story 18.1).

## Risk Mitigation

- **Primary risks:**
  - Story 20.2: a screen fix that changes what Space decides after [P] (Lionel chose to keep the change, option a), or a pseudonym on screen that the end does not write.
  - Story 20.1: a « Processing N » fix inside `sent_entities` or `get_validated_entities`, which Story 15.1's mark reads.
  - A fix that removes the places sent back from the corrected group, which changes what [P] then Space decides.
  - A panel fix that drops the decision records, which `sent_entities` needs for names added with [A] and Shift needs for `decided`.
  - A panel fix that changes a count where each place was decided once (a correction, a custom pseudonym, a type change, a name added by hand).
  - A count fixed for Shift+A and left for Shift+R, or the reverse.
  - The question's « N unique » computed once when the type's review starts, which goes stale when places come back (Story 19.2's REQ-192-01).
- **Mitigation:**
  - Story 20.2's controls (end states and files as on the base) and its screen-equals-file assertions.
  - The controls of Acceptance 1, the [P] cases' final states among them.
  - Existing tests keep their expectations (Acceptance 3), and the [A] cases of Acceptance 1.
  - Every case is tested for Accept and for Reject.
  - The cases count names after places came back, on the key that asks.
- **Rollback plan:** revert the story's merge commit; nothing is stored differently, and nothing is released until Lionel's go.

## Observations (outside this epic, for Lionel to decide if he wants)

- **Two pseudonyms for one name written two ways** (« MEZOR », « Mézor »): known and decided (Story 10.19, Lionel's Q1, Follow-ups (a)); seen in every case of the probe, with or without a correction.

## Definition of Done

- [ ] Story 20.2 merged: after [E] or [T], the [P] screen shows the corrected text, the new type and the pseudonym written, and Space accepts what is shown; every end state and written file as on the base; CHANGELOG `[Unreleased]` entry
- [ ] Story 20.1 merged: after names come back to the command-line review, Shift+A and Shift+R ask, confirm and record the counts of the rule; the final panel and « Processing N » count each place once on every path, [P] and [A] included; every decision and written file as on the base; CHANGELOG `[Unreleased]` entry
- [ ] Each story: tests-first commit and draft PR, QA review, read-only Codex review of the final head under the stopping rule
- [ ] No regression in existing features (full CI green)
- [ ] Before the next release: Lionel's hand check passes

---

## Story Manager Handoff

"Please write Story 20.2, then Story 20.1, for this epic (Lionel, 2026-12-07: "yes small story"; the [P] case of the panel added by the orchestrator under Lionel's rule that old bugs get fixed, same cause; Lionel, 2026-12-08: "yes, a", the [P] screen shows the change; the orchestrator's four decisions of 2026-12-08 on Story 20.1's counting). Key considerations for Story 20.2:

- After [E] or [T], [P] shows the detected name (`workflow.py:430-445`, `ui.py:315-358`) while Space keeps the change (`models.py:526-535`, `:685-686`). Make the screen show the corrected text, the new type and the pseudonym written (Story 11.5's rule); change no key's end state and no written file.
- Your cases: `rgpd-analysis\r201\sm\logs\base_*.log` (twoTypeRevisit, efEditRevisit, twoEditRevisit, twoEditCustom, twoCustomEdit; twoCustomRevisit as the control that is right today). Add a group whose places differ.
- New English on the screen is checked by the PO. Tests first, xfail strict, PRE guards; QA; Codex under the stopping rule; Lionel's hand check.

Key considerations for Story 20.1:

- This changes counts in the command-line review: Shift+A and Shift+R after [E] sends places back (Story 10.19, `validation/workflow.py:507-508`), the final panel on every path, and « Processing N ». Nothing else: no wording, no decision, no detection.
- The cause: a place counted once per group or decision record that holds it. A place sent back stays in the corrected group and is also in its new group; `len(entity_groups)` (`:628`, `:656`) counts both groups; the loops `:636-640` and `:664-668` decide and count the place twice, because `decided` (`:632-634`, `:660-662`) is read once before the loop. The panel (`models.py:834-839`) counts decision records, so any place decided twice, after Shift or after [P], counts twice.
- The PM's measurements and the rule's table are in this epic; the probe is `rgpd-analysis\r201\pm\pm201.py`. Re-measure on your base with your own probe; do not trust a probe that skips the real keys.
- Keep every decision as today, including [P] back to the corrected name then Space, and the last decision winning after [P].
- The panel counts each place once by its review's final state (rule 6): a place added with [A] once as Added, whatever is decided on it; a correction with a custom pseudonym as Modified. Keep the decision records for their readers (`workflow.py:633`, `:661`; `models.py:667-671`).
- « Processing N » counts distinct places at the message (`workflow.py:324-327`, rule 7); `get_validated_entities` and `sent_entities` unchanged; « Total entities to process » equals it.
- Write after Story 20.2 is merged and re-measure the [P] cases on its head; the [P] screen after [E] or [T] is 20.2's.
- Leave the counter « Entity k/N », « Reviewed N unique » and the Shift lines on a name added with [A] unchanged.
- Tests first, xfail strict with `raises=AssertionError`, PRE guards, the controls of Acceptance 1, runs through `process`; Story 19.2's two sent-back expectations change in the fix commit only.
- Re-run the blind check on your final test strings.
- English only; the PO checks that only numbers changed. CHANGELOG entry to Lionel at STOP B.
- Next release; QA; read-only Codex review under the stopping rule; Lionel's hand check before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave every count of the command-line review true to the places it decides, whatever path the user takes."
