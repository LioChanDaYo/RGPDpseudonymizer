# Epic 20: The Command-Line Review Counts Right After Names Come Back - Brownfield Enhancement

**Epic Goal:** In the command-line review (`process`, `batch --workers 1`), after a correction with [E] sends places back to the review as their own names, Shift+A and Shift+R ask about the right number of names, report the right number of places decided, and record one decision per place when Shift+A or Shift+R decides them, so the final summary panel then agrees with « Validation complete. Processing N entities » (a name decided again after [P] aside, Observation 1). Today, with one name written « MEZOR » and « Mézor » and a correction found at neither place, Shift+A asks « Accept all 3 unique PERSON entities (2 total occurrences)? », confirms « ✓ Accepted all 4 PERSON entities (2 total occurrences) », and the panel reads « ✓ Confirmed: 4 » and « Total entities to process: 4 » before « Processing 2 entities ». What is decided and written is already right; only the counts are wrong.

**Target Release:** the next release (none is planned). No tag and no PyPI release without Lionel's explicit go.
**Predecessor:** Epic 19 (Stories 19.1 and 19.2, Done on main `dfada07`). Epics 12, 13, 14, 15, 17, 18 and 19 also target the next release.
**Successor:** none planned. Epics 8 (v2.4) and 9 (v3.0) are unchanged.

**Why a new epic (PM, 2026-12-07):** QA found it while reviewing Story 19.2 and recorded it outside that story's scope: `docs/stories/19.2.cli-singular-counts.story.md` l.1078-1080 (« Observation (outside this story, for Lionel) ») and the re-review l.1123-1125. Story 19.2 changed the nouns next to a count; it did not change the counts.

---

## Scope Rule

One story, Story 20.1: on the path where a correction sends places back to the review, Shift+A and Shift+R count each place once and decide each place once. Nothing else. Out of scope: any wording (only numbers change); the review counter « Entity 2/3 »; the panel's « Reviewed N unique » line; the final panel after a name is decided again by going back with [P] (Observation 1); the desktop app; detection, pseudonyms, the database, the audit log and the written files.

Lionel's decision, word for word:

