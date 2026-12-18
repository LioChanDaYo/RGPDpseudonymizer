# Epic 22: Spreadsheets Withdrawn - Brownfield Enhancement

**Epic Goal:** Spreadsheet input (`.xlsx` and `.csv`) is withdrawn from the app. The PM's KL-014 measurement shows that the real detector leaves many names in clear in spreadsheet cells: out of 220 invented full names, a name alone in a cell was left at least partly in clear 100 times, « NOM Prénom » 126 times, a name in capitals 173 times. The README sells Excel/CSV « for HR/compliance use cases », and those files are columns of names. Lionel decided on 2026-12-16 to warn now and remove in version 3.0. Story 22.1, for the next release, tells users plainly, in the docs, on the command line and in the desktop app, that spreadsheet support is being withdrawn, that it can leave names in clear and that every output must be checked by hand. It also refuses a `.csv` whose columns the app cannot tell apart, which today is cut into the wrong cells and rewritten. Story 22.2, for version 3.0 and only with Lionel's go for 3.0, removes spreadsheet input from the command line and the desktop app, with a clear error, an upgrade note and the `excel` extra gone. The CSV exports of mappings and of the audit log stay. Story 22.1 is Done on main (`fa82bab`): the warning on the command line, on the two desktop screens and in the docs' twenty places; a `.csv` whose guessed separator would cut names into the wrong cells refused before the review on every path (Known Limitations 6 to 10 are the exceptions); and, in the desktop batch with per-document review, every spreadsheet refused before its review (Q1, option (a): the orchestrator, 2026-12-16; its text approved by Lionel, 2026-12-17: "yes"). The plan changed in five places (the PO's note under Compatibility Requirements), and Known Limitations 6 to 10 are added. Lionel's hand check of Story 22.1 stays open, before the next release. Story 22.2 waits for Lionel's go on version 3.0 (PO, 2026-12-18).

**Target Release:** Story 22.1: the next release (none is planned). Story 22.2: version 3.0, gated on Lionel's go for 3.0. No tag and no PyPI release without Lionel's explicit go.
**Predecessor:** Epic 21 (Story 21.1, Done on main `82d7647`). Epics 12 to 21 also target the next release.
**Successor:** none planned. Epic 8 (v2.4) is unchanged. Epic 9 (v3.0, detection) is unchanged; Story 22.2 is a second part of 3.0 and does not depend on it.

**Why a new epic (PM, 2026-12-16):** KL-014 was found by Story 21.1's SM probe (a full name alone in a `.csv` cell missed and written in clear). Lionel asked the PM to measure it first (2026-12-15, "yes, measure it first"). The measurement is in `C:\Users\devea\Documents\GitHub\rgpd-analysis\kl014\`. Lionel then chose withdrawal over a column-marking feature epic (2026-12-16). KL-014 and TD-015 are recorded in `docs/BACKLOG.md` on the open docs branch `docs/epic-21-close` (`73b3413`), not yet on main.

---

## Scope Rule

Two stories.

**Story 22.1 (next release): the warning, and the damaged `.csv` refused.**
- The warning, in one sentence approved by Lionel and used word for word everywhere (Proposal 1):
  - `README.md` and `README.fr.md`; `docs/faq.md` and `docs/faq.fr.md`; the user guides that present Excel/CSV: `docs/CLI-REFERENCE(.fr).md`, `docs/gui-guide(.fr).md`, `docs/installation(.fr).md`, `docs/tutorial(.fr).md`;
  - the command line, as a warning line when `process` or `batch` handles a `.csv` or an `.xlsx`;
  - the desktop app, on the screens where a spreadsheet is processed: the single document's processing screen and the batch screen.
