# Product Backlog - GDPR Pseudonymizer

**Last Updated:** 2026-11-04
**Epic 1 Status:** ✅ Complete (9/9 stories)
**Epic 2 Status:** ✅ Complete (9/9 stories)
**Epic 3 Status:** ✅ Complete (7/7 stories)
**Epic 4 Status:** ✅ Complete (7/7 stories)
**v1.0 MVP:** ✅ LAUNCHED (2026-02-09, PyPI published)
**Epic 6 Status:** ✅ Complete (13/13 stories, v2.0.0 released 2026-03-04)
**Epic 7 Status:** ✅ Complete (7/7 stories, v2.1.0 released 2026-03-17)
**v2.1:** ✅ RELEASED (2026-03-17, PyPI published)
**Epic 10 Status:** ✅ Complete (v2.3.0 released 2026-11-03, PyPI published)

---

## 🎯 Backlog Categories

- **Technical Debt:** Items deferred from Epic 1 that should be addressed
- **High Priority Enhancements:** Critical features for v1.0 MVP
- **Future Enhancements:** Nice-to-have improvements identified during development
- **Monitoring Items:** Things to watch in production/user testing
- **Epic 2+ Items:** Features planned for future epics

---

## 📋 Technical Debt from Epic 1

### HIGH Priority

#### TD-001: Integration Tests for Validation Workflow ✅ COMPLETE (Story 2.0.1)
**Source:** Story 1.7 QA Gate (TEST-001)
**Description:** Add end-to-end integration tests for complete validation workflow beyond unit tests
**Impact:** Reduced confidence in full workflow behavior, edge cases may not be covered
**Effort:** Medium (2-3 days)
**Target:** Epic 2 - Story 2.0.1 (before Story 2.6)
**Epic 2 Assignment:** Story 2.0.1: Integration Tests for Validation Workflow
**Rationale:** Required for Story 2.6 integration testing; pays down Epic 1 technical debt before production workflow
**References:**
- [docs/qa/gates/1.7-validation-ui-implementation.yml](qa/gates/1.7-validation-ui-implementation.yml)
- tests/integration/ directory

**Acceptance Criteria:**
- [x] Full validation workflow tests simulating user actions
- [x] State transition verification (pending → confirmed → rejected)
- [x] Edge case coverage (empty entities, 100+ entities, Ctrl+C interruption)
- [x] Tests run in CI/CD pipeline (Python 3.9-3.13)

---

### MEDIUM Priority

#### TD-002: External User Testing for Validation UI ✅ COMPLETE (Story 4.6 AC10)
**Source:** Story 1.7 QA Gate (AC10)
**Description:** Conduct external user testing (2-3 users) to validate UX with real users
**Impact:** Self-testing showed excellent results (4-5/5), but external validation deferred
**Effort:** Low (1-2 days including participant recruitment)
**Target:** Epic 4 - Story 4.6 AC10 (Beta Feedback Integration & Bug Fixes)
**Epic 2 Decision:** DEFER - Epic 2 focuses on core engine, not validation UI. Better timing after CLI polish (Epic 3).
**Epic 4 Assignment:** Story 4.6 AC10: External user testing with 2-3 users
**Rationale:** CLI is now polished (Epic 3 complete); Story 4.6 is the natural home for user testing before launch
**Completed:** 2026-02-09 (Story 4.6) — ≥4/5 satisfaction, <5 min validation time achieved
**References:**
- [docs/qa/gates/1.7-validation-ui-implementation.yml](qa/gates/1.7-validation-ui-implementation.yml)
- tests/test_corpus/validation_testing/USER_TESTING_GUIDE.md

**Acceptance Criteria:**
- [x] Recruit 2-3 external users (academic researchers, HR professionals, or compliance officers)
- [x] Provide test documents (20-50 entities each)
- [x] Measure: validation time, satisfaction (1-5 scale), completion rate
- [x] Target: ≥4/5 satisfaction, <5 min validation time for 50 entities
- [x] Document feedback and iterate on UX if needed

---

#### TD-003: Resolve Type Ignore Comments in regex_matcher.py ✅ COMPLETE (Commit 4e7533d)
**Source:** Story 1.8 QA Gate
**Description:** Fix 2 instances of `# type: ignore` comments by updating DetectedEntity signature
**Impact:** Minor - doesn't affect functionality but improves type safety
**Effort:** Very Low (20 minutes)
**Target:** Epic 2 - Task 2.1.1 (during Story 2.1 setup)
**Epic 2 Assignment:** Task 2.1.1: Resolve Type Ignore Comments (quick task)
**Rationale:** Quick win (20 min); clean code before Epic 2 adds more regex/NLP integration
**Completed:** 2026-01-22 (Commit 4e7533d) — Added `source` and `is_ambiguous` fields to DetectedEntity, mypy clean
**References:**
- [gdpr_pseudonymizer/nlp/regex_matcher.py:157,222](../gdpr_pseudonymizer/nlp/regex_matcher.py)
- [docs/qa/gates/1.8-hybrid-detection-strategy.yml](qa/gates/1.8-hybrid-detection-strategy.yml)

**Acceptance Criteria:**
- [x] Remove `# type: ignore` comments (lines 157, 222)
- [x] Update DetectedEntity dataclass if needed
- [x] mypy type checking passes with no errors
- [x] All existing tests still pass

---

#### TD-004: Python Version Support Inconsistency ✅ COMPLETE (Story 4.3 AC9 + Story 4.5)
**Source:** PM Review (2026-02-04)
**Description:** Misalignment between pyproject.toml, CI/CD matrix, and documentation regarding Python version support
**Impact:** Medium - Users may attempt installation on untested Python versions; CI doesn't verify claimed compatibility
**Effort:** Low (1-2 hours)
**Target:** Epic 4 - Story 4.3 AC9 (Complete Documentation Package)
**Owner:** DevOps / PM to verify spaCy compatibility before expansion
**Epic 4 Assignment:** Story 4.3 AC9: Python version alignment across all sources
**Rationale:** Story 4.2 confirmed Python 3.12 works on Ubuntu 24.04 and Fedora 39; Story 4.3 documentation package is the natural place to align all references
**Completed:** 2026-02-09 — CI matrix updated to 3.10-3.12; Python 3.13 blocked by thinc (see MON-005)

**Resolved State:**
| Source | Python Versions | Notes |
|--------|-----------------|-------|
| pyproject.toml | `>=3.10,<3.13` | Aligned with CI |
| CI/CD (ci.yaml) | `['3.10', '3.11', '3.12']` | All tested |
| Documentation | 3.10-3.12 | Consistent |

**Acceptance Criteria:**
- [x] Verify spaCy 3.7+ wheel availability for Python 3.12 and 3.13
- [x] If verified: Add 3.12 and 3.13 to CI/CD matrix (ci.yaml)
- [x] If NOT verified: Tighten pyproject.toml to match actual tested versions
- [x] Update ALPHA-INSTALL.md to match pyproject.toml
- [x] Update coding-standards.md to match pyproject.toml
- [x] Update TD-001 acceptance criteria to match actual CI matrix
- [x] All documentation reflects actual tested/supported versions

**References:**
- [pyproject.toml](../pyproject.toml):14
- [.github/workflows/ci.yaml](../.github/workflows/ci.yaml):17
- [docs/ALPHA-INSTALL.md](ALPHA-INSTALL.md):13
- [docs/architecture/19-coding-standards.md](architecture/19-coding-standards.md):27

---

## 📋 Deferred from Story 6.7: Accessibility (WCAG AA)

### Story 6.7.1: Database Performance Threading (AC7 - FE-021) ✅ COMPLETE

**Priority:** HIGH (Critical UX issue for production databases)
**Status:** ✅ **COMPLETED** — Implemented as Story 6.7.2 in v2.0 release (2026-03-04)
**Source:** Story 6.5 QA Gate (PERF-001), deferred from Story 6.7 as AC7

**Description:**
Migrate all DatabaseScreen operations to background threads to prevent GUI freezing when working with large entity databases (1000+ entities). Currently all database operations run on the main GUI thread.

**Impact:** GUI freezes with 1000+ entities until implemented. Violates WCAG AA responsive UI requirements.

**Acceptance Criteria:**
- [ ] Entity listing query runs on background thread via QThreadPool + WorkerSignals
- [ ] Search/filter operations run on background thread
- [ ] Article 17 deletion operations run on background thread
- [ ] CSV export runs on background thread
- [ ] Main GUI thread remains responsive with progress indication during long operations
- [ ] No UI freezing when database contains 1000+ entities

**Tasks:**
- [ ] Create `gui/workers/database_worker.py` — QRunnable subclass with WorkerSignals
- [ ] Implement `list_entities()` worker — runs `repo.find_all()` on background thread
- [ ] Implement `search_entities()` worker — runs search query on background thread
- [ ] Implement `delete_entity()` worker — runs Article 17 deletion on background thread
- [ ] Implement `export_csv()` worker — runs CSV export on background thread
- [ ] Update DatabaseScreen methods to use QThreadPool.globalInstance().start(worker)
- [ ] Connect worker signals to UI updates (progress bars, table refresh, toast notifications)
- [ ] Test with 1000+ entity database — verify no UI freezing

**Files to Create/Modify:**
- `gdpr_pseudonymizer/gui/workers/database_worker.py` (NEW)
- `gdpr_pseudonymizer/gui/screens/database.py` (update to use workers)
- `gdpr_pseudonymizer/gui/workers/__init__.py` (export DatabaseWorker)
- `tests/unit/gui/test_database_worker.py` (NEW - unit tests)

**Rationale for Deferral:**
- Not required for WCAG AA compliance (accessibility requirement)
- Performance enhancement that affects scalability but not core functionality
- Allows Story 6.7 accessibility work to be released independently
- QA flagged as HIGH priority for v2.1 due to user experience impact at scale

---

### Story 6.7.2: Batch Validation Workflow (AC8 - FE-022) ✅ COMPLETE

**Priority:** MEDIUM (Workflow enhancement, not critical for v2.0)
**Status:** ✅ **COMPLETED** — Implemented as Story 6.7.3 in v2.0 release (2026-03-04)
**Source:** Story 6.5 AC3 (DEFERRED-001), deferred from Story 6.7 as AC8

**Description:**
Add optional per-document validation to batch processing workflow. Currently, batch processing pseudonymizes all documents without user validation. This enhancement allows users to review and validate detected entities for each document before pseudonymization.

**Impact:** Users who need entity review in batch mode currently have no option. Reduces trust in batch output quality.

**Acceptance Criteria:**
- [ ] Batch processing optionally integrates with validation screen
- [ ] After entity detection for each document, user can validate/reject entities before pseudonymization proceeds
- [ ] A "Skip validation" toggle remains available (default) for fully automated batch runs
- [ ] Validation screen shows "Document X of Y" indicator in batch mode
- [ ] Navigation between documents in batch validation via Next/Previous buttons

**Tasks:**
- [ ] Add "Validate entities per document" toggle to BatchScreen setup UI
- [ ] Update BatchWorker to emit `validation_required` signal after detection phase (if toggle enabled)
- [ ] Pause batch processing when validation_required emitted → navigate to ValidationScreen
- [ ] Add "Document X of Y" indicator to ValidationScreen in batch mode (detect batch context via `set_context()`)
- [ ] Add Next/Previous document buttons to ValidationScreen in batch mode
- [ ] Resume batch processing after validation complete (user clicks "Finaliser" → emit `validation_complete` signal)
- [ ] Test batch validation workflow end-to-end (5 documents, validate each)

**Files to Modify:**
- `gdpr_pseudonymizer/gui/screens/batch.py` (add validation toggle, emit signals)
- `gdpr_pseudonymizer/gui/screens/validation.py` (add batch mode UI, doc X/Y indicator)
- `gdpr_pseudonymizer/gui/workers/batch_worker.py` (emit validation_required signal)
- `tests/integration/gui/test_batch_validation.py` (NEW - integration tests)

