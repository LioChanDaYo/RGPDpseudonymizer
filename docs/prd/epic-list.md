# Epic List

### Epic 0: Pre-Sprint Preparation (Week -1 to 0)

**Goal:** Prepare test data and development environment foundation to enable Epic 1 to start without blockers, validating basic NLP library viability before full sprint work begins.

---

### Epic 1: Foundation & NLP Validation (Week 1-4)

**Goal:** Select and validate NLP library against accuracy criteria, establish CI/CD infrastructure, and deliver a working "walking skeleton" CLI command that demonstrates basic end-to-end pseudonymization capability for early validation.

---

### Epic 2: Core Pseudonymization Engine (Week 4-8)

**Goal:** Implement production-quality compositional pseudonymization logic with encrypted mapping tables and audit trails, enabling consistent entity replacement across documents while validating architectural scalability for batch processing.

---

### Epic 3: CLI Polish & Batch Processing (Week 11-13)

**Goal:** Complete the pseudonymization engine with LOCATION/ORG support, deliver production-ready batch processing CLI, and provide comprehensive user documentation for v1.0 MVP launch.

---

### Epic 4: Launch Readiness & LLM Validation (Week 14)

**Goal:** Validate LLM utility preservation with real AI services, complete comprehensive documentation package, achieve all NFR quality thresholds, and prepare for confident v1.0 MVP launch with full user support.

---

### Epic 5: v1.1 — Quick Wins & GDPR Compliance ✅ COMPLETE (2026-02-15)

**Goal:** Address deferred alpha/beta feedback, close the GDPR Article 17 compliance gap, improve pseudonym quality and NER accuracy, translate documentation for the French-speaking primary audience, and add PDF/DOCX format support.

---

### Epic 6: v2.0 — Desktop GUI & Broader Accessibility ✅ COMPLETE (2026-03-04)

**Goal:** Expand beyond CLI-only users to the primary growth market — non-technical professionals who need GDPR-compliant pseudonymization but lack command-line comfort — by delivering a cross-platform desktop GUI, standalone executables, French-first internationalization, and WCAG AA accessibility.

---

### Epic 7: v2.1 — GUI Polish, Excel Support & NER Accuracy

**Goal:** Refine the v2.0 desktop GUI based on real user feedback, add Excel/CSV format support for the HR/compliance audience, introduce a neutral pseudonym theme, and improve NER accuracy through regex pattern expansion.

---

### Epic 8: v2.4 — Output Format Preservation & Auto-Update

**Goal:** Enable pseudonymized documents to retain their original format (PDF->PDF, DOCX->DOCX) instead of flattening to plaintext, and implement an auto-update mechanism for standalone executable users.

---

### Epic 9: v3.0 — NLP Accuracy & Intelligence

**Goal:** Transform the pseudonymization engine from "good enough with mandatory validation" to "trustworthy with optional validation" (PARKED — requires Lionel's decision) by fine-tuning a French NER model to 70-85% F1, implementing confidence-based auto-validation (PARKED — requires Lionel's decision), and adding coreference resolution.

> **Sequencing:** Epic 10 precedes Epic 9. Epic 9 starts from Epic 10's merged close-out baseline. The optional no-validation mode, training on users' validation data and crowdsourced annotation are PARKED pending Lionel's decision (see Epic 9 file).

---

### Epic 10: v2.3 — Detection Precision Quick Wins (re-opened for release blockers, Lionel 2026-10-16: Stories 10.12 to 10.18; 10.1 to 10.11 complete 2026-10-15)

**Goal:** Raise detection precision and benchmark trustworthiness with local, deterministic changes (benchmark repair + held-out set, same-type overlap dedup, ORG role filter, LOCATION noise and name-boundary rules, salutation and org-plus-country handling), without lowering recall. Baseline: F1 58.53% at commit `fceef65` (CI run 37013929807). Sequenced before Epic 9; no release inside the epic.

---

### Epic 11: v2.3.1 — Maintenance Fixes