- **The refusal.** A `.csv` whose guessed separator is not a comma, a semicolon, a tab or a vertical bar, and that the reader then splits into more than one column, stops before the review with a clear message (Proposals 2 and 3). The rule comes from the PM's measurement (below): it catches every case measured whose output file is damaged and refuses none of the files read right.
- **Recorded, not changed:** TD-015 (the command-line review of a spreadsheet shows the top of the file as a name's context) stays open until 3.0; the plain-text side of KL-014 (one name per line in a `.txt`: 61 wholly and 54 partly in clear out of 220) stays open as a known limitation.
- **One open question for Lionel** (Q1, below): the desktop batch with « Valider les entités par document » writes a spreadsheet as plain text under its spreadsheet name.

**Story 22.2 (version 3.0): removal.**
- Spreadsheet input goes: `.csv` and `.xlsx` in the command line and the desktop app, the `excel` extra, the tabular reader and writer, the user docs on spreadsheets.
- The outputs stay: `list-mappings --export`, `export` (JSON and CSV) and the desktop CSV export of mappings. They write CSV; they do not read spreadsheets.
- A clear error when a spreadsheet is given; the 3.0 CHANGELOG and README say what changed and why.

Out of scope for both: detection, the review, pseudonyms, the database schema, the files written for every other format, and the accuracy figures.

Decisions, by content:

- **Lionel, 2026-12-16.** The question asked: "Should spreadsheets go out of scope this way: a warning in the next release, then removal in version 3.0? (context: KL-014 measurement — name alone in a cell 100/220 at least partly in clear, « NOM Prénom » 126/220, all caps 173/220; README sells Excel/CSV for HR/compliance lists; alternative was a column-marking feature epic; warning release also refuses or fixes the one-column headerless .csv that gets damaged)". His answer: "yes, warning now and removal in 3.0". (Orchestrator's decision log, word for word.) Not chosen: a feature epic that lets the user mark a column as names.
- **Lionel, 2026-12-15.** "yes, measure it first": the PM measured before any fix was chosen (KL-014).
- **Lionel's rule that an old bug is never deferred because it is old.** The damaged `.csv` and the desktop batch case of Q1 both predate Epic 22.
- **The PM, 2026-12-16, on points that did not go to Lionel:**
  - refuse rather than repair the damaged `.csv` (the orchestrator's brief: the smaller change);
  - the refusal rule by what the separator guess returns, not by "one column without a header row", which the measurement shows is the wrong line (below);
  - a `.csv` with semicolons, tabs or vertical bars stays accepted: its cells are kept and it is written back with commas, as `write_csv` was designed (`utils/tabular_writer.py:139`); no change;
  - one French sentence for every warning, docs and desktop, so Lionel approves one text instead of eight;
  - no figure in the warning: KL-014's names were all invented and outside the app's lists, and how often real names fall outside them is not measured. The figures go in the 3.0 upgrade note (Proposal 8), with that limit.

---

## Existing System Context

PM checked on `82d7647`, 2026-12-16.

**The probe.**
- A copy of the package, `git archive 82d7647 gdpr_pseudonymizer pyproject.toml`, in `C:\Users\devea\Documents\GitHub\rgpd-analysis\r221\pm\base\`. Every log line `pkg=` shows the copy was the package imported.
- The probe `r221\pm\dev\delim.py`, run by `dev\run.bat` (which calls `r171\dev\env.bat`), with the guard after every run (`dev\bat.sh`, `dev\guard.sh`, copied from `r211\dev\`; `logs\guard.log`: five runs, `yaml=ok diff_vs_baseline=none`).
- Invented names only: KL-014's `data\names.tsv`, blind-checked there (`kept_after_blind_check=220`).
- Four modes, one log each in `r221\pm\logs\`:
  - `delim_trip.log`: 39 `.csv` files through the real reader and writers, no detection (`read_csv_structured`, then `write_csv`, the default `.csv` output, and `write_tabular_as_text`, the `-o x.txt` output; and `file_handler.read_csv`, the desktop's read). Cells compared with each file's true cells.
  - `delim_e2e.log`: five of them through `DocumentProcessor.process_document` with the real detector, `skip_validation=True` (the path of `batch --workers 2` and of the desktop batch without review).
  - `delim_desk.log`: the desktop batch's three calls with review, rebuilt (`read_file`, detection, `finalize_document`).
  - `delim_worker.log`: the real desktop `BatchWorker`, per-document review on, Qt offscreen, every detected name accepted.

**Where a spreadsheet goes today.**

| Path | Read | Written |
|---|---|---|
| `gdpr-pseudo process`, `batch` (both modes), desktop batch without review | `process_document` routes `.xlsx` and `.csv` to `_process_document_tabular` (`core/document_processor.py:2293-2298`); `read_excel_structured`, `read_csv_structured` (`utils/tabular_reader.py`) | `write_excel`, `write_csv` (always commas, `tabular_writer.py:139`) or `write_tabular_as_text` for `-o x.txt` |
| desktop single document | `detect_entities` reads with `file_handler.read_file`: cells joined by tabs, rows on lines (`utils/file_handler.py:225`, `:304`) | a temporary text file; « Enregistrer » proposes `<stem>_pseudonymise.txt` (`gui/screens/results.py:270-285`) |
| desktop batch with « Valider les entités par document » | `read_file` (`gui/workers/batch_worker.py:423`) | `finalize_document` writes that text to `<stem>_pseudonymized<same suffix>` (`:315-320`, `:479`): see Q1 |

**The separator guess.** Both CSV readers guess the separator with `csv.Sniffer` on the first 8 KB, falling back to a comma when it gives up: `tabular_reader.py:196-202` (sniff at `:199`) and `file_handler.py:337-343` (sniff at `:340`). The same lines in each.

**What the measurement found** (`delim_trip.log`; « same » means the cells read equal the file's true cells):

| File | Guessed separator | Cells | Default `.csv` output | Desktop read |
|---|---|---|---|---|
| one column of full names, a header row, Windows line ends (`\r\n`) | `'\r'` | same | identical bytes | same |
| the same with Unix line ends (`\n`) | space | « Fenadic Charaquet » → « Fenadic », « Charaquet » | `Fenadic,Charaquet,` | split by a tab |
| one column, header « Nom complet » (two words) | space | the header and every name split | rewritten | split |
| one column of full names, no header row (220, 3 or 1 rows; `\r\n` or `\n`) | space | split | `Fenadic,Charaquet,` | split |
| one column « NOM Prénom », no header row | space | split | rewritten | split |
| one column of hyphenated first names and a surname, no header row | space | « Fenadic-Vorirand Charaquet » split at the space | rewritten | split |
| one column of 1 or 3 first names (with or without a header « Prénom ») | the letter `'n'` | « Fenadic » → « Fe », « adic »; « Prénom » → « Pré », « om » | rewritten | split |
| one column of e-mail addresses (`prenom.nom@exemple.fr`), no header row | `'.'` | split at each dot | `fenadic,charaquet@exemple,fr` | split |
| one column of first names (220 or 10 rows), of surnames in capitals, of names with a header and `\r\n`, of e-mails with a header | `'\r'`, or no guess (comma) | same | identical bytes, or line ends rewritten `\r\n` | same |
| two to five columns separated by commas (with a header or not, 3 to 1,500 rows, quoted commas, times « 10:30 », dates « 2026/03/01 », an empty first column) | `','` | same | identical bytes | same |
| two to five columns separated by semicolons, tabs or vertical bars (with or without a header row, with decimal commas after a header, with spaces in every cell) | `';'`, `'\t'`, `'|'` | same | **rewritten with commas**, cells kept | same |
| two columns separated by semicolons, decimal commas « 100,50 », **no header row** | `','` | « Fenadic Charaquet;100 », « 50 » | identical bytes (the misread cancels out) | split at the comma |

- **Through the real detector** (`delim_e2e.log`): the one-column file without a header row comes out as `Fenadic,Villeurbanne,` and `Fidel Valente,Pelateau,`: each half of a name was treated as a name of its own, some halves got a place pseudonym, and « Fenadic » and « Pelateau » were left in clear. The e-mail file came out as `fenadic,charaquet@exemple,Perpignan`. The comma and semicolon controls kept two cells per row.
- **The refusal rule, tried on all 39 files** (`delim_trip.log`, column « refused by rule »): « the guessed separator is not `,` `;` tab `|`, and the reader finds more than one column » refuses 12 files, all damaged, and accepts 27: 26 read right, and the semicolon file with decimal commas and no header row (Known limitation 5). The one-column files read right (`'\r'` or no guess) give one column, so the rule keeps them.
- **"One column without a header row" is the wrong line:** a header row with Unix line ends, a two-word header, a header « Prénom » with three names, and a one-column file with a header and three names (`'\r'`, accepted, read right) show the header does not decide it.
- **Outside the rule, kept as they are:**
  - semicolons, tabs and vertical bars are written back as commas, cells kept: `write_csv`'s design (« Uses comma as delimiter », `tabular_writer.py:114`); line ends are written `\r\n`;
  - the semicolon file with decimal commas and no header row: the default `.csv` output is byte for byte the input apart from replaced names; only `-o x.txt` and the desktop read split the amount. A Known limitation (5).
- No other separator guess was seen. `csv.Sniffer` can return any character that occurs the same number of times on each line; the rule covers them all.

**The desktop batch with « Valider les entités par document »** (Q1): `delim_worker.log`, the real `BatchWorker` on `liste.xlsx` and a semicolon `liste.csv` of the same six rows, both reviewed:
- `liste_pseudonymized.xlsx`: 151 bytes of text, `Nom\tNote\r\nFenadic Charaquet\tcontrat…`, not a workbook: `openpyxl.load_workbook` fails with `BadZipFile`, so Excel cannot open it;
- `liste_pseudonymized.csv`: the same tab-separated text;
- the same in `delim_desk.log` (the three calls rebuilt);
- the checkbox is on the batch screen, off by default and remembered once ticked (`gui/screens/batch.py:283-286`, `:598`, key `batch_validate_per_document`; the Settings key `batch_validation_mode` is another setting).

**Warning patterns that exist** (reused, no new pattern):
- command line: `format_warning_message`, the yellow « ! … » line (`cli/formatters.py:237-243`); the command line's runtime lines are English only (`cli.po` holds help texts), and the PO checks new English (Story 19.2);
- desktop: the processing screen's `warningPanel` with its `warningLabel` (`gui/screens/processing.py:118-131`, text `:170`), shown today when no name is found;
- desktop single document, a read error: `detection_worker.py:200-214` gives a French text for some `FileProcessingError` (a protected PDF, a corrupt file) and the error's own text otherwise;
- desktop batch, a read error: « Erreur » and the tooltip « FileProcessingError: … » (Story 21.1).

**Technology stack:** Python 3.11-3.13, Poetry, Typer, Rich, PySide6, openpyxl (the optional `excel` extra), pytest. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12).

---

## Stories

### Story 22.1: Spreadsheet Users Are Warned, and a Damaged `.csv` Is Refused

**Problem** (KL-014; PM, 2026-12-16, `82d7647`): a name in a spreadsheet cell is often missed and written in clear, and nothing tells the user. A `.csv` whose separator is guessed wrong (a space, a letter, a dot) is cut into the wrong cells: names are split, each half is treated alone, halves are left in clear, and the file is rewritten with commas.

**Lionel's decision** (2026-12-16, "yes, warning now and removal in 3.0").

**What changes.**
- **The docs.** Proposal 1, in French in the `.fr` files and in English in the others, placed once where each presents Excel/CSV:
  - `README.md`, `README.fr.md`: the « Current limitations » list (`README.md:622-628`), and after the two « Excel/CSV support » feature lines (`:43`, `:176`);
  - `docs/faq.md`, `docs/faq.fr.md`: the section « How do I process PDF, DOCX, Excel, or CSV files? », after « Excel notes » (`:91`);
  - `docs/CLI-REFERENCE(.fr).md`: the `process` notes (`:143-147`) and the `batch` « Supported formats » (`:211`);
  - `docs/gui-guide(.fr).md`: after the drag-and-drop line (`:30`) and the batch discovery line (`:182`);
  - `docs/installation(.fr).md`: the Excel section (`:73`);
  - `docs/tutorial(.fr).md`: the « Supported formats » line (`:531`).
  - Not changed: `docs/index(.fr).md` and `docs/troubleshooting(.fr).md`, which only list the extensions; `docs/api-reference(.fr).md`, which shows only the audit CSV export.
- **The command line.** Proposal 1 in English, through `format_warning_message`:
  - `process`: once, before « Processing document... », when the input ends in `.csv` or `.xlsx` (`cli/commands/process.py:131-139`, `:199`);
  - `batch`: once, before the first document, when the list holds at least one `.csv` or `.xlsx` (`cli/commands/batch.py`, where the « Parallel mode: » line is printed, `:487`);
  - no count in the line, so no singular rule applies (Epic 19).
- **The desktop app.** Proposal 1 in French, with its English for the English app:
  - the single document: the processing screen's warning panel pattern shows it when the file is a `.csv` or an `.xlsx`, from the start of the processing; if no name is found, both texts show;
  - the batch: on the selection screen, a label with the same style, shown while the file list holds at least one `.csv` or `.xlsx`.
- **The refusal.** One shared check, called by both CSV readers right after the separator guess (`tabular_reader.py:199`, `file_handler.py:340`): if the guessed separator is not `,` `;` tab `|` and the reader finds more than one column, it raises `FileProcessingError` with Proposal 2. The read comes before Story 21.1's output check and before any review, so nothing is reviewed or saved; the failure gets the audit row of a read error.
  - command line and desktop batch: « Error: FileProcessingError: » and Proposal 2, as for any read error; « Errors: » in `batch`; exit code 1 for `process`;
  - desktop single document: Proposal 3, the way `detection_worker.py:209-212` gives its French text for a corrupt file;
  - the message holds the path and no cell text (Story 21.1's rule for error texts).
- **Q1**, only if Lionel chooses (a): the desktop batch with review refuses spreadsheets (below).

**Proposals for Lionel** (each French text goes to him word for word, one at a time, with where it appears, an example and the English; the English alone is checked by the PO):

1. **The warning, everywhere** (docs, command line, desktop).
   - French: « Attention : le traitement des tableurs (.xlsx et .csv) sera supprimé dans la version 3.0. Un nom seul dans une cellule peut ne pas être détecté et rester en clair dans le fichier produit. Vérifiez à la main chaque fichier produit. »
   - English: "Warning: spreadsheet support (.xlsx and .csv) will be removed in version 3.0. A name alone in a cell can go undetected and stay in clear in the output file. Check every output file by hand."
   - Where: the docs listed above (French in the `.fr` files); the command line, in English, as « ! Warning: spreadsheet support… » in yellow; the desktop processing screen and batch screen, in the app's language.
   - Example: `gdpr-pseudo process salaries.csv` prints the line before « Processing document... »; in the desktop app, opening `salaries.xlsx` shows it on the processing screen.
2. **The refusal, in the core message** (command line, desktop batch tooltip, audit log). English only, as every `FileProcessingError` text; checked by the PO.
   - English: "Cannot read {path}: the app cannot tell its columns apart and would cut names across cells, so the file is not processed."
   - Example: `gdpr-pseudo process noms.csv`, where `noms.csv` holds one full name per line and no header row: « ✗ Processing Failed », « Error: FileProcessingError: Cannot read C:\…\noms.csv: the app cannot tell its columns apart and would cut names across cells, so the file is not processed. », exit 1.
   - The SM checks that `_sanitize_error_message` (`document_processor.py:2038`) leaves it whole.
3. **The refusal, desktop single document.**
   - French: « Impossible de lire ce fichier : l'application ne parvient pas à séparer ses colonnes et couperait des noms entre plusieurs cellules. Le fichier n'est pas traité. »
   - English: "This file cannot be read: the app cannot tell its columns apart and would cut names across cells. The file is not processed."
   - Where: the error shown when the single document's reading fails, in place of the English core message.
   - Example: dropping `noms.csv` (one full name per line, no header row) on the home screen.
4. **The CHANGELOG `[Unreleased]` entry**, English, shown to Lionel at STOP B. The PM's draft; the SM shortens it to the final behaviour:
   - under a new « ### Deprecated »: "**Spreadsheets (.xlsx, .csv) will be removed in version 3.0 (Story 22.1).** A name alone in a cell can go undetected and stay in clear. The command line, the desktop app, the README and the user guides now say so when a spreadsheet is processed: check every output file by hand."
   - under « ### Fixed »: "**A .csv whose columns cannot be told apart is refused (Story 22.1).** A list in one column, such as full names or e-mail addresses, was read with a space, a letter or a dot as separator, so names were cut across cells and the file was rewritten. Such a file now stops before the review, and nothing is saved."

The refusal does not suggest saving the list as `.txt`: KL-014 measured one name per line in a `.txt` at 61 wholly and 54 partly in clear out of 220.

**Q1 for Lionel: the desktop batch with « Valider les entités par document ».** With that box ticked, a spreadsheet is reviewed, then written as plain text with tabs under its own name: `liste_pseudonymized.xlsx` is not a workbook and Excel cannot open it; `liste_pseudonymized.csv` has tabs instead of its separator (`delim_worker.log`, the real worker). The box is off by default. It is an old fault, outside Lionel's 2026-12-16 question. Options:
- **(a)** in Story 22.1, that batch refuses spreadsheets while the box is ticked: each spreadsheet gets « Erreur » with Proposal 5, before its review, and the other documents run as today;
- **(b)** a Known limitation until 3.0 removes spreadsheet input, with the warning of Proposal 1 on the batch screen;
- **(c)** write those files with the spreadsheet writer: a change to the review path, larger than this story.

PM recommends (a): small, before the review, like the refusal above, and Lionel's rule that an old bug is not deferred because it is old. If (a):

5. **The refusal in the desktop batch with review** (tooltip and report line).
   - French: « Tableur non traité : avec « Valider les entités par document », le fichier écrit ne serait pas un tableur lisible. »
   - English: "Spreadsheet not processed: with « Validate entities per document », the file written would not be a readable spreadsheet."
   - Example: a batch folder holding `liste.xlsx` and `lettre.txt`, the box ticked: `liste.xlsx` shows « Erreur » with this tooltip and is not reviewed; `lettre.txt` is reviewed and written.
   - The text does not advise unticking the box, which would skip the review.

**Not changed:**
- detection, the review, pseudonyms, the database schema;
- the files written for `.txt`, `.md`, `.pdf`, `.docx`, `.xlsx` and for every `.csv` the rule accepts: byte for byte as on the base;
- the accuracy figures and the README's accuracy lines;
- TD-015 and the plain-text side of KL-014: open, recorded in `docs/BACKLOG.md` on `docs/epic-21-close` (`73b3413`); the SM does not change them.

**Scope (the SM writes the detailed story):**
- The shared check and its two calls (`utils/tabular_reader.py`, `utils/file_handler.py`; the check's home is the SM's choice); `gui/workers/detection_worker.py` (Proposal 3); `cli/commands/process.py`, `cli/commands/batch.py` (the warning); `gui/screens/processing.py`, `gui/screens/batch.py` (the warning); `gui/i18n/en.ts`, `en.qm` (the English of Proposals 1, 3, 5), `fr.ts`, `fr.qm` if the project's practice adds the sources there; the docs above; `CHANGELOG.md`; with (a), `gui/workers/batch_worker.py`.
- The SM re-measures the rule on its base with its own probe through the real commands and the real desktop workers, the 39 files above at least, and adds any `.csv` shape it finds in the tests or docs.
- Tests first; QA; Codex under the stopping rule; CHANGELOG to Lionel at STOP B; his hand check before the release.

**Compatibility (the story's tests hold each):**
- Every input the rule accepts: written files, mapping rows, pseudonyms, counts, audit rows and messages as on the base, apart from the new warning line or panel.
- A refused `.csv`: no review, no mapping row, one failure audit row like a read error's, no output file.
- Story 21.1's output check and messages unchanged; Story 18.1's output encoding unchanged (the warning has no character outside cp1252 in English).
- Story 19's singular rule: the new texts hold no count.

**Open questions:** Q1 for Lionel. Proposals 1, 3 and, with (a), 5 go to him one at a time; 2 and 4's English go to the PO and to Lionel at STOP B as usual.

**Acceptance (epic level):**

1. **Tests first on CI:** a tests-first commit and a draft PR before the fix; `xfail(strict=True, raises=AssertionError)` on the base, passing after the fix, PRE guards with `pytest.fail("PRE: …")`. At least:
   - **The warning:** `process` on a `.csv` and on an `.xlsx` prints Proposal 1 once, before « Processing document... »; on a `.txt`, `.md`, `.pdf` and `.docx`, no such line; `batch` on a folder with one `.csv` among `.txt` files prints it once; without one, never. The desktop processing screen shows it for a `.csv` and an `.xlsx`, not for a `.txt`; the batch screen shows it while the list holds one, and hides it when that file leaves the list. Tests read the text from the code at run time.
   - **The refusal, through both readers:** the 12 refused shapes of the measurement through `gdpr-pseudo process` (Typer's runner): exit 1, Proposal 2, no review, 0 mapping rows, one failure audit row, no output; the same through `batch` (both modes), the desktop batch (both modes) and the desktop single document (Proposal 3).
   - **Controls**, passing on the base and after: the 27 accepted shapes give the same output bytes as on the base, and the 26 read right the same cells, a semicolon file included; a `.txt` and an `.xlsx` as on the base.
   - **With (a):** the desktop batch with review on a `.xlsx` and a `.csv`: « Erreur » with Proposal 5, never sent for review, 0 rows; a `.txt` of the same batch reviewed and written.
2. `git diff --name-only <base>...HEAD -- gdpr_pseudonymizer` lists only the files of Scope (another only if the SM shows why). No change under `nlp/`, `pseudonym/`, `validation/`, `data/`; no accuracy run.
3. Full CI green; `performance.yaml` if `core/**` is touched; QA review.
4. **Codex reviews the final head read-only, under the stopping rule** (below), after QA's PASS.
5. The CHANGELOG `[Unreleased]` entry (Proposal 4 as the SM shortens it) approved by Lionel at STOP B.
6. **Before the release, Lionel's hand check**, steps the SM writes:
   - `gdpr-pseudo process` on a two-column `.csv` of invented names: the warning line, then the run as today;
   - the same on a `.csv` of one full name per line without a header row: the refusal, no review, `gdpr-pseudo list-mappings` lists none of its names;
   - the desktop app: a `.xlsx` opened alone shows the warning on the processing screen; a batch folder with a `.csv` shows it on the batch screen; the refused `.csv` dropped alone shows Proposal 3;
   - with (a): the batch with « Valider les entités par document » ticked shows « Erreur » for the spreadsheet.

**Codex stopping rule (the SM copies it into the story before the first review, as in Stories 15.1 to 21.1):**

1. **One** read-only `codex exec` review of the final head, after QA's PASS. Codex never writes code.
2. A **P0 or P1** finding gets one fix only if:
   - it shows one of these:
     - a refused shape that still reaches the review, saves a row or writes a file;
     - an accepted shape whose cells or output differ from the base (a false refusal included);
     - the warning missing on a path that processes a spreadsheet, or shown for another format;
     - cell text in the refusal message;
     - a text other than the approved ones;
     - a change outside the files of Acceptance 2;
   - and it passes the Overfitting Check: real user steps reach it.

   Then one fix, tests first if it changes behaviour, and **one** re-review of the new head.
3. **Every other finding** goes to the orchestrator, who tells Lionel. With his word it goes to `docs/BACKLOG.md` with its realism and a pull trigger, and the story ships.
4. **At most two Codex reviews.** After the second, the work stops and the orchestrator tells Lionel.
5. **Out of scope:** the Known limitations below.

### Story 22.2: Spreadsheet Input Removed (Version 3.0)

**Gate:** the SM starts it only after Lionel's go for 3.0. No tag and no PyPI release without his explicit go.

**What goes:**
- `.csv` and `.xlsx` as input of `process`, `batch` and the desktop app (single document, batch, drop, open dialogs);
- the `excel` extra, and `openpyxl` and `defusedxml` from the `formats` and `all` extras;
- the tabular reader and writer, the routing to them, and the code only spreadsheets reach;
- the user docs on spreadsheets.

**What stays:** `gdpr-pseudo list-mappings --export`, `gdpr-pseudo export` (JSON and CSV), the desktop « Base de données » CSV export, the audit repository's CSV export, and their help texts and `CSV (*.csv)` filters. They write CSV and read no spreadsheet.

**The error:** a spreadsheet given to `process`, named in a `batch` list, dropped or opened in the desktop app, stops with Proposal 6 or 7. A `batch` folder skips its spreadsheets with Proposal 6's line for each one, since discovery would otherwise drop them without a word.

**The upgrade note:** the 3.0 CHANGELOG (« ### Removed ») and README (« What's New in v3.0 », both languages) say what changed and why (Proposal 8). The README's own upgrade line installs `[gui,excel]` (`README.md:52`): the SM measures what pip and Poetry do with an extra that no longer exists before writing the note, instead of assuming.

**Every file that would change** (found by searching `gdpr_pseudonymizer/`, `docs/`, `scripts/`, and `pyproject.toml` by name; line numbers at `82d7647`):

| File | What changes |
|---|---|
| `gdpr_pseudonymizer/core/document_processor.py` | the routing (`:2293-2298`), `_process_document_tabular` (`:2379`), `detect_entities_tabular` (`:2484`), `finalize_document_tabular` (`:2536`, no caller), `_apply_tabular_replacements` (`:2600`), `_check_cells` (`:740`), the `tabular_reader` import (`:68`), the `SpreadsheetCellError` import (`:51`) |
| `gdpr_pseudonymizer/utils/tabular_reader.py` | removed |
| `gdpr_pseudonymizer/utils/tabular_writer.py` | removed (with Story 21.1's `check_tabular_output` and `_require_openpyxl`) |
| `gdpr_pseudonymizer/utils/file_handler.py` | `read_excel` (`:225`), `read_csv` (`:304`), their routing (`:83-87`), `HAS_OPENPYXL` (`:38-42`), the module docstring (`:4`); `check_writable`'s `excel` mode (`:383`, `:478`) |
| `gdpr_pseudonymizer/exceptions.py` | `SpreadsheetCellError` (`:69`) |
| `gdpr_pseudonymizer/validation/workflow.py`, `validation/models.py` | the `cells` parameters (Stories 10.13, 10.15), dead once no spreadsheet comes; removed only where the SM shows text paths unchanged, else left |
| `gdpr_pseudonymizer/gui/widgets/entity_panel.py` | the cell reference in a row (`:424`), same rule |
| `gdpr_pseudonymizer/cli/commands/process.py` | the extension list (`:132`), the help (`:59`), the output suffix comment (`:143-144`), Proposal 6 |
| `gdpr_pseudonymizer/cli/commands/batch.py` | `SUPPORTED_EXTENSIONS` (`:65`), the docstring (`:400`), Proposal 6 per skipped file; Story 22.1's warning |
| `gdpr_pseudonymizer/cli/formatters.py` | a comment naming « [excel] » (`:196`); the code it explains stays |
| `gdpr_pseudonymizer/gui/main_window.py` | the open dialog filter (`:439`) |
| `gdpr_pseudonymizer/gui/screens/batch.py` | the add-files filter (`:581`); Story 22.1's label |
| `gdpr_pseudonymizer/gui/screens/home.py` | a dropped spreadsheet gets Proposal 7 (today `_on_invalid_drop`, `:339-348`) |
| `gdpr_pseudonymizer/gui/screens/processing.py` | Story 22.1's warning |
| `gdpr_pseudonymizer/gui/widgets/drop_zone.py` | `SUPPORTED_EXTENSIONS` (`:22`), the accessible description (`:45`), the filter (`:166`) |
| `gdpr_pseudonymizer/gui/workers/batch_worker.py` | `SUPPORTED_EXTENSIONS` (`:32`); Q1's refusal if (a) |
| `gdpr_pseudonymizer/gui/workers/detection_worker.py` | Story 22.1's Proposal 3 |
| `gdpr_pseudonymizer/gui/i18n/fr.ts`, `en.ts`, `fr.qm`, `en.qm` | the three « Documents (*.txt … *.xlsx *.csv) » filters (`fr.ts:154`, `:991`, `:1448`), the drop zone description (`fr.ts:1001`), Story 22.1's texts, Proposal 7 |
| `pyproject.toml` | `openpyxl`, `defusedxml` (`:44-45`); the extras `excel`, `formats`, `all` (`:50-53`); the mypy override for `openpyxl` (`:228-229`) |
| `poetry.lock` | follows `pyproject.toml` |
| `README.md`, `README.fr.md` | the feature lines (`:43`, `:176`), the install lines (`:52`, `:159-163`), the limitations (`:626-628`), the roadmap and epic history lines stay as history; « What's New in v3.0 » |
| `CHANGELOG.md` | `[3.0.0]` « ### Removed » |
| `docs/faq.md`, `docs/faq.fr.md` | the formats (`:60-61`), the section « How do I process PDF, DOCX, Excel, or CSV files? » (`:65-91`) |
| `docs/CLI-REFERENCE.md`, `.fr.md` | `process` input (`:104`), notes (`:143-147`), `batch` formats (`:211`); the `export` output (`:436`) stays |
| `docs/gui-guide.md`, `.fr.md` | `:30`, `:182` |
| `docs/index.md`, `.fr.md` | the formats line (`:102`, `:101`) |
| `docs/installation.md`, `.fr.md` | the Excel section (`:55-73`) |
| `docs/troubleshooting.md`, `.fr.md` | `:198-199` |
| `docs/tutorial.md`, `.fr.md` | `:531` |
| `docs/BACKLOG.md` | KL-014's spreadsheet part and TD-015 closed by the removal |
| `docs/prd/epic-list.md` | Epic 22's status |

- **Matched the search, not changed:** `cli/commands/export.py`, `cli/commands/list_mappings.py`, `cli/main.py:539`, `locale/fr/LC_MESSAGES/cli.po:157-158` (the export help), `data/repositories/audit_repository.py:343`, `gui/screens/database.py:1040-1041` and the `CSV (*.csv)` lines of `fr.ts`/`en.ts` (the exports); `data/encryption.py:231` (« Excellent »), `resources/pseudonyms/neutral.json:29` (`patronymes.csv`, a source name); `docs/api-reference(.fr).md:349` (the audit export); the « excellent » lines of `docs/architecture/`; `docs/architecture/audit-logging.md` (the audit export); the historical stories, QA gates, release announcements and `docs/ALPHA-*.md`.
- **`scripts/`:** no file mentions spreadsheets.
- **Not searched (outside the PM's search scope):** `installer/`, `gdpr-pseudo-gui.spec` (possible PyInstaller hidden imports for `openpyxl`), `.github/`, `mkdocs.yml`. The SM searches them.
- **Tests, for the SM (file names only):** 34 files under `tests/unit/` and `tests/integration/` name a spreadsheet. Removed whole: `test_tabular_reader.py`, `test_tabular_writer.py`, `test_file_handler_csv.py`, `test_file_handler_excel.py`, `test_excel_csv_integration.py`. Their spreadsheet cases go, the rest stays: among others `test_check_output_first.py`, `test_count_each_place_written.py`, `test_cli_corrections_hand_added.py`, `test_accents_one_form_cli.py`, `test_place_word.py`, `test_project_config.py`. The export tests stay.

**Proposals for Lionel, for Story 22.2** (they go to him when the story starts, after his go for 3.0):

6. **The error on the command line** (and the core message). English, checked by the PO.
   - English: "Spreadsheets (.xlsx, .csv) are no longer supported since version 3.0: a name alone in a cell could stay in clear."
   - `batch`, per skipped file: "Skipped {file}: spreadsheets (.xlsx, .csv) are no longer supported since version 3.0."
7. **The error in the desktop app** (a spreadsheet dropped, opened, or found in a batch folder).
   - French: « Les tableurs (.xlsx et .csv) ne sont plus pris en charge depuis la version 3.0 : un nom seul dans une cellule pouvait rester en clair. »
   - English: "Spreadsheets (.xlsx and .csv) are no longer supported since version 3.0: a name alone in a cell could stay in clear."
   - Changed French texts: the drop zone's « Formats supportés: TXT, MD, PDF, DOCX, XLSX, CSV » loses « , XLSX, CSV »; the three filters « Documents (*.txt *.md *.pdf *.docx *.xlsx *.csv);;Tous (*) » lose « *.xlsx *.csv ».
8. **The upgrade note** (README « What's New in v3.0 », both languages; CHANGELOG « Removed », English).
   - French: « Les tableurs (.xlsx et .csv) ne sont plus pris en charge. Sur 220 noms inventés, absents des listes de l'application, un nom seul dans une cellule restait au moins en partie en clair 100 fois. L'extra `[excel]` n'existe plus. L'export CSV des correspondances et du journal d'audit reste disponible. »
   - English: "Spreadsheets (.xlsx and .csv) are no longer supported. Out of 220 invented names, absent from the app's lists, a name alone in a cell was left at least partly in clear 100 times. The `[excel]` extra no longer exists. The CSV export of mappings and of the audit log stays."
   - The SM adds what its pip measurement shows about `[excel]`.

**Acceptance (epic level):**

1. Tests first, as Story 22.1: each spreadsheet entry point gives Proposal 6 or 7, saves nothing and writes nothing; a `batch` folder with a `.csv` and a `.txt` skips the `.csv` with its line and processes the `.txt`.
2. **Controls:** every other format and every export (`list-mappings --export`, `export` JSON and CSV, the desktop CSV export) as on the base.
3. The package installs and imports without `openpyxl`; `pip install gdpr-pseudonymizer[excel]` measured, the result in the note.
4. Full CI green, `performance.yaml`; QA; Codex under the stopping rule of Story 22.1, its triggers adapted by the SM (a spreadsheet still accepted on a path; an export changed; another format changed).
5. CHANGELOG `[3.0.0]` « Removed » and the README note approved by Lionel at STOP B.
6. Lionel's hand check before 3.0: a `.csv` and a `.xlsx` refused on the command line and in the desktop app; `list-mappings --export x.csv` and `export x.csv` work.

---

## Known Limitations (kept)

1. **KL-014, plain text.** One name per line in a `.txt`: 61 wholly and 54 partly in clear out of 220 (KL-014). Stays open as a known limitation; not in this epic.
2. **TD-015.** The command-line review of a spreadsheet shows the top of the file as a name's context. Display only; gone with the removal in 3.0.
3. **Names in cells until 3.0.** Story 22.1 warns; it does not change detection. Every accepted spreadsheet can still leave names in clear until 3.0.
4. **Separators rewritten.** A `.csv` with semicolons, tabs or vertical bars is written back with commas, and line ends as `\r\n`; the cells are kept. `write_csv`'s design; gone with the removal.
5. **The semicolon file with decimal commas and no header row.** The separator is guessed as a comma, so a name's cell is read with the amount's first half (« Fenadic Charaquet;100 »). The default `.csv` output is the input byte for byte apart from replaced names; `-o x.txt` and the desktop read split the amount. Outside the refusal rule; gone with the removal.
6. **Q1, if Lionel chooses (b):** the desktop batch with « Valider les entités par document » writes spreadsheets as text until 3.0.

Item 6 no longer applies: Q1 was settled with option (a) (the orchestrator, 2026-12-16), so that batch refuses spreadsheets. Added at the close (PO, 2026-12-18), as Story 22.1 records them (its Known limitations 6 to 10, the same numbers, so its 6 takes the place of item 6 above; its 1 to 5 are the epic's):

6. **Rare `.csv` files read right today are refused:** two columns separated by colons; two columns separated by spaces with the names quoted; a one-column list of single first names each preceded by a space; a list whose every line ends with a space. The user sees the refusal before any review and nothing is saved; the same file saved with semicolons or commas is read (the orchestrator, 2026-12-16 and 2026-12-18).
7. **The batch screen's file list is shorter** while the warning panel shows: about two rows at the smallest window (900 × 600), then a scroll bar.
8. **The verdict follows the Python in use** (the orchestrator, 2026-12-17: no line-end normalisation). Python 3.11.18, 3.12.16, 3.13.18 and later guess the separator of a CRLF file as if its line ends were LF. A one-column list with a header and CRLF line ends of about 22 rows or more is read right and accepted on Python 3.11.9 and 3.12.10, cut today and refused on the newer Pythons: the same file can be accepted by one installation and refused by another. A guess equal to the quote character, or one the running `csv` refuses, falls back to the comma (the orchestrator, 2026-12-18).
9. **« NOM, Prénom » cut at the comma** (QA's OBS-221-01; the orchestrator, 2026-12-18). Such cells in a `;`, tab or `|` file with no header row, and a one-column list of them, are guessed as comma-separated, so the surname and the first name go to two cells and a surname alone can stay in clear (93 of QA's 2474 shapes). Unchanged from before the story: the comma is one of the four separators the rule accepts. Also a constructed file (Codex amendment review 1, derived, not executed): 819 quoted first names, blank lines, then an unquoted name with a comma, whose last name is split since the comma fallback.
10. **An Excel Mac « CSV (Macintosh) » file is not read** (QA's OBS-221-02; the orchestrator, 2026-12-18): CR line ends only fail with « new-line character seen in unquoted field », before the story and after it alike.

---

## Order

- Story 22.1 first; Story 22.2 only after Lionel's go for 3.0.
- Story 22.1 touches `tabular_reader.py`, `file_handler.py`, `detection_worker.py`, `process.py`, `batch.py` (CLI), `processing.py`, `batch.py` (screen), the `.ts` files, the docs and the CHANGELOG. Docs PR `docs/epic-21-close` changes `docs/` only (`BACKLOG.md`, `epic-list.md`, Epic 21 and Story 21.1); Story 22.1's docs edits do not touch those files.
- The only file shared with any later story is `CHANGELOG.md` `[Unreleased]`.

---

## Release

Story 22.1 lands on main with its CHANGELOG `[Unreleased]` entry and ships with the next release, none planned, after Lionel's hand check. Story 22.2 waits for Lionel's go for 3.0 and ships in 3.0. No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] Story 22.1: every input the refusal rule accepts gives the same files, rows, pseudonyms, counts, audit rows and messages as on the base, apart from the warning.
- [ ] Story 22.1: a refused `.csv` is never reviewed, saves nothing and writes nothing.
- [ ] Story 22.1: the only new texts are the approved Proposals; no count in them.
- [ ] Story 22.2: every export and every other format unchanged.

**Note (PO, 2026-12-18, at Story 22.1's close):** five points of this epic no longer hold as written; the text above is kept as the PM wrote it. Story 22.1's Decisions Recorded hold each.
- **The refusal rule has two parts** (the orchestrator, 2026-12-18, after Codex review 1, option (b)). For a guess other than `,` `;` tab `|` or `'\r'`, a `.csv` is refused when any row, read in full, splits into more than one field, blank fields included: a list of first names ending in « n » was cut at that letter and still showed one non-blank column, so the epic's column test let it through. A `'\r'` guess keeps the column test: the field count alone would refuse 128 one-column CRLF lists read right today on Python 3.11.9 (QA's 2474 shapes). Measured: none of QA's 2474 shapes changes verdict.
- **No line-end normalisation** (the orchestrator, 2026-12-17). Python 3.11.18, 3.12.16, 3.13.18 and later guess the separator of a CRLF sample as if it were LF (CPython gh-103925), so three one-column lists with a header, read right on Python 3.11.9, are cut today on those Pythons. The refusal follows the guess of the Python in use, so each Python refuses the files whose guessed separator would cut names on that Python (Known Limitations, 8), with Known Limitations 6 to 10 as the exceptions. The epic's « 12 refused, 27 accepted » is Python 3.11.9's count on the PM's 39 shapes.
- **The per-document batch refusal.** Q1 was settled by the orchestrator (2026-12-16, option (a), under Lionel's rule that old bugs get fixed), not by Lionel as this epic planned; Lionel approved its text, Text 3, on 2026-12-17 ("yes"). In the desktop batch with per-document review, every `.xlsx` and `.csv`, damaged or not, is refused before its read, with no audit row (the orchestrator, 2026-12-16: nothing is processed); a `.csv` refused by the rule anywhere else keeps the failure row of a read error.
- **The Python 3.13 quote fix** (the orchestrator, 2026-12-18; found by CI on Python 3.13.18). A « quote all » one-column export is guessed `'"'`, which Python 3.13's `csv` refuses, so the file could not be read at all, on `main` too. A guess equal to the quote character, or one the running `csv` refuses, now falls back to the comma, and the file reads as one column on every Python. Its own CHANGELOG `### Fixed` entry, approved by Lionel on 2026-12-18 ("yes").
- **Three Codex reviews, where the stopping rule says at most two:** review 1 of `9eb76c6`, review 2 of `433c1b1` (after it, no further review: the orchestrator, 2026-12-18), then amendment review 1 of `8a60a6b`, the quote fix, on the orchestrator's decisions of 2026-12-18. No P0 or P1 in any. The third reviewed a new change, made after review 2: the orchestrator's reading, as for Story 21.1's amendments: a change made after the reviews gets its own review; Lionel was told the same day in the chat, no answer from him recorded (Decisions Recorded).

Known Limitations 6 to 10 are added (Known Limitations, above).

## Risk Mitigation

- **Primary risks:**
  - a false refusal: a `.csv` read right today refused by the rule;
  - the refusal in one reader only, so one of the desktop paths still splits names;
  - the warning missing on one path (the desktop batch, the parallel `batch`);
  - in 3.0, removing the CSV exports with the CSV reader, or code that text paths share with spreadsheets.
- **Mitigation:**
  - the 27 accepted shapes as controls, byte for byte;
  - both readers tested through each path;
  - each path tested for the warning;
  - in 3.0, the exports in the controls, and the `cells` code removed only where text paths are shown unchanged.
- **Rollback plan:** revert the story's merge commit. Nothing is stored differently.

## Definition of Done

- [x] Story 22.1 merged: the warning in the docs, on the command line and in the desktop app; the 12 damaged shapes refused through both readers on every path; Q1 settled by Lionel and done as he chose; CHANGELOG `[Unreleased]` approved by Lionel. Merged 2026-12-18 as PR #156, squash `fa82bab` (its change equal to the branch head `3a934db`'s against `82d7647`). The warning: once per `process` and `batch`, on the processing and batch screens, in the docs' twenty places (Text 1, approved by Lionel on 2026-12-16: "Yes"). The refusal through both readers on `process`, `batch` (both modes), the desktop single document and the desktop batch without review: the PM's 12 shapes and the other cut lists the story found (Story 22.1, Context 2 and Findings 2), under the two-part rule (the note above). Q1: settled by the orchestrator, not by Lionel (option (a), 2026-12-16; the note above); Lionel approved its text, Text 3, on 2026-12-17 ("yes"). CHANGELOG `[Unreleased]`: one `### Deprecated` and two `### Fixed` entries, approved by Lionel (2026-12-17: "yes"; the quote fix's, 2026-12-18: "yes")
- [ ] Before the next release: Lionel's hand check of Story 22.1 passes
- [ ] Story 22.2, after Lionel's go for 3.0: spreadsheet input removed with its errors, the exports unchanged, the upgrade note approved; Lionel's hand check passes (waits for Lionel's go on version 3.0)
- [ ] Each story: tests first, QA, read-only Codex review under the stopping rule (at most two), full CI green, no accuracy run (Story 22.1: tests first `915f94c`, `24dee37`, `d52e374`, `83e8499`; draft PR #156; QA gate CONCERNS at `1342d5a` (a review of `d9e1d84`), CONCERNS at `35e6641` (`c683190`), PASS at `0515b80` (`8a60a6b`); Codex, three read-only reviews, no P0 or P1 (the note above); main's CI on `fa82bab`: Test Matrix run 50333338367, ubuntu 3.11.18 and ubuntu 3.13.18 4,677 passed, 31 skipped each, macOS 3.12.10 4,676 passed, 32 skipped, Windows 3.12.10 4,538 passed, 17 skipped; Code Quality, Documentation and CodeQL success; `performance.yaml` dispatches 50124952863 on `b5a6cf5` and 50256360535 on `3a934db`: success, no push run on `main` (`core/` unchanged); no accuracy run: no detection code changed. Story 22.2 to come)

---

## Story Manager Handoff

"Please write Story 22.1 for this epic (Lionel, 2026-12-16: "yes, warning now and removal in 3.0"). Story 22.2 waits for his go for 3.0. Key considerations:

- Q1 goes to Lionel first, through the orchestrator: the desktop batch with « Valider les entités par document » writes a spreadsheet as text under its own name (`r221\pm\logs\delim_worker.log`). Write (a) into the story only if he chooses it.
- Proposals 1, 3 and, with (a), 5 go to Lionel word for word, one at a time, with where each appears, an example and the English. Proposal 2 is English, checked by the PO. Do not change an approved word.
- The refusal rule: the guessed separator is not `,` `;` tab `|` and the reader finds more than one column. One shared check, called by both readers (`tabular_reader.py:199`, `file_handler.py:340`). Re-measure it on your base with your own probe, through the real commands and the real desktop workers, on the 39 shapes of `r221\pm\dev\delim.py` at least.
- The warning: `format_warning_message` on the command line, once per `process` or `batch`; the processing screen's warning panel pattern and a label of the same style on the batch screen. Tests read the texts from the code.
- No change to detection, the review, pseudonyms, the database, the accuracy figures, or any file written for an accepted input.
- TD-015 and KL-014's plain-text side stay open; do not edit `docs/BACKLOG.md` for them.
- Use invented names only, and run the blind check on your final test strings.
- Tests first, xfail strict with `raises=AssertionError`, PRE guards; QA; Codex under the stopping rule, at most two reviews; CHANGELOG to Lionel at STOP B; Lionel's hand check before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave no spreadsheet user without the warning, and no `.csv` cut into the wrong cells."