**Rationale for Deferral:**
- Not required for WCAG AA compliance (accessibility requirement)
- Workflow enhancement that adds user control but is not essential for v2.0
- "Skip validation" default maintains backward compatibility
- Allows Story 6.7 accessibility work to be released independently

---

### Story 6.7.3: Accessibility Integration Tests (AC6, Tasks 14 partial) 📅 v2.1 — Epic 7 Story 7.6

**Priority:** LOW (Testing enhancement)
**Estimated Effort:** 6-8 hours
**Target Release:** v2.1 — Epic 7 Story 7.6
**Source:** Story 6.7 Task 14 (integration tests for AC7/AC8)

**Description:**
Write integration tests for database background threading and batch validation workflow features. Current story has unit tests for accessibility features, but integration tests for AC7/AC8 workflows are deferred pending implementation of those features.

**Impact:** Reduced test coverage for performance features until implemented.

**Acceptance Criteria:**
- [ ] Integration test for keyboard-only document processing workflow (Home → open file → validation → save via keyboard only)
- [ ] Integration test for batch validation workflow (batch setup → detect → validate → next doc → finalize)
- [ ] Integration test for database background threading (open DB with 1000 entities → search → delete → verify responsive)
- [ ] Full GUI regression suite passes with new tests

**Tasks:**
- [ ] Write integration test for keyboard-only document processing workflow (Task 14.1)
- [ ] Write integration test for batch validation workflow (Task 14.2 - depends on Story 6.7.2)
- [ ] Write integration test for database background threading (Task 14.3 - depends on Story 6.7.1)
- [ ] Run full GUI regression suite — verify no existing tests break

**Files to Create:**
- `tests/integration/gui/test_keyboard_navigation.py` (NEW - Task 14.1)
- `tests/integration/gui/test_batch_validation.py` (NEW - Task 14.2)
- `tests/integration/gui/test_database_threading.py` (NEW - Task 14.3)

**Dependencies:**
- **Story 6.7.1** (Database Performance Threading) — Task 14.3 depends on this
- **Story 6.7.2** (Batch Validation Workflow) — Task 14.2 depends on this

**Rationale for Deferral:**
- Depends on completion of Stories 6.7.1 and 6.7.2
- Integration tests cannot be written until features are implemented
- Manual testing procedures already documented in `docs/qa/accessibility-testing.md`

---

## 🌟 Future Enhancements

### LOW Priority

#### FE-001: Visual Indicator for Context Cycling ⏸️ DEFERRED TO EPIC 3
**Source:** Story 1.9 QA Gate (Future Recommendation)
**Description:** Add visual indicator (e.g., dot navigation ● ○ ○) to improve context cycling discoverability
**Impact:** Improves UX for users who may not discover X key for context cycling
**Effort:** Low (1-2 hours)
**Target:** Epic 3 (UI polish) or v1.1
**Epic 2 Decision:** DEFER - Epic 2 has no UI polish scope. Epic 3 Story 3.4 (CLI UX polish) is natural home.
**References:**
- [gdpr_pseudonymizer/validation/ui.py:255-259](../gdpr_pseudonymizer/validation/ui.py)
- [docs/qa/gates/1.9-entity-deduplication-validation-ui.yml](qa/gates/1.9-entity-deduplication-validation-ui.yml)

**Proposed Design:**
```
Context (2/5): ○ ● ○ ○ ○  [Press X to cycle]
"...during the interview with Marie Dubois about..."
```

---

#### FE-002: Batch Operations Visual Feedback ⏸️ DEFERRED TO EPIC 3
**Source:** Story 1.7 QA Gate (Future Recommendation)
**Description:** Add visual feedback for batch operations (Shift+A/R) to confirm action
**Impact:** Improves confidence that batch action was applied correctly
**Effort:** Low (2-3 hours)
**Target:** Epic 3 (UI polish) or v1.1
**Epic 2 Decision:** DEFER - Epic 2 has no UI polish scope. Epic 3 Story 3.4 (CLI UX polish) is natural home.
**References:**
- [gdpr_pseudonymizer/validation/ui.py](../gdpr_pseudonymizer/validation/ui.py)
- [docs/qa/gates/1.7-validation-ui-implementation.yml](qa/gates/1.7-validation-ui-implementation.yml)

**Proposed Design:**
```
✓ Accepted all 15 PERSON entities
  → Marie Dubois (10 occurrences) ✓
  → Jean Martin (5 occurrences) ✓
Press Enter to continue...
```

---

#### FE-003: Performance Regression Tests with pytest-benchmark 🤔 OPTIONAL FOR EPIC 2
**Source:** Story 1.8 QA Gate (Future Recommendation)
**Description:** Add automated performance regression tests using pytest-benchmark
**Impact:** Catch performance regressions in hybrid detection pipeline
**Effort:** Low (1 hour)
**Target:** Epic 2 (optional) - Task 2.6.1 or 2.7.1, or defer to Epic 3
**Epic 2 Assignment:** Task 2.6.1 or 2.7.1 (optional - during Story 2.6 or 2.7)
**Rationale:** Story 2.6 AC5 requires performance validation; automated benchmarks > manual testing. Optional if time permits.
**References:**
- [docs/qa/gates/1.8-hybrid-detection-strategy.yml](qa/gates/1.8-hybrid-detection-strategy.yml)
- AC8 (Story 1.8)
- Epic 2 Story 2.6 AC5, Story 2.7 AC4

**Acceptance Criteria:**
- [ ] Install pytest-benchmark
- [ ] Add benchmark tests for hybrid detection (target: <30s per document)
- [ ] Add benchmark tests for validation workflow (target: <5 min for 100 entities)
- [ ] Integrate into CI/CD pipeline with threshold alerts

---

#### FE-004: Alternative Key for Context Cycling
**Source:** Story 1.9 QA Gate (Future Recommendation)
**Description:** Monitor user feedback on X key for context cycling - consider alternative if conflicts arise
**Impact:** X key may conflict with user muscle memory or other tools
**Effort:** Low (30 minutes to change key binding)
**Target:** Post-MVP (v1.1) if user feedback indicates issue
**References:**
- [gdpr_pseudonymizer/validation/ui.py:42-43](../gdpr_pseudonymizer/validation/ui.py)
- [docs/qa/gates/1.9-entity-deduplication-validation-ui.yml](qa/gates/1.9-entity-deduplication-validation-ui.yml)

**Options to Consider:**
- Tab key (cycle through contexts)
- Arrow keys (Left/Right to cycle)
- V key (View all contexts)

---

---

## 🔥 HIGH Priority Enhancements

#### FE-005: LOCATION and ORGANIZATION Pseudonym Libraries ✅ COMPLETED (Story 3.0)
**Source:** Story 2.9 Alpha Testing Preparation (discovered during quick test)
**Description:** Add LOCATION and ORGANIZATION pseudonym libraries for all 3 themes (neutral, star_wars, lotr)
**Status:** ✅ **COMPLETED** - Implemented in Story 3.0 (2026-02-02)
**References:**
- [docs/stories/3.0.location-org-pseudonym-libraries.story.md](stories/3.0.location-org-pseudonym-libraries.story.md)

---

### MEDIUM Priority

#### FE-006: Expand Organization Pseudonym Library ✅ COMPLETED (Story 4.6)
**Source:** Story 3.0 - Batch processing testing (2026-02-02)
**Description:** Expand neutral theme organization library from 35 to 150-200 entries to support larger document corpora without exhausting the library and falling back to generic naming (Org-001, etc.)
**Status:** ✅ **COMPLETED** - Implemented in Story 4.6 Task 4.6.6 (2026-02-09)
**Outcome:** Expanded neutral.json from 35 to 196 ORG entries (101 companies, 50 agencies, 45 institutions). Location library (80 entries) evaluated as sufficient. Themed libraries (35 each) adequate for their design intent.
**References:**
- [data/pseudonyms/neutral.json](../data/pseudonyms/neutral.json)
- [docs/stories/4.6.beta-feedback-integration-bug-fixes.story.md](stories/4.6.beta-feedback-integration-bug-fixes.story.md)

---

#### FE-007: Gender-Aware Pseudonym Assignment 📅 PLANNED FOR v1.1
**Source:** Alpha/beta user feedback (2026-02)
**Description:** Female names should receive female pseudonyms and male names should receive male pseudonyms, maintaining gender coherence in pseudonymized documents for LLM utility
**Impact:** Medium — improves LLM utility score and document readability; currently female names may receive male pseudonyms
**Effort:** Medium (2-3 days)
**Target:** v1.1 — Epic 5 Story 5.2
**Rationale:** Pseudonym libraries already have gender-tagged first names; only the detection/assignment logic is missing. French first-name gender lookup (from existing library data + INSEE public data) enables gender-matched assignment.

**Acceptance Criteria:**
- [ ] French name gender detection via heuristic lookup (≥90% coverage of common first names)
- [ ] Gender detection integrated into pseudonym assignment pipeline
- [ ] Female entity → female pseudonym, male → male, unknown → combined list (no regression)
- [ ] Compound names handled (first component determines gender)

**References:**
- [gdpr_pseudonymizer/pseudonym/library_manager.py](../gdpr_pseudonymizer/pseudonym/library_manager.py)
- [docs/prd/epic-5-v1.1-quick-wins-gdpr-compliance.md](prd/epic-5-v1.1-quick-wins-gdpr-compliance.md) — Story 5.2

---

#### FE-008: GDPR Right to Erasure — `delete-mapping` Command ✅ COMPLETED (Story 5.1)
**Source:** GDPR Article 17 compliance gap analysis (2026-02)
**Description:** Implement `delete-mapping` CLI command to delete specific entity mappings from the database, fulfilling Article 17 erasure requests. Deleting a mapping converts pseudonymization into anonymization (data exits GDPR scope).
**Status:** ✅ **COMPLETED** — Implemented in Story 5.1 (2026-02-11)
**Outcome:** `delete-mapping` command (by name or UUID, with confirmation + `--force`), `list-entities` command (search/filter/type), ERASURE audit logging, 38 new tests. Full GDPR Article 17 compliance achieved.
**References:**
- [docs/stories/5.1.gdpr-right-to-erasure.story.md](stories/5.1.gdpr-right-to-erasure.story.md)
- [docs/prd/epic-5-v1.1-quick-wins-gdpr-compliance.md](prd/epic-5-v1.1-quick-wins-gdpr-compliance.md) — Story 5.1

**Acceptance Criteria:**
- [x] `delete-mapping` command: delete by entity name or UUID, with passphrase verification
- [x] Confirmation prompt showing entity details (name, type, pseudonym) with permanent deletion warning
- [x] Audit log entry with `operation_type='ERASURE'`
- [x] `list-entities` command with search/filter capability

---

#### FB-004: PDF/DOCX Input Format Support 📅 PLANNED FOR v1.1
**Source:** Alpha/beta user feedback (2026-02)
**Description:** Support PDF and DOCX input formats in the `process` and `batch` commands, extracting text before running the existing NER/validation/pseudonymization pipeline
**Impact:** Medium — second most requested alpha feature; real-world users have documents in PDF (academic papers, legal documents) and DOCX (HR files, interview transcripts)
**Effort:** Medium-High (1-2 weeks)
**Target:** v1.1 — Epic 5 Story 5.5
**Rationale:** Manual conversion to .txt loses formatting and creates friction. Text extraction from PDF/DOCX is well-supported by Python libraries. Output as .txt only for v1.1 (format preservation deferred to v1.2).

**Acceptance Criteria:**
- [ ] PDF text extraction (pdfplumber or PyMuPDF) — multi-page, scanned PDF warning
- [ ] DOCX text extraction (python-docx) — paragraphs, headers, tables (best-effort)
- [ ] New dependencies as optional extras: `pip install gdpr-pseudonymizer[pdf,docx]`
- [ ] No regression in existing .txt/.md processing

