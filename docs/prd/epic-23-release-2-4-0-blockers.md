# Epic 23: v2.4.0 Release Blockers - Brownfield Enhancement

**Epic Goal:** Two faults block the v2.4.0 release. Both already existed in v2.3.2, and ordinary user steps reach both. **At the close (PO, 2026-12-30):** Stories 23.1, 23.2 and 23.3 are Done on main (`20dc6cd`, `ccf0678`, `baa750d`). A name added by hand in the desktop review is the one written, in a single document and in the batch with review; the output, and the four exports measured destroying the database, can no longer be the mapping database, a link to it or one of its side files (Story 23.2's Known limitations 4, 6, 8 and 9 are the exceptions, and Story 23.3's 1 and 4 carry them over). The plan changed in places (the PO's note under Compatibility Requirements), among them one correction to files written with no name added by hand: in the batch with review, a file starting with a BOM can now get another place pseudonym, chosen to fit the word before the place. Two known limitations are added (Known Limitations, 4 and 5). **The epic stays open:** Codex release review 2 (2026-12-30, main `baa750d`) found two older faults; being measured before any new story. Lionel's hand checks of the three stories come before the release; no tag and no PyPI release without Lionel's explicit go.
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

Two stories, in this order, then Story 23.3 (added by the orchestrator, 2026-12-20; its entry under Stories).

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
2. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only the files of each story's Scope (another only if the SM shows why). No change under `nlp/`, `pseudonym/`, `validation/`, `data/`; no accuracy run.
3. Full CI green; `performance.yaml` if `core/**` is touched; QA review.
4. **Codex reviews the final head read-only, under the stopping rule** (below), after QA's PASS.
5. Each story's CHANGELOG `[Unreleased]` entry (Proposals 3 and 4, as the SM shortens them) approved by Lionel at STOP B.
6. **Before the release, Lionel's hand check,** in steps the SM writes:
   - **Story 23.1:** in the desktop app, open a `.csv` starting with a UTF-8 BOM, with a name the app misses. Select the name, add it as « Personne », finish, and save. The saved file shows the pseudonym and no letter of the name. Then do the same with a `.txt` holding an emoji before the name;
   - **Story 23.2:**
     - `gdpr-pseudo process lettre.txt --db test.db -o test.db` shows Proposal 1, and `gdpr-pseudo list-mappings --db test.db` still lists the earlier names;
     - in the desktop app, « Enregistrer sous » on the database shows Proposal 2, and the « Base de correspondances » screen still opens it.

**Codex stopping rule (the SM copies it into each story before the first review, as in Stories 15.1 to 22.1):**

1. **One** read-only `codex exec` review of the final head, after QA's PASS. Codex never writes code.
2. A **P0 or P1** finding gets one fix only if:
   - it shows one of these:
     - **Story 23.1:** a manual addition, highlight, click or tooltip still off its name on a file a user can open;
     - **Story 23.1:** a control case whose row or written bytes differ from the base;
     - **Story 23.2:** an output that is the database, a link to it or one of its side files still written on a path a user can reach;
     - **Story 23.2:** an output that is not the database refused, or Story 21.1's messages changed;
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

---

## Known Limitations (kept)

1. **Story 23.2: a database created for the refused run stays.** When the database does not exist yet and `-o` names the same path (`--db new.db -o new.db`), the command line creates the empty database (`ensure_database`, `process.py:169`) before the check refuses the output. The new database holds only the failure audit row. Nothing is lost.
2. **Story 23.2: the input document is not checked.** An output equal to the input document, or to any other file that is not the database, is outside this epic. Story 21.1 and today's behaviour are unchanged.
3. **Story 23.1: positions only.** The mapping corrects where the editor acts. It does not change what detection finds (KL-014 stays as recorded).

Added at the close (PO, 2026-12-30), as the stories record them; each story's own Known limitations hold the rest:

4. **A `\\?\` path with a trailing dot or space is refused** (Story 23.2's Known limitation 10; Codex review 2's P3; Lionel, 2026-12-27: "Yes", recorded, not fixed). With the `\\?\` prefix Windows keeps a trailing dot or space, so `\\?\C:\work\mappings.db.` is another, legal file; the check refuses it as the database (or, with `-wal`, `-shm` or `-journal` before the dot, as its side file). Only a refusal, never a loss: the user chooses another name.
5. **The doubled line break** (Open Question 1; Story 23.1's Known limitation 1; the orchestrator, 2026-12-20). In the desktop single document's output for a spreadsheet, a cell's `\r\n` is written as `\r\r\n`. Nothing is left in clear; some editors show an empty line inside the cell. It stays until spreadsheet input is removed in 3.0, the same treatment as TD-015. Recorded as `docs/BACKLOG.md` TD-016.

---

## Open Questions for Lionel

1. **The doubled line break in the desktop single document's spreadsheet output.** When a spreadsheet cell holds a Windows line break (`\r\n`), the file the desktop app writes for that spreadsheet holds `\r\r\n` there. Some editors then show an empty line inside the cell's text. Nothing is left in clear, and only spreadsheets reach it, which version 3.0 removes (Epic 22). It is an old fault, outside both P0s, and mapping positions does not change it. Seen in QA's written bytes for `codex_csv_crlf_exact`, `xlsx_crlf_openpyxl` and `csv_python_writer_no_newline` (`f1_results.json`).
   - **(a)** a known limitation in `docs/BACKLOG.md` until 3.0 removes spreadsheet input;
   - **(b)** fixed in Story 23.1, which then also changes how that output is written.

   **PM recommends (a):** it leaves nothing in clear, it is display only, it goes with spreadsheet input in 3.0, and it keeps the release-blocker story to its one guarantee.

No other question goes to Lionel. The points with a conventional answer are taken in the Scope Rule (the PM, 2026-12-20). Proposals 1 to 4 go to him word for word: Proposal 2's French and English one at a time, with where it appears and an example; Proposals 1, 3 and 4 in English.

---

## Order

- Story 23.1 first, then Story 23.2 (the orchestrator's brief, 2026-12-20).
- **Story 23.1 touches** `gui/widgets/entity_editor.py`, possibly `gui/screens/validation.py`, and `CHANGELOG.md`.
- **Story 23.2 touches** `utils/file_handler.py`, `core/document_processor.py`, `gui/workers/batch_worker.py`, `gui/screens/results.py`, the code that hands the results screen its database path (possibly `gui/screens/validation.py`), the `.ts`/`.qm` files and `CHANGELOG.md`.
- **Files shared by the two stories:** possibly `gui/screens/validation.py`, and `CHANGELOG.md` `[Unreleased]`. Story 23.2 starts from main after Story 23.1's merge.
- **Story 23.3** comes after Story 23.2 (the orchestrator, 2026-12-20). It reuses Story 23.2's check, so it starts from main after Story 23.2's merge.

---

## Release

The epic's stories land on main with their CHANGELOG `[Unreleased]` entries, and v2.4.0 ships after them and after Lionel's hand checks: this epic's, and Story 22.1's, which is still open. No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] Story 23.1: every file where no name is added by hand, and the 11 control cases, give the same rows and written bytes as on the base.
- [ ] Story 23.1: detection, the review's text, pseudonyms and the database unchanged.
- [ ] Story 23.2: every output that is not the database or one of its side files gives the same files, rows, pseudonyms, counts, audit rows and messages as on the base; Story 21.1's refusals unchanged.
- [ ] Story 23.2: a refused output leaves the database intact (apart from one failure audit row where one is written), with no review and no mapping row saved.
- [ ] Both: the only new texts are the approved Proposals; no count in them.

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
- **Mitigation:**
  - the test that compares Qt's document with the Python text in both directions on every test file;
  - QA's 8 failing cases and 2 probes as tests that fail first, and the 11 controls byte for byte;
  - links and case measured on Windows CI;
  - the core check tested alone with ordinary outputs;
  - Save-as tested with the database, a link to it and its `-wal`.
- **Rollback plan:** revert the story's merge commit. Nothing is stored differently.

## Definition of Done

- [x] Story 23.1 merged: a name added by hand is the one written for a BOM, `\r\n` in a cell and characters outside the BMP; highlights, clicks, the right-click menu, tooltips and navigation on their names; the 11 controls unchanged; CHANGELOG `[Unreleased]` approved by Lionel. Merged 2026-12-21 as PR #158, squash `20dc6cd` (its tree equal to the branch head `2fa5cad`'s). The position map in `gui/widgets/entity_editor.py`, and for the batch with review the text handed over as an object in `gui/workers/signals.py` (QA's REQ-231-01; the orchestrator, 2026-12-20); the 11 controls unchanged; one correction to files written with no name added by hand, the batch's place pseudonym for a BOM file (the note under Compatibility Requirements). The CHANGELOG entry under `### Fixed`, approved by Lionel on 2026-12-20 ("yes")
- [x] Story 23.2 merged: an output that is the database, a link to it or one of its side files refused on `process`, `batch`, the desktop batch and « Enregistrer sous », with Proposal 1 (English only, needing no approval: the orchestrator, 2026-12-20) and Proposal 2 as Lionel approved it (its French, 2026-12-21: "yes"; the words « would destroy it » kept, 2026-12-21); the database intact; CHANGELOG `[Unreleased]` approved by Lionel. Merged 2026-12-28 as PR #159, squash `ccf0678` (its tree equal to the branch head `468d9cd`'s). Also refused: the Windows spellings of a side file (REL-232-01), a symbolic link to a side file not there yet, a side file of a `--db` given with a trailing dot or space (Codex reviews 1 and 2); Known Limitations, 4 added. The CHANGELOG entry under `### Fixed`, with a clause for the `-wal` case, approved by Lionel on 2026-12-27 ("yes")
- [x] Story 23.3 merged (its entry under Stories), with Story 23.2's Texts 1 and 2 reused word for word and no new text (the orchestrator, 2026-12-28; Lionel has been told and can overrule it). Merged 2026-12-30 as PR #160, squash `baa750d` (its tree equal to the branch head `fbfdc3d`'s). Four writers refuse the database, a link to it and its side files before writing: `list-mappings --export` and `export` before the passphrase is asked, « Exporter les entités » (against the database shown and the one last opened) and « Exporter le rapport ». The CHANGELOG entry under `### Fixed`, approved by Lionel on 2026-12-30 ("yes")
- [ ] Open Question 1 answered by Lionel and done as he chose. (Left open with the epic, PO, 2026-12-30.) Settled by the orchestrator, not by Lionel (2026-12-20): not fixed in Story 23.1, a known limitation until 3.0 removes spreadsheet input (Story 23.1, Known limitation 1; Known Limitations, 5); Lionel was told and can overrule it. recorded as `docs/BACKLOG.md` TD-016 (the orchestrator, 2026-12-30)
- [ ] Each story: tests first, QA, read-only Codex review under the stopping rule (at most two), full CI green, no accuracy run (left open with the epic, PO, 2026-12-30; met so far by Stories 23.1 to 23.3. Story 23.1: tests first `0f9cf91`, `8cf7ca7`; draft PR #158; QA gate FAIL at `daf82b2` (a review of `22bd10b`), PASS at `cf2e093` (`935e5af`); Codex, one review of `cf2e093`, its P2 handled by a test only; main's CI on `20dc6cd`, Test Matrix run 50752216649, green; `performance.yaml` dispatch 50693872175 on `2fa5cad` success, no push run on `main` (`core/` unchanged). Story 23.2: tests first `56e29d7`, `a21798a`, `e94c9fb`, `1e648a6`; draft PR #159; QA gate PASS at `8646cec` (`3caffa9`), `7186ccd` (`8c6ff8c`) and `2af90c1` (`31391d7`); Codex, two reviews, each P1 fixed, no third review (Lionel, 2026-12-27); main's CI on `ccf0678`, Test Matrix run 52237088974, green; Performance & Stability push run 52237089135 and dispatch 52177767852 on `468d9cd` success. Story 23.3: tests first `10e6020`; draft PR #160; QA gate PASS at `8847b64` (`2de201e`); Codex, one review of `8ccba07`, APPROVE; main's CI on `baa750d`, Test Matrix run 52841522596, green; `performance.yaml` dispatch 52729452595 on `fbfdc3d` success, no push run on `main` (`core/` unchanged). No accuracy run: no detection code changed)
- [ ] Before the release: Lionel's hand check of both stories passes (three stories now: Acceptance 6 holds Stories 23.1 and 23.2; Story 23.3's steps are in its « Lionel's hand check (AC6, before the release) »)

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