**Goal:** Raise the Python floor to 3.11 so a dependency refresh can close the open Dependabot alerts on `poetry.lock` (Lionel, 2026-11-05), test Python 3.13 in CI so it is not untested anymore (Lionel, 2026-11-05), and fix the two v2.3.0 release-review bugs: custom pseudonyms refused at finalization, and the import "replace" answer ignored (Lionel, 2026-11-04); fix the passphrase traps and the hardcoded version label found by Lionel's hand check of a 2.3.1 desktop build; fix a real leak, a generated pseudonym that reuses a word of the document, and two people given one pseudonym through values shared by the first-name and last-name lists; and let users find and replace stored pseudonyms that leak a word of their own name (Lionel, 2026-11-10). The review-list fix moves to v2.3.2. Nothing else enters 2.3.1; no tag or PyPI release without Lionel's explicit go.

---

### Epic 12: Windows Installer Uses Its Own Folder (next release, none planned)

**Goal:** The Windows installer always installs into a folder of its own whose name is « GDPR Pseudonymizer », and the uninstaller removes only the files the installer put there, then the folder only if it is empty, so neither can delete a file the installer did not put there (Lionel, 2026-11-18). An upgrade from an install in a hand-typed folder goes into a new subfolder, leaves the old copy untouched, and says so during the installation. Windows installer only; lands on main first; no tag or PyPI release without Lionel's explicit go.

---

### Epic 16: English Labels That Show in French (next release, none planned)

**Goal:** In the desktop app set to English, every text shows English. Story 16.1: the 29 labels whose English translation already exists show that English (review screen, passphrase window, back and continue buttons, step bar). Today their key in `en.ts` was extracted with a broken `\u` escape (`Ajouter comme entitu00e9`), so the English is never found and the French shows, at 31 places in the code (PM, 2026-11-23, `1bb6f57`). Story 16.1 fixes the keys in `en.ts` and `fr.ts`, puts back the symbol in the 9 English translations that hold the same broken escape (« Continue ▶ », « ◀ Back »…), gives English to 5 labels of the same cause, rebuilds the `.qm` files as Story 11.5 did, and adds a guard so it cannot happen again (Lionel, 2026-11-23: "yes"). Story 16.2: the 116 other `tr()` calls with no English (Lionel saw 121, 5 of them now in 16.1), the shortcut list of the settings screen and the 40 entries `fr.ts` lacks, with a guard that every `self.tr` source has an `en.ts` key (Lionel, 2026-11-24: "yes"). The English is new text: the SM writes it and the PO checks it; no French wording changes, and any French source that would change goes to Lionel word for word. Order: 15.1, 16.1, 14.1 (rebased on both), 16.2; no tag or PyPI release without Lionel's explicit go.

---

### Epic 18: The CLI Does Not Report a Failure When Its Output Goes to a File on Windows (next release, none planned)

**Goal:** On Windows, every `gdpr-pseudo` command whose output goes to a file or a script prints its messages with every symbol, does its work and exits 0 when it succeeded, as it does in a console window. Today redirected output is cp1252, which has no « ✓ », « ✗ », « ⚠ », « → », spinner frame or « Ł », so nine commands stop with « Error » and exit 1 or 2: `export` after writing the whole export (QA of Story 17.1, INFO-171-01), `init`, `batch` without review and `list-mappings --export` after their work, `batch` with review, `import-mappings` and `destroy-table` before it, `list-mappings`, `list-entities` and `validate-mappings` on a name with a letter outside cp1252, `validate-mappings --interactive` and `config` on their symbols; only `process` passes, as it alone switches to UTF-8 (PM, 2026-11-29, `379eb2b`). One mechanism for every command; no message wording changes and every symbol is kept, any symbol that cannot be printed goes to Lionel; a redirected file on Windows becomes UTF-8; UTF-8 terminals, console windows, macOS and Linux unchanged (Lionel, 2026-11-29: "yes", asked about the export, with the condition of no text changes). Story 18.1 only; independent of Stories 17.1 and 16.2; no tag or PyPI release without Lionel's explicit go.