**References:**
- [docs/prd/epic-5-v1.1-quick-wins-gdpr-compliance.md](prd/epic-5-v1.1-quick-wins-gdpr-compliance.md) — Story 5.5

---

#### FE-011: NLP Accuracy — Regex Pattern Expansion ✅ Done — Epic 7 Story 7.5
**Source:** Story 4.4 NER Accuracy Report, MON-003 Baseline Review
**Description:** Expand regex patterns to address lowest-accuracy edge case categories identified in Story 4.4 accuracy validation
**Impact:** High — LOCATION FN=37%, ORG FN=66%, Last/First recall=0%. Regex improvements are the fastest path to reducing user-added entities in validation mode
**Effort:** Medium (1-2 days)
**Target:** v1.1 (post-MVP)
**Rationale:** Story 4.4 identified specific pattern gaps causing high false negative rates. These are independent of NLP model fine-tuning and can be implemented incrementally.

**Specific Improvements:**
1. **Last, First name format** (0% recall): Add regex for `LastName, FirstName` pattern (e.g., "Dubois, Jean-Marc")
2. **ORG suffix expansion**: Add patterns for Association, Fondation, Institut, Groupe, Consortium, Fédération
3. **LOCATION dictionary**: Add French city/department/region dictionary to supplement spaCy detection
4. **Title normalization**: Improve matching when titles (Dr., M., Mme.) are part of annotated entities

**Acceptance Criteria:**
- [ ] Last, First regex pattern added to `regex_matcher.py`
- [ ] ORG suffix patterns expanded (target: 15+ suffixes)
- [ ] French geography dictionary added (top 100 cities, 13 regions, 101 departments)
- [ ] Accuracy test re-run shows measurable improvement (target: LOCATION FN <25%, ORG FN <50%)
- [ ] No regression in PERSON detection

**References:**
- [docs/qa/ner-accuracy-report.md](qa/ner-accuracy-report.md) — Edge Case Analysis, Recommendations
- [docs/qa/monitoring-baselines-4.4.md](qa/monitoring-baselines-4.4.md) — MON-003 findings
- [gdpr_pseudonymizer/nlp/regex_matcher.py](../gdpr_pseudonymizer/nlp/regex_matcher.py)

---

#### FE-012: Ground-Truth Annotation Quality Cleanup ✅ Done — Epic 7 Story 7.5
**Source:** Story 4.4 Task 4.4.1 corpus validation
**Description:** Clean up annotation quality issues discovered during Story 4.4 accuracy validation
**Impact:** Medium — annotation quality issues inflate FN counts and make accuracy metrics unreliable for trend analysis
**Effort:** Low (2-4 hours)
**Target:** v1.1 (before next accuracy benchmark)

**Issues Identified:**
1. **Entity count discrepancy:** `tests/test_corpus/annotations/README.md` claims 3,230 entities but actual count is 1,855
2. **board_minutes.json quality:** Entities spanning newlines, ORGs mislabeled as PERSON, truncated entities at hyphen boundaries, garbage annotations (e.g., "élicite Mme")
3. **Title inclusion inconsistency:** Some annotations include titles ("Mme Sophie Laurent") while others don't ("Sophie Laurent")

**Acceptance Criteria:**
- [ ] README entity count corrected to match actual count
- [ ] board_minutes.json annotations cleaned (fix or remove garbage entries)
- [ ] Consistent annotation policy for titles documented
- [ ] Accuracy test re-run to establish clean baseline

**References:**
- [tests/test_corpus/annotations/README.md](../tests/test_corpus/annotations/README.md)
- [tests/test_corpus/annotations/board_minutes.json](../tests/test_corpus/annotations/board_minutes.json)
- [docs/qa/ner-accuracy-report.md](qa/ner-accuracy-report.md) — Known Limitations

---

#### FE-013: Confidence Score Calibration Layer 📅 v3.0 — Epic 9 Story 9.3
**Source:** Story 4.4 Confidence Score Analysis (AC6)
**Description:** Implement a confidence calibration layer to enable confidence-based auto-accept/auto-reject in validation mode
**Impact:** Medium — would allow skipping validation for high-confidence entities, reducing user effort
**Effort:** High (1-2 weeks — requires ML training)
**Target:** v1.1+ (dependent on FE-011 regex improvements first)
**Rationale:** Story 4.4 found 83.8% of entities have confidence=None (spaCy limitation). The 16.2% with regex confidence scores show counterintuitive precision (0.5-0.7 bucket better than 0.7-0.9). A dedicated calibration model is needed.

**Acceptance Criteria:**
- [ ] Calibration model trained on ground-truth corpus
- [ ] All detected entities assigned meaningful confidence (0.0-1.0)
- [ ] Higher confidence correlates with higher precision (monotonic)
- [ ] Optional `--auto-accept-threshold` flag in validation mode

**References:**
- [docs/qa/ner-accuracy-report.md](qa/ner-accuracy-report.md) — Confidence Score Analysis

---

#### FE-014: Extended Coreference Resolution 📅 v3.0 — Epic 9 Story 9.4
**Source:** Story 4.6 FB-001 (alpha feedback — entity variant grouping)
**Description:** Extend entity variant grouping beyond heuristic suffix/prefix matching to full NLP coreference resolution (pronoun resolution, contextual entity linking)
**Impact:** Medium — current heuristic grouping handles common cases (title variants, last-name-only references) but misses pronoun references ("il", "elle") and complex coreference chains
**Effort:** High (1-2 weeks — requires coreference model integration)
**Target:** v1.1+ (dependent on NLP model improvements)
**Rationale:** Story 4.6 implemented basic variant grouping (suffix matching, title stripping, preposition stripping). Full coreference resolution requires a dedicated NLP component (e.g., neuralcoref, crosslingual-coreference) which is out of scope for MVP.

**Acceptance Criteria:**
- [ ] Pronoun resolution for French (il/elle → nearest PERSON entity)
- [ ] Cross-sentence entity linking (contextual coreference)
- [ ] Integration with validation UI (grouped entities include pronoun references)
- [ ] No regression in current variant grouping behavior

**References:**
- [gdpr_pseudonymizer/nlp/entity_grouping.py](../gdpr_pseudonymizer/nlp/entity_grouping.py) — current heuristic implementation
- [docs/qa/alpha-feedback-summary.md](qa/alpha-feedback-summary.md) — FB-001 original feedback

---

#### FE-010: French Documentation Translation 📅 PLANNED FOR v1.1
**Source:** PM session (2026-02-08)
**Description:** Translate all user-facing documentation into French to serve the primary target audience (French-speaking researchers, HR professionals, compliance officers)
**Impact:** High — removes language barrier for the primary user base; lowers adoption friction before v2.0 GUI
**Effort:** Medium (1-2 weeks)
**Target:** v1.1 (Q2-Q3 2026)
**Rationale:** Primary audience is French-speaking (stated across PRD). Documentation translation is independent of the v2.0 GUI i18n effort and delivers immediate value to CLI users.

**Scope:**
- README.md (French version or bilingual)
- ALPHA-INSTALL.md / installation guide
- CLI `--help` text and error messages
- User guide / FAQ / troubleshooting
- CHANGELOG (summary sections)

**Out of Scope (deferred to v2.0 i18n):**
- GUI interface translation
- i18n architecture / framework
- Developer-facing docs (architecture, PRD, stories)

**Acceptance Criteria:**
- [ ] French README available (README.fr.md or bilingual README)
- [ ] French installation guide available
- [ ] CLI `--help` output available in French (via `--lang fr` flag or locale detection)
- [ ] User guide translated into French
- [ ] Language toggle or clear navigation between EN/FR versions
- [ ] Native French speaker review for quality

---

#### FE-015: Excel and Google Sheets Format Support ✅ Done — Epic 7 Story 7.4
**Source:** User inquiry (2026-02-19)
**Description:** Support Excel (.xlsx, .xls) and CSV formats for structured data pseudonymization. Google Sheets require export-to-Excel workflow (local-only architecture constraint).
**Impact:** Medium — HR/compliance professionals (GUI target audience) heavily use Excel for employee data, case management, research datasets
**Effort:** Medium (1-2 weeks)
**Target:** v2.1 or v2.2 (after v2.0 GUI ships)
**Rationale:** Natural extension after v2.0 GUI launch. Can leverage existing DOCX parser patterns. Structural preservation (formulas, formatting) adds complexity vs plain text extraction.

**Scope:**
- **Simple approach:** Process spreadsheet cells as plain text (flatten structure)
- **Advanced approach:** Preserve structure (columns, formulas, formatting) while pseudonymizing specific cells

**Acceptance Criteria:**
- [ ] Excel file loading (.xlsx, .xls) via openpyxl or xlrd
- [ ] CSV file support for simple tabular data
- [ ] Cell-by-cell entity detection and pseudonymization
- [ ] Output format options: Excel (preserve structure) or text (flattened)
- [ ] Google Sheets workflow documented (export → Excel → process)
- [ ] No regression in existing format support

**References:**
- v2.0 GUI target audience (HR professionals, compliance officers)
- Epic 5 Story 5.5 (PDF/DOCX format support — similar pattern)

---

#### FE-016: Neutral/Generic Pseudonym Theme ✅ Done — Epic 7 Story 7.3
**Source:** User request (2026-02-19)
**Description:** Add a "neutral" pseudonym theme option that uses generic identifiers (PER-001, PER-002, LOC-001, ORG-001, etc.) instead of named pseudonyms. Alternative to existing themes (french, lotr, star_wars).
**Impact:** Medium — useful for formal/legal contexts where themed names feel inappropriate, maximum anonymity (no cultural associations), simpler for automated data processing
**Effort:** Low (1-2 days)
**Target:** v2.0 (GUI) or v2.1
**Rationale:** Low implementation effort, clear use case. Can be added alongside GUI theme selector. No pseudonym library needed (counter-based generation).

**Use Cases:**
- Legal/compliance documentation requiring maximum formality
- Research datasets where cultural/thematic associations are undesirable
- Automated processing pipelines that prefer generic IDs
- Users who want pure anonymization without character-based pseudonyms

**Implementation Notes:**
- Counter-based generation per entity type (PERSON-001, LOCATION-001, ORGANIZATION-001)
- Or shorter format: PER-001, LOC-001, ORG-001
- Should support compositional logic (if "Marie Dubois" → PER-001, then "Marie" → PER-001-F, "Dubois" → PER-001-L)
- No library files needed — purely algorithmic

**Acceptance Criteria:**
- [ ] New theme option: `--theme neutral` (CLI) or "Neutral/Generic" (GUI dropdown)
- [ ] Generates identifiers: PER-{n}, LOC-{n}, ORG-{n} (or PERSON-{n} format, TBD)
- [ ] Compositional pseudonymization works (first/last name components)
- [ ] Mapping table stores neutral pseudonyms like any other theme
- [ ] Documentation updated (theme comparison table)
- [ ] No regression in existing theme functionality

**References:**
- Existing themes: data/pseudonyms/{french,lotr,star_wars}.json
- Theme selection: CLI `--theme` flag, GUI settings (Story 6.2)

---

#### FE-017: Persist Last-Used Database Across App Restarts ✅ Done — Epic 7 Story 7.2
**Source:** User feedback (2026-02-20)
**Description:** After selecting a database in the PassphraseDialog, persist that choice so it becomes the default on next app launch. Currently the app auto-detects databases but never remembers which one was last used — users must re-select every session.
**Impact:** Low-Medium — reduces friction for users who always work with the same database; especially important for single-project workflows
**Effort:** Low (1-2 hours)
**Target:** v2.0 (next GUI story)
**Rationale:** Config infrastructure already exists (`default_db_path` in `.gdpr-pseudo.yaml`, `save_gui_config()`). Only needs a `save_gui_config()` call after successful passphrase validation in `PassphraseDialog` or `HomeScreen._start_processing()`.