- **Lionel, 2026-12-07.** The question asked: "Should this go into its own small story (first check whether more than the numbers is wrong, then fix), rather than onto the backlog?" The context he was given: on the CLI review, a correction not found in the text sends places back; Shift+A/R then asks « Accept all 3 unique PERSON entities (2 total occurrences)? » and confirms « ✓ Accepted all 4 PERSON entities (2 total occurrences) »; every time on that path; predates 19.1/19.2. His answer: "yes small story". (Orchestrator's decision log, word for word.)

What it means: the PM first checked whether more than the numbers is wrong (next section). The decisions and the written files are right; the numbers are wrong in three places (the prompt, the confirmation, the final panel), all from one cause. Story 20.1 fixes the numbers. It changes no decision: every key decides the same places as today.

---

## Existing System Context

PM checked on origin/main `dfada07`, 2026-12-07. The probe ran a copy of the package taken with `git archive dfada07` into `C:\Users\devea\Documents\GitHub\rgpd-analysis\r201\pm\pkg\` (LF), with the venv's `python.exe -I -B` from `r201\pm\scratch\`, a scratch home and a scratch database per run. It drives the real `gdpr-pseudo process` (and `batch --workers 1`) through Typer's runner, as QA's `r192\qa\qa_stale.py` did: the detector is replaced so that it finds the invented names given, the keys go through `readchar.readkey`, the typed text through `Prompt.ask`, every confirmation is answered yes. A wrapper around `_review_entities_by_type` keeps the session, so the probe lists every place with its final state, every decision recorded, and the written file. Script `pm201.py`, runners `pm201.bat` and `pm201b.bat`, one log per case in `logs\` (`p_<case>.log`, `b_<case>.log`); 21 runs, all exit 0, every key used, no extra key read.

The invented words are Story 10.19's pair « MEZOR » and « Mézor » and Story 19.2's « Vorlan Mestrix » and « Zorbal Quentrix » (both blind-checked in Story 19.2); « Talbe » (case partA) is new and was not blind-checked by the PM: the SM re-runs the blind check on the final test strings.

**The path (Story 10.19).**

- The review shows the names of one type as a list of groups, `entity_groups` (`validation/workflow.py:409`). A joined group holds one name written in several forms, for example « MEZOR » and « Mézor ».
- [E] on a joined group calls `_apply_correction` (`:507`). A place where the correction is found is corrected (`mark_modified`, `:928`). A place where it is not found is left undecided and comes back to the review as its own name: `_apply_correction` returns new groups made of those places (`:910-916`, `:929-937`), and `:508` inserts them into `entity_groups` right after the corrected group.
- The corrected group stays in the list with every one of its places: `_apply_correction` never removes a place from `group.occurrences`. So each place sent back is listed twice: in the corrected group and in its new group. [P] can return to the corrected group (probe `sentPSpace`: « group 1 of 3 »).

**Where each number comes from.**

| Number | Source | Today on this path |
|---|---|---|
| « N unique » in the Shift+A / Shift+R question | `len(entity_groups)`, `workflow.py:628` (Accept), `:656` (Reject) | counts the corrected group and each group sent back, so a place sent back counts under two names |
| « M total occurrences » in the question and in the confirmation | `total_occurrences`, computed once when the type's review starts, `:415`, printed at `:629`, `:644`, `:657`, `:672` | the places of the type; **right** |
| « Accepted all N » / « Rejected all N » | `affected`, `:635-640` (Accept), `:663-668` (Reject) | the loop walks every group and decides every listed place not in `decided`, a list taken once before the loop (`:632-634`, `:660-662`). A place listed in two groups is decided and counted twice |
| The final panel's « ✓ Confirmed », « ✗ Rejected », « ✏️ Modified », « Total entities to process » | `get_summary_stats`, `validation/models.py:834-839`, counts decision records; `mark_confirmed` and `mark_rejected` add one record per call (`models.py:529`, `:546`); the panel sums them (`validation/ui.py:427-432`, `:453-456`, `:466`) | the second decision of each place sent back adds a second record |
| « Validation complete. Processing N entities » | `len(validated_entities)`, `workflow.py:324-327`, one per place kept | right |

**What the probe measured** (summary lines only; « … » is the same text as the line above it):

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
| `b_sentA`, `b_sentR` | sentA and sentR through `batch --workers 1` | as sentA, sentR | as sentA, sentR | as sentA, sentR | 2, 0 |

Controls, where today's numbers are right:

| Case | Keys | Today |
|---|---|---|
| plainA, plainR | the same text, no correction, Shift+A or Shift+R | « Accept all 1 unique PERSON entity (2 total occurrences)? », « ✓ Accepted all 2 PERSON entities (2 total occurrences) », Confirmed 2; the same for Reject |
| plainSpace | Space | Confirmed 2 |
| twoA | « Zorbal Quentrix et Vorlan Mestrix ont signé. », Space, Shift+A | « Accept all 2 unique PERSON entities (2 total occurrences)? », « ✓ Accepted all 1 PERSON entity (2 total occurrences) », Confirmed 2 |
| sentSpace, sentReject | as sentA, then Space twice, or [R] twice (no Shift) | Confirmed 2 or Rejected 2, Total 2 or 0; one decision per place |
| partSpace | as partA, then Space | Confirmed 1, Modified 1, Total 2 |

**Decisions and written files: right in every case.**

- Each place ends in the state its keys give it: in sentA both places are confirmed and both are replaced in the file; in sentR both are rejected and the file is unchanged (« MEZOR a signé. Mézor valide. »); in sentRA « MEZOR » stays rejected and only « Mézor » is replaced; in partA « Mézor » keeps its correction (« Mézor Talbe », 15-26, replaced whole) and « MEZOR » is confirmed. The equivalent cases with ordinary keys end in the same states (sentSpace, sentReject, partSpace).
- No place is missed, and no place gets two different decisions. A place decided before Shift keeps its decision (sentRA, partA, sentPR), because `decided` is read before the loop and the second pass repeats the same action.
- What is wrong besides the two printed counts: each place sent back gets two identical decision records (« DECISIONS PER PLACE: 'MEZOR'@0: 2, 'Mézor'@15: 2 » in sentA). `user_decisions` is read only at `workflow.py:633`, `:661` and in `models.py` (`get_pending_entities` `:513`, the ADD records in `sent_entities` `:667-671`, `get_summary_stats` `:834-839`), nowhere else in `gdpr_pseudonymizer/`. So no mapping row, audit entry or written file depends on it; the log line `entities_saved_batch` reads `count: 2` in sentA. Only the final panel shows the doubled records.
- The two pseudonyms for « MEZOR » and « Mézor » in the written file (sentA: « Reine Paiva a signé. Ernest Laine valide. ») also occur in every control with no correction (plainA, plainSpace). That is the known "one pseudonym per spelling" (Story 10.19, Lionel's Q1, Follow-ups (a)), unrelated to this path.

**Other paths.**

- Ordinary keys (Space, [R], [E], [C], [T]) on a group sent back decide that group's own places, once each: the numbers and the panel are right (sentSpace, sentReject, partSpace).
- `batch --workers 1` reaches the same code (`cli/commands/batch.py:621` → `core/document_processor.py:604` → `run_validation_workflow`) and prints the same numbers (`b_sentA`, `b_sentR`). `batch` without a review (`batch.py:129`, `skip_validation=True`) shows no review.
- The desktop app does not run `_review_entities_by_type`; it calls only static helpers of `ValidationWorkflow` (`gui/models/validation_state.py`). Not reached.
- Places come back only from a joined group: a group with no `joined_parts` keeps the old span when the correction is not found (`:918-919`) and sends nothing back.

**Checked, and out of scope:**

- **The review counter « Entity 2/3 »** (`display_entity` gets `group_index + 1` and `len(entity_groups)`, `:459-460`): a position in the list that [N] and [P] walk, which still holds the corrected name's own screen. It stays as it is, and Story 19.2's test keeps its `_pre(totals == [1, 3])`.
- **The panel's « Reviewed 1 unique entity (applied to 2 total occurrences) »** (`get_summary_stats` `:843`, `ui.py:441-449`): it counts the names as the detector found them, like the summary screen's « Total entities detected: 2 (1 unique) » at the start. It does not change.
- **A name decided again after [P]** (Observation 1): the panel counts it twice on any path, with or without Shift and with or without places sent back (`p_twoRevisit`, `p_sentPSpace`).

**The right numbers, in plain terms.** In sentA the document holds 2 places of one person, written two ways. After the correction found at neither place, the review holds 2 names, « MEZOR » and « Mézor », of 1 place each. Shift+A should ask « Accept all 2 unique PERSON entities (2 total occurrences)? », confirm « ✓ Accepted all 2 PERSON entities (2 total occurrences) », and the panel should read « ✓ Confirmed: 2 » and « Total entities to process: 2 », as « Processing 2 entities » says.

**The rule (proposed by the PM):**

1. Every place is counted once, however many groups of the review list it.
2. A place sent back counts under the name it came back as and no longer under the corrected name; a corrected name with no place left of its own is not counted.
3. The question's « N unique » is the number of names of the type, counted by 1 and 2, decided or not (today's meaning). « M total occurrences » is the number of places of the type (today's number).
4. « Accepted all N » and « Rejected all N » count the places that this key decides now, each once. A place already decided is neither counted nor changed (today's meaning).
5. Shift+A and Shift+R record one decision per place they decide. So, on this path, the panel counts each place once.
6. Every key decides the same places as today.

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
| every control | as today | as today | as today |

The nouns follow Story 19.2's `== 1` rule (« 1 PERSON entity »); no wording changes.

**Technology stack:** Python 3.11-3.13, Poetry, Typer, Rich, readchar, pytest. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12).

---

## Stories

### Story 20.1: The Command-Line Review Counts Right After Names Come Back

**Problem** (QA of Story 19.2, Observation; PM, 2026-12-07, `dfada07`, `r201\pm\logs\`): after [E] sends places back to the review (Story 10.19), Shift+A and Shift+R count each place sent back under two names and decide it twice. The question overstates the names (« 3 unique » for 2), the confirmation overstates the places decided (« 4 » for 2, « 2 » for 1), and the final panel overstates « Confirmed », « Rejected » and « Total entities to process », which then disagree with « Processing N entities ». What is decided and written is right.

**Scope (the SM writes the detailed story):**

- The rule above, for Shift+A and Shift+R, in `validation/workflow.py`. The SM and the dev choose how (for example counting and deciding distinct places, or a `decided` set that grows inside the loop) and say why.
- Every key decides the same places as today, on every path, including [P] back to the corrected name followed by Space, which today confirms the places sent back too (`p_sentPSpace`).
- No wording changes. English only: Lionel approves no text; the PO checks that only numbers changed.
- CHANGELOG `[Unreleased]` entry, shown to Lionel at STOP B.
- Out of scope: the counter « Entity k/N »; the panel's « Reviewed N unique » line; `get_summary_stats` and the panel code (`models.py:827-853`, `ui.py:414-480`), so the [P] case of Observation 1 stays as it is unless Lionel says otherwise; the desktop app; detection.

**Open questions:** Observation 1, for Lionel before the SM writes the story. Nothing else: the method is the SM's and the dev's technical choice, recorded in the story.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix. The new tests are `xfail(strict=True, raises=AssertionError)` on the base, and pass after the fix (0 XPASS on the base). A broken harness fails with `pytest.fail("PRE: …")`, never an `AssertionError`, as in Story 19.2. At least:
   - through `_review_entities_by_type` and `_apply_correction`, as Story 19.2's `test_c13_c15_after_names_come_back` does: sentA, sentR, sentRA, partA, partR, threeA and sentPR, each asserting the whole question and the whole confirmation as in the rule's table, **one decision record per place** after Shift, and each place's final state;
   - one run through `gdpr-pseudo process` (Typer's runner, detector replaced, real keys), for sentA: the question, the confirmation, the panel's « ✓ Confirmed: 2 » and « Total entities to process: 2 », and the written file with both places replaced;
   - **controls** that pass on the base and after the fix: plainA, plainR, twoA, sentSpace, sentReject, partSpace (their lines, panel and final states as today); `p_sentPSpace` (each place's final state: [P] then Space still confirms the places sent back; its panel stays as today, « ✓ Confirmed: 4 »); and `p_twoRevisit`, which pins today's panel « ✓ Confirmed: 3 » after [P], so the scope cannot widen without Lionel's word (Observation 1).
2. **Output:** pseudonyms change from run to run, so "the same written file" means the same places replaced and the same left in clear (or a fixed pseudonym assigner), never a byte-for-byte comparison.
3. **Existing tests** keep their expectations, except Story 19.2's two sent-back cases (`tests/unit/test_cli_singular_counts.py:669`, `:674`), whose expected question changes from « 3 unique PERSON entities » to « 2 unique PERSON entities » in the fix commit and nowhere else, by design. Their `_pre(totals == [1, 3])` stays.
4. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only `validation/workflow.py` (another file of `validation/` only if the SM shows why in the story). No change under `nlp/`, `pseudonym/` or `core/`; no accuracy run.
5. Full CI green; QA review; **Codex reviews the final head read-only, under the stopping rule written in the story** (below).
6. CHANGELOG `[Unreleased]` entry, shown to Lionel at STOP B.
7. **Before the release, Lionel's hand check** with `gdpr-pseudo process` in a terminal, steps the SM writes. The SM first finds, with the real detector, a short invented text where one name is found in two forms shown as one name (« Entity 1/1 », « Also appears as: … »). Lionel presses [E], types a name that is in neither place, then Shift+A on the next name, and sees: the question counts 2 names and 2 occurrences, the confirmation 2, the panel « ✓ Confirmed: 2 » and « Total entities to process: 2 », then « Processing 2 entities »; the written file replaces both places.

**Codex stopping rule (the SM copies it into the story before the first review, as in Stories 15.1 to 19.2):**

1. **One** read-only `codex exec` review of the final head, after QA's PASS. Codex never writes code.
2. A **P0 or P1** finding gets one fix only if:
   - it shows one of these:
     - a count of the rule's table that does not read as the table;
     - a message or count on any other path that differs from the base;
     - a decision, a final state or a written file that differs from the base, on any path;
     - a change outside the files of Acceptance 4;
   - and it passes the Overfitting Check: real user steps reach it.

   Then one fix, tests first if it changes behaviour, and **one** re-review of the new head.
3. **Every other finding** goes to the orchestrator, who tells Lionel. With his word it goes to `docs/BACKLOG.md` with its realism and a pull trigger, and the story ships.
4. **At most two Codex reviews.** After the second, the work stops and the orchestrator tells Lionel.
5. **Out of scope:** the counter « Entity k/N », the « Reviewed N unique » line, and Observation 1.

---

## Process for Every Story

- Tests first on CI: a tests-first commit and a draft PR before the fix.
- QA review.
- Codex reviews the final head read-only, under the stopping rule. Codex only reviews. Claude BMAD agents write the code. If Codex cannot run, the work stops and Lionel is told.

---

## Order

- Nothing in flight touches `validation/`: the last changes there are Story 19.2 (`6910a4b`) and Story 15.1 (`4c40dc2`), both merged (`git log origin/main -- gdpr_pseudonymizer/validation/`, 2026-12-07). Epic 19 is Done.
- The only file shared with another story is `CHANGELOG.md` `[Unreleased]`: whichever lands second puts its entry next to the other.

---

## Release

Story 20.1 lands on main with its CHANGELOG `[Unreleased]` entry and ships with the next release, none planned. Before that release, Lionel checks it by hand (Acceptance 7). No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] Every key decides the same places as today; each place ends in the same state; the written files replace the same places.
- [ ] No wording changes; only the numbers of the rule's table change.
- [ ] Every count off this path reads as today, including the controls and the [P] case of Observation 1.
- [ ] No change to detection, pseudonyms, the database, the audit log, the desktop app, or the command line's exit codes and output encoding (Story 18.1).

## Risk Mitigation

- **Primary risks:**
  - A fix that removes the places sent back from the corrected group, which changes what [P] then Space decides.
  - A fix in `get_summary_stats` that also changes the [P] case, a scope Lionel has not given.
  - A count fixed for Shift+A and left for Shift+R, or the reverse.
  - The question's « N unique » computed once when the type's review starts, which goes stale when places come back (Story 19.2's REQ-192-01).
- **Mitigation:**
  - The controls of Acceptance 1, `p_sentPSpace` and `p_twoRevisit` among them.
  - Every case is tested for Accept and for Reject.
  - The cases count names after places came back, on the key that asks.
- **Rollback plan:** revert the story's merge commit; nothing is stored differently, and nothing is released until Lionel's go.

## Observations (outside this epic, for Lionel to decide if he wants)

1. **A name decided again after [P].** In the command-line review, going back with [P] and deciding a name again records a second decision, and the final panel counts both: two names confirmed, one of them twice, read « ✓ Confirmed: 3 » and « Total entities to process: 3 », then « Processing 2 entities » (`p_twoRevisit`: Space, [P], Space, Space). Nothing written is wrong. The same cause makes the panel read « Confirmed: 4 » for 2 places when [P] returns to a corrected name whose places came back (`p_sentPSpace`). Story 20.1 does not change it (Scope); if Lionel wants it, it can join Story 20.1 before the SM writes it, or go to the backlog.
2. **Two pseudonyms for one name written two ways** (« MEZOR », « Mézor »): known and decided (Story 10.19, Lionel's Q1, Follow-ups (a)); seen in every case of the probe, with or without a correction.

## Definition of Done

- [ ] Story 20.1 merged: after names come back to the command-line review, Shift+A and Shift+R ask, confirm and record the counts of the rule; every decision and written file as on the base; CHANGELOG `[Unreleased]` entry
- [ ] Tests-first commit and draft PR, QA review, read-only Codex review of the final head under the stopping rule
- [ ] No regression in existing features (full CI green)
- [ ] Before the next release: Lionel's hand check passes

---

## Story Manager Handoff

"Please write Story 20.1 for this epic (Lionel, 2026-12-07: "yes small story"). Key considerations:

- This changes counts in the command-line review (`validation/workflow.py`, Shift+A and Shift+R) after [E] sends places back (Story 10.19, `:507-508`). Nothing else: no wording, no decision, no detection.
- The cause: a place sent back stays in the corrected group and is also in its new group. `len(entity_groups)` (`:628`, `:656`) counts both groups; the loops `:636-640` and `:664-668` decide and count the place twice, because `decided` (`:632-634`, `:660-662`) is read once before the loop; the second decision record inflates the final panel (`models.py:834-839`).
- The PM's measurements and the rule's table are in this epic; the probe is `rgpd-analysis\r201\pm\pm201.py`. Re-measure on your base with your own probe; do not trust a probe that skips the real keys.
- Keep every decision as today, including [P] back to the corrected name then Space.
- Leave `get_summary_stats`, the panel, the counter « Entity k/N » and « Reviewed N unique » unchanged, unless Lionel answers Observation 1 before you write.
- Tests first, xfail strict with `raises=AssertionError`, PRE guards, the controls of Acceptance 1, one run through `process`; Story 19.2's two sent-back expectations change in the fix commit only.
- Re-run the blind check on your final test strings (« Talbe » is new).
- English only; the PO checks that only numbers changed. CHANGELOG entry to Lionel at STOP B.
- Next release; QA; read-only Codex review under the stopping rule; Lionel's hand check before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave every count of the command-line review true to the places it decides, after names come back as before."
