# Epic 23: v2.4.0 Release Blockers - Brownfield Enhancement

**Epic Goal:** Two faults block the v2.4.0 release, and two more since Codex release review 2 (below). All four already existed in v2.3.2, and ordinary user steps reach them. **At the close (PO, 2026-12-30):** Stories 23.1, 23.2 and 23.3 are Done on main (`20dc6cd`, `ccf0678`, `baa750d`). A name added by hand in the desktop review is the one written, in a single document and in the batch with review; the output, and the four exports measured destroying the database, can no longer be the mapping database, a link to it or one of its side files (Story 23.2's Known limitations 4, 6, 8 and 9 are the exceptions, and Story 23.3's 1 and 4 carry them over). The plan changed in places (the PO's note under Compatibility Requirements), among them one correction to files written with no name added by hand: in the batch with review, a file starting with a BOM can now get another place pseudonym, chosen to fit the word before the place. Two known limitations are added (Known Limitations, 4 and 5). **The epic stays open (the orchestrator, 2026-12-30):** Codex release review 2 (main `baa750d`) found two older faults, a P0 and a P1, and QA reproduced both with real user steps, so they become Stories 23.4 and 23.5 (their entries under Stories). Story 23.4: a surname that starts like a title (« M'Doubrané », « Maître-Valorge ») is pseudonymised whole; today its start is written in clear before the pseudonym. Story 23.5: cancelling an analysis drops its result; today a cancelled document's result can replace the next document's. Lionel has been told and can stop either one. Lionel's hand checks of the five stories come before the release; no tag and no PyPI release without Lionel's explicit go.
- **Fault 1, desktop app:** a name the user adds by hand in the review can land a few characters off. Part of the name is then written in clear, and in some files the characters next to it are replaced instead.
- **Fault 2, command line and desktop:** an output path that names the mapping database overwrites the database with the document, so every saved mapping is lost.

A read-only Codex release review of main `655e3c0` (everything since v2.3.2) returned NO-SHIP with these two P0s. QA then reproduced both with the real code.
- **Story 23.1** maps positions between the desktop editor and the document text in both directions, so the name added is the one selected, and the highlights, clicks and tooltips land on their names.
- **Story 23.2** refuses an output that is the mapping database. On the command line and in the desktop batch the refusal comes before the review and before anything is saved; in « Enregistrer sous » it comes before the copy.
- **Story 23.3** (added by the orchestrator, 2026-12-20) refuses the mapping database in four other writers measured destroying it, `list-mappings --export`, the audit-log `export`, the desktop « Exporter les entités » and the desktop batch « Exporter le rapport », with Story 23.2's check (its entry below).

**Target Release:** v2.4.0, the release under review (main `655e3c0` plus this epic). No tag and no PyPI release without Lionel's explicit go.

**Predecessor:** Epic 22 (Story 22.1, Done on main `fa82bab`; docs close `655e3c0`). Epics 12 to 22 also ship in this release.

**Successor:** none planned. Story 22.2 (version 3.0) is unchanged. Epic 8's planned "v2.4" output-format work is a different plan: Epic 23 does not change it.

**Why a new epic (PM, 2026-12-20):** the two faults are outside every open epic. The orchestrator's standing rule from Lionel says a P0 that real user steps reach is fixed before the release, and Lionel's rule that an old bug is never deferred because it is old applies to both.

---

## Scope Rule

Two stories, in this order, then Story 23.3 (added by the orchestrator, 2026-12-20; its entry under Stories), then Stories 23.4 and 23.5 (added by the orchestrator, 2026-12-30; their entries under Stories).

**Story 23.1: a name added by hand in the desktop app is the one written.**
- One mapping in the editor (`gui/widgets/entity_editor.py`) converts positions between Qt's document and the review's Python text, in both directions. It covers the three differences QA measured: a leading byte order mark (BOM), `\r\n` inside the text, and characters outside the Basic Multilingual Plane (BMP), such as emoji.
- Everything in the editor that exchanges a position with the review uses it: the selection sent to « Ajouter comme entité », the overlap test, the highlights, clicks, the right-click menu on a highlighted name, tooltips, and keyboard navigation.
- Detection, the review's text, the pseudonyms and the files written do not change.
- No new user-facing text, apart from the CHANGELOG entry (Proposal 3).

**Story 23.2: the output can never be the mapping database.**
- One shared check refuses an output that is the same file as the mapping database, links included, or one of its SQLite side files (`-wal`, `-shm`, `-journal`).
- **Command line:** `process`, and `batch` through the same processor calls. The refusal comes before the review and before anything is saved.
- **Desktop batch:** the same check, at the same point.
- **Desktop « Enregistrer sous »:** the same check, before the copy. That step comes after the review, so the refusal there keeps the result and lets the user choose another name.
- Each refusal gives a clear message (Proposals 1 and 2).

**Out of scope for both:** detection, the review rules, pseudonyms, the database schema, the accuracy figures, and every file written for an input that worked before.