**Implementation Notes:**
- After successful DB selection + passphrase entry, save `config["default_db_path"] = db_path` via `save_gui_config()`
- On next launch, `PassphraseDialog._populate_db_paths()` already checks `config["default_db_path"]` — just needs to pre-select it in the combo box
- Consider: should "Create a new base" reset the default? Probably yes (new DB becomes default)

**Acceptance Criteria:**
- [ ] After selecting a database, the choice is persisted in `.gdpr-pseudo.yaml` as `default_db_path`
- [ ] On next app launch, the previously used database is pre-selected in the PassphraseDialog combo box
- [ ] Creating a new database also persists it as the new default
- [ ] User can still override by selecting a different database (choice updates the default)
- [ ] No regression in existing database detection or passphrase flow

**References:**
- `gdpr_pseudonymizer/gui/config.py` — `load_gui_config()`, `save_gui_config()`
- `gdpr_pseudonymizer/gui/widgets/passphrase_dialog.py` — `_populate_db_paths()`
- `gdpr_pseudonymizer/gui/screens/home.py` — `_start_processing()`

---

#### FE-018: Show Validation Keyboard Shortcuts in Help Menu ✅ Done — Epic 7 Story 7.2
**Source:** User feedback (2026-02-20)
**Description:** The F1 keyboard shortcuts dialog and the Settings screen shortcuts section only show 6 global shortcuts. The powerful keyboard navigation mode (Enter, Tab, Delete, Escape) and validation shortcuts (Ctrl+Z, Ctrl+F) are completely undocumented in the UI — users can only discover them by accident.
**Impact:** Medium — expert mode is a key productivity feature but zero discoverability makes it effectively invisible to most users
**Effort:** Low (1-2 hours)
**Target:** v2.0 (next GUI story)
**Rationale:** No code logic changes needed — just update the help dialog text and Settings shortcuts section to include all shortcuts.

**Missing Shortcuts (to add):**
- **Navigation mode:** Enter (activate), Tab/Shift+Tab (next/prev entity), Enter (accept), Delete (reject), Shift+F10 (context menu), Escape (exit mode)
- **Validation screen:** Ctrl+Z (undo), Ctrl+Shift+Z / Ctrl+Y (redo), Ctrl+F (filter entities)
- **Editor:** Ctrl++ (zoom in), Ctrl+- (zoom out)

**Acceptance Criteria:**
- [ ] F1 help dialog lists all keyboard shortcuts grouped by context (Global, Validation, Navigation Mode, Editor)
- [ ] Settings screen shortcuts section updated to match
- [ ] Navigation mode section clearly explains how to activate/deactivate (Enter to start, Escape to exit)
- [ ] Shortcuts displayed in French (consistent with existing UI language)
- [ ] No regression in existing help/settings functionality

**References:**
- `gdpr_pseudonymizer/gui/main_window.py:166-176` — `_show_shortcuts()` help dialog
- `gdpr_pseudonymizer/gui/screens/settings.py:181-202` — shortcuts section
- `gdpr_pseudonymizer/gui/widgets/entity_editor.py:369-527` — navigation mode implementation
- `gdpr_pseudonymizer/gui/screens/validation.py:133-148` — validation shortcuts

---

#### FE-019: "Masquer les validées" Toggle — Hide Confirmed Entities ✅ Done — Epic 7 Story 7.1
**Source:** User feedback (2026-02-20)
**Description:** Add a "Masquer les validées" checkbox next to the existing "Masquer les rejetées" toggle. When enabled, confirmed/accepted entities are hidden from the document view, letting users focus on remaining pending entities. Mirrors the existing hide-rejected pattern exactly.
**Impact:** Medium — significantly improves focus during validation of large documents where many entities are already confirmed; complementary to existing "masquer les rejetées"
**Effort:** Low (1-2 hours)
**Target:** v2.0 (next GUI story)
**Rationale:** Exact mirror of existing hide-rejected implementation. Same architecture: checkbox → signal → `set_hide_confirmed()` → skip in `_apply_highlights()`.

**Implementation Notes:**
- Add `_hide_confirmed_cb = QCheckBox("Masquer les validées")` in `EntityPanel._build_ui()` next to existing `_hide_rejected_cb`
- Add `set_hide_confirmed(hide: bool)` method to `EntityEditor` (mirrors `set_hide_rejected`)
- Add skip logic in `_apply_highlights()`: `if is_confirmed and self._hide_confirmed: continue`
- Connect signal in `ValidationScreen._connect_signals()`
- Consider: should this also hide known/auto-accepted entities? Probably yes (same visual state)

**Acceptance Criteria:**
- [ ] "Masquer les validées" checkbox visible next to "Masquer les rejetées" in the entity panel
- [ ] When toggled on, confirmed and known entities are hidden from document highlights
- [ ] Pending and rejected entities remain visible
- [ ] Toggle state does not persist across sessions (same behavior as hide-rejected)
- [ ] No regression in existing hide-rejected functionality
- [ ] Works correctly in both light and dark themes

**References:**
- `gdpr_pseudonymizer/gui/widgets/entity_panel.py:101-103` — existing `_hide_rejected_cb` pattern
- `gdpr_pseudonymizer/gui/widgets/entity_editor.py:98-101, 166-168` — existing `set_hide_rejected` + skip logic
- `gdpr_pseudonymizer/gui/screens/validation.py:128-131` — existing signal connection

---

#### FE-020: Validate-Once-Per-Entity — Group Occurrences on Accept/Reject ✅ Done — Epic 7 Story 7.1
**Source:** User feedback (2026-02-20)
**Description:** When a user accepts or rejects an entity (e.g., "Marie Dupont"), ALL occurrences of that same entity in the document should be accepted/rejected at once. Currently each occurrence has its own `entity_id` and must be validated individually — "Marie Dupont" appearing 8 times requires 8 separate validations.
**Impact:** High — this is the single biggest friction point in the validation workflow for documents with repeated entities; directly reduces validation time proportionally to entity repetition count
**Effort:** Medium (3-4 hours)
**Target:** v2.0 (next GUI story)
**Rationale:** The `bulk_accept(entity_ids)` infrastructure already exists in `GUIValidationState`. The missing piece is grouping reviews by canonical entity text and dispatching a bulk action when any single occurrence is accepted/rejected.

**Implementation Notes:**
- `GUIValidationState` already stores all `EntityReview` objects; need a reverse index from entity text → list of entity_ids
- When `accept_entity(entity_id)` is called, look up all other reviews with the same `entity.text` (or canonical form) and call `bulk_accept()` on all of them
- Use existing `_BulkActionCommand` for undo/redo support (undoing groups all occurrences back)
- Edge case: should this apply to keyboard navigation (Enter) and context menu accept equally? Yes — all accept/reject actions should propagate
- Edge case: partial names — "Marie" vs "Marie Dupont" should NOT group together (different entity text)
- Consider: make this opt-out via a setting? Probably not — validate-once is the expected default behavior

**Acceptance Criteria:**
- [ ] Accepting one occurrence of "Marie Dupont" confirms all occurrences in the document
- [ ] Rejecting one occurrence rejects all occurrences
- [ ] Undo reverses the group action (all occurrences revert to previous state)
- [ ] Sidebar list updates immediately for all affected occurrences
- [ ] Document highlights update immediately for all affected occurrences
- [ ] Different entity texts are NOT grouped (e.g., "Marie" and "Marie Dupont" remain independent)
- [ ] Works from keyboard navigation (Enter/Delete), context menu, and bulk selection
- [ ] No regression in existing bulk accept/reject by type or checkbox selection

**References:**
- `gdpr_pseudonymizer/gui/widgets/validation_state.py:112-115` — `accept_entity()` current single-id logic
- `gdpr_pseudonymizer/gui/widgets/validation_state.py:156-164` — `bulk_accept()` existing infrastructure
- `gdpr_pseudonymizer/gui/widgets/validation_state.py:144` — `EntityReview` with unique `entity_id` per occurrence
- `gdpr_pseudonymizer/gui/screens/validation.py:291-295` — `_on_entity_state_changed()` refresh logic

---

#### FE-021: Database Operations on Background Thread ✅ COMPLETED (Story 6.7.2)
**Source:** Story 6.5 QA Gate (PERF-001)
**Status:** ✅ **COMPLETED** — Implemented in Story 6.7.2 (v2.0 release, 2026-03-04)
**Outcome:** All DatabaseScreen operations (entity listing, search/filter, deletion, CSV export) run on background threads via QRunnable + WorkerSignals pattern.

---

#### FE-022: Batch Validation Workflow ✅ COMPLETED (Story 6.7.3)
**Source:** Story 6.5 AC3 (DEFERRED-001)
**Status:** ✅ **COMPLETED** — Implemented in Story 6.7.3 (v2.0 release, 2026-03-04)
**Outcome:** Optional per-document validation in batch processing. Users can validate/reject entities for each document before pseudonymization proceeds. "Skip validation" remains the default.

---

## 🐛 Planned for v2.3.1

Decided by Lionel on 2026-11-04, after the read-only Codex release review of v2.3.0 (`main` `90abef3`) and QA's check of each finding. Only these two bugs go into 2.3.1, with TD-005, which Lionel added on 2026-11-05: "drop 3.10 in 2.3.1 (beware; 2.3.1 already has stuff planned in it)". None of the three leaves a name in clear.

#### BUG-001: Two custom pseudonyms each accepted, then both refused at finalization 📅 v2.3.1
**Source:** v2.3.0 release review (Codex), verified by QA
**Description:** When two people share a first name and you choose custom pseudonyms where one has a two-word surname (« Aurore Bruneau » for « Élodie Martin », « Aurore Le Goff » for « Élodie Dupont »), both are accepted during review, then finalization refuses both and writes nothing. Its message wrongly blames the mapping database. The cause: a two-word surname in a custom pseudonym is split as first name « Aurore Le » plus surname « Goff ». The same split stores « Inès Le » as the first-name pseudonym of « Ségolène » when « Inès Le Goff » is chosen, so a later « Ségolène » gets « Inès Le Roque ».
**Impact:** A refusal at the end of a review and odd later pseudonyms. No name in clear.
**Where:** `core/custom_pseudonym.py` (finalization reparses the choice with the stored bindings only). New in v2.3.0 (Stories 10.11, 10.16).
**Fix direction:** Keep the first-name/surname split accepted during review, and use the same split to check and to store.
**Status:** ✅ **COMPLETED** — Fixed in Story 11.2 (v2.3.1)
**Outcome:** The review and its end now split the review's custom pseudonyms the same way, so what the review accepts is written. A linking word just before the last word now stays with the last name (Lionel, 2026-11-05, widening his Story 10.11 Q-G rule), so « Inès Le Goff » is « Inès » + « Le Goff »; pseudonyms already saved keep their split. Surnames with two linking words: KL-007.

#### BUG-002: `import-mappings --no-skip-duplicates` replaces nothing when you answer yes 📅 v2.3.1
**Source:** v2.3.0 release review (Codex), verified by QA; first noted in Story 10.7
**Description:** With `--no-skip-duplicates`, answering yes to « Replace existing mapping? » inserts a new row instead of updating the existing one. The database refuses it (one name and type, one row), and the command counts the row as skipped.
**Impact:** Your answer is ignored and the old pseudonym stays. The summary says "Skipped: 1".
**Where:** `cli/commands/import_mappings.py` (the replace branch builds a new entity). Already in v2.2.0.
**Fix direction:** Update the confirmed existing row in one transaction.
**Status:** ✅ **COMPLETED** — Fixed in Story 11.2 (v2.3.1)
**Outcome:** A yes replaces the existing row's pseudonym in one transaction; the row keeps its id and its name as stored. The summary counts it on a "Replaced:" line.