---

### Epic 19: Counts of 1 Use the Singular (next release, none planned)

**Goal:** Every text of the desktop app and of the command line that writes a count next to a word reads right for a count of 1, in French and in English; every other count, 0 included, reads exactly as today (the code tests `== 1`). Today the results screen reads « 1 Personnes » and "1 Persons" (QA of Story 16.2, TXT-162-01), and the PM found the same fault at about 30 places (PM, 2026-12-02, `e2c6838`). Story 19.1: the 13 desktop texts with a count (results screen, detection message, review, database and batch screens) and 3 database-screen sentences in the plural that concern one item (Lionel, 2026-12-03: "yes"). The three results singulars « Personne », « Lieu », « Organisation » are Lionel's, word for word (Lionel, 2026-12-01: "yes"); every other French singular is proposed by the SM grouped by screen and goes to Lionel one group at a time before any code. Story 19.2: the 19 command-line messages, English only, checked by the PO. Lionel chose this scope over the two narrower ones offered (results and detection only; the three counts only) on 2026-12-03. Method: an explicit choice between two `tr()` keys, as Story 11.5 did, so the French app keeps running with no translator and `fr.qm` stays unchanged. Tests read the words from the code at run time, so no test string needs Lionel's approval. The two stories are independent; the PM recommends 19.2 first or both at once. No tag or PyPI release without Lionel's explicit go.

---

### Epic 20: The Command-Line Review Counts Right After Names Come Back (next release, none planned)

**Goal:** In the command-line review (`process`, `batch --workers 1`), after a correction with [E] sends places back to the review as their own names (Story 10.19), Shift+A and Shift+R count each place once and decide it once, and the final summary panel counts each place once on every path, a name decided again after [P] included. Today, with one name written « MEZOR » and « Mézor » and a correction found at neither place, Shift+A asks « Accept all 3 unique PERSON entities (2 total occurrences)? », confirms « ✓ Accepted all 4 PERSON entities (2 total occurrences) », and the final panel reads « ✓ Confirmed: 4 » before « Processing 2 entities » (QA of Story 19.2; PM, 2026-12-07, `dfada07`). Two names confirmed, one of them again after [P], read « ✓ Confirmed: 3 » before « Processing 2 entities »; the orchestrator added that case under Lionel's rule that old bugs get fixed, as it has the same cause (the panel counts decision records, not places). The PM measured that what is decided and written is already right; only the counts are wrong, from one cause. Story 20.1 fixes them, and also makes « Processing N » count a name added with [A] once (it read « Processing 4 » for 3 places), with a place added with [A] counted once as Added (the orchestrator, 2026-12-08); every key decides the same places as today; no wording, detection or desktop change; English only, so Lionel approves no text (Lionel, 2026-12-07: "yes small story"). Story 20.2, first: after [E] or [T], going back with [P] showed the name as detected while Space kept the hidden change, so the file got what was never shown; the [P] screen now shows the corrected text, the new type and the pseudonym written, and Space accepts what is shown (Lionel, 2026-12-08: "yes, a"); end states and files unchanged; new English checked by the PO. Stories 20.2 then 20.1, both Done on main (`14ed0b9`, `85f4e1e`). Story 20.3 (PM, 2026-12-10): in the same review, [E] on a name retyped with [T] keeps the new type, and [E] typing the name as detected undoes a correction; both are older faults found by Story 20.2's SM and QA, taken in under Lionel's rule that old bugs get fixed; one question goes to Lionel first (does [E] with the name as found also undo a [T]?), closed on 2026-12-10 without his choice: the orchestrator decided that [E] puts back the text only and a type chosen with [T] stays (Story 20.3). Story 20.4: « Entities detected » and the audit log's count, which `gdpr-pseudo stats` shows, count each place written once, in `core/` only (QA of Story 20.1, OBS-201-01; Lionel, 2026-12-10: "yes, small story"). Then 20.3 and 20.4, the PM recommending 20.3 first; both Done on main (`44c387c`, `b427de7`), Story 20.4 counting only the places actually replaced in the file, each once (Lionel, 2026-12-11: "option b"). Epic 20 is complete apart from Lionel's hand checks of the four stories, before the next release; no tag or PyPI release without Lionel's explicit go.

