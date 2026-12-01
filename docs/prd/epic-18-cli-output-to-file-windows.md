# Epic 18: The CLI Does Not Report a Failure When Its Output Goes to a File on Windows - Brownfield Enhancement

**Epic Goal:** On Windows, every `gdpr-pseudo` command whose output goes to a file or to another program (`> log.txt`, `> out.txt 2>&1`, a script that reads it) prints the same messages as in a console window, with every symbol, does its work and exits 0 when it succeeded. Today most commands stop on their first « ✓ », « ✗ », « ⚠ », « → », progress spinner or name with a letter outside cp1252, print « Error » and exit 1 or 2: after the work in some commands (the export is complete, the script is told it failed), before it in others (nothing is done).

**Target Release:** the next release (none is planned). No tag and no PyPI release without Lionel's explicit go.
**Predecessor:** Epics 14, 15 and 16 (Stories 14.1, 15.1 and 16.1), merged on main (`379eb2b`). Epics 12, 13 and 17 also target the next release.
**Successor:** none planned. Independent of Story 17.1 and Story 16.2 (see Order). Epics 8 (v2.4) and 9 (v3.0) are unchanged.

**Why a new epic (PM, 2026-11-29):** this changes how the command line prints, nothing else. QA found it while reviewing Story 17.1 and recorded it outside that story's scope: `INFO-171-01` in `docs/qa/gates/17.1-desktop-audit-entry.yml` l.31-35 and l.103 on branch `story/17.1-desktop-audit-entry` (« The same on the base »; probe `rgpd-analysis\r171\qa\cp.bat`, log `logs\cp1252_export.log`, `exit=1`). Story 17.1 touches no CLI file, and Epic 16 is about English texts in the desktop app.

---

## Scope Rule

One story, Story 18.1: the command line prints and exits on Windows with its output sent to a file as it does in a console window. Nothing else. Out of scope: any new or changed message wording; the desktop app; detection, pseudonyms, the database and the audit log; the structured log lines (they already escape every symbol); Typer's tracebacks with local variables (see Observations).

Lionel's decision, word for word:

- Lionel, 2026-11-29. The question asked: "Should the Windows export error be fixed in its own small story?" The context he was given: the export works, then it reports « Error » and exits 1, every time; a script would be told the export failed. His answer: "yes".
The condition given with that decision (the orchestrator's words, not Lionel's): no text changes. The fix keeps every message's wording; only how it is printed may change. If a symbol truly cannot be printed, the story says what replaces it, and that goes to Lionel.

What it means: Story 18.1 fixes the cause, which is shared by every command below, not only the export. The PM measured the export and the other commands (next section); the export is one of nine commands that fail (twelve forms in the table), ten with `replace-pseudonym`, read in the code.

---

## Existing System Context