#### TD-005: Python 3.11 floor and dependency security refresh 📅 v2.3.1
**Source:** 61 open Dependabot alerts on `poetry.lock` (2026-11-05), 6 critical (5 Pillow, 1 certifi)
**Description:** The fixed Pillow 13.0.0 and filelock 4.2.1 need Python 3.11 or later, so with the 3.10 floor a lock refresh closes only 8 of the 61 alerts. Python 3.10 is end of life. PyPI downloads over 90 days: 3.10 = 4, 3.11 = 17, 3.12 = 20.
**Impact:** None for users: the desktop builds leave Pillow out, make no network calls and bundle the spaCy model, and `pip` installs do not use the lock file. On Python 3.10, pip keeps installing 2.3.0.
**Where:** `pyproject.toml`, `poetry.lock`, `mypy.ini`, `.github/workflows/ci.yaml`, `tests/unit/test_project_config.py`, the user docs (Story 11.1).
**Fix direction:** Raise the floor to 3.11 and refresh pillow, certifi, urllib3, setuptools, filelock, fpdf2 and black in the lock.

## 🔎 Known limitations (not scheduled)

KL-001 to KL-005 were found by the same release review. Each of those needs conditions a real user is very unlikely to meet, so none is scheduled (Lionel, 2026-11-04). KL-006 to KL-014 have their own source and decision, in their entries. Reopen one only if a real user reports it (KL-013 also for a database far larger than 20,000 names; KL-014 also at the next change to detection on spreadsheet cells or short text). None but KL-014 leaves a full name in clear; KL-008 and KL-010 say where one word can.