---

### Epic 21: A Failed Write Leaves No Names Saved (next release, none planned)

**Goal:** When the output file cannot be written, `process`, `batch` (both modes) and the desktop batch say so before the review and save nothing. Today the write is the last step, after the review and after the names are saved, so when it fails the names stay saved and every later run, of this document or another, accepts them without review as reused (PM, 2026-12-13, six causes measured on `b427de7`: `-o` naming a folder, a missing drive, a folder without write permission, a read-only output, an output open in Excel, a character Windows forbids in the name). Story 21.1 checks the output after detection and before the review, with each writer's own message, and leaves nothing behind (one rare case aside); it also stops a spreadsheet write error from copying a cell's text, a missed name included, into the audit log (Lionel, 2026-12-13: "yes"; saving the names only after the write, which would reverse Story 10.22's order, not chosen). The orchestrator added that every command-line error line shows its message whole, so the install hint reads `pip install gdpr-pseudonymizer[excel]` (2026-12-13, under Lionel's rule that old bugs get fixed). Four read-only Codex reviews found no P0 or P1; Lionel had the link and folder cases they found fixed in the story (2026-12-14, 2026-12-15), with QA's re-check in place of a third Codex review. Three rare cases are kept as known limitations: a hidden or system output file, a folder that refuses deletion, a shared output in a parallel batch. Story 21.1 is Done on main (`82d7647`). **The epic is complete** apart from Lionel's hand check, before the next release (PO, 2026-12-15); no tag or PyPI release without Lionel's explicit go.

---

### Epic 22: Spreadsheets Withdrawn (next release, then 3.0)

**Goal:** Spreadsheet input (`.xlsx` and `.csv`) is withdrawn from the app. The PM's KL-014 measurement shows that the real detector leaves many names in clear in spreadsheet cells (out of 220 invented full names, a name alone in a cell was left at least partly in clear 100 times), and Lionel decided to warn now and remove in version 3.0 (2026-12-16: "yes, warning now and removal in 3.0"; a feature to mark a column as names not chosen). Story 22.1 tells users, on the command line, on the desktop processing and batch screens and in the docs, that spreadsheets will no longer be accepted from version 3.0, that a name alone in a cell can stay in clear and that every output must be checked by hand. It refuses, before the review, a `.csv` whose guessed separator would cut names into the wrong cells (known limitations 6 to 10 are the exceptions), and, in the desktop batch with per-document review, every spreadsheet, which that batch wrote as text Excel could not open (the orchestrator, 2026-12-16, under Lionel's rule that old bugs get fixed); it also reads on Python 3.13 a `.csv` whose every cell is in quotes. Lionel approved the three French texts and the three CHANGELOG entries (2026-12-16 to 2026-12-18). Five known limitations are added (6 to 10), among them a verdict that can differ between Python versions. Story 22.1 is Done on main (`fa82bab`), Lionel's hand check before the next release; Story 22.2, the removal, waits for Lionel's go on version 3.0 (PO, 2026-12-18). No tag or PyPI release without Lionel's explicit go.

---

**Timeline: Epics 0-4: 14 weeks (v1.0 MVP). Epic 5: 6-7 weeks (v1.1). Epic 6: 10-14 weeks (v2.0). Epic 7: 4-6 weeks (v2.1). Epic 8: 5-7 weeks (v2.4). Epic 9: 8-12 weeks (v3.0). Epic 10: 13.5-20 weeks + 10.6 in parallel (v2.3 candidate, runs before Epic 9)**

---

