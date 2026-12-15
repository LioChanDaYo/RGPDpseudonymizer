# Epic 21: A Failed Write Leaves No Names Saved - Brownfield Enhancement

**Epic Goal:** When the output file cannot be written, the app says so before the review starts and saves nothing. Today the write is the last step: the user reviews the document, the app saves each new name with its pseudonym in the mapping database, and only then tries to write the file. When that write fails, the run ends with « ✗ Processing Failed », but the names stay saved and their pseudonyms stay reserved. The next run accepts those names without review, as « Auto-accepted 2 known entities (2 unique) with existing mappings », and counts them as « Reused entities: 2 » with « New entities: 0 ». This also happens in other documents: a name from a document the user gave up on comes back as « reused » weeks later. The PM reproduced six causes on `b427de7`: `-o` naming a folder, a missing drive, a folder without write permission, a read-only output file, an output open in Excel when a document is run again, and a character Windows forbids in the `-o` name. Story 21.1 checks, before the review, that the output can be written, in a way that changes no existing file. If it cannot, the document stops with the error that today's failed write prints, before anything is reviewed or saved. This applies to `process` and `batch` on the command line and to the desktop batch. The same story fixes a leak in the audit log: when a cell holds a character that Excel files cannot hold, the error text copies the cell's content, a missed name included, into the audit row's `error_message` (Lionel, 2026-12-13: "yes"). Story 21.1 is Done on main (`82d7647`): the check comes after detection and before the review, gives each writer's own message, and leaves nothing behind (Known Limitations, 8, aside); the leak is closed. Lionel chose the check and the leak (2026-12-13: "yes"); the orchestrator added that every command-line error line shows its message whole (2026-12-13, under Lionel's rule that old bugs get fixed), which the CHANGELOG entry Lionel approved names. Four read-only Codex reviews found no P0 or P1; Lionel had the link and folder cases they found fixed in the story (2026-12-14: "no, i want it fixed", "yes, fix them"; 2026-12-15: "yes", QA re-checking with real runs, no third Codex review). Three rare cases are added to the Known Limitations (7 to 9). **The epic is complete** apart from Lionel's hand check, before the next release (PO, 2026-12-15).

**Target Release:** the next release (none is planned). No tag and no PyPI release without Lionel's explicit go.
**Predecessor:** Epic 20 (Stories 20.1 to 20.4, Done on main `b427de7`). Epics 12 to 20 also target the next release.
**Successor:** none planned. Epics 8 (v2.4) and 9 (v3.0) are unchanged.

**Why a new epic (PM, 2026-12-13):** Story 20.4's PO recorded it outside that story, from its SM's `failRow` case (`docs/stories/20.4.stats-count-each-place.story.md` l.641, 2026-12-11): when the writer fails, the mapping rows are saved although no file is written. It is an old bug, outside Epic 20's counts. The PM measured it on 2026-12-12/13 (below), and Lionel chose the fix on 2026-12-13.

---

## Scope Rule

One story, **Story 21.1**:

- **Check the output before the review.** For each document, before its review starts (before its reading and detection where the code allows), the app checks that its output file can be written. The check changes no existing file. If the check fails, the document stops with the message today's writer gives for the same cause, before anything is reviewed or saved. The check applies wherever a review, or a save without review, comes before the write:
  - `gdpr-pseudo process`;
  - `gdpr-pseudo batch`, with review (`--workers 1`) and without (`--workers 2` to `8`);
  - the desktop batch, with per-document review and without.
- **The audit-log leak.** When openpyxl refuses a cell while writing `.xlsx`, no text of the document reaches the audit row's `error_message`, or the screen and the log lines that print the same message.

Nothing else. Out of scope:

- the desktop single document's « Enregistrer » step (below, "The desktop single document");
- a write that fails after the check passed: disk full, a file opened during the review, and format errors other than the leak (Known limitations);
- rows already saved by earlier failed writes in users' databases;
- detection, the review, pseudonyms, the database schema and every message other than the leak's.

Decisions, by content:

- **Lionel, 2026-12-13.** The question asked: "Should this become a small story with fix A only (check the output before the review), plus the audit-log leak? (A: check before the review that the output can be written, catches the six reproduced causes, low risk, touches no earlier decision; B: save only after the write, reverses the 2026-11-02 Story 10.22 order, not chosen; side: a spreadsheet format error copies a cell's name into the audit error text in clear; PM recommended A+B, orchestrator A alone)". His answer: "yes". (Orchestrator's decision log, word for word.)
- **Not chosen: saving the names only after the file is written.** That would reverse Story 10.22's order. Story 10.22 chooses and saves each document's pseudonyms under the database's write lock, then writes the file with the rows committed (`docs/stories/10.22.batch-saved-pseudonym.story.md`, AC1 l.82 and the SM's design l.169). Lionel's answers of 2026-11-02 ("q1 A Q2 A") made that story promise two programs on one database and two people in one batch. The PM had recommended the check and this second fix together; Lionel's "yes" was to the check alone. Story 10.22's order stays.
- **Lionel's rule that an old bug is never deferred because it is old.** Every cause above predates Epic 21, and so does the leak.
- **Lionel's exotic rule** (2026-12-08, "no, a bit exotic isn't it?"). Disk full, a file opened during the review, format errors other than the leak and the NTFS `:` stream stay as Known limitations, with no acceptance criterion.
- **The PM, 2026-12-13, on four points that did not go to Lionel:**
  - where the check goes: in `core/` for the paths whose review runs in `core/`, and in the desktop batch worker for its review (below, "Where the check belongs");
  - its messages: the writer's own, word for word, so no new text in English or French;
  - the NTFS `:` stream: a Known limitation, with no backlog line (Known limitations, 4);
  - an `.xlsx` output when openpyxl is not installed: by reading, the seventh cause of the same bug, as the output cannot be written. The check gives it the writer's existing message. The SM measures it; if no real install can reach it, it is dropped.

---

## Existing System Context

PM checked on `b427de7`, 2026-12-12 and 2026-12-13.

**The probe.**
- A copy of the package in `C:\Users\devea\Documents\GitHub\rgpd-analysis\failrow\base\`. `core/document_processor.py`, `utils/file_handler.py`, `utils/tabular_writer.py` and `gui/workers/batch_worker.py` are identical to `b427de7`'s once line endings are set aside (`git show b427de7:… | cmp`, 2026-12-13).
- The probe `failrow\dev\fr.py`, run with `venv.bat` and `run.bat`, writes one log per case in `failrow\dev\logs\<case>.log`, with the whole screen of some runs in `<case>_shown<N>.txt`.
- The real `gdpr-pseudo process` and `batch` run through Typer's runner. The writer, the database, the audit log, the CLI and the desktop batch worker are real. The detector is replaced so that it finds the invented names given, and every review key is a confirm.
- Each case runs on a fresh database, then runs again once the cause is fixed.

**The blind check** was not run (it needs Python, which this epic's PM run did not use). The SM runs `scripts\accuracy_heldout_blind_check.py --file` on the story's test strings. The invented names of this epic: « Zorbal Quentrix », « Vorlan Mestrix », « Brindel Okaro », « Tessaly Vornac », « Quillane ».

**What a run does today** (`core/document_processor.py`, `process_document` `:2284`):

1. read and detect (`:2301`);
2. the review (`_run_validation`, `:2321`), or nothing in a batch without review;
3. under the database's write lock (Story 10.22, `:2342`), choose each pseudonym and save the new names (`_resolve_pseudonyms`, `save_batch` `:1529`, log line `entities_saved_batch`);
4. write the file (`write_file`, `:2354`).

A failure at step 4 goes to `_handle_processing_error` (`:2071-2099`). It writes one audit row (`PROCESS`, `success=False`, `entity_count=0`, the cleaned message) and returns a failed result. The rows saved at step 3 stay. Spreadsheets (`_process_document_tabular`, `:2374`) follow the same order: review `:2409`, save under the lock `:2434`, write `:2447` through `_apply_tabular_replacements` (`:2589-2636`).

**What the probe measured** (« … » is the folder `C:\Users\devea\Documents\GitHub\rgpd-analysis\failrow\dev\work\<case>`):

| Case (`<case>.log`) | Cause | The run today | Saved after the failure | Next run, cause fixed |
|---|---|---|---|---|
| isDir | `-o …\resultats`, an existing folder | review, then « ✗ Processing Failed », « Error: FileProcessingError: Permission denied: …\resultats », exit 1 | 2 rows (both names, with pseudonyms) | « Auto-accepted 2 known entities (2 unique) with existing mappings », « New entities: 0 », « Reused entities: 2 » |
| noRoot | `-o Q:\resultats\doc_out.txt`, no drive Q: | review, then « Error: FileProcessingError: Cannot write file Q:\resultats\doc_out.txt: [WinError 3] Le chemin d’accès spécifié est introuvable: '[REDACTED]' » | 2 rows | as isDir |
| aclDeny | `-o …\partage\doc_out.txt`, the folder denies writing to the user (`icacls /deny`) | review, then « Error: FileProcessingError: Permission denied: …\partage\doc_out.txt » | 2 rows | as isDir |
| roFile | `-o …\doc_out.txt`, an earlier output marked read-only | review, then « Error: FileProcessingError: Permission denied: …\doc_out.txt » | 2 rows | as isDir |
| lock | a `.csv` run again while its output `tab_pseudonymized.csv` is open, shared read-only as Excel holds it | runs 2 and 3: names already known auto-accepted, a new name reviewed, then « Error: FileProcessingError: Permission denied: … » | run 3 saves the new name (« Brindel Okaro ») | run 4: « Auto-accepted 3 known entities », « Reused entities: 3 » |
| badChar | `-o …\doc_out?.txt` | review, then « Error: FileProcessingError: Cannot write file …\doc_out?.txt: [Errno 22] Invalid argument: '[REDACTED]' » | 2 rows | as isDir |
| abandon, abandonId | as isDir; the user gives up on that document | as isDir | 2 rows (`abandonId`: « PER-001 », « PER-002 ») | **another** document holding one of the names: « Auto-accepted 1 known entity », « Reused entities: 1 »; a later new name gets « PER-003 », so the two numbers stay taken |
| batch1 | `batch --workers 1`, two documents, a's output locked | a: review, then « a.txt: FileProcessingError: Permission denied: … » in « Errors: »; b processed | a's 2 names | « Reused entities 3 » for the two documents |
| batch2 | `batch --workers 2` (no review), a's output locked | a fails, b processed | a's names | a: « Reused entities 2 » |
| guiBatch | desktop batch without review, a's output locked | a: « Erreur », tooltip « FileProcessingError: Permission denied: …\sortie\a_pseudonymized.txt »; b « Traité » | a's 2 names | the names reused |

In every case the audit log holds one row for the failure (`PROCESS success=False entity_count=0`, the message above), and `gdpr-pseudo stats` shows « Failed: FileProcessingError: … ».

**The check, tried against each cause** (`precheck.log`, no CLI run; the method of `fr.py`, the `precheck` case). The method:
- a path that names a folder fails;
- an existing file is opened for appending and closed, which writes nothing;
- otherwise the missing folders are created, as the writer creates them (`file_handler.py:369`), and the file is created new (`open(…, "x")`), then removed.

| Cause | The check |
|---|---|
| noRoot | fails: `FileNotFoundError` (« Le chemin d’accès spécifié est introuvable ») |
| isDir | fails: names a folder |
| roFile | fails: `PermissionError` |
| aclDeny | fails: `PermissionError` |
| badChar | fails: `OSError` « Invalid argument » |
| lock | fails: `PermissionError`; the locked file's bytes and modification time unchanged |
| `-o …\doc_out:v2.txt` (NTFS stream) | passes, and leaves a 0-byte `doc_out` (Known limitations, 4) |
| controls: a new file; a new file in two new folders; an existing writable file | pass; the new file is gone after the check; the new folders stay; the existing file's bytes and modification time are unchanged |

**Where the writes are, and who calls them** (the live call sites):

| Write | Called by | Review before the write |
|---|---|---|
| `process_document` (`:2284`, text formats; `write_file` `:2354`) | `gdpr-pseudo process` (`cli/commands/process.py:200`); `batch --workers 1` (`cli/commands/batch.py:621`); `batch` parallel workers (`batch.py:126`, `skip_validation=True`); the desktop batch without review (`gui/workers/batch_worker.py:330`, `skip_validation=True`) | the CLI review inside `_run_validation` (`:2321`); none without review, but the names are saved all the same |
| `_process_document_tabular` (`:2374`, `.xlsx` and `.csv`; `_apply_tabular_replacements` `:2447`, then `write_excel`, `write_csv` or `write_tabular_as_text`) | `process_document` routes to it (`:2292-2297`), so the same four callers | as above (`:2409`) |
| `finalize_document` (`:2203`; `write_file` `:2258`) | the desktop batch with per-document review (`batch_worker.py:469`, after `validation_required` `:437`); the desktop single document (`gui/workers/finalization_worker.py:129`, a temporary file) | the desktop review, run in the worker between `:437` and `:469` |
| `finalize_document_tabular` (`:2525`) | no caller on any app path (Epic 17) | none |

**The desktop single document.** Its finalize writes to a temporary file the app creates (`finalization_worker.py:104`), so that write does not meet these causes. The user then saves the result with « Enregistrer » (`gui/screens/results.py:281-303`). If that save fails, a toast reads « Erreur lors de l'enregistrement. » and the user can save again (`guiSingle.log`: the save fails while the target is open, then succeeds once it is closed; 2 rows saved, one success row). That document was processed, and its pseudonyms are the ones the user will save. Story 17.1 records this (l.332, PO v1.1: a document finalized and never saved keeps its row). Out of scope.

**The audit-log leak** (`xlsxBad.log`, `xlsxName.log`):
- A `.csv` with a cell holding the control character U+0001 is processed with `-o tab_out.xlsx`. After the review and the save, openpyxl refuses the cell: `IllegalCharacterError`, whose text is the cell's value. `write_excel` wraps it (`utils/tabular_writer.py:75`, `f"Cannot write Excel file {output_path}: {e}"`).
- `_sanitize_error_message` (`:2037-2069`) removes quoted strings and runs of two or more capitalised words. It does not remove one capitalised word or lower-case text. So the audit row reads `FileProcessingError: Cannot write Excel file …\tab_out.xlsx: vu par Quillane\x01 hier cannot be used in worksheets.` « Quillane » is a name the detector missed, now in clear in the audit log. `xlsxBad` leaks « a signé\x01 le contrat » the same way.
- The same message reaches:
  - the `processing_error` JSON line on standard output (`:2082`);
  - the CLI's « Error: » line and its `processing_failed` line (`process.py:248`, `:250`; `xlsxName_shown1.txt`);
  - `gdpr-pseudo stats` « Failed: » (`cli/commands/stats.py:183`);
  - `gdpr-pseudo export`, JSON and CSV (`data/repositories/audit_repository.py:292`, `:403`);
  - a batch's « Errors: » list (`batch.py:140`, `:660`);
  - the desktop batch's tooltip and report (`batch_worker.py:362`; `gui/screens/batch.py:928`, `:1353`, `:1358`), where a path reaches `write_excel`.
- The names stay saved on that path too (2 rows): the write fails after the review. That part is a format error other than the leak (Known limitations, 3).

**Every path where an error text built from document content can reach the audit log or the screen** (read, not run, except row 1):

| # | Where the text is built | What it can carry | Where it goes | In this epic |
|---|---|---|---|---|
| 1 | `write_excel`, `utils/tabular_writer.py:75`: openpyxl's error text | the refused cell's value (measured); a sheet name is document text too | everything listed just above | **fixed** (Story 21.1) |
| 2 | the readers: `utils/file_handler.py:93`, `:157` (PDF), `:219` (DOCX), `:265` (Excel), `:324` (CSV); `utils/tabular_reader.py:106`, `:180`: `f"Cannot read … {file_path}: {e}"` with the library's text | whatever pdfplumber, python-docx, openpyxl or `csv` say about a file they cannot read. No case seen that quotes the document's text | on the paths through `process_document`, cleaned by `_sanitize_error_message`, then as row 1. On the desktop batch with review, the read is in the worker (`batch_worker.py:421-430`): the audit row is cleaned, but the worker then shows `str(e)` uncleaned (`:370`, `:378`) in the tooltip, the report and the `batch_file_error` log line | Known limitation (format errors other than the leak) |
| 3 | detection: `nlp/spacy_detector.py:192`, `nlp/stanza_detector.py:113`: `f"Entity detection failed: {str(e)}"` | the NLP library's text; no case seen that quotes the text | as row 2; the desktop single document's detection shows `f"Détail : {type(e).__name__}: {e}"` uncleaned (`gui/workers/detection_worker.py:95`) | Known limitation |
| 4 | uncleaned `str(e)` for errors outside `process_document`'s own handling: `process.py:255-258`, `:271-274`; `batch.py:151`, `:684-688`, `:748-751`; `batch_worker.py:370-382` | whatever the exception says; rows 1 to 3 reach these lines only on the desktop batch with review (row 2) | screen and log lines | Known limitation; row 1 no longer carries text there either |
| 5 | tracebacks: `gui/error_handler.py:36`, `:63` print the whole chain, and `from e` keeps openpyxl's text in `__cause__` | as row 1 | only for an exception nothing catches; `write_excel`'s is caught by `process_document`. structlog's `format_exc_info` (`utils/logger.py:40`) runs only with `exc_info`, which no call passes | not reached |
| 6 | messages the app builds itself: `CustomPseudonymError` (Story 10.11's approved texts), `SpreadsheetCellError` (Story 10.15), `batch_save_failed` (cleaned), `import_entity_error` (no name since Story 10.22, T10) | no name, by design | | unchanged |

**Technology stack:** Python 3.11-3.13, Poetry, Typer, Rich, PySide6, openpyxl (the optional `excel` extra), pytest. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12).

---

## Stories

### Story 21.1: The Output Is Checked Before the Review

**Problem** (PM, 2026-12-12/13, `b427de7`, `failrow\dev\logs\`): when the output cannot be written, the run fails at its last step, after the review and after the names are saved. The names stay saved and their pseudonyms stay reserved. Every later run, of this document or of another, accepts them without review and counts them as reused. Six causes measured (Existing System Context). Also: when openpyxl refuses a cell, the cell's text, a missed name included, is copied in clear into the audit row and onto the screen.

**Lionel's decision** (2026-12-13, "yes"): check the output before the review, plus the leak. Saving only after the write is not chosen (Decisions).

**Where the check belongs: in `core/` and in the desktop batch worker.**
- **In `core/`, in `process_document` and in `_process_document_tabular`**, inside each one's existing `try`, before the read where the code allows and before `_run_validation` at the latest.
  - One change covers the four callers of the first table: `process`, `batch --workers 1`, the parallel workers and the desktop batch without review. The parallel workers and the desktop batch never pass through `process.py`, so a check in the commands would miss them.
  - Its failure goes through `_handle_processing_error`, like today's failed write: one audit row with the same fields, the same cleaned message, the same failed result, so the same « ✗ Processing Failed » and « Error: » lines, the same « Errors: » list in `batch`, the same exit code 1.
  - A check in the commands would write no audit row. The failure row that the CLI writes today, which Story 17.1 made the desktop's model, would then disappear.
- **In the desktop batch worker, `_process_with_validation`** (`gui/workers/batch_worker.py:402`), before the review signal (`:437`), and before the read (`:421-430`) where the code allows.
  - Its review runs in the worker, between `:437` and `finalize_document` (`:469`), so a check inside `finalize_document` would come after the review.
  - Its failure gets the CLI's failure row, through `_handle_processing_error`, as Story 17.1 did for a read or detection that fails.
  - The tooltip and the report show today's text for the same cause, « FileProcessingError: Permission denied: … » (`guiBatch.log`). A bare `str(e)` through `_run_batch`'s `except` (`:370`) would drop the « FileProcessingError: » prefix. The SM shows how the text stays the same.
- **One shared helper** does the check, in `utils/file_handler.py` next to `write_file` unless the SM shows a better place. It uses the measured method (`precheck.log`) and raises `FileProcessingError` with `write_file`'s own messages:
  - « Permission denied: {path} » for a refusal (`file_handler.py:374`);
  - « Cannot write file {path}: {reason} » for any other cause (`:376`);
  - for an `.xlsx` output without openpyxl, the writer's existing « Excel output requires 'openpyxl'. Install with: pip install gdpr-pseudonymizer[excel] » (`tabular_writer.py:31-35`), if the SM's measurement keeps it in.
- **Per document.** In a batch, a document whose check fails is counted and shown as failed, as a failed write is today. The batch's continue-on-error setting decides the rest, as today. Each document's output is checked when its turn comes, since each can be locked separately.
- **Not changed:**
  - `finalize_document`, which the desktop single document shares and whose write is a temporary file;
  - `finalize_document_tabular` (no caller);
  - `cli/commands/process.py` and `cli/commands/batch.py`.

**What the user sees** (no new text; the six causes print today's words, only earlier):

| Path | Today | After |
|---|---|---|
| `process`, any of the six causes | the review, then « ✗ Processing Failed », « Error: FileProcessingError: … », exit 1 | « Processing document... », then the same « ✗ Processing Failed » and « Error: FileProcessingError: … » lines, exit 1; no detection summary, no review |
| `batch --workers 1` | the review of that document, then « • a.txt: FileProcessingError: … » under « Errors: » | that document is not reviewed; the same line; the other documents as today |
| `batch` without review | « • a.txt: FileProcessingError: … » | the same, and nothing saved for that document |
| desktop batch, with or without review | the document reviewed (with review), then « Erreur », the tooltip « FileProcessingError: Permission denied: … », the report line | the same « Erreur », tooltip and report line; with review, that document is never shown for review, and the review goes on to the next document as after a read that fails (« Continuer en cas d'erreur », on by default, `gui/config.py:22`) |

The message for each cause is the one in the measurement table, on Windows. On Linux and macOS, `-o` naming a folder reads « Cannot write file …: [Errno 21] Is a directory: '[REDACTED]' », as today's writer gives there (by reading, not run). No French text changes or is added.

**The leak: the one changed line.**
- `write_excel` (`tabular_writer.py:75`) keeps « Cannot write Excel file {path}: ». For an error that is not an `OSError`, it adds the error's type name only, never its text. An `OSError` keeps today's text (a path and a reason, no document text).
- After the change, the audit row, `stats`, `export`, the « Error: » line and the JSON lines read:
  « FileProcessingError: Cannot write Excel file C:\…\tab_out.xlsx: IllegalCharacterError »
  where today they read « … tab_out.xlsx: vu par Quillane hier cannot be used in worksheets. ».
- English, on the command line and in the desktop tooltip, as today's message is. The PO checks it. Lionel approves no text, as nothing French changes.
- **The rule the tests hold:** no cell value and no sheet name reaches the message, on any error `write_excel` wraps.

**Scope (the SM writes the detailed story):**
- The helper and its calls: `core/document_processor.py` (`process_document`, `_process_document_tabular`), `utils/file_handler.py` (or the place the SM shows), `gui/workers/batch_worker.py` (`_process_with_validation`); the leak in `utils/tabular_writer.py`.
- The SM measures, on its base, through the real `process`, `batch` (both modes) and the desktop batch worker (both modes): each cause it can reproduce; the time to the error when the check fails (the failure row reads the model's version through `_get_detector`, `:294-307`, which today is already loaded at that point); the `.xlsx` output without openpyxl; whether an `.xlsx` input can bring a control character to `write_excel`.
- Tests first; QA; Codex under the stopping rule; CHANGELOG `[Unreleased]` entry shown to Lionel at STOP B.
- Out of scope: everything in the Scope Rule's list; the other rows of the path table (Known limitations).

**Compatibility (the story's tests hold each):**
- On a successful run, nothing changes: written files, mapping rows, pseudonyms, the counts (« Entities detected », « New entities », « Reused entities », « Processing N », the review panel), the audit rows and every message. Story 20.4's counts are unchanged.
- The check changes no existing file: an existing output keeps its bytes and its modification time (measured, `precheck.log`). The file it creates to test a new output is removed at once.
- The check creates one thing that stays: a missing output folder, which the writer already creates today. So after a failed check, or after the user quits the review, that empty folder stays, where today it would not exist (`process -o new\x.txt` only; `batch` and the desktop batch create their output folder before any document today, `batch.py:497`, `:604`, `batch_worker.py:260`).
- A failed check gives one audit row, with the fields of today's failed write: `PROCESS`, `success=False`, `entity_count=0`, the same message; only its time is shorter. It saves no mapping row.
- Story 10.22's order is kept: choose and save under the write lock, then write.
- Story 15.1's « 0 saved but never written » is extended to the six causes: a document whose output cannot be written saves nothing.
- Story 17.1 is kept:
  - its retry rule (l.331): a desktop finalize retried after an error writes one row per attempt; the desktop single document is not changed;
  - the PO's ruling at l.332 (a desktop document finalized and never saved keeps its row): untouched;
  - its rule that the desktop gets the CLI's row for the same failure.
- No change to detection, the review, pseudonyms, the database schema, exit codes or output encoding (Story 18.1). The only changed text is the leak's line.

**Open questions:** none for Lionel. The SM brings one finding to the orchestrator if it occurs: a cause where the check fails while today's write succeeds (a false refusal), or the reverse on a cause of the measurement table.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix. The new tests are `xfail(strict=True, raises=AssertionError)` on the base and pass after the fix, with PRE guards (`pytest.fail("PRE: …")`, never an `AssertionError`). At least:
   - **Each cause through `gdpr-pseudo process`** (Typer's runner, detector replaced, real keys): exit 1; the « Error: » line as today; the review never starts (no « Press Enter to begin validation review »); 0 mapping rows; one audit row as today's; an existing output's bytes and modification time unchanged. Then the same document, cause fixed: both names are reviewed, « New entities: 2 », « Reused entities: 0 ».
   - **Platforms.** CI runs on Linux, macOS and Windows. A `?` in a name, a missing drive and a file held open as Excel holds it only fail on Windows: those tests run on the Windows leg and are skipped elsewhere with the reason. Portable stand-ins where they exist: a parent path that is an existing file for the missing drive; `chmod` for the read-only file and the folder without write permission (a folder `0o555` on Linux and macOS, `icacls /deny` on Windows, as `fr.py`). Every test must pass after the fix on the leg it runs on, so 0 XPASS on any leg.
   - **`batch --workers 1`** on two documents, one output held open: that document is not reviewed and saves nothing; the other is reviewed and written as today; « Errors: » as today.
   - **`batch` without review** (`--workers 2`) the same: nothing saved for the failed document.
   - **The desktop batch worker**, with per-document review (the real worker, as Story 10.10's `test_batch_review_real_worker.py`) and without: the failed document is never sent for review, saves nothing, gets the CLI's failure row, and shows today's tooltip text; the next document is reviewed and written.
   - **The leak:** a `.csv` whose cell holds U+0001, a one-word name the detector misses and lower-case words, processed with `-o …xlsx`. Neither the cell's words nor the name appear in the audit row, `stats`, `export` (JSON and CSV), the « Error: » line or the JSON lines on the screen. The message reads as above. The same on a sheet name, if the SM finds a way to reach it.
   - **Controls**, passing on the base and after the fix: a successful run of `process` and of each batch mode (written file, rows, pseudonyms, counts, audit row as on the base); an existing writable output, run again (unchanged until the write, then written as today); a new output in a new folder (written as today); a write made to fail after the check (`write_file` refused, as Story 17.1's tests do): names saved and one failure row, as today (Known limitations, 2); Story 17.1's and Story 20.4's tests unchanged.
2. **Existing tests.** Many patch `write_file` and pass an output path that the check now opens for real (`tests/unit/test_document_processor.py:75`, `:326`, `:784`; `tests/integration/test_document_processor_integration.py:63`, `:126`, `:231`; `tests/unit/test_audit_entry_controls.py:241`; `tests/unit/test_count_each_place_written.py:340`). The SM lists every one whose output path cannot be written, and gives each a writable path without changing what it asserts. Any expectation that has to move moves in the fix commit only, with the reason.
3. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only `core/document_processor.py`, `utils/file_handler.py`, `utils/tabular_writer.py` and `gui/workers/batch_worker.py` (another file only if the SM shows why). No change under `nlp/`, `pseudonym/`, `validation/`, `data/` or `cli/`; no accuracy run.
4. Full CI green; **`performance.yaml` green**, as `core/**` triggers it; QA review.
5. **Codex reviews the final head read-only, under the stopping rule** (below), after QA's PASS.
6. CHANGELOG `[Unreleased]` entry, short, shown to Lionel at STOP B: the output is checked before the review, so a document whose output cannot be written stops before anything is reviewed or saved, with the six causes named in plain words; the spreadsheet error no longer copies a cell's text into the audit log.
7. **Before the release, Lionel's hand check** with `gdpr-pseudo` in a terminal and the desktop app, steps the SM writes:
   - `process` on a short text with two invented names and `-o` set to an existing folder: the run stops with « ✗ Processing Failed » and « Error: FileProcessingError: Permission denied: … » before any review screen; `gdpr-pseudo list-mappings` lists neither name; then with `-o` a file name: both names are reviewed, « New entities: 2 », « Reused entities: 0 ».
   - A `.csv` processed once; its output opened in Excel; a new name added to the `.csv`; `process` again: it stops before the review; Excel closed, `process` again: the new name is reviewed and written.
   - The desktop batch with per-document review, one output open in Excel: that document shows « Erreur » without being reviewed, the others are reviewed and written (« Continuer en cas d'erreur » on, its default).
   - The SM's `.csv` holding a control character, processed with `-o out.xlsx`: `gdpr-pseudo stats` reads « Failed: FileProcessingError: Cannot write Excel file …: IllegalCharacterError », with no word of the cell.

**Codex stopping rule (the SM copies it into the story before the first review, as in Stories 15.1 to 20.4):**

1. **One** read-only `codex exec` review of the final head, after QA's PASS. Codex never writes code.
2. A **P0 or P1** finding gets one fix only if:
   - it shows one of these:
     - a cause of the measurement table that still reaches the review, or saves a row;
     - a check that refuses an output today's writer writes (a false refusal);
     - a check that changes an existing file, or leaves anything but the missing output folder;
     - a message for a cause that differs from today's writer's, other than the leak's line;
     - document text in the message of `write_excel`;
     - a written file, mapping row, pseudonym, count or audit field of a successful run that differs from the base;
     - a change outside the files of Acceptance 3;
   - and it passes the Overfitting Check: real user steps reach it.

   Then one fix, tests first if it changes behaviour, and **one** re-review of the new head.
3. **Every other finding** goes to the orchestrator, who tells Lionel. With his word it goes to `docs/BACKLOG.md` with its realism and a pull trigger, and the story ships.
4. **At most two Codex reviews.** After the second, the work stops and the orchestrator tells Lionel.
5. **Out of scope:** the Known limitations below.

---

## Known Limitations (kept, under Lionel's exotic rule)

1. **Disk full during the write.** The check passes, the write fails after the review, and the names stay saved, as today. Today's writer also opens the output with `open(…, "w")` before writing (`file_handler.py:371`), so an earlier output at that path is emptied (`diskFullTruncate.log`: a write made to fail with « No space left on device » leaves the earlier output at 0 bytes; not a real full disk).
2. **A file opened during the review.** The check passes, then the user opens the output in Excel before the review ends: the write fails after the save, as today. The check closes the gap only up to the review.
3. **Format errors other than the leak.** A cell holding a character that Excel files cannot hold, written as `.xlsx`, still fails after the review, and its names stay saved (`xlsxBad`, `xlsxName`); only its message changes. The readers' and the detector's error texts (rows 2 to 4 of the path table) are not changed: no case seen carries document text.
4. **The NTFS `:` stream: a Known limitation, with no backlog line.** `-o …\doc_out:v2.txt` on Windows reports « ✓ Processing Successful » and writes the pseudonymized text into a hidden stream of a 0-byte file `doc_out` (`colon.log`: `dir /r` shows `doc_out:v2.txt:$DATA`, 70 bytes). It is not a failed write. The check passes it, and creates the same 0-byte `doc_out` the writer creates right after. No name leaks: the hidden stream holds the pseudonymized text. It needs a colon typed into a file name, which Windows Explorer refuses, and there is no user step that would pull a fix, so no backlog line.
5. **Rows saved by earlier failed writes stay** in users' databases, as Story 15.1 left its own (its PO note, l.653). Removing them is a database change. A user removes one with `gdpr-pseudo delete-mapping`.
6. **The desktop single document's « Enregistrer »**: out of scope (Existing System Context).

Added at the close (PO, 2026-12-15), as Story 21.1 records them (its Known limitations 7 to 9, the same numbers):

7. **A hidden or system output file (Windows).** The check's open of an existing file is allowed, the writer's `open(…, "w")` is refused: the check passes, the review runs, the names are saved and the write fails with « Permission denied », as today. It needs an earlier output marked hidden or system by hand (SM, `hidden`; QA's re-check of `a55eea5`).
8. **A folder where the user may make files but not delete them** (a deny-delete ACL). The check passes, as the writer would, but cannot remove the empty file it made; the writer writes over it, and after a quit review the empty file stays (SM, `alt`, noDelete; QA's re-check of `a55eea5`).
9. **A shared output in a parallel batch** (QA's OBS-211-01; the orchestrator, 2026-12-13: recorded, not fixed). Two documents of one batch that write to the same output, with two or more workers, on a fresh output folder: the two checks can race, and one document is refused with « [Errno 17] File exists » and saves nothing, where today both are written and the last one kept. QA measured 3 of 9 fresh runs with an instant stand-in detector, 0 of 24 with the real detector, never with one worker. The collision itself predates the epic.

---

## Order

- One story. Nothing in flight touches its files: `core/document_processor.py` last changed in Story 20.4 (`b427de7`); docs PR #152 changes docs only.
- The only file shared with any later story is `CHANGELOG.md` `[Unreleased]`.

---

## Release

Story 21.1 lands on main with its CHANGELOG `[Unreleased]` entry and ships with the next release, none planned. Before that release, Lionel checks it by hand (Acceptance 7). No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] On every successful run: the same written files, mapping rows, pseudonyms, counts, audit rows and messages as on the base. Story 20.4's counts unchanged.
- [ ] The check changes no existing file; the only thing it leaves is a missing output folder, which the writer creates today.
- [ ] A failed check gives the same audit row and the same message as today's failed write for that cause, saves nothing, and starts no review.
- [ ] Story 10.22's order kept; Story 15.1's « 0 saved but never written » extended to the six causes; Story 17.1's retry rule kept and its PO ruling at l.332 untouched.
- [ ] The only changed text is the `write_excel` line; no French text changes.

**Note (PO, 2026-12-15, at the close):** three points of this epic no longer hold as written; the text is kept as the PM wrote it. The check leaves no missing output folder behind: it makes what the writer would make and removes it at once, so nothing stays after a refused check or a quit review (the orchestrator, 2026-12-13; Story 21.1, Context 3; Known Limitations, 8, the exception). Acceptance 3's four files became twelve: the eight `cli/` files of the error lines, the orchestrator's addition of 2026-12-13 (Story 21.1, AC3), with no change of text. The Codex stopping rule's « at most two » reviews became four: two amendment reviews, each of a fix Lionel asked for (2026-12-14), then QA's re-check with real runs in place of a third (Lionel, 2026-12-15).

## Risk Mitigation

- **Primary risks:**
  - a check that refuses an output today's writer writes: a false refusal stops a document that would have worked (a network share, OneDrive, a path the writer would create);
  - a check that changes an existing output, for example by opening it for writing instead of appending, which would empty it;
  - a check placed after the review on one path (the desktop batch with review), or missing on one (the parallel workers);
  - a desktop tooltip that loses today's text;
  - the leak fixed in `_sanitize_error_message` alone, which cannot tell a one-word name from ordinary words.
- **Mitigation:**
  - each cause tested with a control that passes on the base, on each platform;
  - the existing output's bytes and modification time compared;
  - each caller tested on its own path;
  - the message compared with the base's for each cause;
  - the leak fixed where the message is built, with the "no document text" rule tested on every reader.
- **Rollback plan:** revert the story's merge commit. Nothing is stored differently; a failed check saved nothing, and nothing is released until Lionel's go.

## Definition of Done

- [x] Story 21.1 merged: each of the six causes stops the document before its review, with today's message, and saves nothing, through `process`, `batch` (both modes) and the desktop batch (both modes); the `write_excel` message carries no document text; every successful run as on the base; CHANGELOG `[Unreleased]` entry approved by Lionel. Merged 2026-12-15 as PR #153, squash `82d7647` (its change equal to the branch head `08f6964`'s against `b427de7`; tests first `6b1a906` and `b87ba07`; the CHANGELOG entry under `### Fixed`, after Story 20.4's, approved by Lionel on 2026-12-13: "yes"). Lionel chose the check before the review and the leak (2026-12-13: "yes"); every command-line error line now shows its message whole, the orchestrator's addition of 2026-12-13 under Lionel's rule that old bugs get fixed, named in the entry he approved. Twelve files under `gdpr_pseudonymizer/` (Story 21.1, AC3); nothing stays after a refused check or a quit review; Known Limitations 7 to 9 added
- [x] Tests-first commit and draft PR, QA review, read-only Codex review of the final head under the stopping rule (at most two) (draft PR #153; tests first `6b1a906`, `b87ba07`, `773f39a`, `072b10d`, `d936a82` (a test only), `2278fd3`, `e290ddc`, `7dc2229`. QA gate CONCERNS at `160f157` (a review of `01fd82c`), PASS at `35ff031` (`446cd38`), PASS at `808fbb1` (`a55eea5`, real runs). Codex, four read-only reviews, no P0 or P1 in any: review 1 of `446cd38` (a P2 and a P3 fixed, the orchestrator, 2026-12-13); review 2 of `5885e15` (a P3 answered by a test; a P2, a link through a missing folder, fixed: Lionel, 2026-12-14, "no, i want it fixed"); amendment review 1 of `71103cf` (a folder that existed removed, an append-only output, a two-link chain, fixed: Lionel, 2026-12-14, "yes, fix them"); amendment review 2 of `4b384f5` (`O_CREAT` for a protected sticky folder, the folder retry, a link into another folder, fixed: Lionel, 2026-12-15, "yes"). No Codex review of the final code head `a55eea5`: Lionel chose QA's re-check with real runs instead (2026-12-15))
- [x] No regression in existing features: full CI green, `performance.yaml` included; no accuracy run (main's CI on `82d7647`: Test Matrix run 49650873097, ubuntu 3.11 and ubuntu 3.13 4,495 passed, 31 skipped each, Windows 4,356 passed, 17 skipped, macOS 4,494 passed, 32 skipped (on the one allowed rerun; its first attempt was not acquired, GitHub capacity); Code Quality, Documentation and CodeQL success; Performance & Stability (push run 49650873238) success. `performance.yaml` dispatches 49127456486 on `cb81e78` and 49547600499 on `808fbb1`: success. No accuracy run: no detection code changed)
- [ ] Before the next release: Lionel's hand check passes

---

## Story Manager Handoff

"Please write Story 21.1 for this epic (Lionel, 2026-12-13: "yes": check the output before the review, plus the audit-log leak; saving only after the write not chosen). Key considerations:

- The check goes in `process_document` and `_process_document_tabular`, inside their `try`, before the read where the code allows and before `_run_validation` at the latest. It also goes in the desktop batch worker's `_process_with_validation`, before `validation_required`. The CLI commands do not change. Say why if you move it.
- One helper, next to `write_file`. Use the measured method (`failrow\dev\fr.py`, the `precheck` case; `logs\precheck.log`): a folder fails; an existing file is opened for appending; otherwise the folders are created and the file is created new, then removed. Use `write_file`'s two messages, so every cause prints today's words.
- The desktop tooltip and report must keep today's « FileProcessingError: … » text.
- Re-measure on your base with your own probe, through the real commands and the real desktop batch worker, each cause you can reproduce, with the next run after the fix. Also measure: the time to the error when the check fails before detection; the `.xlsx` output without openpyxl; whether an `.xlsx` input can bring a control character to `write_excel`.
- CI runs Linux, macOS and Windows: Windows-only causes run on the Windows leg only, skipped elsewhere with the reason; use portable stand-ins where they exist; 0 XPASS on every leg.
- Grep `tests/unit` and `tests/integration` for tests that patch `write_file` or pass an output path: the check now opens that path for real. Keep what they assert.
- The leak: `utils/tabular_writer.py:75` gives the error's type name for anything that is not an `OSError`. No cell value or sheet name in the message. Test it on the audit row, `stats`, `export`, the « Error: » line and the JSON lines.
- The one changed English line is checked by the PO; no French text.
- Re-run the blind check on your final test strings.
- Tests first, xfail strict with `raises=AssertionError`, PRE guards; QA; Codex under the stopping rule, at most two reviews; `performance.yaml` (`core/**`); CHANGELOG to Lionel at STOP B; Lionel's hand check before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave no name saved for a document whose output could not be written, on every cause the app can see before the review."