PM checked on origin/main `379eb2b`, 2026-11-29. The probes ran the installed `gdpr-pseudo` launcher of the main checkout's Poetry environment (Python 3.11) with `PYTHONPATH` set to the worktree `rgpd-wt-18` at `379eb2b`, so the code that ran is main's (`enc.py`: `pkg=C:\Users\devea\Documents\GitHub\rgpd-wt-18\gdpr_pseudonymizer\__init__.py`). Every run had its own scratch database, an invented passphrase and made-up French text (no corpus file). Scripts and logs: `C:\Users\devea\Documents\GitHub\rgpd-analysis\r181\pm\` (`run.bat T` and `run.bat C`, `console.bat`; `logs\T_summary.txt`, `logs\C_summary.txt`, `logs\K_summary.txt`, one log per command in `logs\T\`, `logs\C\`). The two review commands (`process`, `batch --workers 1`) ran through `drive.py`, which only presses the space bar for the review (`readchar.readkey`); everything else is the real CLI.

**The cause.**

- On Windows, when stdout is a file or a pipe, Python writes it in the ANSI code page, cp1252 on a French Windows (`enc.py` with stdout sent to a file: `stdout.encoding=cp1252 isatty=False`). In a console window, Python writes to the console in Unicode (`stdout.encoding=utf-8 isatty=True`, code page 850, `logs\K_summary.txt`).
- cp1252 has no « ✓ » (U+2713), « ✗ » (U+2717), « ⚠ » (U+26A0), « → » (U+2192), « ℹ » (U+2139), no Braille spinner frames (U+280B, U+2819), no emoji, and no « Ł » (U+0141). When Rich writes one of them, Python's encoder raises `UnicodeEncodeError: 'charmap' codec can't encode character '\u2713'`.
- `UnicodeEncodeError` is a `ValueError`. Each command's `except ValueError` or `except Exception` catches it and prints its usual failure message: `export.py:220` prints « X Error: Error » and exits 1 (`:228-233`); `init.py:139-146`, `batch.py:746-753` and `destroy_table.py:297-304` print their own error title and exit 2. `config` catches nothing and prints a Python traceback.
- Rich already swaps table borders for `+ - |` when the encoding is not UTF-8, so tables print; symbols written in the messages, spinner frames and the names themselves are not swapped.
- `cli/commands/process.py:44-59` already rewraps stdout and stderr in UTF-8 on Windows, which is why `process` passes. Nothing else does it: `main.py` imports each command lazily (`:162` onwards), and `batch` does not import `process.py`. The rewrap is skipped when `pytest` is loaded (`:45`).
- Why no test and no probe saw it: in-process tests capture output in UTF-8 and the `process.py` rewrap is skipped under pytest; the CLI tests that run a child process set `PYTHONIOENCODING=utf-8` (Story 10.18, `docs/stories/10.18.cli-no-review-add.story.md` l.501, l.795); agent probes set `PYTHONUTF8=1` (for example Story 10.21 l.850, and QA's `r171\qa\e2e_cli.bat`).
- With `PYTHONUTF8=1` every command below exits 0 (`run.bat C`).

**Every command, with its output sent to a file on Windows** (`run.bat T`, stdout and stderr to the log file; `run.bat C` is the same with `PYTHONUTF8=1`):

| Command | Exit (T) | Its work, in T | What stops it | Exit (C) |
|---|---|---|---|---|
| `export audit.json` (also `> file` alone, `.csv`, and QA's `poetry -C … run` form) | **1** | done: the file holds all 3 operations of the database | « ✓ Exported… » (`export.py:201-203`) | 0 |
| `init` | **2** | done: the database is created and opens with the passphrase | the spinner (`init.py:103-107`); « ✓ Database Initialized Successfully » never printed | 0 |
| `batch --workers 2` (no review) | **2** | done: both files written, 2 PROCESS rows; the summary table is not printed | « ✓ Processing complete » (`batch.py:285`) | 0 |
| `batch --workers 1` (with review) | **2** | **not done**: no file read, 0 files written, 0 rows | the first spinner (`batch.py:515-532`), before the first file | 0 |
| `import-mappings` | **1** | **not done**: 0 of 12 mappings imported | the spinner (`import_mappings.py:127-142`) | 0 |
| `destroy-table --force` | **2** | **not done**: the database is still there | « ⚠️ WARNING: PERMANENT DATA LOSS » (`destroy_table.py:194`), before the deletion | 0 |
| `list-mappings --export maps.csv` | **1** | done: the CSV holds all 12 mappings | « ✓ Exported… » (`list_mappings.py:164`) | 0 |
| `list-mappings` | **1** with a name holding « Ł » (the table stops at that row); 0 without such a name | prints | the name « Łucja Wrzosek » (invented), U+0141 | 0 |
| `list-entities` | **1**, same name | prints until that row | U+0141 | 0 |
| `validate-mappings` | **1**, same name | prints until that row | U+0141 | 0 |
| `validate-mappings --interactive` | **1** | the review stops at the first « y »: 1 of 12 mappings (flags are not stored, so nothing is lost but the review) | « → Flagged » (`validate_mappings.py:349`) | 0 |
| `config` (show) | **1**, with a Python traceback | prints part of the settings | « ✓ » / « ✗ » before each settings file (`config_show.py:316`, `:318`), always printed | 0 |
| `process` (with review) | 0 | done | none: `process.py:44-59` rewraps stdout in UTF-8 | 0 |
| `stats`, `delete-mapping --force`, `replace-pseudonym --all` (nothing to replace), `config --init`, `config set`, `--help`, `process --help`, `--version` | 0 | done; same lines as in C | no symbol on these paths | 0 |

Same cause, not run by the PM (read in the code):

- `replace-pseudonym` when it does replace: it prints « old → new » (`replace_pseudonym.py:169-175`) after the replacement is saved and its REPLACEMENT row written, so it would report an error after the work.
- `batch --workers 1` with a review and `process` show emoji and symbols in the review (`validation/ui.py`, for example « 📋 Entity Detection Summary » `:207`, « ✓ Confirmed » `:450`, « ⚠ Still to review » `:398`); `batch` already stops before them, `process` passes thanks to its rewrap.
- `batch`'s other endings: « ✗ Processing stopped » (`:672`, `:699`), « ⚠ n/m files processed successfully » (`:829`), « ✗ All files failed to process » (`:832`); `init`'s « ✗ Initialization failed » (`init.py:114`); `cli/validators.py:342`, `:346` (« ✓ New database created successfully », when `process` or `batch` creates the database); the pseudonym-change notice « ⚠ … » and « • name: shown → written » (`formatters.py:293-303`, Story 11.5).
- Any command that prints a name or a pseudonym holding a letter outside cp1252 (Polish, Czech, Romanian, Vietnamese…), whatever the symbols.
- The Windows standalone build's `gdpr-pseudo.exe` starts through the same `cli_main` (`scripts/standalone_entry.py:139-141`); not built or run by the PM.

**In a plain console window** (`console.bat`, opened with `start /wait`, stdout the console, code page 850, no `PYTHONUTF8`): every command of the table, `export` included, exits 0 and does its work (the export holds its 3 operations, the import 12 mappings, `destroy-table` deletes its copy). What the window showed was not captured: only exit codes and files were checked.

**Technology stack:** Python 3.11-3.13, Poetry, Typer, Rich, pytest. CI tests on `ubuntu-22.04` (3.11, 3.13), `macos-latest` and `windows-latest` (3.12) (`docs/ci-cd.md` l.326-333).

---

## Stories

### Story 18.1: The CLI Does Not Report a Failure When Its Output Goes to a File on Windows

**Problem** (PM, 2026-11-29, origin/main `379eb2b`, `r181\pm\logs\T_summary.txt`; first seen by Story 17.1's QA, `INFO-171-01`):

- On Windows, with its output sent to a file, `export` writes the whole export, then prints « X Error: Error » and exits 1, every time. A script is told the export failed although it did not.
- Eight other commands stop the same way (table above), and `replace-pseudonym` would too when it replaces. Three of them do nothing at all: `batch --workers 1` (with review), `import-mappings` and `destroy-table`. Three print part of their table and stop on a name with a letter outside cp1252.
- Why it matters: a user who keeps a log (`> log.txt`) or runs the tool from a script gets wrong exit codes, wrong « Error » messages and, for three commands, no work done.

**Scope (the SM writes the detailed story):**

- **One mechanism for every command**, in one place that every entry reaches (`cli_main`, the Typer callback, or where the SM shows it is reached by every command and by `scripts/standalone_entry.py`), so that output sent to a file or a pipe on Windows is written in UTF-8, as `process` already writes it. The SM and the dev choose the mechanism and say why. It must not depend on whether pytest is loaded. `process.py:44-59` is replaced by it or kept with it, never wrapped twice.
- **Every message keeps its wording and its symbols**: « ✓ », « ✗ », « ⚠ », « ⚠️ », « → », « • », « ℹ », the emoji of the review, the spinner, and every name and pseudonym as stored. No symbol is replaced by another character. If the dev finds a case where a symbol truly cannot be printed, the story stops: the list of each symbol, where it is printed and the proposed replacement go to Lionel, word for word, before any change.
- **What may change, only in output sent to a file or a pipe on Windows:**
  - the file is UTF-8 instead of cp1252, as `process` writes today; accented French letters (« é ») are written in UTF-8 too;
  - table borders are drawn with line characters (« ┌─┐ ») instead of « + - | », as on macOS and Linux and as with `PYTHONUTF8=1`;
  - the spinner's last frame shows before a progress line (« ⠋ ✓ Processor initialized »), as in `process` today.
  The SM writes these in the story and in the CHANGELOG entry.
- **Unchanged:** output in a console window on Windows; output on a UTF-8 terminal; output on macOS and Linux, redirected or not, when their stream is UTF-8 (the usual case; a mechanism that also acts on a non-UTF-8 stream there says so, Acceptance 1); what is read from the keyboard and from stdin; exit codes of real failures (a wrong passphrase still exits 1 with « Authentication Failed »).
- Ships with the next release (none planned), with a CHANGELOG `[Unreleased]` entry in the project's usual style.
- Out of scope: any wording change; the desktop app; Typer's traceback settings (Observations); the structured log lines.

**Open questions:** none for Lionel unless a symbol truly cannot be printed (above). The mechanism and its place are the SM's technical choices, recorded in the story.

**Acceptance (epic level):**

1. **Tests first on CI**: they fail on `379eb2b` and pass after the fix on the `windows-latest` runner. At least:
   - a test that runs the real CLI entry (`cli_main`, in a child process) with stdout sent through a cp1252 stream (`PYTHONIOENCODING=cp1252`, no `PYTHONUTF8`), for each command of the table, including a name with a letter outside cp1252 (an invented one) and the two review commands;
   - the same with stdout sent to a file and no encoding variable at all, the real Windows default;
   - on Ubuntu and macOS, the story states which way the mechanism goes, and the tests follow it: if it acts on Windows only, the cp1252 tests are skipped there with that reason written; if it acts on any stream that is not UTF-8, the tests run there too and the Compatibility line names that change for macOS and Linux (Lionel sees it in the story);
   - no test of this story sets `PYTHONIOENCODING=utf-8` or `PYTHONUTF8=1`, and none goes through a path that skips the fix under pytest.
2. **Exit 0 and the full output for every affected command** of the table (`export` `.json` and `.csv`, `init`, `batch` with and without review, `import-mappings`, `destroy-table`, `list-mappings` with and without `--export`, `list-entities`, `validate-mappings` with and without `--interactive`, `config`) and for `replace-pseudonym` when it replaces: its work done (the files and rows the table names), and its output text equal, line by line, to a UTF-8 run of the same command, apart from times, dates and table borders.
3. Every symbol of the scope is in the output, unchanged; no message wording changes (a test compares the output to the source strings, or the dev shows the diff of `gdpr_pseudonymizer/` has no change to a message string).
4. Output on a UTF-8 stream is the same as on `379eb2b` (a test pins it on every runner). macOS and Linux: no change (the same test, and full CI green on both).
5. A real failure still fails: a wrong passphrase, a missing database and an invalid output format keep their message and exit code (a test per case, redirected).
6. `process` keeps exactly its current output; stdout is wrapped once.
7. Detection is untouched: the diff has no change under `gdpr_pseudonymizer/nlp/`, `pseudonym/` or `core/`; no accuracy run is needed unless one of them changes (then the run and its lines as in Epic 17).
8. Full CI green; QA review; Codex reviews the final head read-only, under the stopping rule written in the story.
9. CHANGELOG `[Unreleased]` entry, which says what changes in a redirected file on Windows.
10. **Before the release, Lionel's hand check on Windows**: `gdpr-pseudo export audit.json … > out.txt`, then `echo %ERRORLEVEL%` shows 0, `out.txt` shows « ✓ Exported … » and `audit.json` is complete; and the same export in a console window still shows its « ✓ ».

---

## Process for Every Story

- Tests first on CI: a tests-first commit and a draft PR before the fix.
- QA review.
- Codex reviews the final head read-only, under the stopping rule. Codex only reviews. Claude BMAD agents write the code.

---

## Order

- **Independent of Story 17.1.** Story 17.1 changes `core/document_processor.py`, `gui/workers/*` and the GUI, and no file under `gdpr_pseudonymizer/cli/` (`git diff --stat origin/main story/17.1-desktop-audit-entry -- gdpr_pseudonymizer/cli`: empty, 2026-11-29). Story 18.1 changes the CLI (and `validation/ui.py` only if the SM's mechanism needs it). The only file both touch is `CHANGELOG.md` `[Unreleased]`: whichever lands second puts its entry next to the other at rebase.
- **Independent of Story 16.2.** Story 16.2 changes `tr()` texts of the desktop app and the `.ts` and `.qm` files; Story 18.1 touches none of them and adds no text.
- Either can land first.

---

## Release

Story 18.1 lands on main with its CHANGELOG `[Unreleased]` entry and ships with the next release, none planned. Before that release, Lionel runs `gdpr-pseudo export … > out.txt` on Windows (Acceptance 10). No tag and no PyPI release without Lionel's explicit go.

---

## Compatibility Requirements

- [ ] No message wording changes; every symbol is kept.
- [ ] Output on a UTF-8 terminal is unchanged; macOS and Linux are unchanged on a UTF-8 stream; any change on a non-UTF-8 stream there is named in the story (Acceptance 1).
- [ ] Output in a Windows console window is unchanged.
- [ ] In a redirected file on Windows only: UTF-8 instead of cp1252, line-drawn table borders, the spinner's last frame, as stated in the story and the CHANGELOG.
- [ ] Exit codes of real failures are unchanged.
- [ ] No change to the desktop app, detection, the database, the audit log or the export format.

## Risk Mitigation

- **Primary risks:**
  - A fix that works in the tests but not in the real app (the `pytest` gate of `process.py:45` is how this went unseen).
  - stdout wrapped twice (by the new mechanism and by `process.py`), or a wrapper that breaks the review's keyboard input or Rich's console detection.
  - A program that reads the output in cp1252 now sees UTF-8 for accented letters.
  - A command left out (the table lists those measured; the SM re-measures every command).
- **Mitigation:**
  - The cp1252 tests run the real entry in a child process on the Windows runner, without the variables that hid it; on Ubuntu and macOS they run or are skipped as the story states.
  - A test pins one wrapping and the unchanged output of `process`.
  - The CHANGELOG says the redirected file is UTF-8; Lionel's hand check opens it.
  - The SM's own probe on main repeats the table, with its exit codes, and the story lists every command checked.
- **Rollback plan:** revert the story's merge commit; nothing is stored differently, and nothing is released until Lionel's go.

## Observations (outside this epic, for Lionel to decide if he wants)

- `config` stops with a full Python traceback that shows the local variables of each step (Typer's default). Here they held only the character that failed; the PM did not check what another uncaught error would show. Story 18.1 removes this crash; it does not change Typer's traceback settings.

## Definition of Done

- [x] Story 18.1 merged: every command of the table exits 0 with its full output and its work done when its output goes to a file on Windows; wording and symbols unchanged; UTF-8 terminal, console window, macOS and Linux unchanged; CHANGELOG `[Unreleased]` entry. Merged 2026-12-01 as PR #140, squash `f4d9f11`
- [x] Tests-first commit and draft PR, cp1252 tests through the real entry, QA review, read-only Codex review of the final head under the stopping rule (tests first `0fee655`, draft PR #140; the tests run `cli_main()` in a child process with its output sent to a file and through a cp1252 pipe; QA gate PASS on `d6bf412`; Codex review 1 on `615e8e7`: no findings)
- [x] No regression in existing features (full CI green). Main's CI on `f4d9f11` green (Test Matrix 46639348889: 3,936 passed, 19 skipped on each of ubuntu 3.11, ubuntu 3.13 and macOS; Windows 3,798 passed, 4 skipped; Code Quality, Documentation and CodeQL green)
- [ ] Before the next release: Lionel's hand check of `gdpr-pseudo export … > out.txt` on Windows passes

---

## Story Manager Handoff

"Please write Story 18.1 for this epic (Lionel, 2026-11-29: "yes"; with the condition of no text changes). Key considerations:

- This changes how an existing Python/Poetry CLI (Typer, Rich) prints when its output goes to a file or a pipe on Windows. Nothing else: no message wording, no desktop app, no detection, no database.
- The cause: redirected stdout on Windows is cp1252; Rich raises `UnicodeEncodeError` (a `ValueError`) on « ✓ », « ✗ », « ⚠ », « → », spinner frames, emoji and names with letters outside cp1252; each command's `except` turns it into « Error » and exit 1 or 2 (`export.py:220`, `init.py:139`, `batch.py:746`, `destroy_table.py:297`; `config` crashes). Only `process` rewraps stdout in UTF-8 (`cli/commands/process.py:44-59`, skipped under pytest).
- Integration points: `cli/main.py` (`cli_main` `:767`, the callback `:52`, the lazy command imports), `process.py:44-59`, `scripts/standalone_entry.py:139-141`, the Rich consoles of each command module (`Console()` in `cli/` and `validation/ui.py`).
- Re-measure every command with your own probe on main, output sent to a file, without `PYTHONUTF8` or `PYTHONIOENCODING`, against a control with `PYTHONUTF8=1`; the PM's scripts are in `rgpd-analysis\r181\pm\`. Do not trust a probe or test that sets either variable.
- Every symbol kept; any symbol that truly cannot be printed stops the story and goes to Lionel with its replacement.
- The cp1252 tests must pass on the Windows runner; say whether the mechanism acts on Windows only or on any non-UTF-8 stream, and skip or run those tests on Ubuntu and macOS to match (Acceptance 1).
- Write in the story what changes in a redirected file on Windows (UTF-8, line-drawn borders, spinner frame) and nothing else.
- Independent of Stories 17.1 and 16.2; only `CHANGELOG.md` is shared with 17.1.
- Next release; tests first; QA; read-only Codex review under the stopping rule; Lionel's hand check of `gdpr-pseudo export … > out.txt` before the release.
- Each story must include verification that existing functionality remains intact.

The epic should leave a Windows user able to log or script any command and trust its exit code."