### Epic 15: The Review List Matches the Written File (next release, none planned)

**Goal:** Every row the review list shows matches what is written in the output file (desktop single document and batch, command-line review, every output format): two detections that overlap or cover the same text never both show a pseudonym when only one will be written. Today, on the 25 dev documents, 32 review rows in 17 documents show a pseudonym written nowhere in the file, and no notice tells the user (PO of Story 14.1, 2026-11-22, `1bb6f57`; text search, QA confirms by hand), which breaks Story 11.5's promise. The SM and the dev choose the mechanism; each candidate goes to Lionel with what the user sees and an example, and any new French text is approved by Lionel word for word. No detection change and no accuracy drop without Lionel's go (Lionel, 2026-11-22: "we need to fix the old bug", then "yes, its own story first"). Story 15.1 only; lands on main first, before Story 14.1; no tag or PyPI release without Lionel's explicit go.

---

### Epic 13: Place Pseudonyms That Fit the Word Before Them (next release, none planned)

**Goal:** A place pseudonym is chosen to fit the word right before the place where it first appears (« à », « en », « de », « d' », « du », « au », or no such word), so no drawn place name reads wrong (no more « à Grand Est » or « de Le Centre-Ville »); one place keeps one pseudonym in every document; stored pseudonyms are reused as stored. First decided as a pseudonym of the same kind (Lionel, 2026-11-19: "yes"); redesigned around the word before the place, the geography list no longer the basis (Lionel, 2026-11-20: "yes, redesign it"). Story 13.1 only; lands on main first; no tag or PyPI release without Lionel's explicit go.

---

### Epic 14: First Names Found on Short Text (next release, none planned)

**Goal:** A first name on its own in a short text (an email greeting or sign-off, a chat, a one-line note, a single spreadsheet cell) is found and offered for review far more often than today, so it is not left in clear text: QA measured 23.5% of the library's first names missed in 10 short French sentences, mostly spaCy MISC spans the app drops (2026-11-22, `1bb6f57`). The SM and the dev choose the mechanism; the trade-off between missed names and non-names replaced goes to Lionel with numbers before it is fixed. When nothing is found, the desktop app no longer says the document may hold no personal data; any new French text is approved by Lionel word for word. No accuracy drop on the dev corpus without Lionel's go (Lionel, 2026-11-22: "yes, write the story"). Story 14.1 only; lands on main first; no tag or PyPI release without Lionel's explicit go.

---

### Epic 17: The Desktop App Writes a Processing Entry in the Audit Log (next release, none planned)

**Goal:** Every document the desktop app writes after a review gets one PROCESS entry in the audit log, equal to the command line's entry for the same document (the input file, `entity_count` of every entity sent, model and version, theme, success), apart from the timestamp, the processing time and the path. Today the desktop single document and the desktop batch with review end in `finalize_document`, which logs nothing on success, and a failure row without its file (PM, 2026-11-27, `379eb2b`; 0 rows after a desktop finalize, as Story 15.1's PO measured). A desktop document that fails gets the failure entry the command line writes, with its file. No double entries on the paths that already log (desktop batch without review, CLI `process` and `batch`). No new text on screen, no change to what the command line writes, no schema or export change, detection untouched (Lionel, 2026-11-27: "Yes write a proceeded entry, own small story"). Story 17.1 only; independent of Story 16.2; no tag or PyPI release without Lionel's explicit go.

**Note:** the `entity_count` of every entity sent is Lionel's 2026-11-23 rule (Story 15.1, Q5). Since Story 20.4, this rule is replaced for these numbers by Lionel's decision of 2026-12-11 ("option b"): « Entities detected », the audit `entity_count`, `stats`, `export` and the batch totals count only the places actually replaced in the file, each once (PO, 2026-12-12; Story 20.4, Decisions Recorded).

---

### Epic Definitions of Done