- **KL-001:** `delete-mapping` can miss a v2.2.0 row of a name with five or more accented words, when that name's accents were stored two ways and v2.2.0 cut a « Mé… » word as the title « Me ». The command then reports the erasure as complete.
- **KL-002:** Two programs opening a pre-2.3 database for the first time within the same milliseconds: one can wrongly report "format not recognised". Opening it again works.
- **KL-003:** Desktop batch review can hang if « Annuler le lot » is clicked in a window of a few microseconds. A second click ends it.
- **KL-004:** In single-document mode, if you open the next document and reach its review before the previous one finishes writing (0.1 to 0.25 s), the previous result is offered under the next file's name.
- **KL-005:** `delete-mapping "Meprof"` erases the v2.2.0 row of « Mèprof » (a name made only of title abbreviations, saved as a lone accent).
- **KL-006:** With the PER-001 style only (`--theme neutral_id`): after « Marie Dubois » and « Marie Dupont », a bare « Marie » gets PER-001-P in one run and PER-002-P in later runs. The default style gives the same pseudonym in every run (measured over three runs). Three places pick the pseudonym of a bare first name, each by its own rule: the first matching name in the document (`core/document_processor.py:625`), the reload of saved mappings, where the last saved wins (`pseudonym/library_manager.py:790-792`), and the database lookup, where the first saved wins but which is never reached, because the reloaded value is checked first (`pseudonym/assignment_engine.py:359-374`). Which Marie a bare « Marie » means can never be known from the text. Found on 2026-11-05, not by the release review; Lionel, 2026-11-05: "backlog it". Reopen if a `neutral_id` user reports it.
- **KL-007:** A custom pseudonym whose surname has two linking words (« Aurore de La Fontaine », « Aurore van der Berg »), chosen for « Élodie Martin » when no other custom pseudonym of the review shares its first name, keeps only the last linking word with the last name: first name « Aurore de », last name « La Fontaine ». A later « Élodie » alone is then written « Aurore de ». Next to another custom pseudonym with the same first name it is usually split right; but when that other pseudonym's surname starts with the same linking word (« Aurore de Sousa » next to « Aurore de La Fontaine »), the two are stored with different first names (« Aurore » and « Aurore de »), and a later « Élodie » alone is written « Aurore ». No name is left in clear. Found by the Story 11.2 SM's check of the rule Lionel chose on 2026-11-05 ("2: widen the rule (Recommended)"); backlogged as rare on the orchestrator's instruction. Reopen if a user reports it.
- **KL-008:** A pseudonym part kept for consistency can be a real name of a later document. Example: a first document saves « Élodie Martin » as « Claire Morin »; in a later one that also names a real « Claire Petit », « Élodie Dupont » is written « Claire … ». One real first name keeps one pseudonym first name (Story 10.11, Q-D), so the part is not drawn again. Measured on generated case files with the default library: in 4.2% of documents (2.4% with a realistic mix of names, 6.1% with very common names); 0.05% with the Star Wars and Lord of the Rings libraries. No full name is left in clear. In 3 of 21,595 names, the kept part was a word of the person's own name (« Michel Bernard » written « Bernard Aubert »); Story 11.7 finds those and warns when such a document is written. Found by the Story 11.5 SM; measured in Story 11.6. Kept by Lionel, 2026-11-11. Reopen if a user reports it.
- **KL-009:** A drawn pseudonym is compared with the names and capitalised words of the document being written, not with names saved from other documents (custom pseudonyms are). Measured on generated case files with the default library: 5.2% of drawn first or last names equal a real name saved from an earlier document (0.14% with the Star Wars and Lord of the Rings libraries), and a drawn place can equal a real town saved from another document (234 times in 23 databases), since the library's towns are real French towns. No name of the document being written is left in clear. Found by the Story 11.5 SM; measured in Story 11.6. Kept by Lionel, 2026-11-11. Reopen if a user reports it.
- **KL-010:** A document being written while `replace-pseudonym` or « Remplacer la sélection » runs on the same mapping database can still write the old pseudonym: it chose its pseudonyms before the replacement and writes its file after. Only that document is affected, as a document already written is; process its original document again to write the new pseudonym. It needs a replacement and a document being processed at the same time on one database; not measured. Found by the Codex review of Story 11.7. Kept by Lionel, 2026-11-12. Reopen if a user reports it.
- **KL-011:** For a name found with two titles (« M. le Dr Paul Lefèvre »), the review list shows « M. » in front of the pseudonym, while the file replaces the whole « M. le Dr Paul Lefèvre » with the pseudonym alone. Of 14 title forms measured, it is the only one where the list and the file differ. Nothing is left in clear. Found by the Story 11.5 SM's title probe. Kept by Lionel, 2026-11-13. Reopen if a user reports it.
- **KL-012:** An install of 2.3.2 or earlier that is never upgraded keeps its old uninstaller, which deletes the whole install folder, including files the installer did not put there. It matters only for a folder typed by hand during the install. Installing the next version first gives the new uninstaller (or, for a typed folder, a copy in its own subfolder and a message saying how to delete the old one). Found by the orchestrator, 2026-11-18. Reopen if a user reports it.
- **KL-013:** In the desktop « Base de données » screen, with the own-word rows shown (Story 11.7), clicking « Remplacer la sélection (N) » builds the replacement plan on the window's thread before the confirmation dialog appears, so the window does not respond for that moment: about 273 ms at 10,000 saved names and 549 ms at 20,000. Nothing is written during it, and the replacement itself runs in the background as before. Found by Story 11.7 QA (QA Results, PERF-117-01, low). Lionel, 2026-11-21: recorded as a known limitation. His answer: "yes". Reopen if a user reports the pause, or for a database far larger than 20,000 names.
- **KL-014:** A full name the detector does not know, with little text around it, can be missed and written in clear. A missed name is never shown in the review, and the file is written with it in clear. First seen alone in a spreadsheet cell by the Story 21.1 SM's probe with the real detector (`baseR_realCells.log`; Story 21.1, Observations): in a two-row `.csv`, « Quilla Dorn » was found and replaced, « Vorlan Mestrix » was not. Measured by the PM on 2026-12-15 (`rgpd-analysis\kl014\`: `logs\run_rep1..3.log`, `data\results_rep1.tsv`, `data\names.tsv`): 220 invented full names, blind-checked (`checked=740 not_in_main_corpus=740`), the real detector through the real `process` command, three runs with identical results. Out of 220: a full name alone in a cell, 44 left wholly in clear and 56 more partly in clear, the part left mostly the surname (`.csv` and `.xlsx` the same); the surname in capitals before the first name, 68 wholly and 58 partly; the whole name in capitals, 100 and 73; the name after a civil title (Mr or Mrs, written in French), 0; the first name alone, 42 in clear; the surname alone, 55; the name inside a sentence, 26 and 35. Plain text is no better: one name per line in a `.txt` gives 61 wholly and 54 partly in clear. So the cause is a name outside the app's name lists with little text around it, not the spreadsheet; the layout (a header, the columns, the separator) has no effect, because each cell is analysed alone. A name saved from an earlier document is not caught again when the detector misses it: 0 of 29. Limit of the measurement: all the names were invented, outside the app's lists; how often real users' names fall outside them is not measured. Noted by the orchestrator on 2026-12-13 as outside Story 21.1; recorded here by the orchestrator, 2026-12-15 (the brief for Epic 21's close). Lionel, 2026-12-15: before a fix is chosen, the PM measures with the real detector how often a full name alone in a spreadsheet cell is missed. His answer: "yes, measure it first". The measurement is done. Lionel, 2026-12-16: spreadsheet support is withdrawn, in Epic 22 (to be written): the next release warns, in the user docs and on screen, that spreadsheet support is being withdrawn and can leave names in clear, and version 3.0 removes spreadsheet input. His answer: "yes, warning now and removal in 3.0". Epic 22's Story 22.1 has put the warning on main (`fa82bab`, PR #156, 2026-12-18), for the next release: the command line, the desktop app and the user docs say that spreadsheets will no longer be accepted from version 3.0, that a name alone in a cell can stay in clear and that every output file must be checked by hand. Story 22.2 removes spreadsheet input in 3.0, after Lionel's go. The withdrawal covers only the spreadsheet part: the same cause leaves names in clear in plain text with one name per line (61 wholly and 54 partly in clear out of 220, above), which stays open as a known limitation. Reopen if a user reports a name left in clear in a spreadsheet, or at the next change to detection on spreadsheet cells or short text.

Further non-leak items decided during Epic 10 are listed in the Backlog sections of Stories 10.19 to 10.22 (`docs/stories/`).

---

## 📊 Monitoring Items

### MON-001: Validation UI Performance with Real Users
**Source:** Story 1.9 QA Gate
**Description:** Monitor user validation time with real-world large documents (100+ entities)
**Metric:** Validation time per unique entity, user completion rate
**Target:** <10 seconds per unique entity, ≥90% completion rate
**Action if Missed:** Investigate UX bottlenecks, consider additional optimizations

---

### MON-002: Hybrid Detection Processing Time in Production
**Source:** Story 1.8 QA Gate
**Description:** Monitor hybrid detection processing time to ensure 0.07s average holds at scale
**Metric:** Processing time per document (avg, p95, p99)
**Target:** <30s per document (current: 0.07s)
**Action if Missed:** Profile performance, optimize regex patterns or spaCy loading

---

### MON-003: LOCATION and ORG Detection Accuracy
**Source:** Story 1.8 QA Gate
**Description:** Monitor LOCATION (+24.2%) and ORG (+3.1%) detection improvements in production
**Metric:** User-reported false negatives (missed entities) by type
**Target:** <10% user-added entities for LOCATION/ORG
**Action if Missed:** Add additional regex patterns for LOCATION/ORG

---

### MON-004: Context Cycling UX Discoverability
**Source:** Story 1.9 QA Gate
**Description:** Track whether users discover and use X key for context cycling
**Metric:** Usage logs (if added), user survey feedback
**Target:** ≥50% of users use context cycling for multi-occurrence entities
**Action if Missed:** Improve discoverability (e.g., FE-001 visual indicator)

---

### MON-005: spaCy Python 3.12/3.13/3.14 Compatibility
**Source:** Story 1.8 QA Gate, PM Review (2026-02-04)
**Owner:** PM (quarterly check) + DevOps (implementation)
**Description:** Monitor spaCy releases for Python version compatibility; verify wheel availability before expanding support
**Metric:** spaCy release notes, PyPI wheel availability, GitHub issues
**Frequency:** Quarterly review (or upon major spaCy/Python release)
**Target:** Add Python version to CI within 1 month of confirmed spaCy wheel availability
**Action if Available:**
1. Verify spaCy wheels available on PyPI for target Python version
2. Test locally: `pip install spacy` on target Python version
3. Run full test suite on target version
4. If passing: Update CI matrix, pyproject.toml, and documentation (see TD-004)

**Current Status (2026-11-05):**
| Python | spaCy Status | CI Status | Action Needed |
|--------|--------------|-----------|---------------|
| 3.12 | ✅ Verified | ✅ In matrix | None |
| 3.13 | ✅ Verified (thinc 8.3.13 has cp313 wheels) | ✅ In matrix (Story 11.3) | None: closed for 3.13 |
| 3.14 | Not measured | ❌ Not in matrix (`python = "<3.14"`) | Monitor |

**Story 11.3 Measurement (2026-11-05):** The thinc blocker is gone: the locked thinc 8.3.13, spaCy 3.8.14, numpy 2.2.6, srsly 2.5.3, blis 1.3.3, cymem, preshed and murmurhash publish cp313 wheels. Python 3.13 is tested in CI from Story 11.3 (`test (ubuntu-22.04, 3.13, false)`). Correction to the Story 7.6 line below: PySide6-Essentials 6.7 does not support Python 3.13. Every 6.7 release declares `Requires-Python <3.13`; the first release that allows 3.13 is 6.8.0.2 (2024-10-24). Story 11.3 moved PySide6-Essentials to 6.8.3 for every Python version; the desktop app now needs macOS 12 or later with pip, and the DMG declares macOS 14 (it bundles NumPy's macOS 14 build). 3.14 stays monitored.

**Story 7.6 Confirmation (2026-03-17):** Python 3.13 still blocked by `thinc` v9.1.1 (no cp313 wheels). PySide6-Essentials supports 3.13 via stable ABI. Documented in CHANGELOG.md Known Issues. Will be added once thinc ships cp313 wheels.

**Story 4.6 Finding (2026-02-09):** Python 3.13 blocked by `thinc` (spaCy's ML backend). Neither thinc 8.3.2 (locked) nor thinc 9.1.1 (latest) publishes cp313 wheels. Also blocked: `srsly` <2.5.0 and `numpy` <2.1.0 lack 3.13 wheels. Re-evaluate when thinc publishes 3.13 support.

**References:**
- spaCy releases: https://github.com/explosion/spaCy/releases
- spaCy PyPI: https://pypi.org/project/spacy/#files
- TD-004: Python Version Support Inconsistency

---

## 🧪 Test maintenance (not scheduled)

Test gaps found during a story and kept out of its scope. Each waits for its pull trigger.

#### TD-006: The long-line test checks only the first organisation pattern ⏸️ Until the organisation patterns change
**Source:** Story 11.8, the SM's probe (Dev Notes "Found while preparing, not in scope"), 2026-11-18
**Description:** `tests/unit/test_hybrid_boundaries_run_on.py::TestOrgNameShape::test_adversarial_line_is_linear` runs organisation patterns 0 and 1 over three long lines, but no line contains a keyword such as « Société » or « Institut ». So pattern 1 fails at once at every position and is never exercised: it took 0.29 ms whether healthy or slowed. The test guards pattern 0 only.
**Impact:** None today. A change that made pattern 1 backtrack on a long line would not fail this test.
**Where:** `gdpr_pseudonymizer/resources/detection_patterns.yaml`, `organizations` pattern 1 (the prefix keyword pattern, l.88); the test above.
**Fix direction:** A long line led by a keyword, so the test guards pattern 1 too.
**Pull trigger:** The next change to the organisation patterns in `gdpr_pseudonymizer/resources/detection_patterns.yaml`.
**Decision:** Lionel, 2026-11-19. The question asked: "Shall docs/BACKLOG.md get a line saying the long-line test only checks the first organisation pattern, to look at again the next time the organisation patterns change?" His answer: "yes".

#### TD-008: Two desktop batch tests of Story 11.5 do not patch the dialogs ⏸️ Until the desktop batch screen or its review flow changes
**Source:** Story 13.1 QA, TEST-131-01 (QA Results, round of 2026-11-21, section 4), 2026-11-21
**Description:** `tests/unit/gui/test_review_list_written_pseudonym_review.py::test_desktop_batch_previews_use_the_theme_and_are_written` (Story 11.5's T22) installs no `_Dialogs(monkeypatch)`, and `::test_desktop_type_change_updates_the_list_at_once[batch]` (T25) installs it only in its `single` branch. If a regression made the review and the end disagree, these two cases would open the real « Pseudonymes remplacés » dialog (`gdpr_pseudonymizer/gui/screens/batch.py:1220`, title; `:1223`, `.exec()`) and block until the pytest timeout, instead of failing fast. Story 13.1 fixed the same gap in its own P11 and P12 with `_Dialogs(monkeypatch)` in every case (`87b3a42`); under mutant M24 the batch case went from the 300 s timeout to 1.3 s.
**Impact:** None while the code is right. Such a regression would show in these two cases as a 300 s timeout, not as a failed assert.
**Where:** the two tests above.
**Fix direction:** `dialogs = _Dialogs(monkeypatch)` at the start of each test, before the case branch, as Story 13.1's P11 and P12 do (`tests/unit/gui/test_place_word_review.py`).
**Pull trigger:** The next change to the desktop batch screen or its review flow.
**Decision:** Lionel, 2026-11-21: Story 11.5's T22 and T25[`batch`] get this backlog line, to be fixed at the next change to the desktop batch screen or its review flow. His answer: "yes".

#### TD-009: Three details of Story 13.1's place-draw speed fix are not pinned by a test ⏸️ Until the place draw changes
**Source:** Story 13.1 QA, TEST-131-03 (QA Results, round of 2026-11-21; `docs/qa/gates/13.1-place-same-kind.yml`), 2026-11-21
**Description:** Three details of the speed fix (PERF-131-01) pass every test. M45a: the draw re-calling `accepts_value` on each attempt adds at most one tier build per successful draw. M45e: `accepts_value` checking the fit before the free check costs one tier build per review proposal. Q8: `accepts_value`'s place branch without `_place_free`; its used half is masked by `_proposal_row`'s own used check, and its real-name half matters only when the end's names refuse a place the review's names did not. None changes what is drawn or brings back per-attempt work.
**Impact:** None today. A later change could bring one of these back without a test failing.
**Where:** `gdpr_pseudonymizer/pseudonym/library_manager.py`, `_select_location` (l.744), `accepts_value` (l.238) and `_place_free` (l.288); `gdpr_pseudonymizer/core/document_processor.py`, `_proposal_row` (l.1128); W8, `tests/unit/test_place_word.py::test_used_up_draw_builds_its_tiers_once`.
**Fix direction:** From QA: a W8 case on a fresh library, and a `_proposal_row` case where the end refuses a place on its real-name check.
**Pull trigger:** The next change to how place pseudonyms are drawn (`library_manager.py` `_select_location` / `accepts_value`).
**Decision:** Lionel, 2026-11-21: these three details of Story 13.1's speed fix get this backlog line, to be pinned at the next change to how place pseudonyms are drawn. His answer: "yes".

---

## 🔧 Code and data maintenance (not scheduled)

Items found during a story, kept out of its scope, that are not test gaps. Each waits for its pull trigger.

#### TD-010: Re-running the gender lookup script would change three sets of names ⏸️ Until someone re-runs `scripts/build_gender_lookup.py`
**Source:** Story 11.6 (Dev Notes, "The gender lookup is not changed by this story"), 2026-11-10; raised again by the orchestrator, 2026-11-22
**Description:** `gdpr_pseudonymizer/resources/french_gender_lookup.json` was built once by `scripts/build_gender_lookup.py` (Story 5.2) from the `neutral` pseudonym library's male and female first names and `french_names.json`. Story 11.6 cleaned the pseudonym lists but did not re-run the script, so the table still reflects the old lists. Re-running it on today's lists would make three changes: « Felix » (male today, l.270) and « Nancy » (female today, l.828) drop out of the table, and « Ayden » and « Ayoub » (ambiguous today, l.948-949) become male only. See also Story 11.6's note, which lists further plain forms that would drop out (« Anaelle », « Annaelle »). The same note also names « Andrea », but the script keeps « Andrea » ambiguous whatever the lists say (`KNOWN_AMBIGUOUS`, `scripts/build_gender_lookup.py:48`, applied at l.391-395), so it would not drop out.
**Impact:** None today: nothing runs the script. The script writes only `data/french_gender_lookup.json` (`scripts/build_gender_lookup.py:422-424`), while the app reads `gdpr_pseudonymizer/resources/french_gender_lookup.json` (`resources/__init__.py:11`, `pseudonym/gender_detector.py:41-43`); Story 11.6 found the two copies identical. The changes reach users only if a re-run's table is also copied into the resource: then a real « Felix » or « Nancy » would get no gender (the detector does not fold accents), and a real « Ayden » or « Ayoub » would always get a male pseudonym.
**Where:** `scripts/build_gender_lookup.py`; `data/french_gender_lookup.json` (the script's output); `gdpr_pseudonymizer/resources/french_gender_lookup.json` (the copy the app reads, through `resources/__init__.py` `FRENCH_GENDER_LOOKUP_PATH` and `pseudonym/gender_detector.py`).
**Fix direction:** Before copying a re-run's table into the resource, diff it against today's and decide these names on purpose, not by the script's side effect.
**Pull trigger:** Any re-run of `scripts/build_gender_lookup.py`, or any change to either copy of `french_gender_lookup.json`.
**Decision:** Lionel, 2026-11-22, recorded in the orchestrator's decision log (no story holds it), after the context was explained to him (the table built once from the pseudonym lists, Story 11.6 cleaning the lists but not the table, and the three changes above). The question asked: "Should the next docs PR add a backlog line warning not to re-run the gender lookup script without checking these three changes?" His answer: "yes, add the line".

#### TD-011: Debug log lines hold detected names ⏸️ Until a user can turn on DEBUG logging
**Source:** Codex review 1 of Story 14.1, P2 (on `ac72640`; Story 14.1, Task 5.2 and Decisions Recorded), 2026-11-26
**Description:** 11 DEBUG log calls put detected text or a name in a field (counted by the PO on `2f18895`): in `gdpr_pseudonymizer/nlp/hybrid_detector.py`, `duplicate_entity_removed` (l.1017), `org_supersedes_person` (l.1051), `ambiguous_entity_added` (l.1063, `regex_text` and `spacy_text`), `junk_only_entity_filtered` (l.2087), `entity_boundary_trimmed` (l.2098), `title_only_entity_filtered` (l.2137) and `label_word_entity_filtered` (l.2177); in `gdpr_pseudonymizer/core/document_processor.py`, `component_matched_in_batch` (l.918 and l.926, `component` and `matched_entity`) and `processing_entity` (l.1428, `entity_text`); in `gdpr_pseudonymizer/nlp/entity_grouping.py`, `ambiguous_person_names_detected` (l.296, the names themselves). Codex's example: Story 14.1's rule adds a person inside an organisation spaCy found, and the merge then logs both texts in `ambiguous_entity_added`.
**Impact:** None today: no user can reach DEBUG. The CLI commands call `configure_logging()` at its default, INFO (`utils/logger.py:16`), and the desktop app calls `configure_logging("INFO")` (`gui/app.py:49`). The config file's `logging.level` is checked and parsed (`utils/config_manager.py:134` into `config.log_level`; `cli/config.py:247`) but never passed to `configure_logging`, although `gdpr-pseudo config set logging.level DEBUG` is accepted and shown as an example (`cli/commands/config_show.py:332`, `:380`): a user can set DEBUG and nothing changes. `--verbose` sets nothing (`cli/main.py:150-158`). Once DEBUG is reachable, these lines write names to the log in clear.
**Where:** the 11 calls above; `gdpr_pseudonymizer/utils/logger.py`.
**Fix direction:** Log positions, types and counts instead of text, as Story 14.1's `lone_first_name_added` (`hybrid_detector.py:1672`) does. The fix includes a test that no log line holds a name: detection and processing run at DEBUG on a text with invented names, and none of them appears in the captured log.
**Pull trigger:** Before any user-facing way to turn on DEBUG logging (applying `logging.level`, a working `--verbose`, a desktop option).
**Decision:** Lionel, 2026-11-26. The question asked: "Should the names in debug logs go on the backlog, to be fixed before anything lets a user turn on debug logging? (~35 debug lines in hybrid_detector.py and document_processor.py log detected text; no user path reaches DEBUG today: CLI and GUI call configure_logging at INFO, config logging.level parsed but never applied, --verbose sets nothing; includes the old 'processing_entity' line. Options a backlog, b own story after 14.1, c fix in 14.1 + 2nd Codex. The P3 speed finding to the backlog too.)" His answer: "a", the backlog: no story of its own and no fix in Story 14.1. The question's "~35" counted more widely; the 11 calls above are those whose fields hold text, one of them in a third file.

#### TD-012: The lone-first-name rule's overlap scan grows with the square of the number of names ⏸️ Until the rule changes or a user reports slowness
**Source:** Story 14.1 QA, PERF-141-01 (QA Results; `docs/qa/gates/14.1-first-names-short-text.yml`), and Codex review 1 of Story 14.1, P3, 2026-11-26
**Description:** `_lone_first_names` (`gdpr_pseudonymizer/nlp/hybrid_detector.py:1626`) checks each listed first name it meets against every person span found so far, including the ones it has just added (`any(a < end and start < b for a, b in persons)`, l.1652), so its time grows with the square of the number of names. QA measured: a 10,000-line list of names adds about 2.17 s; a 10,158-word document adds 86 ms (detection 5.41 s → 5.57 s).
**Impact:** Negligible on ordinary documents next to spaCy; a long list of names is slower to process.
**Where:** `_lone_first_names`, above.
**Fix direction:** From QA: keep the persons sorted and find overlaps with `bisect`.
**Pull trigger:** The next change to that rule, or a user report of slowness.
**Decision:** Lionel, 2026-11-26, in the same question as TD-011 ("The P3 speed finding to the backlog too."). His answer: "a", the backlog.

#### TD-013: A language switch in Settings leaves the screen-reader texts in the old language until restart ⏸️ Until a user reports it or the language switch changes
**Source:** Story 16.2 QA, UX-162-01 (QA Results; `docs/qa/gates/16.2-texts-with-no-english.yml`), 2026-12-01; Story 19.1 QA, UX-191-01 (QA Results; `docs/qa/gates/19.1-desktop-singular-counts.yml`), 2026-12-05
**Description:** Choosing another language in Settings while the app runs (`gdpr_pseudonymizer/gui/screens/settings.py:397`, `_on_language_changed`, which calls `switch_language` at l.407; `gui/i18n/translator.py:102`) installs the new translator, and Qt sends a `LanguageChange` event; each screen's own `changeEvent` then calls its `retranslateUi`, which sets its visible texts again (for example `MainWindow.changeEvent`, `gui/main_window.py:283`, calls `retranslateUi`, l.249). No `retranslateUi` sets a screen-reader name or description again, apart from two widgets of the database screen (`gui/screens/database.py:315-316`, `:326-327`). `MainWindow.retranslateUi` sets the « Fichiers récents » menu title again (l.260) but does not rebuild its items, so the placeholder « (aucun fichier récent) », built by `_rebuild_recent_menu` (l.402, its text at l.406), keeps the old language. QA's probe (the app started in French, switched to English through the settings handler, 7 screens swept): 90 distinct screen-reader names and descriptions stay French, 77 of them Story 16.2's and 13 that had English before (« Éditeur de document »), and the menu line too. The visible texts do switch. The review rows read aloud switch only when they are built again: each row stores its text in `AccessibleTextRole` when it is created (`gui/widgets/entity_panel.py:459`, in `_create_entity_item`, l.413), and `EntityPanel.changeEvent` (l.192) calls `retranslateUi` (l.179), which neither rebuilds the rows nor sets that text again, so rows already shown keep the old language until the list is filled again (`populate`, l.207). The switch also sets the results screen's three counts back to « 0 »: `ResultsScreen.changeEvent` (`gui/screens/results.py:151`) calls `retranslateUi` (l.132), which sets the zero-state texts (l.137-146), while the real counts are set only by `show_results` (l.156, the counts at l.200-210). During a review, the switch also sets the review panel's « Entités (0) » and « Reste : 0 » (`gui/widgets/entity_panel.py:181-182`, in `retranslateUi`) until the next update, since the real values are set only at l.278 (`populate`) and l.492-495 (`_update_pending_counter`); this is read in the code, not run. Texts from earlier stories behave the same way. Story 19.1's QA found three more texts of this kind (UX-191-01, measured by its driver on the base and on the head, with identical texts; lines read at `3978f59`). The database screen's `retranslateUi` (`gui/screens/database.py:289`) sets its status line to « 0 correspondances » (l.311), so the screen shows that, with no selected count, while rows are still listed; the real text is set only by `_update_status` (l.723, its text at l.735), which runs when a row is ticked or unticked (`_on_cell_changed`, l.721) or the table is filled again (`_populate_entity_table`, l.587, calls it at l.629: on a load, l.565, and on a search or a type filter, `_apply_filters`, l.641). The line under the results counts (« 1 nouvelle | 2 réutilisées | 1.5s ») is set only by `show_results` (`gui/screens/results.py:222`), and the detection message (« Nous avons trouvé … dans votre document. ») only by `ProcessingScreen._on_finished` (`gui/screens/processing.py:340`); neither `retranslateUi` (`results.py:132-149`, `processing.py:167-180`) sets them again, so both keep the old language until the next document. The base reads the same before Story 19.1 (at `6910a4b`: `database.py:311`, `results.py:199`, `processing.py:327`). Two more resets of the same kind, read in the code, not run (the same lines at `6910a4b`): the database screen's `retranslateUi` also sets its delete button back to « Supprimer la sélection (0) » (`database.py:312`) while rows stay ticked, until `_update_status` sets the real count again (l.742-743); and the analysis screen's `retranslateUi` sets its phase line back to « En attente... » (`processing.py:169`), so after « Analyse terminée » (set at l.315, in `_on_finished`) or « Erreur » (set at l.372, in `_on_error`) it reads « En attente... » until the next document starts (`start_processing`, l.208).
**Impact:** Always, after a language change in Settings, until the app restarts: a screen reader reads the old language, and the File menu shows the old placeholder when there is no recent file. The results screen's three counts go back to « 0 » until the next results are shown, and during a review the panel's entity and remaining counts may show 0 until they next change. The database screen's status line reads « 0 correspondances » while rows are still listed, until a row is ticked or unticked, a search or type filter changes, or the list is loaded again; the line under the results counts and the detection message keep the old language until the next document. Read in the code, not run: the database screen's delete button reads « Supprimer la sélection (0) » while rows stay ticked, until the next tick, search, filter or load, and after an analysis the phase line reads « En attente... » instead of « Analyse terminée » or « Erreur » until the next document. Starting the app in the chosen language is correct: `gui/app.py` installs the translator (l.79) before it builds the window (l.89).
**Where:** the `retranslateUi` method of each screen and widget (e.g. `gui/screens/batch.py:511`); `gui/main_window.py`, `retranslateUi` (l.249) and `_rebuild_recent_menu` (l.402).
**Fix direction:** From QA: on `LanguageChange`, set the screen-reader names and descriptions again, and rebuild the recent-files placeholder.
**Pull trigger:** A user report, or the next change to the language switch.
**Decision:** Lionel, 2026-12-02. The question asked: "Should the screen-reader texts after a language switch go on the backlog, as a line to fix when someone needs it?" His answer: "yes, backlog".

#### TD-014: Some command-line lines drop bracketed text from names and paths, or stop on it ⏸️ Until a user reports it or one of these commands' output changes
**Source:** Story 21.1, the dev's search of `cli/` (Dev Notes « Markup in `cli/` », 2026-12-13, after QA's gate) and its Observations (the success lines); the orchestrator, 2026-12-15
**Description:** The command line prints most lines through Rich markup. There, a bracket that opens with a lowercase letter, `#` or `@` is read as a style tag, so the bracket and the text inside it are not shown, and a backslash just before such a bracket is read as an escape and not shown. A bracket that opens with `/` is read as a closing tag: when no matching tag is open, as with `[/b]`, Rich raises `MarkupError` and the command stops with an error at that line. When a line puts a user's or a document's text inside that markup, such text is shown with a part missing, or, if it holds an unmatched closing tag, the command stops there. Story 20.2 measured that stop on its [P] screen, for a name typed with [E] as « Zorbal [/b] » (QA's REL-202-01: `MarkupError`, exit 1, no file written). Story 21.1 fixed this for the 14 error lines only (its AC10). Before that fix, QA measured it on two error lines: `gdpr-pseudo config set batch.workers [x]` showed « … base 10: '' », with `[x]` dropped, and `destroy-table --db` with a path through a folder whose name is in lowercase brackets showed that folder name without the backslash before it. The lines below are known by reading the code: they take the same text the same way. Names and pseudonyms from the database: the table cells of `list-entities` and `list-mappings`, `validate-mappings` (its table and its per-mapping lines), `delete-mapping` and `import-mappings`. The user's search filter in `list-entities` and `list-mappings`. Paths: `process`'s « Input: » and « Output: » lines (`cli/commands/process.py:212-213` at `82d7647`), `batch`'s « No supported files found in … » (`batch.py:454`), `config --init`'s « Config file already exists: » and « Created: » (`config_show.py:184`, `:191`), `init` (`init.py:90`, `:128`), `destroy-table` (`destroy_table.py:196`) and `export`. The value in `config set`'s « Set {key} = {value} » (`config_show.py:450`): `logging.file` takes any text (`config_show.py:340`) and the value is written to the config file (`:449`) before that line puts it into markup (`:450`), so a value holding an unmatched closing tag is already saved when the command stops. Example, by reading: `gdpr-pseudo process C:\files\[draft]\letter.txt` prints « Input: C:\files[draft]\letter.txt »; on Linux or macOS, `/home/ana/[draft]/letter.txt` prints « /home/ana//letter.txt ».
**Impact:** Text inside lowercase brackets is hidden every time such text is printed; the files written, the mapping rows and the stored values are unchanged. An unmatched closing tag such as `[/b]` can make the command stop with an error at the line that prints it; what the command did before that line stays done, and for `config set` the value is already saved. Rare, by reading (not run): names, paths and values rarely hold such a bracket (one that opens with a capital letter or a digit, such as `[ARCHIVE]` or `[2]`, is shown whole).
**Where:** the calls listed in Story 21.1's Dev Notes « Markup in `cli/` » under « Other lines that print a user's or a document's text through markup » (line numbers as of that search, on the code of `cb81e78`; several moved in `446cd38`, so those above are given at `82d7647`).
**Fix direction:** As Story 21.1 did for the error lines: where the text ends the line, print it with `markup_then_text` (`cli/formatters.py`, from Story 21.1), since `rich.markup.escape` alone doubles a backslash at the end of the text there; where a closing tag follows the text, keep `rich.markup.escape` on it. For each command, a test with a bracketed name, path and value, an unmatched closing tag included.
**Pull trigger:** A user report of a name, path or value shown with a part missing, or of a command stopping on one, or the next change to one of these commands' output.
**Decision:** The orchestrator, 2026-12-15 (the brief for Epic 21's close), from Story 21.1's Dev Notes and Observations. Lionel's word on this line is not recorded here.

#### TD-015: The command-line review of a spreadsheet shows the top of the file as a name's context ⏸️ Until spreadsheet input is removed in 3.0
**Source:** the PM's KL-014 measurement, 2026-12-15 (`rgpd-analysis\kl014\work\rep1\csv_S1_hdr\f\screen.txt`, lines 2666 to 2675); the orchestrator, 2026-12-16
**Description:** For a spreadsheet, the command-line review shows each name's « Context » from the top of the file, not from the name's own row. Measured by the PM: the name on row 182 was shown with rows 1 to 4. The likely cause, by reading: the review computes the context on the joined text of the file (`gdpr_pseudonymizer/validation/workflow.py:267`, `precompute_all(document_text, entities)`), with positions measured inside each cell.
**Impact:** Display only: the names found, the decisions, the pseudonyms and the file written are unchanged. A user who reads the context to decide on a name sees the wrong rows.
**Where:** `gdpr_pseudonymizer/validation/workflow.py:267` (at `82d7647`) and the context precomputer it calls.
**Fix direction:** None planned: it goes away with the removal of spreadsheet input in 3.0 (Epic 22, to be written).
**Pull trigger:** None before 3.0; recorded and not scheduled.
**Decision:** The orchestrator, 2026-12-16, after Lionel's decision of the same day to withdraw spreadsheet support (KL-014).

#### TD-016: The desktop app writes a spreadsheet cell's Windows line break twice ⏸️ Until spreadsheet input is removed in 3.0
**Source:** QA's Epic 23 measurements, 2026-12-20 (`rgpd-analysis\r240\verify\f1_results.json`, the `written_bytes_repr` of `codex_csv_crlf_exact`, `xlsx_crlf_openpyxl`, `csv_python_writer_no_newline`); Epic 23, Open Question 1; Story 23.1, Known limitation 1
**Description:** In the desktop single document's output for a spreadsheet, a cell that holds a Windows line break (`\r\n`) is written as `\r\r\n`. Some editors then show an empty line inside the cell's text. The review's text holds `\r\n` and the writer opens the file in text mode (Story 23.1, Known limitation 1). Older than Epic 23, and the same with Story 23.1's fix (the same bytes apart from the name).
**Impact:** Display only: nothing is left in clear; only spreadsheets reach it.
**Where:** the desktop single document's spreadsheet output (Story 23.1, Known limitation 1, with the cases measured).
**Fix direction:** None planned: it goes away with the removal of spreadsheet input in 3.0 (Epic 22, Story 22.2).
**Pull trigger:** None before 3.0; recorded and not scheduled.
**Decision:** The orchestrator, 2026-12-20, on Epic 23's Open Question 1, as recorded in Story 23.1 (Decisions Recorded): a known limitation until spreadsheet input is removed in 3.0, the same treatment as TD-015, not fixed in Story 23.1; Lionel was told and can overrule it. Recorded here by the orchestrator's brief for the Stories 23.1 to 23.3 close, 2026-12-30.

#### TD-017: A title before hyphenated initials is left out of the file while the review shows it ⏸️ Until a user reports it or the title handling changes
**Source:** Story 23.4 QA, REQ-234-05 (QA Results; `docs/qa/gates/23.4-title-start-of-surname.yml`), 2027-01-01; the orchestrator, 2027-01-01
**Description:** A real title before hyphenated initials (« Mme A.-M. Vaupré », « M. J.-M. Vaupré », « Mme M.-M. Vaupré ») is dropped from the written file: the file reads « Eytan Marin » while the review shows « Mme Eytan Marin ». Measured by QA: the command line with a stand-in detector, all three names; the command line with real detection, « M. J.-M. Vaupré » and « Mme M.-M. Vaupré » (real detection splits « Mme A.-M. Vaupré » into two people there); the desktop with a stand-in, « Mme A.-M. Vaupré ». The same on the code before Story 23.4 (`c90264f`) and with it (`7ae6dd3`): older than Story 23.4 and outside it. Story 23.4's Known limitation 2 covers the same initials without a title in front.
**Impact:** Nothing is left in clear: the title is dropped, not a letter of the name. The review list and the file differ (Story 11.5's rule is that the list shows what the file writes). These are the likeliest spellings of such initials in real French letters.
**Where:** the replacement prefix of a person (`core/document_processor.py`, `_compute_replacement_prefix`) for a name whose initials hold a title word after a hyphen (« -M. »), against the review's title (`validation/workflow.py`, `_with_title` and `_get_pseudonym`; `build_pseudonym_previews` in the desktop). Not traced further.
**Fix direction:** A new story if Lionel wants it: keep the real title in front of the pseudonym, as the review shows it.
**Pull trigger:** A user report, or the next change to the title handling.
**Decision:** The orchestrator, 2027-01-01, on Story 23.4 QA's REQ-234-05: pre-existing and the same on the base, so out of Story 23.4; recorded as an Observation for Lionel in the story and here. Lionel's word on this line is not recorded here.


---

## 🚀 Epic 2+ Planned Features

### Epic 2: Core Pseudonymization Engine (Week 6-10)

**Planned Stories:**
- Story 2.1: Pseudonym generator with themed libraries (Star Wars, LOTR, French names)
- Story 2.2: Compositional pseudonymization (FR4-5) - "Marie Dubois" → "Leia Organa", "Marie" → "Leia"
- Story 2.3: Encrypted mapping tables with passphrase protection
- Story 2.4: Mapping table persistence (SQLite) for batch processing
- Story 2.5: Audit logging for GDPR compliance

**Dependencies from Epic 1:**
- Story 2.2 depends on Story 1.7 validation UI for flagging ambiguous components
- Story 2.4 stores validation user modifications (FR12)

---

### Epic 3: CLI Polish & Batch Processing (Week 11-13)

**Planned Stories:**
- Story 3.1: Batch processing for multiple documents
- Story 3.2: Progress reporting for large batches
- Story 3.3: Configuration file support (.gdpr-pseudo.yaml)
- Story 3.4: CLI UX polish (better error messages, help text)
- Story 3.5: Installation guide and user documentation

**Confirmed Additions from Backlog:**
- ✅ **FE-005:** LOCATION and ORGANIZATION pseudonym libraries (HIGH priority - new Story 3.X or integrate into Story 3.1)

**Potential Additions from Backlog:**
- FE-001: Visual indicator for context cycling (if high user demand)
- FE-002: Batch operations visual feedback

---

### Epic 4: Launch Readiness & LLM Validation (Week 14)

**Planned Stories:**
- Story 4.1: LLM validation (verify pseudonymized docs maintain utility)
- Story 4.2: Methodology documentation for academic citation
- Story 4.3: FAQ and troubleshooting guide
- Story 4.4: Launch checklist (README polish, license selection, etc.)

**Must Complete from Backlog:**
- TD-002: External user testing (→ Story 4.6 AC10)
- TD-004: Python version support alignment (→ Story 4.3 AC9)
- FE-006: Organization pseudonym library expansion (→ Story 4.6 AC9)
- MON-001, MON-003, MON-004 review (→ Story 4.4 AC9)
- MON-002, MON-005 review (→ Story 4.5 AC9)

---

### v1.1 — Epic 5: Quick Wins & GDPR Compliance (Q2 2026)

**Epic File:** [docs/prd/epic-5-v1.1-quick-wins-gdpr-compliance.md](prd/epic-5-v1.1-quick-wins-gdpr-compliance.md)
**Status:** ✅ PM APPROVED (2026-02-11)
**Estimated Duration:** 6-7 weeks (ceiling: 8.5 weeks)

**Assigned to Epic 5 (7 stories):**
- ✅ **FE-008:** GDPR Right to Erasure → Story 5.1 (HIGH) — **DONE** (2026-02-11)
- ✅ **FE-007:** Gender-Aware Pseudonym Assignment → Story 5.2 (MEDIUM)
- ✅ **FE-011 + FE-012:** NER Accuracy & Annotation Quality → Story 5.3 (MEDIUM)
- ✅ **FE-010:** French Documentation Translation → Story 5.4 (MEDIUM)
- ✅ **FB-004:** PDF/DOCX Input Format Support → Story 5.5 (MEDIUM)
- ✅ **FE-001 + FE-002 + FE-003:** CLI Polish & Minor Enhancements → Story 5.6 (LOW)
- ✅ v1.1 Release Preparation → Story 5.7 (HIGH)

**Deferred to v1.2+:**
- FE-013: Confidence score calibration layer (depends on FE-011, HIGH effort)
- FE-014: Extended coreference resolution (research-level complexity)
- FE-004: Alternative context cycling key (monitor user feedback)

**Deferred to v2.0+:**
- FE-009: Standalone executables (coupled with GUI)
- FE-010b: CLI `--help` i18n (requires i18n framework; Typer/click compat risk)
- FB-005: Desktop GUI
- Fine-tuned French NER model (requires curated training data)
- Multi-language support (English, Spanish, German)
- Optional `--no-validate` flag (requires confidence calibration first)

---

## 📝 Notes

### How to Use This Backlog

1. **Technical Debt Items (TD-xxx):** Should be addressed before MVP launch (Week 14) or immediately after
2. **Future Enhancements (FE-xxx):** Nice-to-have items for v1.1 or later
3. **Monitoring Items (MON-xxx):** Track metrics in production, act if targets missed
4. **Epic 2+ Items:** Already planned in roadmap, listed here for visibility

### Prioritization Criteria

- **HIGH:** Blocks production deployment or significantly impacts quality
- **MEDIUM:** Important but not blocking, should address before MVP launch
- **LOW:** Nice-to-have, can defer to v1.1 or later

### Adding New Backlog Items

When adding items from future stories:
1. Assign ID (TD-xxx, FE-xxx, MON-xxx)
2. Specify source (story, QA gate, user feedback)
3. Estimate effort (Very Low, Low, Medium, High)
4. Set target (Epic 2, Epic 3, Epic 4, v1.1, etc.)
5. Define acceptance criteria or monitoring metrics

---

## ✅ Completed Backlog Items

### CB-001: Entity Deduplication (Story 1.9)
**Original Source:** Story 1.7 QA Gate (UX-001)
**Completed:** 2026-01-23
**Outcome:** 66% validation time reduction for large documents, 100% Epic 1 complete

---

**Backlog Maintained By:** Sarah (Product Owner)
**Review Cadence:** End of each epic
**Last Review:** 2026-03-17 (Epic 7 complete — v2.1.0 release, all backlog items assigned to Epic 7 marked Done)
**Last Update:** 2026-11-05 (Story 11.3 — MON-005 closed for Python 3.13)
**Next Review:** After Epic 8 planning or next feature cycle

---

## 📊 Epic 2 Backlog Summary

### **Completed in Epic 2:**
- ✅ **TD-001:** Integration Tests for Validation Workflow → Story 2.0.1
- ✅ **TD-003:** Resolve Type Ignore Comments → Task 2.1.1

### **Added During Epic 2 (Assigned to Epic 3):**
- ✅ **FE-005:** LOCATION and ORGANIZATION Pseudonym Libraries → Epic 3 (HIGH priority)

### **Optional for Epic 2:**
- 🤔 **FE-003:** Performance Regression Tests → Task 2.6.1 or 2.7.1 (if time permits)

### **Deferred from Epic 2:**
- ⏸️ **TD-002:** External User Testing → Epic 4
- ⏸️ **FE-001:** Visual Indicator for Context Cycling → Epic 3
- ⏸️ **FE-002:** Batch Operations Visual Feedback → Epic 3

### **Monitoring During Epic 2:**
- 📊 **MON-002:** Hybrid detection processing time (Story 2.6 performance validation)
- 📊 **MON-005:** spaCy Python 3.14 compatibility (passive monitoring)

**Epic 2 Status:** ✅ Complete (9/9 stories)
**Epic 2 Actual Duration:** 6 weeks (within allocated 5-week estimate + 1 week tolerance)
**Alpha Release:** v0.1.0-alpha - 2026-01-30