**Decisions, by content:**
- **The orchestrator's standing rule from Lionel:** a P0 that real user steps reach is fixed before the release. Both findings are P0s that real steps reach (QA, 2026-12-20).
- **Lionel's rule that an old bug is never deferred because it is old.** Both faults are in v2.3.2 (QA's `_v232` files, below).
- **The orchestrator's brief, 2026-12-20:**
  - fault 1 is fixed by mapping positions both ways in the editor (QA's recommendation). Not chosen: normalising line endings before detection, Codex's first suggestion. QA showed it would not cover the BOM and emoji cases, and it would change the bytes of files written today;
  - fault 2 covers the command line (`process`, and `batch` through the same path) and the desktop (batch, and « Enregistrer sous »);
  - every new user-facing text, French or English, goes to Lionel word for word.
- **The PM, 2026-12-20, on points with a conventional answer (none goes to Lionel):**
  - the database's SQLite side files `-wal`, `-shm` and `-journal` are refused like the database. The database runs in WAL mode (`data/database.py:314`, side files named at `:203`), so a document written over its `-wal` while the database is open would damage it. It is the same comparison at no extra cost;
  - "the same file" means: `os.path.samefile` when both paths exist, which covers symbolic links, hard links, letter case on Windows and `..`. Otherwise, the two paths are compared once fully resolved and case-normalised. On every reachable path the database exists when the check runs (command line: `ensure_database`, `cli/commands/process.py:169`; desktop: the workers' `init_database`). The SM measures both kinds of link on Windows CI;
  - a refused output writes a failure audit row, as Story 21.1's refused outputs do. The database is intact at that point;
  - « Enregistrer sous » shows its refusal with the screen's existing toast for a failed save (`gui/screens/results.py:301-306`). This reuses the screen's pattern and adds no new one. The SM sets a duration long enough to read the text, at least the failed save's 4,000 ms.

---

## Existing System Context

The PM checked the code at `655e3c0` on 2026-12-20, and read the Codex review and QA's files.

**The Codex review:** `C:\Users\devea\Documents\GitHub\rgpd-analysis\r240\codex\review1_final.txt`, read-only, of main `655e3c0` against v2.3.2. Two P0s, no P1 to P3 outside the accepted limitations, verdict NO-SHIP. Codex used source inspection and probes only.

**QA's measurements:** `C:\Users\devea\Documents\GitHub\rgpd-analysis\r240\verify\`, 2026-12-20.
- Scripts: `f1_desktop_add.py` and `f2_output_names_db.py`. Results: `f1_results.json` and `f2_results.json`. Logs: `f1_out.txt` and `f2_out.txt`.
- The same scripts were run on v2.3.2, from the copy `verify\v232\gdpr_pseudonymizer\`: `f1_results_v232.json`, `f2_results_v232.json`, `f1_out_v232.txt`, `f2_out_v232.txt`.
- The package imported for the main runs was the repository's working tree at `655e3c0` (`versions.package_file` in `f1_results.json`). The tree's only change was `.claude/settings.local.json`, which holds no code. It was not an archive copy.
- Python 3.11.9 and PySide6 6.8.3 on Windows, Qt offscreen. Invented names only.

### Fault 1: a name added by hand lands on the wrong characters

**How QA measured it:** `f1_desktop_add.py` drives the real `ValidationScreen`, the real `EntityEditor` context menu and the real `FinalizationWorker`. Only detection is replaced: the name « Céliane Vaupré » is "missed" so the user adds it by hand. Each case selects the name in the editor, chooses « Ajouter comme entité › Personne », finalizes, and reads the written file.

**The cause** (QA, confirmed by the PM at `655e3c0`):
- `contextMenuEvent` takes Qt's `selectionStart()` and `selectionEnd()` (`gui/widgets/entity_editor.py:494-495`) and sends them through `add_entity_requested` (`:557-559`).
- `_handle_add_entity` slices the review's Python text with them (`gui/screens/validation.py:662`).
- Qt's document, filled by `setPlainText(state.session.document_text)` (`entity_editor.py:97`), does not count characters the way the Python string does:

| In the Python text | Python counts | Qt counts |
|---|---|---|
| a leading BOM `\ufeff`, which the readers keep | 1 | 0 (dropped) |
| `\r\n` | 2 | 1 (one paragraph break) |
| a character outside the BMP, such as an emoji | 1 | 2 (UTF-16) |

Every position after such a character is shifted by one per character.

**The 21 cases** (`f1_results.json`; « span » = start and end positions):

| Case | File | Qt selection | Python span of the name | Row added | Written | Result |
|---|---|---|---|---|---|---|
| `codex_csv_crlf_exact` | `.csv`, 7 `\r\n` inside a quoted cell before the name | 79-93 | 86-100 | « tact :\tCéliane » | « …ConFloyd Lamy Vaupré » | the surname « Vaupré » in clear; « tact :\t » replaced |
| `xlsx_crlf_openpyxl` | `.xlsx`, 3 `\r\n` in a cell | 50-64 | 53-67 | « : Céliane Vau » | « Contact Elie Moraispré » | « pré » in clear; « : » replaced |
| `xlsx_crlf_amp13_raw` | `.xlsx`, cell with `&#13;&#10;` | 50-64 | 53-67 | « : Céliane Vau » | « …Nogueirapré » | « pré » in clear |
| `csv_python_writer_no_newline` | `.csv` written by Python without `newline=""`, 3 `\r\n` in a cell | 50-64 | 53-67 | « :\tCéliane Vau » | « …Girardpré » | « pré » in clear |
| `txt_bom_crlf` | `.txt` with a BOM | 71-85 | 72-86 | « Céliane Vaupr », with a leading space | « Contact : Lou Texieré » | « é » in clear |
| `csv_bom_excel_utf8` | `.csv` starting with a UTF-8 BOM | 31-45 | 32-46 | « \nCéliane Vaupr » | « Lyon\r\nClarisse Renaulté » | « é » in clear |
| `txt_emoji_lf` | `.txt`, one emoji before the name | 48-62 | 47-61 | « éliane Vaupré\n » | « Contact : CYoanna Remy » | « C » in clear; the line break after the name replaced |
| `docx_emoji` | `.docx`, two emoji before the name | 51-65 | 49-63 | « liane Vaupré » | « Contact : CéAnica Perez » | « Cé » in clear |
| 11 controls: `txt_crlf`, `md_crlf`, `txt_lone_cr`, `docx_shift_enter`, `docx_paragraphs`, `pdf_three_lines`, `csv_lf_in_quoted`, `csv_crlf_rows_lf_in_cell`, `csv_lone_cr_in_quoted`, `xlsx_lf_openpyxl`, `xlsx_crlf_x000D_raw` | `.txt`/`.md` with CRLF (read in text mode), `.docx` line breaks and paragraphs, `.pdf`, `.csv` with LF or a lone CR in cells, `.xlsx` with LF or a literal `_x000D_` | equal to the Python span | | the name | the name replaced | right |

- **The size of the shift.** It equals the number of differing characters before the name: 1 for a BOM, 1 per emoji, and 1 per `\r\n`. QA measured shifts of 3 (three cases) and 7 (one case) for `\r\n`. A BOM or emoji shifts the selection one way: a BOM leaves the end of the name in clear, an emoji leaves the start. `\r\n` leaves the end in clear: the last 3 letters, or with 7 the whole surname.
- **Which files are safe today:** plain CRLF `.txt` and `.md`, which are read in text mode so their `\r\n` becomes `\n`; `.docx` line breaks and paragraphs; `.pdf`; and `.csv` with LF line ends. Spreadsheets reach the CRLF case only when a cell holds `\r\n`; a cell holding LF is right (`csv_crlf_rows_lf_in_cell`, `xlsx_lf_openpyxl`). Which tools write `\r\n` inside a cell is not measured. Which tools write a file starting with a UTF-8 BOM is not measured. An emoji can be in any e-mail or letter.
- **v2.3.2 (`f1_results_v232.json`):** QA re-ran 3 of the 8 failing cases on v2.3.2: `codex_csv_crlf_exact`, `txt_emoji_lf` and `csv_bom_excel_utf8`. Each gives the same selection, the same row and the same letters in clear. The other five were not re-run on v2.3.2.

**Also shifted (display only):** the editor feeds Python positions to Qt, and Qt positions to the review, in other places too.
- **Highlights:** `_apply_highlights`, `entity_editor.py:276-277`, `:291-292`.
- **Clicks and the right-click menu on a highlighted name:** `_entity_at_position`, `:451`, `:456`, `:480`.
- **Tooltips:** `_char_at` `:385`, `_hover_text` `:401`, `_char_box` `:347-368`.
- **Scrolling and keyboard navigation:** `scroll_to_entity` `:130`, `_scroll_to_nav_entity` `:672`, `_nav_open_context_menu` `:727`.
- **The overlap test that decides whether « Ajouter comme entité » is offered:** `_selection_overlaps_entity`, `:563`.

QA measured two of them:
- `txt_emoji_reject_probe`: three emoji before « Orlane Quistrel ». Its highlight covers « 😀 Orlane Quist ». The highlight of « Céliane Vaupré » covers « : Céliane Vau ». Right-clicking it and choosing « Rejeter » changed the right row. The name is in clear in the output because the user rejected it; the shift changed only where the highlight is drawn.
- `codex_csv_reject_probe`: with CRLF in a cell, the highlight of « Céliane Vaupré » lies past the end of Qt's document, and right-clicking the name shows no menu at all.

QA saw no change to a written file through these displays. `_selection_overlaps_entity` mixes the two kinds of position too; QA did not measure it.

**One more observation in the same data (outside both P0s):** in the desktop single document, a spreadsheet cell that holds `\r\n` is written as `\r\r\n` in the output (the `written_bytes_repr` of `codex_csv_crlf_exact`, `xlsx_crlf_openpyxl` and `csv_python_writer_no_newline`). Mapping positions does not change it. See Open Question 1.

### Fault 2: an output path that names the mapping database destroys it

**How QA measured it:** `f2_output_names_db.py` runs the real command line (`gdpr_pseudonymizer.cli.main.app` through Typer's runner) and the real desktop « Enregistrer sous » handler.
- Replaced: detection, which returns fixed names, and the command line's review, where the user accepts every name (as the repository's end-to-end tests do).
- For the desktop, `QFileDialog.getSaveFileName` returns the database's path. The native « replace? » prompt cannot run offscreen.
- Each database starts valid: 61,440 bytes, `integrity_check` ok, 2 or 3 entities.

| Case (`f2_results.json`) | Command or action | Exit | Database after |
|---|---|---|---|
| `process_o_eq_db` | `gdpr-pseudo process lettre.txt --db mappings.db -o mappings.db` | 1 | 61,440 bytes, starting with the document's text (« Dimitri Ináci… »); « file is not a database » |
| `process_default_db` | `gdpr-pseudo process lettre.txt -o mappings.db` (the default database) | 1 | the same |
| `process_csv_o_eq_db` | the same with `liste.csv` | 1 | the same, starting « nom\tville\r\nFahd » |
| `batch_db_named_like_output` | `gdpr-pseudo batch in -o out --db out\lettre_pseudonymized.txt --workers 1` | 1 | the same |
| `desktop_save_as` | « Enregistrer sous » on the database's path | (toast « Document enregistré avec succès. ») | 25 bytes, the document alone (« Alexiane Pelletier signe. ») |

- **What the user sees on the command line:**
  - « ✗ Processing Failed » and « Error: DatabaseError: (sqlite3.DatabaseError) database disk image is malformed », followed by the SQL of the audit insert;
  - the path is not named;
  - the error comes after the database is lost: the run saves its mappings, then the writer opens the database's path with `"w"` (Codex: `utils/file_handler.py:433`, `core/document_processor.py:2359`) and writes the document there, and then the audit insert fails;
  - so the run's own new mappings are lost along with the older ones.
- **Sizes after:** on the command line the file is still 61,440 bytes, starts with the document's text and is no longer a database; why its size stays is not measured. Desktop « Enregistrer sous » uses `shutil.copy2` (`gui/screens/results.py:290`), which replaces the whole file, so the database becomes the 25-byte document.
- **`batch`** reaches it only with a database deliberately named like an output (`<stem>_pseudonymized.<ext>`), which is implausible. It goes through the same processor call (`cli/commands/batch.py:130`, `:632`).
- **Desktop « Enregistrer sous »** needs the user to switch the filter to « Tous (*) » and accept Qt's native replace prompt. The save is then reported as a success.
- **The desktop single document's processing** writes to a new temporary file (`gui/workers/processing_worker.py:128`, `gui/workers/finalization_worker.py:104`), so it can never be the database. « Enregistrer sous » is the only step where the user picks that document's path.
- **The desktop batch** writes `<output folder>\<stem>_pseudonymized<suffix>` (`gui/workers/batch_worker.py:318-319`). Like the command-line `batch`, it is reached only with a database named like an output.
- **Story 21.1's `check_writable`** (`utils/file_handler.py:441`) accepts the database: it opens the existing file for appending and closes it, and that succeeds. It is called at `core/document_processor.py:2309` (`process_document`), through `check_tabular_output` at `:2397` (`_process_document_tabular`), and at `gui/workers/batch_worker.py:462` (the desktop batch with per-document review).
- **v2.3.2 (`f2_results_v232.json`):** two cases re-run. `process_o_eq_db` through the call the `process` command makes, `DocumentProcessor(db).process_document(input, output)` (QA's `QA_DIRECT=1`, because v2.3.2's command line cannot run twice under Typer's runner; `f2_output_names_db.py:100-117`): failed, and the database is 61,440 bytes starting « April Machado si… », no longer a database. `desktop_save_as`: the database becomes the 22-byte document « Emeric Guichard signe. ». The other three cases were not re-run on v2.3.2.
- **The results screen holds no database path today** (`gui/screens/results.py`): the path used for the document's processing must reach it for the check.

**Technology stack:** Python 3.11-3.13, Poetry, Typer, Rich, PySide6 6.8, SQLAlchemy on SQLite (WAL mode), pytest, pytest-qt. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12).

---

## Stories

### Story 23.1: A Name Added by Hand in the Desktop App Is the One Written

**Problem:** in the desktop review, the positions Qt gives for a selection are used as positions in the Python text. A BOM, a `\r\n` inside the text or an emoji before the name shifts them. The name added by hand is then partly written in clear, and in five of the eight cases the characters next to it are replaced instead (the table above, 8 cases, 3 of them confirmed on v2.3.2).

**What changes:**
- **One mapping in the editor,** built when the review's text is set (`set_validation_state`, `entity_editor.py:94-97`). It converts a Python position to a Qt position and back, for a BOM, `\r\n` and characters outside the BMP. Where it lives and how it is built is the SM's choice, within these limits:
  - it is checked against the text Qt actually holds, in addition to the three known cases;
  - any other difference between Qt's document and the Python text makes a test fail.
- **Qt to Python:** the selection sent to « Ajouter comme entité » (`:494-495`, `:557-559`). The overlap test (`_selection_overlaps_entity`, `:563`) works in Python positions. The click and right-click lookup (`_entity_at_position`, `:451`, `:456`, `:480`) and the tooltip lookup (`_char_at`, `_hover_text`, `:385`, `:401`) also work in Python positions.
- **Python to Qt:** the highlights (`:276-277`, `:291-292`), `scroll_to_entity` (`:130`), keyboard navigation (`:672`, `:727`) and the tooltip box (`_char_box`, `:347-368`).
- **`validation.py:662` is unchanged:** it slices the Python text with the Python positions it now receives.
- **What the user gets:**
  - the row added shows the selected text: a selection across a line break shows the Python line break where Qt shows its paragraph separator;
  - the written file replaces exactly that text;
  - every highlight covers its name;
  - clicking or right-clicking a highlighted name acts on that name;
  - tooltips show over their own name.

**Not changed:**
- detection, the review's Python text, the CLI review, pseudonyms, the database;
- every written file where no name is added by hand, and the 11 control cases: byte for byte as on the base;
- the `\r\r\n` of the desktop single document's spreadsheet output (Open Question 1).

**No new user-facing text** apart from the CHANGELOG entry (Proposal 3).

**Scope (the SM writes the detailed story):**
- `gui/widgets/entity_editor.py`, and `gui/screens/validation.py` only if the SM shows why.
- Tests in a new test file.
- `CHANGELOG.md` `[Unreleased]`.
- The SM re-measures on its base with its own probe through the real `ValidationScreen`, `EntityEditor` and `FinalizationWorker`, on QA's 21 cases at least.

**Compatibility (the story's tests hold each):**
- The 11 control cases: the same rows, highlights and written bytes as on the base.
- The review's text, detected entities, pseudonyms, mapping rows and audit rows unchanged for every case.
- Story 10.20's « Modifier le texte... » (Python positions only, `validation.py:795-806`) unchanged.

### Story 23.2: The Output Can Never Be the Mapping Database

**Problem:** an output path that names the mapping database empties it and writes the document in its place. Every saved mapping is lost, those of the run included. The command line then reports « database disk image is malformed » without naming the path, and the desktop reports a successful save (the table above; `process` and Save-as confirmed on v2.3.2).

**What changes:**
- **One shared check** (its home is the SM's choice; `utils/file_handler.py` holds Story 21.1's `check_writable`). It raises `FileProcessingError` with Proposal 1 when the output is the database, by the test in the Scope Rule (links included), or one of its side files `-wal`, `-shm`, `-journal`.
- **Its calls:**
  - `process_document` with Story 21.1's check (`core/document_processor.py:2309`), and `_process_document_tabular` with `check_tabular_output` (`:2397`). These cover `process`, both `batch` modes (`cli/commands/batch.py:130`, `:632`) and the desktop batch without review;
  - the desktop batch with per-document review, with Story 21.1's check (`gui/workers/batch_worker.py:462`);
  - « Enregistrer sous » (`gui/screens/results.py:270`), before `shutil.copy2` (`:290`). The database path used for the document's processing must reach the results screen for this.
- **Before Story 21.1's check:** on the processor and desktop batch paths, the new check runs before `check_writable`, which accepts the database. Like that check, it comes after detection and before the review, and nothing is saved.
- **What the user sees:**
  - **`process`:** « ✗ Processing Failed », « Error: FileProcessingError: » followed by Proposal 1, exit code 1; no review, no mapping row, one failure audit row; the database intact (`integrity_check` ok, its earlier rows unchanged);
  - **`batch`:** the document listed under « Errors: » with Proposal 1; the other documents run as today;
  - **desktop batch:** « Erreur », with the tooltip « FileProcessingError: » followed by Proposal 1, as for Story 21.1's refusals; the other documents run as today;
  - **desktop « Enregistrer sous »:** Proposal 2 in the failed save's toast; nothing copied; the database unchanged; the temporary output kept, so the user can save again under another name.
- **The message holds the path and no document text** (Story 21.1's rule for error texts). The SM checks that `_sanitize_error_message` (`core/document_processor.py:2038`) leaves it whole.

**Proposals for Lionel.** Each text goes to Lionel word for word. French texts go one at a time, with where they appear, an example and the English.

1. **The refusal, core message** (command line `process` and `batch`, desktop batch tooltip, audit row). English only, as every `FileProcessingError` text; Lionel approves the English word for word (the orchestrator's brief, 2026-12-20).
   - English: "Cannot write file {path}: it is part of the mapping database, and writing the document there would destroy it. Choose another output file."
   - It starts with "Cannot write file {path}:", like the writer's own messages (`utils/file_handler.py:546`).
   - Example: `gdpr-pseudo process lettre.txt --db mappings.db -o mappings.db` gives « ✗ Processing Failed », then « Error: FileProcessingError: Cannot write file mappings.db: it is part of the mapping database, and writing the document there would destroy it. Choose another output file. », and exit 1. `gdpr-pseudo list-mappings --db mappings.db` still lists the earlier names.
2. **The refusal, desktop « Enregistrer sous ».**
   - French: « Ce fichier fait partie de votre base de correspondances : enregistrer le document à sa place la détruirait. Choisissez un autre nom de fichier. »
   - English: "This file is part of your mapping database: saving the document in its place would destroy it. Choose another file name."
   - Where: the toast of the results screen, in place of « Document enregistré avec succès. », in the app's language. « base de correspondances » is the app's term (the « Base de correspondances » screen).
   - Example: after a document is processed, « Enregistrer sous », filter « Tous (*) », pick `mappings.db`, accept the replace prompt. The toast shows this text, and `mappings.db` still opens in the « Base de correspondances » screen.

**Not changed:**
- every output that is not the database or one of its side files: Story 21.1's check, its messages and the written files as on the base;
- the desktop single document's processing, which writes to a temporary file;
- detection, the review, pseudonyms, the schema.

**Scope (the SM writes the detailed story):**
- `utils/file_handler.py` (or the check's home) and `core/document_processor.py` (the two calls).
- `gui/workers/batch_worker.py`, `gui/screens/results.py`, and the code that hands the results screen its database path (`gui/screens/validation.py:1326-1332`, or the SM's choice).
- `gui/i18n/fr.ts`, `en.ts`, `fr.qm`, `en.qm` (Proposal 2), and `CHANGELOG.md` `[Unreleased]`.
- The SM re-measures on its base with its own probe: QA's five cases, a symbolic link and a hard link to the database under another name, the database in other letter case on Windows, a path with `..`, and `-o mappings.db-wal`.

**Compatibility (the story's tests hold each):**
- Every output that is not the database: the same files, rows, pseudonyms, counts, audit rows and messages as on the base.
- Story 21.1's six refused-output cases: the same messages as on the base.
- Story 19's singular rule: the new texts hold no count.
- Story 18.1's output encoding: Proposal 1 holds no character outside cp1252.

### Story 23.3: Other Writers Can Never Overwrite the Mapping Database

**Why (the orchestrator, 2026-12-20, on Story 23.2's SM's Question 1):** two other writers were measured destroying the database. Those are real user steps with the same harm as fault 2, so they are fixed before v2.4.0, in this story. They stay out of Story 23.2.

**Measured by Story 23.2's SM on `d4271a7`** (Windows, Python 3.11.9, PySide6 6.8.3; `C:\Users\devea\Documents\GitHub\rgpd-analysis\r232\sm\`, `logs\sig_base.txt` lines 30 to 32, `work\fin2_base\results.json`; each database valid before, with two mappings):
- **`gdpr-pseudo list-mappings --export mappings.db`** (`cli/commands/list_mappings.py:161-162` → `:288`, `open("w")`; case `x_list_export`): the database is replaced by the CSV export, 381 bytes starting « entity_type,full », no longer a database. The command prints « ✓ Exported 2 mappings to …mappings.db » and exits 0.
- **Desktop « Base de correspondances » › « Exporter les entités »** (`gui/screens/database.py:1037-1052` → `gui/workers/database_worker.py:455`, `open("w")`; case `x_desk_export`): measured at the worker, given the database's path, not through the save dialog. The database is replaced by the CSV, 211 bytes, no longer a database.
- **`gdpr-pseudo export mappings.db`** (the audit log; `cli/commands/export.py:108-115`; case `x_export_audit`): refused by its extension check (« Output format '.db' is not supported. »), exit 1, the database intact.

**Measured by Story 23.3's SM on `ccf0678`** (`C:\Users\devea\Documents\GitHub\rgpd-analysis\r233\sm\`, `logs\sig_fin2_base.txt`, `work\fin2_base\results.json`): both destroy the database too, so Story 23.3 covers four writers:
- the desktop batch « Exporter le rapport » (`gui/screens/batch.py:1333-1388`, `write_text`; case `r_db`): « Rapport exporté. », and the database is replaced by the report, 375 bytes starting « GDPR Pseudonymiz », no longer a database;
- `gdpr-pseudo export` onto a database whose name ends in `.json` or `.csv`, which its extension check lets through (cases `e_db`, `e_csvdb`; also through a hard link so named, `e_hardlink_json`): the export is written over the database (789 and 391 bytes), then « Unexpected Error … database disk image is malformed », exit 2.

**Scope:** each writer that a user can point at the database refuses it before writing, with Story 23.2's `check_not_database` (`utils/file_handler.py`). Each refusal needs its own words (an export or a report, not "the document"), so new texts, each to Lionel word for word, French ones one at a time. Story 23.3 starts from main after Story 23.2's merge.

### Story 23.4: A Surname That Starts Like a Title Is Pseudonymised Whole

**Why (the orchestrator, 2026-12-30):** Codex release review 2 (`C:\Users\devea\Documents\GitHub\rgpd-analysis\r240\codex\review2_final.txt`, read-only, of main `baa750d`, verdict NO-SHIP) found one P0 and one P1, both already in v2.3.2. QA reproduced both with the real code (`C:\Users\devea\Documents\GitHub\rgpd-analysis\r240\verify2\`). Lionel's standing rule says a P0 or P1 that real user steps reach is fixed before the release. Real steps reach both, so the P0 is this story and the P1 is Story 23.5. Lionel has been told and can stop either one.

**Problem:** the title pattern (`utils/french_patterns.py:18`) ends a title word with `(?!\w)\s*`, so an apostrophe or a hyphen may follow it. A surname that starts like a title then loses that start as if it were a title. The mapping key drops it, and the replacement keeps it as a title prefix, written in clear before the pseudonym (`core/document_processor.py:998-1003`). The review list shows the title it finds, a space and the pseudonym (« M. Sacha Pagès » for « M. M'Doubrané », written « M. MSacha Pagès »), so the user sees no cue. Codex's example used a real surname; the names here are QA's, all invented.

**Measured by QA on `baa750d`** (`verify2\`, script `p0_title.py`; Windows, Qt offscreen; the real code, from the copy `verify2\baa750d\`):
- **The forms** (`p0_table_baa750d.json`, `out_p0_title_baa750d_table.txt`): the real `strip_french_titles`, `mapping_key`, `_compute_replacement_prefix` and the preview's title match, with the pseudonym « Isaline Verne »:

| Name in the document | Key saved | Written | Review list |
|---|---|---|---|
| « M'Bavéla », « M’Bavéla » | « 'Bavéla », « ’Bavéla » | « MIsaline Verne » | « M Isaline Verne » |
| « m'Bavéla » | « 'Bavéla » | « mIsaline Verne » | « m Isaline Verne » |
| « M. M'Bavéla »; also after « Mme » and « Monsieur » | « 'Bavéla » | « M. MIsaline Verne » | « M. Isaline Verne » |
| « M'Bavéla Awa » | « 'Bavéla Awa » | « MIsaline Verne » | « M Isaline Verne » |
| « M.-C. Vaupré » | « -C. Vaupré » | « M.Isaline Verne » | « M. Isaline Verne » |
| « M-C Vaupré » | « -C Vaupré » | « MIsaline Verne » | « M Isaline Verne » |
| « Maître-Valorge », « Dr-Ostrane », « Mme-Corvaline », « Mlle-Sorbin », « Pr-Halvane », « Prof-Halvane », « Me-Ludor », « Me'Ludor » | the rest, starting with « - » or « ' » (« -Valorge », « 'Ludor ») | the title word glued to the pseudonym (« MaîtreIsaline Verne ») | the title word, a space, the pseudonym |
| « Awa M'Bavéla » | « Awa 'Bavéla » | « Isaline Verne » | « Isaline Verne » |
| « J.-M. Vaupré » | « J.-Vaupré » | « Isaline Verne » | « Isaline Verne » |
| controls « N'Bavéla », « M. Vaupré », « Maître Valorge », « Dr Ostrane » | the name without its title | the title, if any, a space, the pseudonym | the same |

- **Real steps, every path:**
  - command line `process` with the real review, only the keys scripted (`p0_cli_baa750d.json`): accepted as found, « …transmis par M'Bavéla le 3 mars… » is written « …transmis par MCharline Flores le 3 mars… », and « M. M'Doubrané a appelé… » is written « M. MSacha Pagès a appelé… » while the review showed « M. Sacha Pagès ». The same in a letter, at both occurrences; with « Maître-Valorge », « Dr-Ostrane » and « Me'Ludor » accepted; with [A] when nothing was found; with « M’Kessilo » added after « Monsieur »; and after correcting a partial span;
  - [T], a curly « M’Bavéla » found as a place changed to a person (`p0_extra_baa750d.json`, `curly_location_to_person`): « MLilou Roy »;
  - desktop single document, with the real `DetectionWorker`, `ValidationScreen`, the editor's menu and `FinalizationWorker` (`p0_desktop_baa750d.json`): the same leftovers, accepted or added by hand;
  - desktop batch with « Valider les entités par document » (`p0_batch_baa750d.json`): three documents, written « MRaphaëlle Jourdan », « Monsieur MAyna Monnier » and « MaîtreAminata Mace »;
  - initials (`p0_extra_baa750d.json`, `accept_initials`): « M.-C. Vaupré » written « M.Laurence Abreu » on the command line, and with the same « M. » left in the desktop app.
- **What stays in clear:** the letter « M » or « m », the whole title word (« Maître », « Dr », « Me »…) or the initial « M. ». The rest of the name is replaced.
- **With a first name in front** (« Awa M'Bavéla »): no letter is in clear, but the row is damaged (« Awa 'Bavéla », last name « 'Bavéla »), and a title in front is lost from the file. « Mme Awa M’Bavéla » is written « Clémence Bodin… » on the command line and « Sienna Bouvier… » in the desktop app, where the list shows « Mme » and the pseudonym (`accept_mme_first_last_curly`).
- **Detection** (`p0_detect_baa750d.json`, 52 sentences, nothing replaced):
  - the surname alone or after a title is found whole as a person in 6 of 10 sentences with a straight apostrophe (« M'Bavéla » 2 of 5, « M'Doubrané » 4 of 5) and in 0 of 10 with a curly one (« M’Bavéla », « M’Kessilo »: found as a place, or not found). So the curly form leaks only after [T] or an add;
  - after a first name, the two apostrophes together are found whole in 11 of 12 sentences: the row is damaged, and nothing is in clear;
  - each title word followed by a hyphen or an apostrophe, alone in its sentence, is found whole (1 of 1 each), and « M.-C. Vaupré » too; « M-C Vaupré » is not (0 of 1).
- **The saved rows are damaged, and the name as written does not find them** (`mapping_rows` in each file; `p0_row_baa750d.json`; the `del_*` cases of `p0_extra_baa750d.json`). The rows: « 'Bavéla », « ’Kessilo », « Awa 'Bavéla », « -Valorge », « -Ostrane », « 'Ludor », « -C. Vaupré ».
  - `delete-mapping "M'Bavéla"`, `"Awa M'Bavéla"` and `"M.-C. Vaupré"` answer « No entity found matching: … », and the row stays. `delete-mapping` looks the name up with `find_all_by_full_name_any_capitals` (`cli/commands/delete_mapping.py:139`; `data/repositories/mapping_repository.py:602-618`), which reaches the name's variants and Story 10.20's old rows, but not these;
  - by the saved text, « 'Bavéla » and « Awa 'Bavéla » are deleted. « -C. Vaupré » cannot be given: the command line reads it as an option (« No such option: -C »). « -Valorge » was not tried;
  - the repository search behind the desktop « Base de correspondances » (`search_entities`) finds nothing for « M'Bavéla »; « Bavéla » finds « 'Bavéla ».
- **v2.3.2** (`p0_table_v232.json`, `p0_cli_v232.json`, `p0_desktop_v232.json`, `p0_batch_v232.json`, `p0_extra_v232.json`, `p0_row_v232.json`): the same keys, leftovers and failed deletions. Detection was not run on v2.3.2.

**The readers of the title pattern** (the PM, at this branch's `735cad3`, whose code is `baa750d`'s):
- **the key, the file and the review:**
  - the key, `core/mapping_key.py:39` (every type: places and organisations are keyed through it too; read in the code, not measured) and `:88-91`;
  - the replacement prefix, `core/document_processor.py:999`, `:1005`, through `pseudonym/assignment_engine.py:236`, which also splits the first and last name saved (`parse_full_name`, `:379`);
  - the previews, `core/document_processor.py:2193`, and the command-line review's `validation/workflow.py:1139`, `:1166`;
  - the forms rule's `name_words`, `validation/models.py:73`;
- **detection:** `nlp/hybrid_detector.py:83`, `:310`, `:535`, and the variant grouping, `nlp/entity_grouping.py:67`;
- **the replay of keys saved by earlier versions (Story 10.20):** `former_keys` (`core/mapping_key.py:168`), `core/legacy_names.py` (it reads the pattern's shape and raises if that changes, `:113-145`) and `data/repositories/mapping_repository.py:84-109`.

**What changes:**
- **One recognition of a title, shared** by the key, the replacement prefix, both review previews and `name_words`:
  - a title word followed directly by an apostrophe or a hyphen, with or without its « . », is part of the name. That covers the straight and curly apostrophes and the hyphen at least; the SM lists any other apostrophe or hyphen character it covers;
  - neither « M. » nor « M » of « M.-C. » counts as a title. Adding `'’-` to the `(?!\w)` lookahead alone does not do it, because the pattern backtracks to « M » (QA);
  - titles are still found wherever today's strip finds them (`strip_french_titles` takes off every match, then repeats). Only the forms above change;
  - where it lives and how it is written is the SM's choice.
- **The rows saved in the damaged form are still found,** for reuse and for erasure, from the name as written in the document:
  - **reuse:** a later « M'Bavéla » gets the pseudonym of the row « 'Bavéla », and a later « Binta M'Bavéla » keeps the link to the saved last name « 'Bavéla »;
  - **erasure:** `delete-mapping` with the name as written, and the desktop « Base de correspondances » search and deletion, find the damaged row;
  - **how:** as Story 10.20's old keys (`former_keys`), replayed with the old pattern, and found only when the old key carries a sign that no correct name has (Lionel, 2026-10-22, "A: Only with a sign (Rec.)"). For this story the sign is an apostrophe or a hyphen that starts a word or follows another one (the orchestrator, 2026-12-31: widened from "a word that starts with an apostrophe or a hyphen", because Story 23.4's SM measured « Awa Vaupré-'Bavéla » and « J.--C. Vaupré », saved for « Awa Vaupré-M'Bavéla » and « J.-M.-C. Vaupré », with no word starting with one). Every damaged key among the 42 forms Story 23.4 changes has one (« J.-Vaupré » has none and keeps its key: Known Limitations, 7); a cut right after another character leaves none (« .'Bavéla » for « Dr.M'Bavéla ») and is not found (Story 23.4's Known limitation 7). Adding the sign is not enough alone: `_former` skips the text equal to today's key (`core/mapping_key.py:157-162`, "what an earlier version saved is today's key itself"). Once today's key is « M'Bavéla », the saved « 'Bavéla » is never replayed for a name with no accent, and only from its decomposed form for an accented one. So the SM also replays today's key itself through the old pattern, then applies the sign (today `_former` would class « 'Bavéla » as "cut" and drop it, `:171-178`);
  - no saved row is rewritten (Lionel, Qa, Story 10.20).
- **The old pattern stays available, unchanged, for the replays** (`former_keys`, `legacy_names.py`, `mapping_repository.py`), so Story 10.20's old rows are found exactly as on the base.
- **Detection does not change:** detection and the variant grouping keep reading today's pattern. No change under `nlp/`, and no accuracy run. If that cannot hold, the SM stops and goes back to the orchestrator.
- **What the user gets:**
  - « M. M'Doubrané a appelé… » is written « M. Sacha Pagès a appelé… », as the review shows;
  - « M'Bavéla », « Maître-Valorge » and « M.-C. Vaupré » are replaced whole, and the review list shows the pseudonym with no title in front;
  - « Mme Awa M’Bavéla » keeps « Mme » in the file, as the list shows;
  - the row is saved with the whole name (« M'Doubrané », « Maître-Valorge », « M.-C. Vaupré »).

**Not changed:**
- detection and its variant grouping;
- every name with no title word followed directly by an apostrophe or a hyphen: the same key, review list, written text and saved first and last name as on the base. Among them: QA's controls, Story 11.5's 14 title forms (KL-011 stays as recorded), and « J.-M. Vaupré », a title word after a hyphen (Known Limitations, 7);
- Story 10.20's old rows, found as on the base;
- files already written, and damaged rows, which stay as saved (Known Limitations, 6).

**No new user-facing text** apart from the CHANGELOG entry (Proposal 5).

**Scope (the SM writes the detailed story):**
- `utils/french_patterns.py`, `core/mapping_key.py`, `core/document_processor.py`, `pseudonym/assignment_engine.py` and `validation/workflow.py`. Also `validation/models.py` if the forms rule needs it, and `core/legacy_names.py`, `data/repositories/mapping_repository.py` and `pseudonym/library_manager.py` (where saved first and last names are reloaded, KL-006) only for the old keys and the saved last name's reuse. Another file only if the SM shows why. No change under `nlp/`.
- Tests in a new test file; `CHANGELOG.md` `[Unreleased]`.
- The SM re-measures on its base with its own probe through the real command line, desktop single document and desktop batch with review: QA's forms (`TABLE_FORMS` in `p0_title.py`), its accepted, added, corrected and [T] cases, and its deletions.

### Story 23.5: Cancelling an Analysis Drops Its Result

**Why:** Codex release review 2's P1 (the orchestrator, 2026-12-30; Story 23.4's « Why »).

**Problem:** in the desktop single document, « Annuler » during the analysis only goes back home (`gui/screens/processing.py:411-415`). The analysis goes on, and nothing ties its signals to the document opened. `_on_finished` keeps any result that arrives and shows « Continuer » (`:329-383`), and `start_processing` does not clear the previous result (`:211-263`). So the analysis of a document A that the user cancelled can replace the result of the next document B.

**Measured by QA on `baa750d`** (`verify2\`, script `p1_cancel.py`; the real `MainWindow`, `HomeScreen`, `ProcessingScreen`, `ValidationScreen` and `ResultsScreen`, real detection, the buttons clicked; the only stand-in is a wait before detection, released by the script; invented names only):
- **Four orders** (`p1_screens_baa750d.json`, `out_p1_cancel_baa750d_screens.txt`). A is opened, « Annuler » is clicked during its detection, B is opened (passphrase cached), then:
  - `codex_A_during_B`: A finishes while B is in detection;
  - `B_first_then_A_on_summary`: B finishes, then A finishes while the user reads B's summary;
  - `back_from_B_review`: B finishes, the user opens B's review, A finishes, the user goes back to the analysis and clicks « Continuer »;
  - `A_then_B_then_continue`: A finishes, then B finishes, then « Continuer ».
- **In the first three orders,** the header names B, the summary counts A's names, and « Continuer » opens A's review. A's text is written with A's names replaced, as `bail_A_pseudonymise.txt` in A's folder (the path the save dialog offers). B is never processed. No name is in clear, and no file is wrong or overwritten.
- **In the fourth,** B's result arrives last and B is processed correctly. « Céliane Vaupré » stays in clear in B's file there because detection did not find it (B's review lists only « Gaspard Ollivrin »); that is not this fault.
- **The window:**
  - real detection, nothing replaced (`p1_timing_baa750d.json`): 2.1 to 2.6 s warm for 2 to 5 pages, 4.9 s warm for 30 pages, 9.7 s for the first 2-page document of a session (the model load included);
  - with no stand-in at all (`p1_warm10_15000_baa750d.json`, `p1_warm20_15000_baa750d.json`, `p1_warm30_15000_baa750d.json`, `p1_cold30_15000_baa750d.json`): with a 15,000-word A (about 30 pages) and a short B opened 1 to 3 s after « Annuler », A's result replaced B's in all four runs. With a 1,000-word A, B's result came last (`p1_warm10_1000_baa750d.json`, `p1_cold10_1000_baa750d.json`, `p1_cold30_1000_baa750d.json`). The earlier runs without a word count in their name give no reading on this point;
  - so a long A and a short B need no fast click, and the wrong result stays until the user clicks.
- **v2.3.2** (`p1_screens_v232.json`, `out_p1_cancel_v232_screens.txt`): the four orders end the same way. No timing run on v2.3.2.
- **Related:** KL-004 (`docs/BACKLOG.md:772`) is the same family at the write, with a window of 0.1 to 0.25 s. This one is at detection, with a window of seconds.

**Read in the code, not measured by QA** (the SM measures each):
- a late error of A (`_on_error`, `:385-409`) shows A's error and sends the user home while B is being analysed;
- a late progress of A moves B's progress bar (`_on_progress`, `:319-327`);
- when the language model is missing, the end of A's download starts a detection of the current document (`_on_model_downloaded`, `:285-287`), so B can be analysed twice; A's download failure is a route the epic did not name: it shows « Erreur de téléchargement » and sends the user home while B's download runs (measured by Story 23.5's SM, `d_error_B`; in scope, the orchestrator, 2026-12-31);
- the File menu's open action and its recent files are refused only while a batch runs (`gui/main_window.py:417-442`), so B can be opened while A is still being analysed, without « Annuler »;
- `DetectionWorker.cancel()` exists (`gui/workers/detection_worker.py:81-83`), and « Annuler » never calls it. Calling it is not enough alone: a result may already be on its way.

**What changes:**
- After « Annuler », and when another document is opened, every signal of the earlier analysis (progress, result, error, the model download's end and its failure) is ignored before it touches anything, and its result is cleared. How an analysis is identified is the SM's choice; the batch ties each signal to its run (Story 10.14). This also covers a remembered passphrase the database refuses: on the base, when the earlier analysis's refusal is handled while the next document's own check runs, the next document's refusal leaves the refused passphrase remembered, against Story 11.4's guarantee (Story 23.5's `k_passphrase_held`; in scope, the orchestrator, 2026-12-31).
- Only the analysis of the document the header names can show its summary and reach « Continuer », the review and the write.
- This holds in QA's four orders, in the runs with a long A and no stand-in, and on the routes read in the code above. It does not hold when the user leaves the analysis through a menu without « Annuler » (« Ouvrir un dossier », Paramètres): if that analysis then fails, its message still appears and sends the user home; nothing reaches the review or a file (Story 23.5's Known limitation 1, accepted by the orchestrator, 2026-12-31).
- Whether the cancelled analysis is also told to stop is the SM's choice; the guarantee holds either way.

**The batch, by the PM's reading (read, not run; QA did not measure it), measured as read by Story 23.5's SM (`b_stale`, the same on the base and with the fix):** it does not have this flaw. Each signal of a batch run carries its run number, and a signal of another run is ignored (`gui/screens/batch.py:808-818`, `_is_stale` `:852`; Story 10.14 AC3). A second batch is refused while one runs (`:739-742`). « Annuler le lot » cancels the worker, which ends with its own result (`:1045-1048`). Story 23.5 does not change the batch.

**Not changed:**
- every analysis that is not cancelled or replaced: the same screens, results and files as on the base;
- the batch, and KL-004 (kept as recorded);
- detection, the review, pseudonyms, the database.

**No new user-facing text** apart from the CHANGELOG entry (Proposal 6). Cancelling shows no new message.

**Scope (the SM writes the detailed story):**
- `gui/screens/processing.py`, and `gui/workers/detection_worker.py` or `gui/screens/home.py` only if the SM shows why. Story 23.5's SM changes `processing.py` only (2026-12-31).
- Tests in a new test file (pytest-qt, the real screens, detection held back as in `p1_cancel.py`); `CHANGELOG.md` `[Unreleased]`.
- The SM re-measures on its base with its own probe: QA's four orders, a long A with no stand-in, a late error, the end of a model download (the download stood in), and B opened from the File menu while A is analysed.

---

## Acceptance (epic level)

1. **Tests first on CI.** A tests-first commit and a draft PR come before each fix. Tests are `xfail(strict=True, raises=AssertionError)` on the base and pass after the fix, with PRE guards (`pytest.fail("PRE: …")`). Tests read the approved texts from the code at run time. At least:
   - **Story 23.1, through the real `ValidationScreen`, `EntityEditor` context menu and `FinalizationWorker` (Qt offscreen, as QA's `f1_desktop_add.py`):**
     - QA's 8 failing cases: the row added equals the selection, and the written file replaces the whole name, with no letter of it in clear;
     - the characters next to the name are unchanged;
     - QA's two probes: in `txt_emoji_reject_probe`, the Qt text under each highlight equals its row's text; in `codex_csv_reject_probe`, right-clicking the name opens its menu and acts on its row.
   - **Story 23.1, for every test file:**
     - for every entity, the Qt text under its highlight equals the Python slice;
     - a test that maps every Python position to Qt and back, and compares Qt's document with the Python text, so that a fourth kind of difference fails a test;
     - the overlap test refuses a selection that overlaps a name and offers one that does not, in a file with a BOM, CRLF in a cell, and an emoji.
   - **Story 23.1, controls,** passing on the base and after: the 11 control cases give the same rows and the same written bytes.
   - **Story 23.2, every reachable path, the database intact afterwards** (`integrity_check` ok; its earlier rows unchanged; at most one new row, the failure audit row; the earlier mappings listed):
     - `gdpr-pseudo process` (Typer's runner) with `-o` equal to `--db`, with `-o` equal to the default database, and with a `.csv` input: exit 1, Proposal 1, no review, no mapping row from this run, one failure audit row;
     - the same through a symbolic link and a hard link to the database under another name, the database's path in other letter case (Windows), a path with `..`, and `-o mappings.db-wal`;
     - `gdpr-pseudo batch` in both modes, with the database named like an output: that document under « Errors: » with Proposal 1, the others written;
     - the desktop batch, with and without per-document review: « Erreur » with Proposal 1 in the tooltip, never sent for review, the others written;
     - desktop « Enregistrer sous » on the database, on a link to it and on its `-wal`: Proposal 2, nothing copied, the temporary output kept, and a second « Enregistrer sous » to a new name works.
   - **Story 23.2, the core check alone:** it refuses the database and its side files, and accepts a new path, an existing other file and the database's folder. This covers callers no user step reaches.
   - **Story 23.2, controls,** passing on the base and after: Story 21.1's refusal tests unchanged; an ordinary `-o` written as on the base.
   - **Story 23.4, on every path** (command line `process` with the real review, desktop single document, desktop batch with review):
     - QA's forms, accepted, added, corrected and changed to « Personne » with [T]: the written text holds no letter of the name and no leftover title, and the review list and the file show the same title, or none;
     - the row saved holds the whole name;
     - the damaged rows QA measured (« 'Bavéla », « ’Kessilo », « Awa 'Bavéla », « -Valorge », « -Ostrane », « 'Ludor », « -C. Vaupré »), seeded in a database: a later document reuses their pseudonym (a later « Binta M'Bavéla » keeps the saved last name's), `delete-mapping` with the name as written deletes them, and the desktop search finds them;
     - detection: the same spans, types and order on the base and after, for QA's 52 sentences at least (`p0_detect_baa750d.json`).
   - **Story 23.4, controls,** passing on the base and after: QA's controls, Story 11.5's 14 title forms, « J.-M. Vaupré », and Story 10.20's old-key tests.
   - **Story 23.5, through the real screens** (Qt offscreen, detection held back as in `p1_cancel.py`):
     - QA's four orders: after « Annuler », A's late result changes nothing; the summary, « Continuer », the review and the file are B's, and nothing is written for A;
     - a late error, a late progress and a late model download failure of A change nothing on B's screen, and a remembered passphrase the database refuses is forgotten even when A's refusal is handled first;
     - B opened from the File menu while A is analysed, without « Annuler »: only B reaches the review;
     - the end of a model download after « Annuler » starts no detection.
   - **Story 23.5, controls,** passing on the base and after: an analysis that is not cancelled reaches its review and its file as on the base.
2. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only the files of each story's Scope (another only if the SM shows why). No change under `nlp/`, `pseudonym/`, `validation/`, `data/` (Story 23.4: no change under `nlp/`, and `pseudonym/`, `validation/` and `data/` only as its Scope lists); no accuracy run.
3. Full CI green; `performance.yaml` if `core/**` is touched; QA review.
4. **Codex reviews the final head read-only, under the stopping rule** (below), after QA's PASS.
5. Each story's CHANGELOG `[Unreleased]` entry (Proposals 3 and 4, and 5 and 6 for Stories 23.4 and 23.5, as the SM shortens them) approved by Lionel at STOP B.
6. **Before the release, Lionel's hand check,** in steps the SM writes:
   - **Story 23.1:** in the desktop app, open a `.csv` starting with a UTF-8 BOM, with a name the app misses. Select the name, add it as « Personne », finish, and save. The saved file shows the pseudonym and no letter of the name. Then do the same with a `.txt` holding an emoji before the name;
   - **Story 23.2:**
     - `gdpr-pseudo process lettre.txt --db test.db -o test.db` shows Proposal 1, and `gdpr-pseudo list-mappings --db test.db` still lists the earlier names;
     - in the desktop app, « Enregistrer sous » on the database shows Proposal 2, and the « Base de correspondances » screen still opens it.
   - **Story 23.4:**
     - `gdpr-pseudo process` on a `.txt` holding « M. M'Doubrané a appelé hier pour son dossier. », accepting the name: the file shows « M. » and the pseudonym, with no « M » glued to the pseudonym;
     - in the desktop app, in « Contact : Maître-Valorge signe. », accept or add « Maître-Valorge » as « Personne », finish and save: the file shows the pseudonym alone;
   - **Story 23.5:** in the desktop app, open a long document (30 pages or more), click « Annuler » during the analysis, then open a short one. The summary, the review and the saved file are the short document's, and nothing is saved for the long one.

**Codex stopping rule (the SM copies it into each story before the first review, as in Stories 15.1 to 22.1):**

1. **One** read-only `codex exec` review of the final head, after QA's PASS. Codex never writes code.
2. A **P0 or P1** finding gets one fix only if:
   - it shows one of these:
     - **Story 23.1:** a manual addition, highlight, click or tooltip still off its name on a file a user can open;
     - **Story 23.1:** a control case whose row or written bytes differ from the base;
     - **Story 23.2:** an output that is the database, a link to it or one of its side files still written on a path a user can reach;
     - **Story 23.2:** an output that is not the database refused, or Story 21.1's messages changed;
     - **Story 23.4:** a letter of a name or a leftover title written in clear for a form a user can process; a damaged row not found for reuse or erasure; a detection span that differs from the base; a control's key, review list or written text that differs from the base;
     - **Story 23.5:** a cancelled or replaced analysis whose result, error, progress or model download (its end or its failure) still reaches the screen, the review or the write, or leaves a refused passphrase remembered;
     - a text other than the approved ones;
     - a change outside the files of Acceptance 2;
   - and it passes the Overfitting Check: real user steps reach it.

   Then one fix, tests first if it changes behaviour, and **one** re-review of the new head.
3. **Every other finding** goes to the orchestrator, who tells Lionel. With his word it goes to `docs/BACKLOG.md` with its realism and a pull trigger, and the story ships.
4. **At most two Codex reviews per story.** After the second, the work stops and the orchestrator tells Lionel.
5. **Out of scope:** the Known Limitations below.

---

## Proposals for Lionel, CHANGELOG (English, shown to Lionel at STOP B)

These are the PM's drafts. The SM shortens each to the final behaviour.

3. **Story 23.1**, under « ### Fixed »: "**A name added by hand in the desktop review is the one written (Story 23.1).** In a file starting with a UTF-8 byte order mark (BOM), with an emoji before the name, or with Windows line breaks inside a spreadsheet cell, the selected name was added a few characters off: some of its letters stayed in clear in the saved file, and in some of these files the characters next to it were replaced. The highlights, clicks and tooltips of the review were shifted the same way."
4. **Story 23.2**, under « ### Fixed »: "**The output can no longer be the mapping database (Story 23.2).** An output path naming the mapping database, such as `process -o mappings.db` or the database chosen in the desktop « Enregistrer sous », overwrote the database with the document and lost every mapping. Such an output is now refused, links included. On the command line and in the desktop batch the refusal comes before the review, and nothing is saved. In « Enregistrer sous » nothing is copied, and the document can be saved under another name."
5. **Story 23.4** (the PM, 2026-12-30), under « ### Fixed »: "**A surname that starts like a title is pseudonymised whole (Story 23.4).** A name starting with a title abbreviation followed by an apostrophe or a hyphen, such as « M'Doubrané », « Maître-Valorge » or the initials « M.-C. », lost that start as if it were a title: it stayed in clear in front of the pseudonym (« M. MSacha Pagès »), while the review showed « M. Sacha Pagès ». The whole name is now replaced. Mappings an earlier version saved in the cut form are still found, for reuse and by `delete-mapping` with the name as written."
6. **Story 23.5** (the PM, 2026-12-30; as Story 23.5's SM shortened it, 2026-12-31, to what was measured: the PM's last sentence, "A cancelled analysis now changes nothing", dropped by the orchestrator, 2026-12-31, because the cancelled analysis still runs to its end; the refused passphrase in one clause), under « ### Fixed »: "**Cancelling an analysis drops its result (Story 23.5).** In the desktop app, an analysis cancelled with « Annuler », or left running when another document was opened, could still reach the screen: its result could replace the new document's, so « Continuer » opened the earlier document's review and saved it, and its error message could appear later and send the user to the home screen, even from the new document's review, and a passphrase the database refused could stay remembered. Now only the analysis of the document the screen names reaches the summary, the review and the saved file."

---

## Known Limitations (kept)

1. **Story 23.2: a database created for the refused run stays.** When the database does not exist yet and `-o` names the same path (`--db new.db -o new.db`), the command line creates the empty database (`ensure_database`, `process.py:169`) before the check refuses the output. The new database holds only the failure audit row. Nothing is lost.
2. **Story 23.2: the input document is not checked.** An output equal to the input document, or to any other file that is not the database, is outside this epic. Story 21.1 and today's behaviour are unchanged.
3. **Story 23.1: positions only.** The mapping corrects where the editor acts. It does not change what detection finds (KL-014 stays as recorded).

Added at the close (PO, 2026-12-30), as the stories record them; each story's own Known limitations hold the rest:

4. **A `\\?\` path with a trailing dot or space is refused** (Story 23.2's Known limitation 10; Codex review 2's P3; Lionel, 2026-12-27: "Yes", recorded, not fixed). With the `\\?\` prefix Windows keeps a trailing dot or space, so `\\?\C:\work\mappings.db.` is another, legal file; the check refuses it as the database (or, with `-wal`, `-shm` or `-journal` before the dot, as its side file). Only a refusal, never a loss: the user chooses another name.
5. **The doubled line break** (Open Question 1; Story 23.1's Known limitation 1; the orchestrator, 2026-12-20). In the desktop single document's output for a spreadsheet, a cell's `\r\n` is written as `\r\r\n`. Nothing is left in clear; some editors show an empty line inside the cell. It stays until spreadsheet input is removed in 3.0, the same treatment as TD-015. Recorded as `docs/BACKLOG.md` TD-016.

Added with Stories 23.4 and 23.5 (the PM, 2026-12-30):

6. **Story 23.4: files and rows written before the fix stay as they are.** A file an earlier version wrote keeps its leftover (« M. MSacha Pagès »): process the original again to write it right. A damaged row stays as saved, since no saved row is rewritten (Story 10.20's rule); it is found for reuse and erasure (Story 23.4's entry).
7. **Story 23.4: a title word after a hyphen inside a name** (« J.-M. Vaupré ») is still taken off the key, which is saved « J.-Vaupré » (QA's `p0_table_baa750d.json`). Nothing is in clear, and the file is right. Its key stays as on the base: keying it whole would lose the link to the rows already saved, which carry no sign. Whether `delete-mapping "J.-M. Vaupré"` finds the row is not measured; the SM measures it and records the result in the story.
8. **Story 23.4: names that differ only in the title word share one old key.** « Mme-Corvaline » and « Mlle-Corvaline » were both saved « -Corvaline », so reuse or erasure by one of them reaches the old row of the other. The sign rule does not tell them apart: an earlier version stored nothing more.

---

## Open Questions for Lionel

1. **The doubled line break in the desktop single document's spreadsheet output.** When a spreadsheet cell holds a Windows line break (`\r\n`), the file the desktop app writes for that spreadsheet holds `\r\r\n` there. Some editors then show an empty line inside the cell's text. Nothing is left in clear, and only spreadsheets reach it, which version 3.0 removes (Epic 22). It is an old fault, outside both P0s, and mapping positions does not change it. Seen in QA's written bytes for `codex_csv_crlf_exact`, `xlsx_crlf_openpyxl` and `csv_python_writer_no_newline` (`f1_results.json`).
   - **(a)** a known limitation in `docs/BACKLOG.md` until 3.0 removes spreadsheet input;
   - **(b)** fixed in Story 23.1, which then also changes how that output is written.

   **PM recommends (a):** it leaves nothing in clear, it is display only, it goes with spreadsheet input in 3.0, and it keeps the release-blocker story to its one guarantee.

No other question goes to Lionel. The points with a conventional answer are taken in the Scope Rule (the PM, 2026-12-20). Proposals 1 to 4 go to him word for word: Proposal 2's French and English one at a time, with where it appears and an example; Proposals 1, 3 and 4 in English.

**Stories 23.4 and 23.5 (the PM, 2026-12-30): no question goes to Lionel.** Proposals 5 and 6 (English, CHANGELOG) go to him at STOP B; no French text is expected, and any new French text goes to him word for word, one at a time. The points with a conventional answer, none of them for Lionel:
- **The damaged rows are found by the sign rule** Lionel chose for Story 10.20 (2026-10-22, "A: Only with a sign (Rec.)"): an old key is found only when it carries a sign that no correct name has. Here the sign is an apostrophe or a hyphen that starts a word or follows another one (the orchestrator, 2026-12-31: widened from "a word that starts with an apostrophe or a hyphen" for « Awa Vaupré-'Bavéla » and « J.--C. Vaupré », measured by Story 23.4's SM). Every damaged key among the 42 forms Story 23.4 changes has one (« J.-Vaupré » has none: Known Limitations, 7; a cut right after another character, « .'Bavéla » for « Dr.M'Bavéla », has none either and is not found: Story 23.4's Known limitation 7).
- **« J.-M. Vaupré » stays as today** (Known Limitations, 7): nothing is in clear, and keying it whole would cut it off from the rows already saved, which carry no sign.
- **Detection keeps today's pattern,** so the detected names do not change and no accuracy run is needed.
- **The batch is not changed:** by reading, it already ties each signal to its run (Story 23.5's entry; measured by its SM, `b_stale`).
- **KL-004 stays out of Story 23.5,** as recorded: it is at the write, and the orchestrator's decision covers the analysis only.

---

## Order

- Story 23.1 first, then Story 23.2 (the orchestrator's brief, 2026-12-20).
- **Story 23.1 touches** `gui/widgets/entity_editor.py`, possibly `gui/screens/validation.py`, and `CHANGELOG.md`.
- **Story 23.2 touches** `utils/file_handler.py`, `core/document_processor.py`, `gui/workers/batch_worker.py`, `gui/screens/results.py`, the code that hands the results screen its database path (possibly `gui/screens/validation.py`), the `.ts`/`.qm` files and `CHANGELOG.md`.
- **Files shared by the two stories:** possibly `gui/screens/validation.py`, and `CHANGELOG.md` `[Unreleased]`. Story 23.2 starts from main after Story 23.1's merge.
- **Story 23.3** comes after Story 23.2 (the orchestrator, 2026-12-20). It reuses Story 23.2's check, so it starts from main after Story 23.2's merge.
- **Stories 23.4 and 23.5** come after Story 23.3 (the orchestrator, 2026-12-30): Story 23.4 first, the P0, then Story 23.5.
  - **Story 23.4 touches** `utils/french_patterns.py`, `core/mapping_key.py`, `core/document_processor.py`, `pseudonym/assignment_engine.py`, `validation/workflow.py`, possibly `validation/models.py`, `core/legacy_names.py`, `data/repositories/mapping_repository.py` and `pseudonym/library_manager.py`, also `core/custom_pseudonym.py` (the orchestrator, 2026-12-31: the SM showed the saved-real-name check needs it), and `CHANGELOG.md`.
  - **Story 23.5 touches** `gui/screens/processing.py` only (its SM, 2026-12-31: `gui/workers/detection_worker.py` and `gui/screens/home.py` need no change), and `CHANGELOG.md`.
  - **Files shared by the two stories:** `CHANGELOG.md` `[Unreleased]` only. Each starts from main after the merge before it.

---

## Release

The epic's stories land on main with their CHANGELOG `[Unreleased]` entries, and v2.4.0 ships after them and after Lionel's hand checks: this epic's (Stories 23.1 to 23.5), and Story 22.1's, which is still open. No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] Story 23.1: every file where no name is added by hand, and the 11 control cases, give the same rows and written bytes as on the base.
- [ ] Story 23.1: detection, the review's text, pseudonyms and the database unchanged.
- [ ] Story 23.2: every output that is not the database or one of its side files gives the same files, rows, pseudonyms, counts, audit rows and messages as on the base; Story 21.1's refusals unchanged.
- [ ] Story 23.2: a refused output leaves the database intact (apart from one failure audit row where one is written), with no review and no mapping row saved.
- [ ] Both: the only new texts are the approved Proposals; no count in them.
- [ ] Story 23.4: detection unchanged (the same spans for QA's 52 sentences at least); every name with no title word followed directly by an apostrophe or a hyphen keeps its key, review list, written text and saved first and last name; Story 10.20's old rows found as on the base.
- [ ] Story 23.5: every analysis that is not cancelled or replaced gives the same screens, results and files as on the base; the batch unchanged.
- [ ] Stories 23.4 and 23.5: no new text apart from their CHANGELOG entries (Proposals 5 and 6).

**Note (PO, 2026-12-30, at the close):** these points of this epic no longer hold as written; the text is kept as the PM wrote it, apart from the Definition of Done's Story 23.2 and Story 23.3 lines. The stories' Decisions Recorded hold each.
- **Story 23.1's batch path.** The epic put the fix in `entity_editor.py`, with `validation.py` only if needed. QA's REQ-231-01 (gate FAIL on `22bd10b`) found that in the desktop batch with « Valider les entités par document », a `.txt` or `.md` starting with a BOM still wrote a name added by hand one character early: the batch hands the review its text through a Qt signal, and a `str` argument of a Qt signal drops one leading U+FEFF (`gui/workers/signals.py`, the same in v2.3.2). The orchestrator had it fixed in the story, the signal carrying the text as an object, and amended its AC3 to allow `signals.py` (2026-12-20).
- **The batch place pseudonym.** With the BOM kept, the batch's place draw reads the same word before the place as the single document does, so in the batch with review a file starting with a BOM can get another place pseudonym, even with no name added by hand (Codex review 1's P2). The orchestrator ruled the new draw the correct one under Story 13.1's rule and amended the story's guarantee to name this one correction (2026-12-20); the CHANGELOG entry Lionel approved says so. So, in the batch with review, for a file starting with a BOM, the review's text now keeps the BOM and the place pseudonym can change: the Scope Rule's « Detection, the review's text, the pseudonyms and the files written do not change », Story 23.1's « Not changed » and Compatibility (the review's text, pseudonyms, every written file with no name added by hand) and the first two Compatibility Requirements hold apart from that. No product change followed the P2, only a test (BR-place), so there was no second Codex review.
- **Open Question 1** was settled by the orchestrator (2026-12-20), not by Lionel: the doubled line break stays a known limitation until 3.0 removes spreadsheet input, the same treatment as TD-015 (Known Limitations, 5; `docs/BACKLOG.md` TD-016). Lionel was told and can overrule it.
- **Proposal 1 needed no approval.** The epic sends every text to Lionel; the orchestrator ruled that Proposal 1, English only, needs none, since Lionel validates only French product texts (2026-12-20). Lionel kept « would destroy it » for both texts and approved Proposal 2's French (2026-12-21). Story 23.2's CHANGELOG entry adds a clause for the `-wal` case, where the command reported success.
- **Story 23.2's reviews.** QA's review, PASS on `3caffa9`, found REL-232-01: five Windows spellings of a side file (a trailing dot or space, `\\?\`, `\\localhost\C$`, `::$DATA`) passed the check and lost the database. It was fixed in the story (Lionel, 2026-12-27: "yes fix"), and QA's re-check gave PASS on `8c6ff8c`. Codex review 1, of `7186ccd`, found a P1: on Linux and macOS, a symbolic link to a side file not there yet. It was fixed (Lionel, 2026-12-27: "yes fix"). Codex review 2, of `068ea5f`, found a P1: the side files were named after `--db` as given, so a database given with a trailing dot or space left its real `-wal` open to `-o`. It was fixed. Its P3 became Known Limitations, 4 (Lionel, 2026-12-27: "Yes"). There was no third Codex review: QA checked the last fix instead, PASS on `31391d7` (Lionel, 2026-12-27). The refusal has exceptions the story records: a side file in other letter case on macOS, a hard link on a file system without file numbers, another mapping database than the one in use, the side file of a `--db` that is itself a symbolic link (Story 23.2's Known limitations 4, 6, 8 and 9; Story 23.3's 1 and 4).
- **Story 23.3: four writers, not two.** The orchestrator's entry of 2026-12-20 named two writers. Story 23.3's SM measured two more on `ccf0678`, the batch report and `export` onto a database named `.json` or `.csv`, and the story covers all four (lines 10 and 245 to 247, the PO's `f0705b9`).
- **Story 23.3's stale path.** After a failed opening of another database, « Base de correspondances » keeps showing the first database's names with « Exporter les entités » enabled, while its database path names the other one. The export checks both databases (the SM, 2026-12-28). DE-stale-other tests the second (QA's TEST-233-01; the orchestrator, 2026-12-29).
- **Story 23.3's texts.** Line 249 asks for each refusal in its own words, as new texts to Lionel. The orchestrator decided on 2026-12-28 that Story 23.2's Texts 1 and 2 are reused word for word, « the document » being close enough, so there is no new text; Lionel has been told and can overrule it. Line 249 stays as written (Story 23.3, Findings 2).

Known Limitations 4 and 5 are added (Known Limitations, above).

## Risk Mitigation

- **Primary risks:**
  - **Story 23.1:** a mapping that covers the three measured differences but not a fourth one Qt has, so a manual addition is still off for some file;
  - **Story 23.1:** a mapping applied in one direction only, so the highlights are right but the added name is not, or the reverse;
  - **Story 23.1:** a change to a control case's written bytes;
  - **Story 23.2:** a link, letter case or `..` that the comparison misses on Windows;
  - **Story 23.2:** a false refusal of an ordinary output;
  - **Story 23.2:** « Enregistrer sous » without the database path, so the check there compares nothing.
  - **Story 23.4:** the pattern changed in place, so detection or Story 10.20's replay reads the new one: detection changes, or old rows are lost (`legacy_names.py` raises if the pattern's shape changes);
  - **Story 23.4:** a damaged row found by a lookup for another person, through an old key with no sign;
  - **Story 23.4:** a control's key changed, so a saved name is no longer reused;
  - **Story 23.5:** one signal of the cancelled analysis left unguarded (its error, its progress, the model download's end or its failure).
- **Mitigation:**
  - the test that compares Qt's document with the Python text in both directions on every test file;
  - QA's 8 failing cases and 2 probes as tests that fail first, and the 11 controls byte for byte;
  - links and case measured on Windows CI;
  - the core check tested alone with ordinary outputs;
  - Save-as tested with the database, a link to it and its `-wal`;
  - Story 23.4: the old pattern kept for detection and the replays, detection's spans compared on the base and after, the sign rule, the controls and Story 10.20's tests;
  - Story 23.5: a test for each signal and each of QA's orders.
- **Rollback plan:** revert the story's merge commit. Nothing is stored differently, apart from Story 23.4's new rows, which hold the whole name (« M'Doubrané »): after a revert of Story 23.4, a later document would not reuse them.

## Definition of Done

- [x] Story 23.1 merged: a name added by hand is the one written for a BOM, `\r\n` in a cell and characters outside the BMP; highlights, clicks, the right-click menu, tooltips and navigation on their names; the 11 controls unchanged; CHANGELOG `[Unreleased]` approved by Lionel. Merged 2026-12-21 as PR #158, squash `20dc6cd` (its tree equal to the branch head `2fa5cad`'s). The position map in `gui/widgets/entity_editor.py`, and for the batch with review the text handed over as an object in `gui/workers/signals.py` (QA's REQ-231-01; the orchestrator, 2026-12-20); the 11 controls unchanged; one correction to files written with no name added by hand, the batch's place pseudonym for a BOM file (the note under Compatibility Requirements). The CHANGELOG entry under `### Fixed`, approved by Lionel on 2026-12-20 ("yes")
- [x] Story 23.2 merged: an output that is the database, a link to it or one of its side files refused on `process`, `batch`, the desktop batch and « Enregistrer sous », with Proposal 1 (English only, needing no approval: the orchestrator, 2026-12-20) and Proposal 2 as Lionel approved it (its French, 2026-12-21: "yes"; the words « would destroy it » kept, 2026-12-21); the database intact; CHANGELOG `[Unreleased]` approved by Lionel. Merged 2026-12-28 as PR #159, squash `ccf0678` (its tree equal to the branch head `468d9cd`'s). Also refused: the Windows spellings of a side file (REL-232-01), a symbolic link to a side file not there yet, a side file of a `--db` given with a trailing dot or space (Codex reviews 1 and 2); Known Limitations, 4 added. The CHANGELOG entry under `### Fixed`, with a clause for the `-wal` case, approved by Lionel on 2026-12-27 ("yes")
- [x] Story 23.3 merged (its entry under Stories), with Story 23.2's Texts 1 and 2 reused word for word and no new text (the orchestrator, 2026-12-28; Lionel has been told and can overrule it). Merged 2026-12-30 as PR #160, squash `baa750d` (its tree equal to the branch head `fbfdc3d`'s). Four writers refuse the database, a link to it and its side files before writing: `list-mappings --export` and `export` before the passphrase is asked, « Exporter les entités » (against the database shown and the one last opened) and « Exporter le rapport ». The CHANGELOG entry under `### Fixed`, approved by Lionel on 2026-12-30 ("yes")
- [ ] Story 23.4 merged (its entry under Stories): a surname that starts with a title word followed by an apostrophe or a hyphen is replaced whole, on the command line, in the desktop single document and in the batch with review; the review list and the file agree; the rows saved in the damaged form found for reuse and erasure; detection unchanged; CHANGELOG `[Unreleased]` approved by Lionel
- [ ] Story 23.5 merged (its entry under Stories): after « Annuler », or when another document is opened, the earlier analysis no longer reaches the screen, the review or the write (it still runs to its end: the orchestrator, 2026-12-31, dropped "changes nothing"); only the document the header names reaches « Continuer », the review and the write; the batch unchanged; CHANGELOG `[Unreleased]` approved by Lionel
- [ ] Open Question 1 answered by Lionel and done as he chose. (Left open with the epic, PO, 2026-12-30.) Settled by the orchestrator, not by Lionel (2026-12-20): not fixed in Story 23.1, a known limitation until 3.0 removes spreadsheet input (Story 23.1, Known limitation 1; Known Limitations, 5); Lionel was told and can overrule it. recorded as `docs/BACKLOG.md` TD-016 (the orchestrator, 2026-12-30)
- [ ] Each story: tests first, QA, read-only Codex review under the stopping rule (at most two), full CI green, no accuracy run (left open with the epic, PO, 2026-12-30; met so far by Stories 23.1 to 23.3. Story 23.1: tests first `0f9cf91`, `8cf7ca7`; draft PR #158; QA gate FAIL at `daf82b2` (a review of `22bd10b`), PASS at `cf2e093` (`935e5af`); Codex, one review of `cf2e093`, its P2 handled by a test only; main's CI on `20dc6cd`, Test Matrix run 50752216649, green; `performance.yaml` dispatch 50693872175 on `2fa5cad` success, no push run on `main` (`core/` unchanged). Story 23.2: tests first `56e29d7`, `a21798a`, `e94c9fb`, `1e648a6`; draft PR #159; QA gate PASS at `8646cec` (`3caffa9`), `7186ccd` (`8c6ff8c`) and `2af90c1` (`31391d7`); Codex, two reviews, each P1 fixed, no third review (Lionel, 2026-12-27); main's CI on `ccf0678`, Test Matrix run 52237088974, green; Performance & Stability push run 52237089135 and dispatch 52177767852 on `468d9cd` success. Story 23.3: tests first `10e6020`; draft PR #160; QA gate PASS at `8847b64` (`2de201e`); Codex, one review of `8ccba07`, APPROVE; main's CI on `baa750d`, Test Matrix run 52841522596, green; `performance.yaml` dispatch 52729452595 on `fbfdc3d` success, no push run on `main` (`core/` unchanged). No accuracy run: no detection code changed)
- [ ] Before the release: Lionel's hand check of both stories passes (five stories now: Acceptance 6 holds Stories 23.1, 23.2, 23.4 and 23.5; Story 23.3's steps are in its « Lionel's hand check (AC6, before the release) »)

---

## Story Manager Handoff

"Please write Story 23.1, then Story 23.2, for this epic. They are v2.4.0 release blockers found by the Codex release review of `655e3c0` and reproduced by QA (`rgpd-analysis\r240\verify\`). Key considerations:

- Proposals 1 to 4 go to Lionel word for word through the orchestrator. Proposal 2's French goes one at a time, with where it appears, an example and its English. Do not change an approved word.
- Open Question 1 (the doubled line break in the desktop spreadsheet output) goes to Lionel first. Write (b) into Story 23.1 only if he chooses it.
- **Story 23.1:**
  - one mapping in the editor, used in both directions everywhere the editor exchanges a position with the review (the lines listed above);
  - re-measure QA's 21 cases with your own probe through the real `ValidationScreen`, `EntityEditor` and `FinalizationWorker`;
  - add the test that compares Qt's document with the Python text, so an unlisted difference fails.
- **Story 23.2:**
  - one shared check: `samefile` when both paths exist, otherwise the resolved, case-normalised paths; the database and its `-wal`, `-shm`, `-journal`;
  - call it with Story 21.1's checks and in « Enregistrer sous » before the copy;
  - get the database path to the results screen;
  - measure links and letter case on Windows CI.
- No change to detection, the review rules, pseudonyms, the database schema, the accuracy figures, or any file written for an input that worked before.
- Use invented names only, and run the blind check on your final test strings.
- Tests first, xfail strict with `raises=AssertionError`, PRE guards; QA; Codex under the stopping rule, at most two reviews per story; CHANGELOG to Lionel at STOP B; Lionel's hand check before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave no name added by hand written anywhere but where the user selected it, and no output path able to destroy the mapping database."

**Handoff for Stories 23.4 and 23.5 (the PM, 2026-12-30):**

"Please write Story 23.4, then Story 23.5, for this epic. They are v2.4.0 release blockers found by Codex release review 2 of `baa750d` (`rgpd-analysis\r240\codex\review2_final.txt`) and reproduced by QA (`rgpd-analysis\r240\verify2\`). Key considerations:

- **Story 23.4:**
  - one recognition of a title, shared by the key, the replacement prefix, both review previews and `name_words`;
  - today's pattern kept, unchanged, for detection and for Story 10.20's replays;
  - the damaged rows found through `former_keys`: today's key itself replayed through the old pattern (`_former` skips it today), then the new sign (a word starting with an apostrophe or a hyphen; widened by the orchestrator, 2026-12-31, to an apostrophe or a hyphen that starts a word or follows another one: lines 309 and 491); the saved last name reused too;
  - detection's spans compared on the base and after; re-measure QA's forms on the command line, the desktop single document and the batch with review.
- **Story 23.5:**
  - every signal of the analysis (progress, result, error, the model download's end) tied to the document opened, and the result cleared at « Annuler » and at each new document (the download's failure and the refused passphrase added by the orchestrator, 2026-12-31: Story 23.5's entry, "What changes");
  - re-measure QA's four orders, a long A with no stand-in, a late error, the end of a model download and an open from the File menu; confirm the batch reading.
- Proposals 5 and 6 go to Lionel at STOP B. No French text is expected; any new French text goes to him word for word, one at a time.
- Use QA's invented names only, and run the blind check on your final test strings.
- Tests first, xfail strict with `raises=AssertionError`, PRE guards; QA; Codex under the stopping rule, at most two reviews per story; Lionel's hand check before the release.

The two stories should leave no part of a name written in clear because it looks like a title, and no cancelled analysis able to reach the review or the write."