**Epic 0 DoD:**
- ✓ Initial test corpus created (10 French documents with ground truth annotations)
- ✓ Development environment configured (Python 3.9+, Poetry, pytest)
- ✓ Quick spaCy benchmark completed (initial accuracy estimate)
- ✓ Ready to begin Epic 1 Sprint 1 without blockers

**Epic 1 DoD:**
- ✓ NLP library selected (spaCy or Stanza) with ≥85% accuracy validated on 20-30 document test corpus
- ✓ CI/CD pipeline operational (GitHub Actions testing on 2+ platforms)
- ✓ Walking skeleton: Basic `process` command runs end-to-end (naive pseudonymization)
- ✓ Git workflow and code quality tooling established
- ✓ Can demonstrate basic pseudonymization concept to alpha testers

**Epic 2 DoD:**
- ✓ Compositional pseudonymization logic (FR4-5) passes comprehensive unit tests
- ✓ Compound name handling (FR20) implemented and tested
- ✓ Encrypted mapping table operational with Python-native encryption
- ✓ Audit logging (FR12) captures all required fields
- ✓ Single-document performance meets NFR1 (<30s for 2-5K words)
- ✓ Architectural validation: Basic batch processing proves design scales
- ✓ **Alpha Release:** 3-5 friendly users provide initial feedback (after week 6)

**Epic 3 DoD:**
- ✓ LOCATION and ORGANIZATION pseudonym libraries complete for all 3 themes (50+ locations, 30+ orgs per theme)
- ✓ Batch processing CLI functional with process-based parallelism (NFR2: <30min for 50 docs)
- ✓ Progress reporting with real-time indicators for large batches
- ✓ Configuration file support (.gdpr-pseudo.yaml) operational
- ✓ CLI UX polish complete (error messages, help text)
- ✓ User documentation complete (installation guide, tutorial, CLI reference)
- ✓ Performance regression tests (pytest-benchmark) integrated
- ✓ **Post-Alpha Improvements:** Alpha tester feedback integrated into Story 3.0 implementation

**Epic 4 DoD:**
- ✓ LLM utility preservation validated: ≥80% utility score (NFR10) with real ChatGPT/Claude API testing
- ✓ Cross-platform installation achieves ≥85% success rate (NFR3) across all target platforms
- ✓ Comprehensive documentation complete (NFR13): installation guide, tutorial, methodology, FAQ
- ✓ Error message catalog finalized with style guide compliance (NFR7)
- ✓ NER accuracy thresholds validated (NFR8: <10% false negatives, NFR9: <15% false positives)
- ✓ All bug fixes from beta testing applied (10% scope allowance)
- ✓ Ready for public early adopter release with full support capability

---

### Release Strategy

- **Week 10 (Post-Epic 2):** Alpha release v0.1.0 to 3-5 friendly users for core functionality feedback ✅ COMPLETE (2026-01-30)
- **Week 13 (Post-Epic 3):** Beta release v0.2.0 to 10-15 early adopters for production workflow validation ✅ COMPLETE
- **Week 14+ (Post-Epic 4):** Public v1.0 MVP release to broader early adopter community ✅ COMPLETE (2026-02-09, PyPI published)
- **Q2 2026 (Epic 5):** v1.1 release — GDPR erasure, gender-aware pseudonyms, PDF/DOCX, French docs, NER accuracy improvements ✅ COMPLETE (2026-02-15)
- **Epic 6:** v2.0 release — Desktop GUI, standalone executables, French-first i18n, WCAG AA accessibility ✅ COMPLETE (2026-03-04)
- **Epic 7:** v2.1 release — GUI polish, Excel/CSV support, neutral theme, NER regex expansion
- **Epic 8:** v2.4 release — Output format preservation (DOCX->DOCX, PDF->PDF), auto-update
- **Epic 9:** v3.0 release — Fine-tuned NER model, confidence calibration, coreference resolution, optional validation
- **Epic 10:** v2.3 candidate — detection precision quick wins. No release is part of the epic; v2.3.0 ships only on Lionel's explicit go

---

**Epic 5 DoD:**
- ✓ GDPR Article 17 `delete-mapping` command operational
- ✓ Gender-matched pseudonyms for ≥90% of common French first names
- ✓ NER accuracy improved: LOCATION FN <25%, ORG FN <50%
- ✓ French documentation available for primary user workflows
- ✓ PDF and DOCX input format support functional
- ✓ CLI polish and minor enhancements applied
- ✓ v1.1.0 published on PyPI

**Epic 6 DoD:**
- ✓ Desktop GUI functional on Windows 10/11 and macOS 13+
- ✓ Standalone executables (.exe, .app) tested on target platforms
- ✓ Visual entity validation interface operational
- ✓ French GUI translation complete and reviewed
- ✓ WCAG AA accessibility checklist passed
- ✓ CLI functionality fully preserved (no regressions)
- ✓ v2.0.0 published on PyPI and standalone downloads on GitHub Releases

**Epic 7 DoD:**
- [x] Validate-once-per-entity operational (FE-020)
- [x] All keyboard shortcuts documented in Help menu (FE-018)
- [x] Hide-confirmed toggle functional (FE-019)
- [x] Last-used database persisted across sessions (FE-017)
- [x] Neutral pseudonym theme (PER-001, LOC-001, ORG-001) functional (FE-016)
- [x] Excel (.xlsx) and CSV format support operational (FE-015)
- [ ] NER regex patterns expanded, accuracy improved (FE-011)
- [ ] Ground-truth corpus cleaned (FE-012)
- [ ] v2.1.0 published on PyPI and GitHub Releases

**Epic 8 DoD:**
- [ ] DOCX input produces pseudonymized DOCX output with formatting preserved
- [ ] PDF input produces pseudonymized PDF output (overlay approach)
- [ ] Auto-update notification functional in standalone executables
- [ ] v2.4.0 published on PyPI and GitHub Releases

**Epic 9 DoD:**
- [ ] Fine-tuned French NER model achieves F1 >= 70% on held-out test set
- [ ] All entities receive calibrated confidence scores (0.0-1.0)
- [ ] Coreference resolution links pronouns to antecedent entities
- [ ] Optional `--no-validate` mode functional with guard rails — **PARKED, requires Lionel's decision**
- [ ] v3.0.0 published on PyPI and GitHub Releases
- [ ] Fine-tuned model package available for installation

**Epic 10 DoD:**
- [x] Annotation guidelines approved by Lionel and applied to the whole corpus; held-out set (≥5 documents) scored separately
- [x] Same-type overlap dedup and ORG role filter shipped (10.2)
- [x] Line-break span boundaries and run-on regex shapes fixed (10.3a, split from 10.3, Lionel, 2026-10-06)
- [x] LOCATION noise filters and name-boundary rules shipped (10.3b, split from 10.3, Lionel, 2026-10-06)
- [x] Type-aware exact match in the merge shipped (10.3c, added at 10.3a STOP R, Lionel, 2026-10-06)
- [x] Salutation splitting / bare first names and org-plus-country merge shipped (10.4)
- [x] DB init no longer deletes a database another process created (10.5, data-layer hardening, Lionel, 2026-10-07)
- [x] Mapping lookup is type-aware: the same text under another type gets its own pseudonym and row; continuity for existing databases as Lionel decides at the story's STOP (10.7, data layer, added by Lionel at 10.3c STOP R, 2026-10-09)
- [x] Desktop app keys candidates by type: one span found with two types gives two candidates, rejecting one keeps the other, and no confirmed occurrence is dropped (10.8, 10.3c regression, before any release, added by Lionel, 2026-10-13)
- [x] Desktop app edit applies to every occurrence of the name and type, as in the CLI; no other occurrence is left in clear (10.9, before the next release, added by Lionel, 2026-10-13)
- [x] Desktop batch review keeps each document's own result and decisions, and an action on a hand-added row acts on that row only (10.10: PRE-001 to PRE-003, before any release, added by Lionel, 2026-10-14)
- [x] A custom pseudonym ("Changer le pseudonyme", CLI [C]) is used in the written file and stored for later documents (10.11, after 10.7, before any release; added by Lionel, 2026-10-14)
- [ ] The erasure log keeps no erased name: `delete-mapping` records date, row id, type and reason only; names already in the log are removed and the file compacted once on the first 2.3.0 open; every deletion overwrites the deleted data (10.12, release blocker B1, Lionel 2026-10-16)
- [ ] A warning before writing a document with names still to review, in desktop batch review and single-document validation, and a line in the CLI's final summary, with the texts Lionel approved (10.13, release blocker B2, Lionel 2026-10-16)
- [ ] Desktop app: opening a document or folder during a batch is refused with a message that leads back to the batch, every batch hand-off is tied to its run, and finalization works on copies of the review (10.14, Codex release review #1 and #4, Lionel 2026-10-16)
- [ ] CLI: on Excel and CSV files, a name corrected with [E] or retyped with [T] is replaced in its cell, and a name added with [A] is replaced at every place of that name and type (10.15, Codex release review #2 and the PO's finding, Lionel 2026-10-16)
- [ ] Custom pseudonyms: a name of the review counts whatever its capitals, the generation guard keeps roles and spellings, and the reach follows the current name (10.16, Codex release review #6, #7 and #8, Lionel 2026-10-16)
- [ ] Desktop app: a name added by hand is replaced at every place of that name and type (10.17, the PO's finding, Lionel 2026-10-16)
- [ ] CLI: when nothing is left to review, `process` and `batch --workers 1` ask, for each such file, whether to add a missed name before writing it; the false "All entities have existing mappings" line is gone; with no answer, that document stops with a clear line and nothing is written (10.18, the 10.15 PO's finding, Lionel 2026-10-16)
- [x] Final-exam set (10.6): 30 documents frozen and annotated by two models before 10.4 merged, adjudicated by Lionel after 10.4 merged, then committed as plain files (documents' sha256 checked against the freeze record; no encryption, Lionel, 2026-10-09) and scored exactly once at close-out; accuracy output carries 95% bootstrap ranges; Lionel picks the public figure among main, held-out and final exam
- [x] Every story closed with a cited CI accuracy run (G1), independent QA check (G2), no unapproved recall drop (G3), held-out numbers (G5, 10.2, 10.3a, 10.3b, 10.3c, 10.4)
- [x] Close-out baseline recorded as Epic 9's starting point, with the `[Overall]`/`[PERSON]`/`[LOCATION]`/`[ORG]`/`[HELD-OUT …]` lines pasted into the QA report (`accuracy-results` artifacts are kept 30 days, `.github/workflows/accuracy.yaml:83`), not just the run ID; no release cut without Lionel's go

---

### NFR Validation Distribution (Incremental Quality Gates)

| NFR | Epic 1 | Epic 2 | Epic 3 | Epic 4 |
|-----|--------|--------|--------|--------|
| NFR1 (Single-doc performance) | - | ✓ Validate | ✓ Maintain | ✓ Verify |
| NFR2 (Batch performance) | - | Architectural spike | ✓ Validate | ✓ Verify |
| NFR3 (Installation success) | Basic setup | - | Sample (2-3 platforms) | ✓ Comprehensive |
| NFR5 (Startup time) | - | ✓ Validate | ✓ Maintain | ✓ Verify |
| NFR6 (Crash rate) | - | Unit test coverage | ✓ Integration testing | ✓ Comprehensive |
| NFR7 (Error messages) | Basic errors | Core errors | CLI errors | ✓ Complete catalog |
| NFR8-9 (Accuracy) | ✓ Benchmark | ✓ Validate | ✓ Maintain | ✓ Comprehensive |
| NFR10 (LLM utility) | - | - | - | ✓ Validate |
| NFR13 (Documentation) | Basic README | API docs start | User guide draft | ✓ Complete |

---
