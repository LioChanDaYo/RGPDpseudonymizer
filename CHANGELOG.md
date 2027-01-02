# Changelog

All notable changes to the GDPR Pseudonymizer project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Deprecated

- **Spreadsheets (.xlsx, .csv) will no longer be accepted from version 3.0 (Story 22.1).** A name alone in a cell can stay in clear. The command line, the desktop app, the README and the user guides now say so whenever a spreadsheet is processed: check every output file by hand.

### Fixed

- **Windows installer: the app always gets a folder of its own, and uninstalling removes only the app's files (Story 12.1).** The installer now always installs into a folder named "GDPR Pseudonymizer": if you type another folder, such as `D:\Outils`, it installs into `D:\Outils\GDPR Pseudonymizer`. The uninstaller now removes only the files, shortcuts and registry entries the installer created, then the folder if it is empty; before, it deleted the whole install folder, including files of yours saved in it. An installation in the default folder, or in a folder chosen with Browse, is upgraded in place as before. If your earlier version is in a folder you typed, the new version goes into its "GDPR Pseudonymizer" subfolder, the earlier version is left as it is, and the installer tells you so.
- **A place pseudonym fits the word before the place (Story 13.1).** A new place pseudonym is now chosen to read right after the word before the place: after « à » a city (« signé à Dijon », no more « signé à Grand Est »), after « en » a region (« en Normandie », no more « en Lyon »), after « de » a name starting with a consonant (« de Metz », no more « de Le Centre-Ville »), after « d' » a name starting with a vowel (« d'Orléans », no more « d'Lyon »), after « du » or « au » a masculine region (« au Périgord », no more « au Bretagne »), and with no such word a name without an article. After « le », « la », « l' », « les », « des », « aux » or « région », a region that reads right there comes first (« dans le Quercy », « La Région Bretagne »). A place is drawn once, for the first « à », « en », « de », « d' », « du » or « au » before it in the document, or, if none stands before it, for the first of the other words. Names that start with an article, such as « Le Havre », « Le Mans » and the ten district names such as « Le Centre-Ville », are no longer drawn. The default theme gains 15 masculine region names, such as « Berry » and « Périgord », used after « du », « au », « le » and « région ». A place keeps its pseudonym in every document, and pseudonyms already saved are kept. With the default theme, one database holds 48 places after « à », 14 after « en », 49 after « de », 13 after « d' » and 19 after « du » or « au » before « Location-001 » is used; before this change it held 80, whatever the word.
- **Every review row matches what is written (Story 15.1).** Review lists now say when a row's pseudonym is not written because another row replaces the same text (for example a place « Diego » and a person « Diego » on the same word, or « France » inside « Google France »): in the desktop app « (non écrit) » appears before the row's pseudonym, or « (non écrit 1 fois sur 2) » when only some of its places are concerned, and the command line adds a `Written instead:` line naming the group or groups whose pseudonym is written. Rejecting the row that is written still writes the other. The review document's hover text, which was never displayed, now shows each highlighted name's type, pseudonym and confidence (« Lieu : Diego »), and, where a pseudonym is not written, which row's pseudonym is (« Pseudonyme non écrit ici : c'est celui de « Diego » (Lieu) qui est écrit. »). When two detections overlap only in part (for example the organisation « Google France » and the person « France, Thomas Kim »), both are now written: the person's pseudonym replaces its own words after the organisation (« Thomas Kim »), which were left in clear before. The mapping table no longer saves a pseudonym that is never written, on every path, including the desktop batch without review and the command line's parallel `batch`. The « Reste » counter of the desktop review list now also updates after a decision on a row hidden by « Masquer les validées »; before, it could show one name too few.
- **The desktop app in English shows English on the review screen, the passphrase window, the back and continue buttons and the step bar (Story 16.1).** About thirty labels had an English translation that the app never found, so they showed in French: the review list's title, check boxes, filter field and buttons, the "already known" tag, "Add as entity" in the right-click menu, the passphrase window, the back, continue and finalize buttons, and the step bar. They now show their English, with their arrows ("◀ Back", "Continue ▶"). The batch review's "◀ Previous", "Next ▶", "Validate and continue ▶" and "Validate and finish ▶" buttons and the "Hide confirmed" check box now have English too. The French app is unchanged.
- **A first name on its own is found (Story 14.1).** A first name of the app's lists written alone (« Merci Nadia pour votre aide. », « Réponse de Nadia : d'accord. », « Salut Nadia, », « Cordialement,⏎Nadia », « Le Dr Nadia est là. ») is now found and offered for review wherever it stands: on a test of the 739 first names of the default pseudonym library, each in 10 short sentences, none is now missed, against 23.5% before. The cost: a word that is also a first name is now offered as a name whenever it starts with a capital (« Pierre » in « Pierre de taille », « Azure », « Ruby »); you reject it in the review. A word in lower case never is. A first name after a title keeps its title when the title is found with it (« M. Bernard »). In the desktop app, when nothing is found, the message no longer says the document may hold no personal data: it says a name can escape detection and how to add it.
- **The desktop app records each document it writes in the audit log (Story 17.1).** A document written from the desktop app after a review, alone or in a batch, now gets the same processing entry in the audit log as on the command line: its file, the model and its version, the theme and the number of entities. A desktop document that cannot be read, analysed or written now gets the command line's failure entry, with its file, instead of no entry or an entry without its file. `gdpr-pseudo export`, `gdpr-pseudo stats` and the database screen's last operation now include desktop use.
- **On Windows, the command line no longer reports a failure when its output goes to a file (Story 18.1).** With its output sent to a file or read by a script (`gdpr-pseudo export audit.json > out.txt`), most commands printed « Error » at their first symbol, such as « ✓ », and exited with a failure; some stopped before their work. Every command now does its work and exits 0, and such files are written in UTF-8. In Windows PowerShell, `>` still garbles the symbols; the exit code and the work are right.
- **The desktop app in English shows English for more than a hundred texts that were still in French (Story 16.2).** The screen-reader names and descriptions, the counts on the results screen, the batch statuses and messages, the review's document counter and notices, the cancel button of confirm windows and the shortcut list on the settings screen are now in English. In the French app, the keyboard-shortcut group titles now show in French (« Général », « Accueil »…), and the screen reader no longer says that cancelling a batch keeps the documents already processed.
- **The command line uses the singular for a count of 1 (Story 19.2).** Messages such as "Exported 1 operations" and "(1 results)" now read "Exported 1 operation" and "(1 result)". Every other count reads as before.
- **The desktop app writes the singular for a count of 1 (Story 19.1).** The results screen, the detection message, the review, the database screen, the batch screen and the batch report now read « 1 Personne », « 1 entité acceptée », « 1 correspondance » or « ~1 minute », in French and in English. Every other count reads as before.
- **After [P], the command-line review shows the change already made (Story 20.2).** Going back with [P] to a name corrected with [E] or retyped with [T] now shows the corrected text, the new type and the pseudonym that will be written, so Space accepts what is shown. Before, the screen showed the name as detected while the file got the change.
- **The command-line review counts each place once (Story 20.1).** After a correction sends names back to the review, Shift+A and Shift+R ask about and report the right number of names and places. The final summary and « Processing N entities » now count each place once, also after going back with [P] or adding a name with [A]. What is decided and written does not change.
- **In the command-line review, [E] keeps a type chosen with [T], and [E] with the name as found undoes a correction (Story 20.3).** Correcting a name retyped with [T] used to put back the type the name was found with; the new type now stays. Typing with [E] the name exactly as it was found now puts it back as found, its custom pseudonym removed; before, the correction stayed and was written. A type changed with [T] stays until [T] changes it again.
- **« Entities detected », the batch totals and the audit log count only the names actually replaced (Story 20.4).** They counted every name sent to be replaced, even one that was not replaced in the file; they now count each place replaced once, so they equal « New entities » plus « Reused entities ». A name added with [A] in the command-line review, then confirmed or corrected, no longer counts twice.
- **The output is checked before the review (Story 21.1).** A document whose output cannot be written now stops before its review, with the same message as before, and saves no names. A spreadsheet write error no longer copies cell text into the audit log, and error lines show their whole message, so the install hint reads `pip install gdpr-pseudonymizer[excel]`.
- **A .csv whose columns cannot be told apart is refused (Story 22.1).** A one-column list, such as full names or e-mail addresses, was cut into cells at a space, a letter or a dot, so names were split and the file was rewritten; such a file now stops before the review, and nothing is saved. With "Validate entities per document", the desktop batch now refuses spreadsheets before their review: it used to write them as plain text under their own name, which Excel could not open.
- **A .csv whose every cell is in quotes is read on Python 3.13 (Story 22.1).** On Python 3.13 such a file, for example a one-column list saved with every cell quoted, could not be read at all ("bad delimiter or quotechar value"); it is now read as one column.
- **A name added by hand in the desktop review is the one written (Story 23.1).** In a file starting with a byte order mark, with an emoji before the name, or with Windows line breaks inside a spreadsheet cell, a name selected and added with « Ajouter comme entité » was added a few characters off: some of its letters stayed in clear in the saved file, and sometimes the characters next to it were replaced instead. The highlights, clicks, tooltips and keyboard navigation of the review were shifted the same way. They now land on the selected name. In a batch with « Valider les entités par document », a file starting with a byte order mark now also gets the same place pseudonyms as when it is opened alone, chosen to fit the word before each place.
- **The output can no longer be the mapping database (Story 23.2).** An output path naming the mapping database, such as `process -o mappings.db` or the database chosen in the desktop « Enregistrer sous », overwrote the database with the document and lost every mapping; with the database's `-wal` file as the output the command even reported success. Such an output is now refused, links included. On the command line and in the desktop batch the refusal comes before the review, and nothing is saved. In « Enregistrer sous » nothing is copied, and the document can be saved under another name.
- **Exports can no longer overwrite the mapping database (Story 23.3).** An export file naming the mapping database, such as `list-mappings --export mappings.db`, or the database chosen in the desktop « Exporter les entités » or « Exporter le rapport », overwrote the database and lost every mapping; `list-mappings` and the desktop even reported success. The audit-log `export` did the same for a database named `.json` or `.csv`. Such an export is now refused, links and the database's side files included, before anything is written; on the command line the passphrase is not asked.
- **A surname that starts like a title is pseudonymised whole (Story 23.4).** A name starting with a title word followed by an apostrophe or a hyphen, such as « M'Doubrané », « Maître-Valorge » or the initials « M.-C. Vaupré », lost that start as if it were a title: it stayed in clear in front of the pseudonym (« M. MSacha Pagès »), while the review showed « M. Sacha Pagès ». When such a name is found or added whole, it is now replaced whole, on the command line and in the desktop app. Mappings an earlier version saved in the cut form are still reused and found by `delete-mapping` with the name as written.
- **Cancelling an analysis drops its result (Story 23.5).** In the desktop app, an analysis cancelled with « Annuler », or left running when another document was opened, could still reach the screen: its result could replace the new document's, so « Continuer » opened the earlier document's review and saved it, and its error message could appear later and send the user to the home screen, even from the new document's review, and a passphrase the database refused could stay remembered. Now only the analysis of the document the screen names reaches the summary, the review and the saved file.

---

## [2.3.2] - 2026-11-17

### Fixed

- **The review list shows the pseudonym that is written (Story 11.5).** In the desktop app and the command line, the pseudonym shown next to a new name during the review is now the one written in the document and saved. Before, it was drawn again when the document was written, so the document almost never held the pseudonym shown. In the desktop list, changing a name's type, or setting a custom pseudonym that another listed name must share, now updates those names at once; one undo reverts both. If a pseudonym shown can no longer be used when the document is written (for example, another document gave it to another name in the meantime), another one is written and a message lists each change. The list also no longer shows a newly drawn pseudonym that is a name of the document; since 2.3.1 such a draw is not written (Story 11.6), but the list could still show it.
- **Desktop batch review: the new pseudonyms shown use your theme (Story 11.5).** Before, the list showed new pseudonyms of the default theme. Names already saved keep their saved pseudonym, whatever the theme.
- **Desktop review: a saved name with a title keeps its title in the list (Story 11.5).** « Mme Élodie Martin », saved earlier, now shows « Mme Isabelle Almeida », as the document reads. Before, the list showed « Isabelle Almeida ». One exception remains, recorded as KL-011: a name with two titles, such as « M. le Dr Paul Lefèvre », is listed with « M. » in front of its pseudonym while the document holds the pseudonym alone; no part of the name is left in clear.
- **Windows installer: installing over an earlier version shows the right version number.** Installing over an earlier version left the earlier version's files in place, so the desktop app showed the earlier version number: installing 2.3.2 over 2.3.1 showed "2.3.1". The installer now removes them first. If the desktop app or the command line is open, the installer now asks you to close it first, and installs nothing until you do.

---

## [2.3.1] - 2026-11-12

### Changed

- **Python 3.11 is the new minimum (Story 11.1).** Python 3.10 is no longer supported: it reached end of life in October 2026. On Python 3.10, `pip install gdpr-pseudonymizer` keeps installing 2.3.0, the last version that supports it. Validated: Python 3.11 and 3.12.

- **Python 3.13 is tested in CI (Story 11.3).** The second Ubuntu Python 3.11 test job now runs Python 3.13, desktop GUI tests included; Python 3.11 stays tested by the coverage job. Validated: Python 3.11, 3.12 and 3.13.

- **The desktop app moves to Qt 6.8 (PySide6-Essentials 6.7.3 → 6.8.3, Story 11.3).** PySide6 6.7 does not install on Python 3.13; 6.8.3 does, so `pip install gdpr-pseudonymizer[gui]` now installs the desktop app on Python 3.13. This applies to every Python version and to the desktop builds. Installed with pip, the desktop app now needs macOS 12 or later (it needed macOS 11). The macOS DMG now declares macOS 14 as its minimum: it bundles NumPy's macOS 14 build, as the 2.3.0 DMG already did, so an older Mac now gets a clear message instead of a failure at start. On Linux on ARM processors (aarch64, for example a Raspberry Pi or an ARM server), `pip install gdpr-pseudonymizer[gui]` now needs glibc 2.39 or later, such as Ubuntu 24.04 or Debian 13 (it needed glibc 2.31). The Linux AppImage is built for x86_64 and is not affected.

### Fixed

- **Custom pseudonyms refused at finalization (Story 11.2).** When two people of one document share a first name and you choose a pseudonym for each, the end of the review now accepts what the review accepted. Before, a pseudonym with a two-word surname next to another with the same first name (« Aurore Le Goff » and « Aurore Bruneau ») was accepted during review, then both were refused at the end with a message blaming the mapping database, and nothing was written; in the other order, the second was refused during review.
- **A particle surname in a custom pseudonym stays a surname (Story 11.2).** In a pseudonym you choose of three words or more, a linking word just before the last word (le, la, de, du, des, da, van, von and the like) now belongs to the last name: « Inès Le Goff » is first name « Inès » and last name « Le Goff ». Before, it was « Inès Le » + « Goff », so a later « Ségolène » alone was written « Inès Le ». Pseudonyms already saved keep their split.
- **`import-mappings --no-skip-duplicates`: a yes to "Replace existing mapping?" now replaces it (Story 11.2).** The existing row takes the imported pseudonym, and the summary counts it on a new "Replaced:" line. Before, nothing changed and the row was counted as skipped.
- **Two people could get the same pseudonym from the app's name lists (Story 11.6).** The pseudonym libraries repeated names and held some in two lists. The default library's last names counted 500 entries but only 412 different names; 44 of them were also first names (« Martin », « Thomas », « Tanguy »…), and some names were there twice with and without an accent (« Lefèvre » and « Lefevre », « Félix » and « Felix »). So one person's lone « Cédric » and another person's lone « Dupont » could both be written « Tanguy »; this happened in 13 of 22 test databases of about 1,000 names each. No name was left in clear. The Star Wars and Lord of the Rings libraries had the same kind of repeats. Every library now holds each name once, in one list, and the lists were refilled with new names: at least 500 different first names and 500 different last names each. In the Star Wars and Lord of the Rings libraries, a name that is a real surname of that world (« Skywalker », « Proudfoot ») stays a last name only. A new pseudonym first or last name given to a real first or last name is also never one already saved for another name, accents ignored. Pseudonyms already saved keep their values. A mapping database can now hold more different real last names than before: about 490 with each library (about 400 with the default library before, 270 with Star Wars). With the Star Wars and Lord of the Rings libraries it holds fewer different first names of one gender than before (about 185 to 295 instead of 255 to 385), still enough for every generated case file of about 1,000 names in our tests, where at most 88 of the 202 female first names of Star Wars and 83 of the 187 of Lord of the Rings were used.
- **Desktop app: a passphrase too short for a new mapping database is refused in the passphrase window (Story 11.4).** When the database you chose does not exist yet, the window now shows « La phrase secrète doit contenir au moins 12 caractères. » under the passphrase, and « Continuer ▶ » stays disabled until the passphrase has at least 12 characters. Before, the window accepted it; with « Mémoriser pour cette session » ticked (the default), every document then opened on its own was refused with that message, and the passphrase window did not come back until the app was closed. If a remembered passphrase is refused when a new database is created, the app now forgets it, so the next document asks again.
- **Desktop app: a wrong passphrase for an existing mapping database is refused at the start, for a single document and for a batch (Story 11.4).** Before, a wrong passphrase went unnoticed until the end: a single document showed no pseudonyms in its review and failed at « Finaliser » with an English error message, and a batch failed file by file with that English message; with « Mémoriser pour cette session » ticked, the wrong passphrase also stayed remembered for the next document or batch. The app now checks the passphrase before it reads the first document, shows « Phrase secrète incorrecte. Veuillez réessayer. » and forgets it, so the next document or batch asks again.
- **Desktop app: the version shown is the installed version (Story 11.4).** The splash screen and « À propos » showed 2.0.0 whatever the installed version. They now show the installed version, in the desktop installers too.

### Security

- **A pseudonym drawn by the app could leave a real name of the document in clear (Story 11.6).** The pseudonyms the app draws for new names did not look at the document. So a name could get one of its own words back: « Élodie Martin » could be written « Élodie Ramos » or « Sylvie Martin », and « Marseille » could stay « Marseille ». With the default pseudonym library, on realistic French documents, this happened in about 1 run in 167 to 1 in 17 (20,000 runs of each of five test documents), depending on the document; the same flaw was in 2.2.0 and 2.3.0. A drawn name could also be another real name of the same document, in up to 16% of runs. Now a first name, last name, place or organisation drawn for a new pseudonym is drawn again when any of its words, or any part of a hyphenated word, is a name of the document or one of its words starting with a capital letter (a small linking word such as « Le » or « de » followed by another word is not compared on its own, so « Le Mans » can still be drawn in a document that names « Le Havre »); so a company drawn as « Groupe Commercial Lyon » is drawn again in a document that names Lyon, and a town drawn as « Saint-Denis » in one that names a « Denis ». Pseudonyms already saved in your mapping database are kept as they are, so a name processed before keeps its pseudonym. A saved pseudonym that already held a word of its own name keeps it, and a new name that shares that first or last name gets the same part. Story 11.7 of this release handles those saved pseudonyms.
- **Saved pseudonyms that hold a word of their own name can now be found and replaced (Story 11.7).** Before 2.3.1, a pseudonym drawn for a new name could hold one of that name's own words: « Élodie Martin » saved as « Élodie Lucas », « Marseille » saved as « Marseille ». Story 11.6 stops new draws from doing this, but pseudonyms already saved stay as they are: they are written again in every later document, and a saved first or last name is passed on to everyone who shares it (a later « Élodie » alone is written « Élodie »). On test databases generated with the default pseudonym library, between 0 and 30 saved pseudonyms in 1,000 held a word of their own name: the most when nearly every name is a common French name. `gdpr-pseudo validate-mappings` now marks them `OWN` (`--own-words` lists only them), and the desktop database screen counts them. A place or an organisation is marked only when the shared word is its whole name, its whole pseudonym, or a town of the pseudonym library, not a common word such as « Centre » or « France »; pseudonyms you chose yourself and `neutral_id` identifiers are not checked. `gdpr-pseudo replace-pseudonym` and « Remplacer la sélection » on the database screen replace them with a new pseudonym drawn under Story 11.6's rule; the pseudonyms of the names that share the replaced first or last name change with them, so that one name keeps one pseudonym. Documents already written keep the old pseudonym, and the database no longer says which name it stood for: process their original documents again to write the new pseudonym. The old pseudonym is freed, as an erased one is: it may later be given to another name. When a document is written and the database holds such pseudonyms, the command line prints a note and the desktop app shows one once per session.

- **Dependency refresh closes the open Dependabot alerts on the development lock file (Story 11.1).** In `poetry.lock`: Pillow 12.3.0 → 13.0.0, filelock 3.32.0 → 4.2.9, certifi 2026.7.22 → 2026.10.23, urllib3 2.7.0 → 2.8.0, setuptools 83.0.0 → 84.2.1, fpdf2 2.8.7 → 2.9.0, black 26.5.1 → 26.10.1. The Python 3.10 backports tomli and exceptiongroup leave the lock. fpdf2 2.9.0 no longer pulls in defusedxml, so defusedxml 0.7.1 is now declared with openpyxl (extras `excel`, `formats` and `all`), which uses it to block XML entity expansion in Excel files. None of these alerts reached users: the desktop builds leave Pillow out (`gdpr-pseudo-gui.spec`), make no network calls and bundle the spaCy model, and `pip` installs do not use the lock file.

- **stanza 1.15.0 closes Dependabot alert #109 (Story 11.3).** In `poetry.lock`, stanza 1.14.0 → 1.15.0 (remote code execution through pickle deserialization in the lemmatizer); stanza 1.15.0 adds orjson 3.13.0. stanza is a development dependency: the desktop builds leave it out (`gdpr-pseudo-gui.spec`) and `pip` installs do not include it.

---

## [2.3.0] - 2026-11-03

### Added

- **Confidence ranges in the accuracy report (Story 10.6 PR A).** Benchmark reporting only: no detector, scorer or ground-truth change, and no metric changed.
  - **New report lines.** The accuracy suite prints a 95% confidence range for precision, recall and F1, for Overall and each type, on the main corpus and on the held-out set: eight `[CI95 …]` lines (`[CI95 Overall]` … `[CI95 HELD-OUT ORG]`). The range comes from a bootstrap over documents (resampled with replacement, 10,000 resamples, fixed seed 20261008, percentile interval), so the output is deterministic. Each line states `unit=document` and the document count.
  - **Per-document counts.** The `accuracy-results` artifact also holds `accuracy-per-document.json`, the main corpus's per-document, per-type TP/FP/FN. Nothing per document is stored for the held-out set.
  - **Script.** `scripts/accuracy_paired_delta.py delta` gives the paired range of the change between two runs (same documents, resampled together), so a story can say whether a gain is outside it. `recompute` rebuilds the main-corpus range lines from the JSON.
  - **Numbers.** CI accuracy run `37856056081`: the eight existing lines are byte-identical to `37678069251`. For example, main-corpus F1 79.41% has the range 76.34%–82.64%; held-out F1 76.79% has 72.22%–81.77% (6 documents).

- **Final-exam set and its CI job (Story 10.6 PR B).** Benchmark side only: no detector or scorer change, and no number changes.
  - **The set.** `tests/test_corpus/final_exam/`: 30 synthetic French documents, written by GPT from a brief Lionel approved. 15 carry the known hard cases and 15 are natural.
    - Two models (GPT and Gemini) annotated them independently under the annotation guidelines, and Lionel adjudicated the disagreements.
    - The files are committed as plain text with their sha256 fingerprints (`FINGERPRINTS.sha256`), checked against the record frozen before Story 10.4 merged.
  - **Scored once.** The `final_exam` job of `accuracy.yaml` runs only on a manual dispatch with `final_exam="final exam"` on `main`.
    - It checks the ledger (`RUNS.md`) and the fingerprints, then prints `[FINAL-EXAM …]` lines (all documents, planted half, natural half) with their `[CI95 FINAL-EXAM …]` lines.
    - The regular accuracy job is unchanged and never loads the set. The exam's figures are published once, at Epic 10 close-out.
  - **Guard.** `tests/unit/test_final_exam_leakage.py` fails if a final-exam-only string appears in the detector resources or the unit tests. It reports paths and hashes only, and its allowlist needs Lionel's approval.
  - **Tooling.**
    - `scripts/final_exam_fingerprints.py` (record, check, ledger check).
    - `scripts/final_exam_adjudication.py` (convert, agreement, grouped adjudication files, a local adjudication page, merge with a G5 check, report).
    - A dummy fixture (`tests/fixtures/final_exam_dummy/`) for proving the job without spending the real run.

### Changed

- **Same name, two types: separate pseudonyms (Story 10.7).** The mapping database now keeps one row per name and type. Detection does not change, and no accuracy figure changes.
  - **Same name, two types.** "Zorbaville" the town and "Zorbaville" the company now get two pseudonyms and two rows. Before, they shared one row and one pseudonym.
  - **Known under one type, found under another.** A name stored under one type and found under another type now reaches review. Before, it was accepted without review, with the stored pseudonym. The same name with the same type is still accepted without review, with its stored pseudonym.
  - **One place, both types confirmed.** When one place is found with two types and both are confirmed, both rows are stored, each with its own pseudonym. At that place the output shows one pseudonym, the first in the validated list (a type already in the database comes before one confirmed during review), as before. At the other places, each type's occurrences get that type's pseudonym.
  - **Batch runs** (`batch` with several workers) have no review: a name found under two types gets one pseudonym per type.
  - **`delete-mapping "Name"`** lists every saved pseudonym of that name (one for each type it was saved under; since Story 10.19, also one for each way it was written with capitals: see "Names written in capitals, and deleting a name across capitals (Story 10.19)" under "Fixed") and deletes all of them, with one erasure audit entry for each. `delete-mapping --id` deletes only one and tells you which others remain for the same name written exactly the same way, and their types. Each erasure audit entry records the id and type of the saved pseudonym deleted, not its name (Story 10.12, under "Fixed").
  - **`import-mappings`** skips (or asks about) a name only when the target database holds it with the same type. The same name with another type is imported as its own row.
  - **Desktop app.** A name already in the database is recognised as known with the same key and type as on the command line, so a form with a title ("Dr Zorbalia") is known when "Zorbalia" is stored as a person. Before, the desktop app compared the raw text, under any type. Names found twice at one place with two types are Story 10.8's fix (see "Fixed").
  - **Upgrading: existing databases are converted once.**
    - The first time this version opens a database made by an earlier version, it converts the file in place to the new format. Any open does it: processing, the read-only commands (`list-entities`, `list-mappings`, `stats`, `export`, `validate-mappings`), the source database of `import-mappings`, the passphrase check of `destroy-table`, the desktop app, and a backup copy you open.
    - Every stored pseudonym is kept, with its name, type and id. The database's schema version becomes 1.1.0.
    - The conversion is all or nothing. If it cannot be made (read-only file or folder, full disk, file used by another program), the command stops with a message and the file is unchanged.
    - When several `batch` workers start on a database made by an earlier version, it is converted once, before they start. A program that opens the database during a conversion waits for it to finish.
    - Occurrences that earlier documents had under another type got the stored pseudonym. Processed again, they reach review and, if confirmed, get their own pseudonym.
    - **Going back:** after the conversion, opening the database with version 2.2 or older is unsafe. That version looks names up without their type, and its `delete-mapping` removes one row of a name without saying that another remains. Copy your database file before upgrading if you may need to go back; such a copy also keeps names you erase later.
    - Recommendation, as before: keep using the same mapping database across versions for consistent pseudonyms.

- **Public accuracy figures now lead with the blind final exam (Story 10.6, Epic 10 close-out).** README, README.fr, the FAQ, the docs home page and the tutorial state F1 61.4% (95% range 59.3–63.6%) and recall 60.6% on 30 unseen documents written by a different author (CI run `38382553368`), with 82.6% on the development corpus and 78.1% on the held-out set as context (CI run `38212303870`). The previous figure (F1 58.53%, v2.2.0) stays in the historical table.

- **People addressed in greetings, organisations with their country, short forms and defined aliases are now offered (Story 10.4).**
  - **Greetings.** On a greeting line, each person is offered separately: "Zorbalia, Quentrel," used to be one candidate "Zorbalia, Quentrel" and is now two, "Zorbalia" and "Quentrel". A first name alone on a short line ending with a comma ("Zorbalia,"), or right after "Bonjour", "Merci", "Bonne initiative" or "Félicitations" at the start of a line ("Merci Zorbalia."), is offered as a person. Only known first names count, and only on such lines: the same first name in running text is not affected. The opener list is in `gdpr_pseudonymizer/resources/salutations.yaml`.
  - **Organisation + place.** An organisation followed by its country, region or city ("Zorbtech France", "Zorbtech Paris", "Zorbtech UK") is offered as one organisation, and the place is still offered on its own. A job title such as "VP Europe" is never merged. UK, US, USA, UE and EU are listed in `gdpr_pseudonymizer/resources/place_abbreviations.yaml`.
  - **Short forms.** An all-caps short form whose letters are the initials of an organisation named in the same text ("ZRQ" for "Zorbal Régionale Quentrix") is offered as an organisation wherever it stands alone, never inside a reference code ("PROP-2024-ZRQ-001") and never for a role word ("CEO", "VP").
  - **Defined aliases.** A short name defined in a contract (`ci-après dénommée "ZORBTECH"`) is offered as an organisation at every occurrence, when it is the name of an organisation found in the same text.
  - **First names used alone.** After a person is named in full ("Zorbalia Quentrel"), the first name used alone in the same document ("Zorbalia rejoint le comité") is offered as a person. A capitalised common word that is also that first name can be offered too (for example "Pierre" meaning stone, in a document that names a "Pierre …"): one more candidate to reject, never a name left in clear.
  - **Smaller fixes.** A title-stripped exact match in the merge now needs one span inside the other, so in "Zorbalia Dr Zorbalia" both occurrences are covered; an organisation keyword followed by "de", "du", "des", "la", "le", "et", "&" or an elision ("Chambre de Commerce …") is detected whole.
  - **Numbers.** CI accuracy run `38173542707` vs `37975010715` (identical to the 10.3c close-out run `37963522411`), same ground truth:
    - precision 79.20% → 80.68%, recall 79.77% → 84.65%, F1 79.49% → 82.62%;
    - PERSON F1 94.39% → 94.88%, LOCATION 77.43% → 77.66%, ORG 45.92% → 58.07%;
    - misses 448 → 340 (PERSON 42 → 30, LOCATION 52 → 51, ORG 354 → 259), with no recall drop in any type. 79 of the 95 ORG misses removed come from one contract that defines two aliases.
    - Paired delta (`scripts/accuracy_paired_delta.py`, same documents resampled together): the overall precision and F1 gains are outside the paired range (precision +1.48 points, range +0.51 to +2.64; F1 +3.13 points, range +0.65 to +6.68), and so are the ORG gains. The PERSON and LOCATION gains are within their paired ranges: they are recall fixes, not claimed as score gains.
    - Held-out set (same run): recall 74.46% → 77.06% (ORG misses 28 → 22), F1 76.79% → 78.07%, precision 79.26% → 79.11% (two more PERSON candidates that are not annotated).
  - **Upgrading: pseudonym continuity.** This story does not change the mapping schema; Story 10.7 does: one row per name and type, schema version 1.1.0, and existing databases are converted once (see "Same name, two types: separate pseudonyms (Story 10.7)" above). Keys are the entity text with titles stripped (and prepositions, for places), whitespace collapsed, together with the entity type.
    - Split greetings: "Zorbalia, Quentrel" used to be one key; now each name has its own key ("Zorbalia", "Quentrel"), and an existing pseudonym for either name is reused. The old two-name key is no longer used.
    - A first name newly offered on a greeting line, or used alone after the full name, gets the pseudonym already stored for that first name, or a new one; the existing person-name component match applies unchanged.
    - Organisation + place: "Zorbtech France" is a new key, different from "Zorbtech", so the branch gets its own pseudonym. The place "France" keeps its own key; in the output, the organisation's replacement covers the place at that position.
    - Short forms and defined aliases get their own key ("ZRQ", "ZORBTECH"), so their own pseudonym: the short form is no longer left in clear, but the output does not show that it is the same organisation as the full name.
    - The lookup became type-aware with Story 10.7: see "Same name, two types: separate pseudonyms (Story 10.7)" above.
    - Recommendation: keep using the same mapping database across versions for consistent pseudonyms. Re-process with the previous version if byte-identical output with an old run is required.

- **A name found by both detectors with different types is no longer dropped (Story 10.3c).**
  - **What you see.** The pattern-based detection and the language model sometimes find the same text with different types: the same span, or the same text once a title such as "Dr" is removed. For example, the patterns find LOCATION "Zorbaville" and the model finds ORG "Zorbaville". The pattern candidate used to be dropped silently. Now both candidates reach validation and you choose the right type.
    - The command-line validation marks the pattern candidate "(ambiguous)". The desktop app lists the two entries, without a marker.
    - When both detections have the same type, nothing changes: one candidate, as before.
    - A person name reshaped before the merge (particle added, trailing role removed) that becomes the exact text of an organisation or place detection is no longer lost.
  - **Hyphenated place and company names.** A hyphenated name that the model already detects as a place or an organisation, and in which neither part is a known first name ("Zorbal-Quentrac"), is not offered as a person as well: this is the behaviour before 10.3c. The place or organisation candidate stays, so the name is still replaced. A hyphenated name with a known first name in it ("Jean-Zorbal") is offered both ways, flagged ambiguous.
  - **Numbers.** CI accuracy run `37963522411` vs `37891970847` (identical to the 10.3b close-out run `37641796495`), same ground truth:
    - precision 79.24% → 79.20%, recall 79.59% → 79.77%, F1 79.41% → 79.49%;
    - PERSON F1 94.31% → 94.39%, LOCATION 76.98% → 77.43%, ORG 46.00% → 45.92%;
    - misses 452 → 448 (PERSON 44 → 42, LOCATION 54 → 52, ORG 354 → 354), with no recall drop in any type.
    - Paired delta (`scripts/accuracy_paired_delta.py`, same documents resampled together): the overall recall gain is outside the paired range (+0.18 points, range +0.05 to +0.33). The precision and F1 changes are within their paired ranges, so they are not claimed as gains.
    - Held-out set (same run): unchanged (F1 76.79%, recall 74.46%).
  - **Upgrading: pseudonym continuity.** This story does not change the mapping schema; Story 10.7 does: one row per name and type, schema version 1.1.0, and existing databases are converted once (see "Same name, two types: separate pseudonyms (Story 10.7)" above). Keys are the entity text with titles stripped (and prepositions, for places), whitespace collapsed, together with the entity type.
    - If you confirm both candidates of a pair (say LOCATION "Zorbaville" and ORG "Zorbaville"), each type gets its own row and its own pseudonym (Story 10.7; see "One place, both types confirmed" above). Rejecting one candidate gives the earlier result for the other, in the command line and, since Story 10.8, in the desktop app (see "Fixed").
    - If the name is already in your database under one of the two types, that candidate is accepted automatically with its stored pseudonym, as a known entity, and the other type reaches review (Story 10.7).
    - The lookup became type-aware with Story 10.7: see "Same name, two types: separate pseudonyms (Story 10.7)" above.
    - Recommendation: keep using the same mapping database across versions for consistent pseudonyms. Re-process with the previous version if byte-identical output with an old run is required.

- **Fewer false places; names with particles or Mc/Mac kept whole; trailing roles trimmed (Story 10.3b).**
  - **Particles.** A name is no longer cut before its particle: "M. Jean-Zorbal Le" becomes "M. Jean-Zorbal Le Quentrix", and "Mme Zorbalia van der Zorb" and "Zorbal d'Quentrac" stay whole.
    - Recognised particles: le, la, de, du, des, d', van, von, der, den, ter, ten, Di, Da, Del, Della, Dos, and their capitalised or all-caps forms. The list is in `gdpr_pseudonymizer/resources/person_boundaries.yaml`.
    - A particle is not taken when the next words are an organisation or a place ("… de Quentrix SA", "… de Zorbaville"), or more than one capitalised word.
    - The hard-wrapped-name join reads the same list, except that "Le", "La", "De", "Du" and "Des" starting the next line are not taken as particles ("Le Comité" stays out of the name).
    - A role after an article ("Zorbalia le Directeur") and a place after the particle ("… du Havre") are not taken as surnames.
  - **Mc/Mac.** "Mme Sarah McZorbal" is no longer cut at "Mc".
  - **Trailing roles.** A role stuck to a name on the same line is removed: ", Responsable …", "<Name> DRH", "<Name>):", and "<Name> - Lead <Org>". The ", Role" and " - Lead" cuts are made only when every other capitalised word removed (such as an organisation) is detected on its own, so it is never left in clear. "Dubois, Jean-Marc" ("Last, First") is never cut.
  - **Fewer false places.** Places whose whole text is a common word, label or jargon term are no longer offered: "CONFORME", "CC", "OK", "Équipe", "Constat", "SecNumCloud", "Pentest", … The list is in `gdpr_pseudonymizer/resources/location_noise_filter.yaml`. Fragments such as "à Dr" are dropped too.
    - Real places are kept even when they are not in the bundled dictionary ("BOSTON"). "US", "USA", "UK", "UE" and "EU" are always kept.
    - Company names detected as places are left as they are, so they are still pseudonymized.
  - **Numbers.** CI accuracy run `37641796495` (identical to `37586903397`) vs `37459114468`, same ground truth:
    - precision 77.64% → 79.24%, recall 79.32% → 79.59%, F1 78.47% → 79.41%;
    - PERSON F1 93.87% → 94.31%, LOCATION 71.94% → 76.98% (false places 109 → 71), ORG 46.00% (unchanged);
    - misses 458 → 452 (PERSON 50 → 44, LOCATION 54 → 54, ORG 354 → 354), with no recall drop in any type.
    - Held-out set (same run): F1 76.44% → 76.79%, recall unchanged (74.46%).
  - **Upgrading: pseudonym continuity.** This story does not change the mapping schema; Story 10.7 does: one row per name and type, schema version 1.1.0, and existing databases are converted once (see "Same name, two types: separate pseudonyms (Story 10.7)" above). Keys are the entity text with titles stripped (and prepositions, for places), whitespace collapsed, together with the entity type.
    - A completed name ("Jean-Zorbal Le Quentrix" instead of "Jean-Zorbal Le") gets its own key. An existing database keeps the row of the truncated form, and the full name gets its own row or is resolved by component matching. Spaces do not matter: a particle joined by a no-break space gives the same key as one joined by a plain space.
    - A name without its trailing role ("Zorbalia" instead of "Zorbalia, Responsable") has the bare name as its key. An existing database may already hold it, in which case the person keeps the pseudonym it already has.
    - Rows for common words and fragments offered as places in earlier versions ("CONFORME", "à Dr") stay in the database but are no longer applied.
    - Recommendation: keep using the same mapping database across versions for consistent pseudonyms. Re-process with the previous version if byte-identical output with an old run is required.

- **Names and organisations no longer run across lines, clauses or lists (Story 10.3a).**
  - **Line breaks end a name.** A detected name or organisation no longer carries the next line with it: a heading, a signature line ("Cordialement,"), or a job title under a name. The pattern-based detection joins name words only with spaces (including no-break spaces). A model detection that still crosses a line is cut into one candidate per line. Lines without a capital letter or digit are dropped, and every piece goes through the usual filters.
  - **Organisation names stop at the name.** A pattern-detected organisation is now a run of up to six capitalised words. Lower-case "de", "du", "des", "la", "le", "et", "&" are allowed between them, and "d'" or "l'" are glued to the next word. A comma, the rest of a sentence, or a leading "La société …" / "Quand la direction de …" is no longer swallowed. For example, "Institut Zorbal à Zorbaville, notamment le Dr" now gives "Institut Zorbal", and "Quentrix SA, Vardel SA" gives two organisations.
  - **Sentence starts are protected.** When a run-on organisation span is cut back to a clause, the first word of a sentence now counts as a possible name. The cut is refused if that word would be left unreplaced.
  - **Hard-wrapped names.** A one-word person name at the end of a prose line is joined to the surname that starts the next line, so "… signé par Zorbalia⏎Quentrix, …" is offered as one candidate. This targets names wrapped by PDF text extraction. A blank line, punctuation at the line end, a second name or a "Label:" line prevent the join.
  - **Numbers.** CI accuracy run `37459114468` vs `37385301566`, same ground truth:
    - precision 77.35% → 77.64%, recall 78.33% → 79.32%, F1 77.84% → 78.47%;
    - PERSON F1 93.82% → 93.87%, LOCATION 71.94% (unchanged), ORG 43.31% → 46.00%;
    - misses 480 → 458 (PERSON 53 → 50, LOCATION 54 → 54, ORG 373 → 354), with no recall drop in any type.
    - Held-out set (same run): F1 72.36% → 76.44%, recall 69.70% → 74.46%.
  - **Upgrading: pseudonym continuity.** This story does not change the mapping schema; Story 10.7 does: one row per name and type, schema version 1.1.0, and existing databases are converted once (see "Same name, two types: separate pseudonyms (Story 10.7)" above).
    - Mapping keys are the normalized entity text, so the new, shorter spans have different keys from the old run-on ones. An organisation now comes out alone ("Institut Zorbal") instead of inside a sentence-long span. Its key is the bare name, which an existing database may already hold from other documents, so it may reuse that pseudonym. The old run-on keys stay in the database but are no longer applied.
    - A name that ran into the next line ("Zorbalia Quentrix⏎Directeur") is now offered without the next line. Its key is the bare name.
    - A run-on organisation span that v2.2 / 10.2 cut back at a sentence start may now be kept whole, when cutting it would leave a capitalised first word unreplaced.
    - Recommendation: keep using the same mapping database across versions for consistent pseudonyms. Re-process with the previous version if byte-identical output with an old run is required.

- **Fewer false candidates in validation: one candidate per name, and no job titles offered as organisations (Story 10.2).**
  - **One candidate per place.** When two detections of the same type overlap, one span is offered instead of fragments. For example, "Jean-Luc" and "Jean-Luc Martin" at the same place now give only "Jean-Luc Martin".
    - The containing span is kept, except when the extra words are all lower-case without digits ("près de Lyon" → "Lyon").
    - A span that runs over a line break (a name plus the next line's heading) is cut at the break.
    - Two spans that partly overlap become one span covering both, instead of keeping one and leaving the rest of the other unreplaced.
    - For organisations, a span that ran on over a sentence or a list can be cut back to the clause that holds the name. The cut is made only when every other capitalised word it removes is still covered by another organisation detection (titles such as "Dr" and the first word of a sentence aside; Story 10.3a removed the sentence-start exception, see "Sentence starts are protected" above). Clause boundaries are a line break; ",", ";" or ":" followed by a space; or a sentence period (abbreviations such as "Corp." or "Inc." do not end a sentence). Example: a span over "Quentrix SA, Zorbalia Conseil, et Vardel Group" is cut into the three names when each is also detected on its own. It is kept whole when one of them is not, so no name is left unreplaced. Person names are never cut, because "Last, First" contains a comma.
    - Overlaps between different types are unchanged: a place inside an organisation name is still offered.
  - **Job titles are not organisations.** Role acronyms (CTO, CFO, DRH, DPO, RSSI, COMEX, …) and VP titles ("VP", "VP Sales", "VP Europe") are no longer offered as ORG.
    - The list is in `gdpr_pseudonymizer/resources/org_role_filter.yaml`. Real organisations with acronym names (CNIL, ANSSI, BNP, EY) are not affected.
    - The place in a VP title is still offered, as a location ("VP Europe" → "Europe").
  - **Numbers.** CI accuracy run `37385301566` vs `37189862679`, same ground truth:
    - precision 66.69% → 77.35%, recall 79.91% → 78.33%, F1 72.70% → 77.84%;
    - false positives 884 → 508;
    - PERSON F1 88.68% → 93.82%, LOCATION 67.83% → 71.94%, ORG 39.61% → 43.31%.
  - **Recall trade-off.** Recall drops slightly in every type: FN +21 PERSON, +4 LOCATION, +10 ORG. This trade-off was approved for this release. Measured on the 25 main-corpus documents:
    - Almost all of these misses are boundary changes: the name is still covered by a span of the same type. One location miss is covered only by a detection of another type.
    - 3 annotated names lose coverage compared with v2.2. One organisation name is now partly unreplaced (a span merged across a heading line, then cut at the line break), and two short names were covered in v2.2 only by accident, inside a wrong-type span that is now cut back.
    - All three are handed to the next story (10.3).
  - **Held-out set** (same run): F1 61.51% → 72.36%, with recall 72.29% → 69.70%.
  - **Upgrading: pseudonym continuity.** This story does not change the mapping schema; Story 10.7 does: one row per name and type, schema version 1.1.0, and existing databases are converted once (see "Same name, two types: separate pseudonyms (Story 10.7)" above).
    - Existing mapping databases keep working: rows created by v2.2 are still found by exact key, so an entity already mapped keeps its pseudonym.
    - Fragments are no longer offered. v2.2 could show both "Jean-Luc" and "Jean-Luc Martin" at the same place, and accepting both created two mapping rows, although the output only used the longer one. Now only one is offered there, so no row is created for the fragment.
    - New databases can differ from old ones for short forms. In a project started with this version, a later standalone "Jean-Luc" no longer finds a row created from an overlapping fragment. It is resolved by component matching or gets a new pseudonym. A document processed with v2.2 and re-processed with a fresh database can therefore show a different pseudonym for such short forms.
    - Partial overlaps now resolve to one span covering both. In v2.2 the output kept the earlier-starting span and left the rest of the other unreplaced; now the whole covered text is replaced as one entity. The mapping key is the combined text, so it differs from the v2.2 key. Check such spots during validation.
    - Role words are no longer pseudonymized as organisations. "CTO", "DRH" and the like now appear unchanged in the output (they are job titles, not personal data); the place in "VP Europe" is still pseudonymized as a location. Rows a v2.2 database holds for role words stay, but are no longer applied.
    - Recommendation: keep using the same mapping database across versions for consistent pseudonyms. Re-process with v2.2 if byte-identical output with an old run is required.

### Fixed

- **Desktop app: a name found at one place with two types is two separate candidates again (Story 10.8).** Since Story 10.3c, the same text at the same place can be offered with two types, for example ORG "Zorbaville" and LOCATION "Zorbaville". The desktop app kept one entry per text and place, so the two types got in each other's way:
  - accepting or rejecting one type changed the other one too;
  - both rows showed the same pseudonym preview;
  - when both were accepted, the places of one type could be dropped: with ORG "Zorbaville" found twice and LOCATION "Zorbaville" found at the first place, the second "Zorbaville" stayed in clear in the output.
  - Now each type is its own candidate, with its own places, its own highlights and its own accept or reject, in single-document and batch validation, and each row now has its own preview entry, title included; the suggested pseudonym itself becomes type-aware with Story 10.7. This part came with Story 10.3c and was never in a release.
  - Also fixed, older (in v2.2.0): when one text was found with different types at different places, accepting or rejecting one type changed the other too.
  - The command-line validation was not affected. Detection, the mapping database and its schema do not change, and no accuracy figure changes.

- **Desktop app: editing a name now applies to every occurrence of it, as in the CLI (Story 10.9).** In the review list, a name found at several places is one row. Editing its text used to change only the place the row stood for, and the name was not pseudonymized at its other places: it stayed in clear in the output. This was in every desktop release since v2.0.0.
  - Now the edit applies to every occurrence of that name and type, each place adjusted to the edited text, as the command line does. Where the edited text is not found at a place, that place keeps its current span (the span an earlier edit gave it, otherwise its detected span) and is still pseudonymized. One undo reverts the whole edit, and the highlights show exactly the places that will be pseudonymized.
  - In batch validation, where each place is its own row, the edit reaches every row with the same name and type, as accept and reject already do.
  - A correction of a name or of its type never reaches a place you rejected on its own: if "Zorbal" is also found inside the place name "Saint-Zorbal" and you reject that place on its own, correcting the name elsewhere leaves "Saint-Zorbal" as it is.
  - Changing the type of a name in the desktop app now applies to every occurrence too, as in the command line.
  - The edit dialog now places the edited text as the command line does: where it overlaps the name, otherwise on the name's own place. Before, it could put the edit on another place of the name nearby.
  - After an edit, the edit dialog now opens on the edited name, so a second edit builds on the first: after extending "Zorbalia" to "Quentrix Zorbalia", adding a title no longer leaves "Quentrix" in clear at any place.
  - The command-line validation was not affected. Detection, the mapping database and its schema do not change, and no accuracy figure changes.

- **Desktop app: batch validation keeps each document's own result and decisions (Story 10.10).** In batch processing with validation per document:
  - "◀ Précédent" then "Valider et continuer" sent the earlier document's list as the result of the document waiting for validation. That document was written with the other document's positions: some of its names stayed in clear and its text was damaged, while the summary still listed it as processed. Now only the document waiting for validation can be validated; on a document already validated, the button is disabled and a line says why. Changes made there stay on screen but are not applied.
  - "◀ Précédent" then "Suivant ▶" rebuilt the waiting document from its detections, so every accept, reject, edit, type change and added name made on it was lost, and validating then left those names in clear. Now each document keeps its decisions while you move between documents, and a document already validated shows the decisions it was validated with.
  - In batch validation, where each place of a name is its own row, rejecting a row you added by hand with the same text and type as a detected name rejected the detected rows instead, so they stayed in clear (and accepting it confirmed them). Now accepting or rejecting a row you added acts on that row only.
  - Correcting a name, or changing its type, now reaches every place of that name and type, the places you added by hand included, from whichever row you correct, and the name gets one pseudonym everywhere. A place you rejected on its own is skipped and left as is. Before, a correction made on a place the detector found did not reach a place you added, so the added text stayed in clear there.
  - A decision you make on one place now survives the actions on the whole name. In batch validation, where accepting or rejecting one place of a name does the same at every place of that name, a place you accepted or rejected on its own (ticked in the list, or rejected with Ctrl+Shift+R) keeps that decision when you then reject, accept or correct the name from another place. Before, rejecting the name from another place also rejected a place you had accepted on its own, so the name stayed in clear there; and accepting the name again accepted a place you had rejected on its own. Places that only followed the name still follow it: accept a name, then reject it from any place, and every place is rejected. A correction follows the same rule. "Accepter les déjà connues" now leaves a place you rejected as rejected, and a corrected place as "modifié".
  - Also fixed: a single document opened while a batch was waiting for validation (with Ctrl+O, or from the recent files) was sent as the result of the waiting batch document, which was then written with the single document's positions; and after a batch run with validation, a single document validated in the same session stayed in batch mode and was not pseudonymized. Now a single document is always validated on its own.
  - The "◀ Précédent" defects and the single-document cases were in every desktop release since v2.0.0; the reject on a row added by hand, the actions on a whole name that overrode a decision made on one place, and "Accepter les déjà connues" accepting a rejected place again were in v2.2.0; the correction that reaches every place builds on Story 10.9 and was never in a release. The command-line validation was not affected. Detection, the mapping database and its schema do not change, and no accuracy figure changes.

- **A custom pseudonym is now used in the written file and kept for later documents (Story 10.11).** "Changer le pseudonyme" in the desktop app and [C] in the command line let you choose a name's pseudonym, but the choice was never used: the file got a generated pseudonym instead. Nothing was left in clear. This was in every version since v1.0.0.
  - Now your pseudonym replaces the name at every place in the file, and it is stored in the mapping database, so later documents and runs reuse it. For a person, a later first name or last name used alone gets the matching part of your pseudonym (split at its last space; the app's own two-word last names, such as Da Silva, stay whole); a one-word pseudonym is kept for the full name only.
  - In batch review, setting it on one place of a name sets it on every place of that name, except a place you rejected on its own; one undo reverts it everywhere. Rejecting the name afterwards from a found place rejects the places it reached, as after a correction.
  - Some pseudonyms are refused, with a message that says why: for a name that already has a stored pseudonym (it keeps it; remove the name from the database first to change it); when the first or last name already has a part in the database (your pseudonym must use it); when it, or a part of it, is already used for another name; or when it repeats a real name: a name of the review, whatever its capitals (a name you rejected does not count), a capitalised word of the document, or a name stored in the database. If you mark such a name only after setting your pseudonym, the file is not written, and the error says that your pseudonym now matches a name in this document.
  - Correcting a name, or changing its type, removes the pseudonym you set on it; set it again if you want it.
  - In the command-line review, going back to a name with [P] and pressing Space no longer loses a correction you made with [E], and no longer leaves a name you rejected and then accepted in clear. These were in every version.
  - Detection, the database schema and the accuracy figures do not change. A pseudonym you set is stored with the theme "custom", which `list-mappings` (and its exports), `validate-mappings`, `delete-mapping` and `stats` show.

- **The erasure log no longer keeps the erased name (Story 10.12).** Since v1.1.0, `delete-mapping` wrote the erased person's name into the database's audit log, which is not encrypted: anyone with the file could read it without the passphrase, and `export` copied it out. Every deletion also left encrypted copies of the name in unused space inside the file.
  - New erasure entries keep the date, the deleted row's id and type, and the reason, not the name. The deletion, its confirmation and the lines on screen are unchanged.
  - The first time this version opens a database (any command, or the desktop app), it removes the name from the erasure entries written by earlier versions, keeping every other field, then compacts the file once (rewrites it without its unused space). The `-wal` file grows to about the size of the database while it does. If the names cannot be removed (read-only file or folder, full disk, file used by another program), the command stops with a message and the audit log is unchanged; a compaction that cannot finish is retried at the next open.
  - Every deletion, in the command line and in the desktop app, now overwrites the deleted data with zeros.
  - Not changed: files already written by `export` or by a mapping export (`list-mappings --export`, the desktop app's CSV export), copies of a database that this version never opens, and text typed in `--reason`. The `--reason` help now asks for a request reference, never the person's name.
  - The CLI reference no longer says that the audit log is encrypted: it never was. Detection, the database schema and the accuracy figures do not change.

- **Names still to review are announced before a document is written (Story 10.13).** A name you neither accept nor reject is not pseudonymized: it stays in plain text in the output file. Nothing said so before writing:
  - In desktop batch review, "Valider et continuer" and "Valider et terminer" wrote the document at once. Now, when names still to review would stay in plain text, a window "Noms encore à vérifier" gives their number and asks first: "Annuler" returns to the review, nothing is written and the batch still waits on that document; "Continuer quand même" writes it as before.
  - In single-document validation, "Finaliser" showed only the "Résumé de validation" window, whose counts leave these names out. Now the same window comes first, only when such names are left.
  - In the command line, a name skipped with [N] (or the right or down arrow) and never decided was written in plain text, and the final summary did not show it. Now the summary ends with "⚠ Still to review: N (left in plain text)" when there are any.
  - The number counts different names: a name found at several places counts once, and a name whose every place is covered by a name that is written (the same text accepted with another type at the same place) does not count, since nothing of it stays in plain text.
  - In English, the window reads "Names still to review", with "Continue anyway" and "Cancel". Detection, the mapping database and its schema do not change, and no accuracy figure changes.

- **Command line: a name you correct or retype in an Excel or CSV file is now replaced (Story 10.15).** A name corrected with [E] or retyped with [T] (or both, or corrected and then given your own pseudonym with [C]) was left in clear in its cell, while its pseudonym was stored in the mapping database. This was in every earlier version. Now it is replaced in its cell, at every place of its group, with the pseudonym stored for it. A run where a name you validated cannot be placed in its cell now stops with an error, before the output file is written and before any pseudonym is stored. Where a name you correct partly overlaps another name (one you accepted, one already in the mapping database, or another name you typed), the whole span now takes the pseudonym of the name you corrected, so nothing of either stays in clear; this also fixes text documents, where it happened in earlier versions.

- **Command line: a name you add with [A] is now replaced at every place (Story 10.15).** It was replaced only at the first place found, and in Excel and CSV files at no place, while its pseudonym was stored; the first place could even be inside a longer word. This was in every earlier version. Now every place of that name and type is replaced: every occurrence of the text you typed as a whole word, in the text or in every cell. A name inside a longer word is not replaced, and a hyphen joins words: a name inside a hyphenated word, such as « Saint-… », is not replaced; add the whole hyphenated word if it is a name. A place where the detector found the same name with the same type keeps the decision you made there. Where the name you add partly overlaps another name, the whole span takes the pseudonym of the name you added, so nothing of either stays in clear. Detection, the database schema and the accuracy figures do not change.

- **Command line: a document with no new name to review now asks whether to add a name the detector missed (Story 10.18).** Since v1.0.0, `process` and `batch` one file at a time wrote such a document without any review when the detector found no name in it, or only names already in the mapping database, so a name it missed could not be added with [A]; the screen said "All entities have existing mappings. Skipping validation." even when nothing was found. Now the command line says which case it is and asks « Add a name the detector missed before the file is written? »: with y you add names as with [A] (every place of each name), and with n the file is written as before. With `--entity-types`, the lines speak of the selected types. In `batch` one file at a time, the question is asked for each such file.
  - For scripts: a run with no input (closed stdin, `< NUL` or `< /dev/null`, or a pipe that runs out) now stops for such a document, writes nothing for it and shows "NoAnswerError: No answer could be read, …"; in a batch that file fails and the next one is processed, or, with `--no-continue-on-error`, the batch stops at that file. Piping the answer still works: `n` writes the file as before; `y` followed by each name, its type and the next answer adds them.
  - The CLI reference gave `batch --workers` a default of 1; the default is 4, and only `--workers 1` shows the review. It also listed a `batch --stop-on-error` option, which does not exist (typing it gives "No such option"); it now names the real option, `--no-continue-on-error`. Corrected in English and French.
  - Detection, the database schema and the accuracy figures do not change.

- **Desktop app: a running batch is never mixed with another run or lost, and a document is written exactly as you confirmed it (Story 10.14).**
  - While a batch runs, from "Démarrer" until its summary, every way of opening a document or a folder now shows the window "Lot en cours" and opens nothing: File › "Ouvrir un document..." (Ctrl+O), "Ouvrir un dossier..." (Ctrl+Shift+O) and "Fichiers récents", and on the home screen the "Ouvrir un dossier" button, the drop zone and the recent files. Its button "Revenir au lot" brings back the batch where it waits, with your review as you left it. To stop a batch, "Annuler le lot" works as before.
  - Before, a second batch could start beside the first and mix with it: a document could be written with the other batch's review, leaving a name in plain text. Opening a document left the batch waiting with no way back, and the home screen's button dropped the batch, so "Annuler le lot" could no longer stop it. Each batch run's messages, kept reviews and results are now tied to that run, so a late message from an earlier run is ignored.
  - A change made in the review while a document is written (a correction, an undo, a type change) no longer changes what is written: the document is written with the list you confirmed. While it is written, the text, the list and the review's keyboard shortcuts are disabled; they come back if writing fails. Before, a correction made at that moment could leave part of a name in plain text while the full name was stored. This was also in v2.2.0.
  - In English, the window reads "Batch in progress" with "Back to the batch", and the review screen's "Annuler le lot" button (and its confirmation window's title and button) now reads "Cancel batch", as on the batch screen. Detection, the mapping database and its schema do not change, and no accuracy figure changes.

- **Names whose accents are stored as a separate mark (Story 10.20).** Some PDFs and programs store an accented letter as the plain letter followed by a separate accent mark; it looks the same on screen, but the app treated such a name as a different name from the same name written the usual way. Such a name could be cut by the detector (« Mme Zórbalia » found as « Mme Zo », the end of the name left in the written file), keep the letters « Me » of a name such as « Mélora » in clear before its pseudonym, be reported « not found » with [A], be left partly in clear by a correction (in the command line and in both desktop reviews), be shown as two names in the review, get a second pseudonym in a later file, and not be found, or be only partly erased, by `delete-mapping`; the searches of `list-entities`, `list-mappings` and the desktop app did not find it. All of this was already so in v2.2.0, except the « Mme Zo » cut, which was never released. Every file read, every name you type and every comparison with your saved names now use the usual (composed) form of accented letters, so a document storing its accents apart is now detected exactly as the same document written the usual way. Written files therefore come out in that form: the same look, different bytes, also where no name was replaced. Names an earlier version saved with a separate mark, or saved wrongly because of it (« Maître » kept in front, letters lost), are still found, reused and erased, except a name that lost its last letters; nothing in your database is rewritten. A custom pseudonym equal to a name an earlier version saved wrongly, a name cut at its end included, is refused. When the same name was saved both ways, later files use the pseudonym saved the usual way; `delete-mapping` with the name lists and erases both, and its screen now reads « You are about to delete the following N saved pseudonyms (all of this name, whatever its type or its capitals): ». Detection, the database schema and the accuracy figures do not change.

- **Desktop app: a name you add by hand is now replaced at every place (Story 10.17).** A name you added by selecting it in the document ("Ajouter comme entité") was replaced only at the place you selected, while its pseudonym was stored in the mapping database: its other places stayed in clear. This was in every earlier version. Now every place of that name and type in the document is replaced: every occurrence of the selected text as a whole word, including where it is written with other capitals (« ZORBAL » for « Zorbal »), and where it is written entirely in capitals without its accents (« HELENE » for « Hélène »), but never in a word written entirely in small letters (adding « Petit » leaves « petit »). A name inside a longer word is not replaced, and a hyphen joins words: a name inside a hyphenated word, such as « Saint-… », is not replaced; the place you selected always is. A place where the detector found the same name with the same type keeps the decision you make there. In single-document validation the added name is one row and its highlights show every place; in batch validation each place gets its own row. One undo removes the name at every place. Where the name you add partly overlaps another name that is written, the whole span takes the pseudonym of the name you added, so nothing of either stays in clear. Also fixed: a name you corrected so that it partly overlaps another name being written (for example « Quentrix » corrected to « Zorbal Quentrix » next to « Vorlan Zorbal ») left part of a name in clear, while both pseudonyms were stored (every earlier version); now the whole span takes the corrected name's pseudonym. The command-line validation is Story 10.15. Detection, the database schema and the accuracy figures do not change.

- **Names written in capitals, and deleting a name across capitals (Story 10.19).** In the command line, a name you add with [A] is now also replaced where it is written with other capitals (« ZORBAL », or « Vorlan ZORBAL » for « Vorlan Zorbal »), and in capitals without its accents (« HELENE » for « Hélène »), never in a word written entirely in small letters: adding « Petit » never replaces « petit ». Those places stayed in clear in every earlier version, and the command line could even say that every place was already in the review. A name you correct in the review now also covers its places written in capitals: « ZORBAL QUENTRIX », corrected as « Zorbal Quentrix », was written « [pseudonym] QUENTRIX », already in v2.2.0; in the desktop app's batch review, the correction also reaches the same name written with other capitals, except a place you rejected on its own. In the command-line review, a name written in capitals without its accents (« VORLENE » beside « Vorlène ») is now shown with the name, as one name, so one correction covers both; the desktop app's reviews reach it too. `delete-mapping` with a name now also deletes the saved pseudonyms of the same name written with other capitals or in capitals without its accents, listed with the others before you confirm, each with its own erasure entry; earlier versions kept them. After `delete-mapping --id`, the line about the others left says « mapping » instead of « row » (« 1 other mapping with the same name remains (type: ORG). »). Names that differ only in capitals still get one pseudonym each. Detection, the database schema and the accuracy figures do not change.

- **One name, one pseudonym, when documents are saved at the same moment (Story 10.22).** `gdpr-pseudo batch` runs several documents at once (4 by default). When two of them met the same new name (a person, a place or an organisation) at the same moment, each chose a pseudonym, the mapping database kept one, and the other document's output file was written with a pseudonym the database never saved: the name appeared under two pseudonyms across the batch, that file could not be traced back through the database, and its pseudonym could later be given to someone else. The same happened to a first or last name written alone, and two different names could be saved with one pseudonym (with the `neutral_id` theme, « PER-001 » for both). It was already so in v2.2.0. Now a document chooses and saves its pseudonyms while no other document can: the next one waits, then reuses what was saved. The same holds when the desktop app and the command line work on one mapping database at the same time; there, a pseudonym you chose in the desktop review is either saved and used by both, or refused with the usual « can no longer be used » message when the other program saved first, and nothing is written for that document. This never left a name in clear. Every program working on a mapping database now also waits for another one's write as long as a batch document does, where it failed after 5 seconds, so a deletion made while a batch runs keeps its erasure record and an import no longer leaves rows out. A failed `import-mappings` line in the log no longer holds the name, nor do three internal error messages. Detection, the database schema and the accuracy figures do not change.

- **One rule for a name's forms (Story 10.21).** A name of two words or more is now found wherever its letters are written, whatever their accents and capitals, in small letters too: « Élorine du Prélis » reaches « ÉLORINE DU PRÉLIS », « Elorine du Prelis » and « élorine du prélis ». This holds when you add a name, correct one, in the review's grouping, in the desktop's batch review and in delete-mapping: deleting « Zélvine Vorlanne » also deletes a saved « Zelvine Vorlanne », and the rows earlier versions saved damaged for it. When you add or correct such a name, the places it reaches take its pseudonym: two people whose names of two words differ only by an accent then share it, and an ordinary two-word phrase written like the name is replaced with it. Two writings the detector finds whole and you accept as they are keep a pseudonym each, as before. A name of one word is found as before: « Barre » never reaches « Barré », « Petit » never « petit ». So when you correct a name the review found only in part (« Élorine du Prélis » found as « Élorine ») with its full name, however you type its accents and capitals, the correction covers the whole name where it is written with the same spaces between its words as you type them; it covered only the part found, leaving « du Prélis » in clear beside the pseudonym, already in v2.2.0. Detection, the database and the accuracy figures do not change.

- **Two runs creating the same new mapping database at once no longer lose it (Story 10.5).**
  - Two runs that create the same new mapping database at the same moment no longer lose it. The first run's database (its mappings and passphrase setup) is always kept; the second run stops with "Database already exists". Before, on Linux and macOS, the second run could delete the database the first one had just created; on Windows, it stopped with an unexpected file-access error.
  - A failed or interrupted (Ctrl+C) database creation no longer leaves a partial database, or its `-wal`/`-shm` files, behind.
  - **Upgrading:** this fix does not change existing databases. Story 10.7 converts them once to schema version 1.1.0 (see "Same name, two types: separate pseudonyms (Story 10.7)" above). No action needed for this fix.

- **A hard-wrapped name keeps one pseudonym; the wrapped-name join is faster (10.3a QA follow-up).**
  - **One key per name.** The mapping key now turns every run of whitespace (line break, tab, no-break space, repeated spaces) into one space, after titles (and, for places, prepositions) are stripped. "Zorbalia⏎Quentrix", joined by the 10.3a hard-wrapped-name rule, and "Zorbalia Quentrix" now share one mapping row and one pseudonym. Before, the wrapped spelling got a row of its own and, through the pseudonym collision check, a second pseudonym for the same person. The validation preview and the known-entity check use the same key, so the preview matches the output.
  - **Speed.** The wrapped-name join no longer scans the whole candidate list once per person name. With 8,000 person candidates it took 4.9 s and now takes 0.04 s or less (same machine). Its output is unchanged.
  - **Detection is unchanged.** The main-corpus detections are identical (2,263), and CI accuracy run `37506971042` matches `37480506234` (main) on all eight metric lines, held-out included.
  - **Upgrading: pseudonym continuity.** This story does not change the mapping schema; Story 10.7 does: one row per name and type, schema version 1.1.0, and existing databases are converted once (see "Same name, two types: separate pseudonyms (Story 10.7)" above).
    - Names previously stored with unusual spacing (no-break space, line break, tab, double space) receive a new pseudonym once after upgrading; single-space names are unaffected. Every main-corpus detection has a single-space key.
    - After that one change the new pseudonym is stable, whichever spacing a later document uses. New rows are always stored with single spaces. The old rows stay in the database but are no longer applied. Check such names during validation of the first documents processed after the upgrade.

- **Accuracy benchmark repaired, held-out set added (Story 10.1, benchmark-only, same detector).**
  - The 25 annotation files were repaired by hand under written, approved guidelines (`tests/test_corpus/annotations/GUIDELINES.md`). This covers 96 truncated names, junk labels, missing organisations and places, and nested places in organisation names. Every edit is logged in `docs/qa/10.1-annotation-change-log.md`.
  - Ground truth: 1,737 → 2,215 entities.
  - CI accuracy run `37189862679` (vs `37013929807` on the old ground truth, same detector): F1 58.53% → 72.70% (P 48.42% → 66.69%, R 73.98% → 79.91%); PERSON 72.93% → 88.68%, LOCATION 44.99% → 67.83%, ORG 12.85% → 39.61%. LOCATION recall fell from 88.71% to 80.99% because 139 LOCATION annotations were added.
  - A separate six-document held-out set, never used for tuning, is scored on its own: held-out F1 61.51% (P 53.53%, R 72.29%), same run.
  - `scripts/auto_annotate_corpus.py`, the source of the truncations, is retired.
  - New tests guard annotation integrity and held-out leakage.

- **The accuracy benchmark now scores entities the way the app handles them.** The app strips titles and prepositions before pseudonymizing ("Mme Isabelle Moreau" → "Isabelle Moreau", "à Paris" → "Paris"), but `tests/accuracy` compared raw text, so each such correct detection counted as a false positive plus a false negative. The scorer now applies the same normalization (`strip_french_titles`, plus `strip_french_prepositions` for LOCATION). Same detector, same corpus: F1 32.34% → **58.53%** (precision 48.42%, recall 73.98%); PERSON 72.93%, LOCATION 44.99%, ORG 12.85%.

- **Documentation accuracy figures corrected again.** The v2.2.0 docs update (#76) replaced the ~60% F1 claim with ~32%, calling the Story 5.3 figure wrong. That was itself wrong: ~32% was a strict-scoring artefact. README, FAQ, index and tutorial (EN + FR) now state the reproducible 58.53% and explain the scoring change.

- **`import-mappings`: the option that asks for each duplicate is now named correctly.** The documentation (CLI reference and tutorial, EN + FR) and the command's docstring named a `--prompt-duplicates` option that does not exist; they now name `--no-skip-duplicates`, the option `gdpr-pseudo import-mappings --help` lists.

---

## [2.2.0] - 2026-09-29

### Added

- **Choose the spaCy model.** `--model` and `pseudonymization.model` now accept any spaCy package name (e.g. `en_core_web_trf` for English) in addition to `spacy`, which still selects the French `fr_core_news_lg`. Previously the value was only written to the audit log and the French model was always loaded, so using another language required editing the source. Unknown values (e.g. `--model english`) are rejected instead of silently falling back to French. The model choice affects NLP detection only; regex patterns, dictionaries and pseudonym libraries remain French.

- **Change an entity's type during validation (`[T]`).** A person detected as LOCATION or ORG can be retyped in place (PERSON / LOCATION / ORG) instead of being rejected and re-added by hand. Applies to every occurrence in the group.

- **`build-executables` can be dispatched for a specific version.** `workflow_dispatch` now takes an optional `version` input, stamped into installer internals and artifact names. Blank keeps the previous behaviour exactly (derive from the tag ref, else `dev`). This makes it possible to rebuild installers for an already-published release without moving its tag — moving a tag would re-trigger `release.yaml`, which fails against an already-published PyPI version. Used to backfill v2.1.3's installers.

### Removed

- **macOS Intel (x86_64) DMG is no longer published.** GitHub no longer serves `macos-13` Intel runners — a job targeting that label is accepted and then never assigned (verified: it sat queued indefinitely while `build-macos-arm64` and `build-linux`, dispatched in the same run at the same second, both completed). The remaining option, cross-building from an Apple Silicon runner via `arch -x86_64`, does not work: `setup-python` installs an arm64 interpreter on `macos-14`, so `venv_x86` is an arm64 environment holding arm64 wheels, and PyInstaller correctly refuses it with `IncompatibleBinaryArchError: cryptography/hazmat/bindings/_rust.abi3.so is incompatible with target arch x86_64 (has arch: arm64)`. The `build-macos-x86_64` job has been removed rather than left permanently failing. **Intel Mac users: `pip install gdpr-pseudonymizer` — both the CLI and the GUI work.** Releases now ship Windows, Linux and macOS Apple Silicon.

### Changed

- **Regex name patterns accept non-French letters and hyphenated names after titles.** Letter classes in `detection_patterns.yaml` now cover Latin-1 and Latin Extended-A (í ñ ø å ş ı ł č š ž ő…) instead of French accents only, so "María" is no longer cut to "Mar" and "Yılmaz" to "Y". The title pattern accepts hyphenated names ("Dr. Marja-Liisa Mikkola", "Dr. Fatima Al-Mansoor").

### Fixed

- **A fresh `pip install` crashed on import.** `pyproject.toml` allowed SQLAlchemy `^2.0.0`, so pip now resolves SQLAlchemy 2.1, which rejects `mapped_column()` receiving both `default=` and `insert_default=`. Every command failed with `ArgumentError`, including `gdpr-pseudo --help` (v2.1.3 installed from PyPI into a clean environment is affected). CI and the installers were unaffected because they use the locked 2.0.51. The redundant `insert_default=` arguments are removed (the code now also works on 2.1), and SQLAlchemy is capped below 2.1 until CI tests it. **v2.1.3 users hitting this error: `pip install "sqlalchemy<2.1"`.**

- **Editing an entity with `[E]` no longer erases neighbouring text.** The edited text kept the original span's offsets, and replacement is offset-based: trimming "Thanks, Aino" to "Aino" still replaced all of "Thanks, Aino", deleting "Thanks, " from the output. The span now moves to where the edited text sits (shrinking or extending it); if the text is not found next to the original span, the original offsets are kept as before.

- **The audit log records the NLP model actually used.** Every operation was logged as `spacy-unknown`; it now records e.g. `fr_core_news_lg-3.8.0` or `en_core_web_trf-3.8.0`.

- **"Last, First" matching no longer turns any "Word, Word" pair into a PERSON.** `last_first_names` matched "Merci, Jean", "Weber, Directeur" (a surname followed by a job title), "Paribas, Crédit" and, on English text, "Thanks, Aino". During validation these spans overlap the real name, so editing them with [E] deleted the neighbouring word. The pattern now requires the part after the comma to be a known first name (new `require_known_first_name` option, checked against the name dictionary). "Dubois, Jean-Marc" and "Martin, Sophie" still match.

- **Entity spans no longer carry timestamps or stray punctuation at their edges.** Some NER models (seen with `en_core_web_trf` on meeting transcripts) return spans such as "Aino Virtanen 24:85:01". Because mappings are keyed on the full entity text, every timestamp created a separate entity and a separate pseudonym. `HybridDetector` now trims letterless tokens from PERSON span edges, and timestamps/punctuation from ORG and LOCATION edges, before merging (ORG/LOCATION keep bare numbers such as "Studio 54").

  Accuracy (25-document benchmark): F1 31.79% → 32.34%, precision 25.38% → 26.75%, false positives 2,173 → 1,944. Measured recall falls 42.54% → 40.88%, but that drop comes from contaminated ground truth, not from lost detections: 36 of the 37 comma-containing annotations are artefacts of the old pattern ("Mesdames, Messieurs", "Oui, Auto"). With them excluded, recall is unchanged. See `docs/qa/ner-accuracy-report.md`.

- **A failing platform no longer strips every installer from a release.** `upload-release` was gated on all four build jobs succeeding, so one broken matrix cell skipped the upload entirely — which is why v2.1.3 published to PyPI successfully and still shipped a GitHub Release with zero assets, where v2.1.1 shipped four. It now runs under `if: always()` (which still waits for every build job to finish; it only stops one failure from skipping the upload), attaches whichever installers were produced, emits a warning annotation naming any that are missing, and fails only if no platform produced anything at all.

- **The x86_64 dependency install was silently producing a broken environment.** Recorded for the archaeology, since the job itself is now gone: torch has no macOS x86_64 wheels from 2.8 onward and reached this project only transitively, through `stanza` in the dev group. Poetry does not skip an unresolvable package — it aborts the entire install, leaving every package sorting after `torch` uninstalled. The casualty was `wasabi`, which `thinc` imports, so the build died on `ModuleNotFoundError: No module named 'wasabi'` while appearing to blame spaCy. The step's `|| true` suppressed the exit code but not the damage. Installing with `--without dev` resolved it and let the build proceed to the arch check above, which is what exposed the real, unfixable problem.

  Regression window: the install break dates to the torch 2.13.0 bump in v2.1.2 (2026-07-26). v2.1.1 (2026-04-27) was the last release to ship a complete asset set.

---

## [2.1.3] - 2026-09-19

**GDPR Pseudonymizer v2.1.3 — Security Patch**

Dependency security update resolving 2 Dependabot alerts (2 High, one CVE). No source code changes; no functional changes.

### Security

- **cryptography `>=48.0.1,<49.0.0` → `>=50.0.1,<51.0.0`** (Dependabot #46 direct / #45 transitive, High) — GHSA-g6cj-pr64-35w5 / CVE-2026-69247: `pkcs7_decrypt_der`, `pkcs7_decrypt_pem` and `pkcs7_decrypt_smime` report `EnvelopedData` decryption failures in distinguishable ways — one of them disclosing the exact length recovered from the RSA operation — and the same distinction is observable by timing. An application that decrypts attacker-supplied `EnvelopedData` and reflects the outcome hands the attacker a Bleichenbacher oracle against the content-encryption key. Introduced in 44.0.0, fixed in 50.0.0 (RFC 3218 mitigation: the content-encryption algorithm is now resolved before the private key is used, and a random key of the expected length is substituted on failure so all paths perform identical work).

  **Reachability: the vulnerable API is never called by this project.** Unlike the v2.1.2 advisory (a vulnerable OpenSSL bundled in the wheel, which affects every consumer regardless of API use), this is an API-specific CVE. The project's entire `cryptography` surface is three imports in `gdpr_pseudonymizer/data/encryption.py` — `AESSIV`, `PBKDF2HMAC` and `SHA256` — and `grep` over the codebase returns zero hits for `pkcs7`, `PKCS7` or `EnvelopedData`. Exploitation additionally requires a service that auto-decrypts untrusted `EnvelopedData` at high volume, such as an S/MIME gateway; this is a local-first CLI and desktop tool. **Runtime risk to this application is nil.**

  **The bump is for downstream installers, and it is the whole point.** The published 2.1.2 metadata capped `cryptography` at `<49.0.0`, which sits entirely inside the advisory's vulnerable range (`>=44.0.0,<50.0.0`). Every `pip install gdpr-pseudonymizer` therefore resolved to a vulnerable `cryptography` with no upgrade path available to the user — the same metadata trap v2.1.2 fixed for the previous advisory. Raising the constraint is the fix; the reachability analysis above explains why no code change accompanies it.

- **Lockfile impact is exactly one package.** `poetry lock` under Poetry 2.2 preserves unrelated pins by default; the regenerated `poetry.lock` changes `cryptography` 48.0.1 → 50.0.1 and nothing else. No transitive upgrade, no downgrade, no collateral churn.

### Verified

- `cryptography.__version__` reports 50.0.1 in the project environment
- `AESSIV`, `PBKDF2HMAC` and `SHA256` imports resolve unchanged on the new major (48 → 50 spans two majors; no API break on this surface)
- Vault encryption re-verified on 50.0.1: encrypt/decrypt round-trip preserves plaintext, no plaintext leakage into ciphertext, and the AES-SIV deterministic property (same plaintext + key → same ciphertext) still holds — the property compositional pseudonymization depends on
- `tests/unit/test_encryption.py` + `tests/integration/test_encrypted_database_integration.py`: 35 passed
- Local quality gates (Windows, Python 3.11): black, ruff, mypy all pass (102 source files, no issues)
- `poetry check --lock` exit 0 — lock consistent with `pyproject.toml`
- Dependabot open alerts: 2 → 0 (code scanning: 0 open; secret scanning: 0 open)

---

## [2.1.2] - 2026-07-26

**GDPR Pseudonymizer v2.1.2 — Security Patch**

Dependency security update resolving 21 Dependabot alerts (13 High, 6 Medium, 2 Low). No source code changes; no functional changes.

### Security

- **cryptography `>=46.0.5,<47.0.0` → `>=48.0.1,<49.0.0`** (Dependabot #28 direct / #30 transitive, High) — GHSA-537c-gmf6-5ccf: vulnerable OpenSSL bundled in the published `cryptography` wheels. Unlike an API-specific CVE, this affects every consumer of the wheel regardless of which APIs are called, so no "vulnerable API not invoked" exemption applies — the constraint bump is the fix. **This is the only change visible to `pip install` users:** the published 2.1.1 metadata pinned `cryptography<47.0.0`, holding installations inside the vulnerable range with no upgrade path. Vault encryption re-verified on 48.0.1 (Fernet encrypt/decrypt round-trip).
- **Lockfile bumps — reach users via the standalone executables, which bundle the resolved environment:** Pillow → 12.3.0 (13 alerts: 10 High, 3 Medium — heap overflow in `ImageCmsTransform.apply()` plus decoder CVEs; reaches the project transitively through the optional `pdfplumber` extra), stanza → 1.14.0 (CVE-2026-54499, High), torch → 2.13.0 (3 alerts), idna → 3.18 (CVE-2026-45409), pymdown-extensions → 11.0.1 (CVE-2026-46338, docs toolchain). These are dev/transitive dependencies not declared in the published package metadata, so `pip install` resolution is unaffected by them.

### Fixed

- **CI: mypy `python_version` 3.9 → 3.10** in `mypy.ini` — the torch 2.13 bump exposed that mypy at 3.9 cannot parse `match` statements in torch's source, failing the quality gate. 3.10 is the project's minimum supported version (matches `requires-python` and the black/ruff `py310` targets). Note: the root `mypy.ini` takes precedence over `[tool.mypy]` in `pyproject.toml`, which is therefore dead configuration.

### Changed

- **Added `.gitattributes`** normalizing line endings to LF, ending the CRLF churn produced by mixed Windows/WSL editing (working tree reported ~780 spuriously modified files).
- **`test_internal_links_no_warnings`** now matches real mkdocs `WARNING` log lines instead of any occurrence of the substring "warning", which the Material for MkDocs 9.7.7 promotional banner tripped.

### Verified

- Local quality gates (Windows): black, ruff, mypy all pass; pytest 1819 passed / 9 skipped / 2 xfailed
- CI on `426b6eb`: Code Quality, CodeQL and the full 4-cell test matrix (Ubuntu 3.10/3.11, macOS 3.12, Windows 3.12) all green
- Dependabot open alerts: 21 → 0

---

## [2.1.1] - 2026-04-27

**GDPR Pseudonymizer v2.1.1 — Security Patch**

Lockfile-only security update addressing 2 Dependabot alerts. No source code changes; no functional changes.

### Security

- **lxml 6.0.2 → 6.1.0** (Dependabot #20, High) — Patches CVE for XXE to local files via default configuration of `iterparse()` and `ETCompatXMLParser()`. Audit confirmed the vulnerable APIs are not invoked anywhere in the GDPR Pseudonymizer codebase; lxml is a transitive dependency via `python-docx`. Bump applied as defense-in-depth.
- **python-dotenv 1.2.1 → 1.2.2** (Dependabot #19, Medium) — Patches symlink-following vulnerability in `set_key()` allowing arbitrary file overwrite via cross-device rename fallback. Audit confirmed `set_key()` is not used; only `load_dotenv()` (read path) is used in development scripts. Bump applied as defense-in-depth.

### Verified

- Local quality gates (Windows): black, ruff, mypy all pass; pytest 1673 passed / 1 skipped / 152 deselected (spaCy tests deselected per known Windows Story 4.6.1 issue)
- CI matrix on PR #68: 9/9 checks green across Ubuntu / macOS / Windows × Python 3.10 / 3.11 / 3.12 (full suite incl. spaCy on Linux & macOS)

---

## [2.1.0] - 2026-03-17

**GDPR Pseudonymizer v2.1.0 — GUI Polish, Excel/CSV Support & NER Accuracy**

### Added

- **Validate-once-per-entity** (Story 7.1, FE-020) — Accepting or rejecting one entity occurrence now applies to all same-text occurrences in the document; undo reverts the entire group
- **"Masquer les validées" toggle** (Story 7.1, FE-019) — New checkbox to hide confirmed/known entities from document highlights, letting users focus on remaining pending entities
- **Keyboard shortcuts help dialog — all groups** (Story 7.2, FE-018) — F1 dialog now lists all shortcut groups: Global, Home, Validation, Navigation Mode, Editor, Results, Batch, Database, Settings. Navigation Mode section includes an explanatory paragraph on how to activate (Enter) and deactivate (Escape) navigation mode.
- **Settings screen shortcuts sync** (Story 7.2, FE-018) — Settings screen shortcuts section is now driven by the same `get_all_shortcuts()` registry as the F1 dialog; always in sync.
- **Database path persistence** (Story 7.2, FE-017) — After selecting, browsing to, or creating a database in the passphrase dialog, the path is persisted as `default_db_path` in `.gdpr-pseudo.yaml` and pre-selected on next launch.
- **English F1 dialog translations** — All shortcut action strings and dialog UI labels in the F1 help dialog are now correctly translated to English when the application language is set to English.
- **Neutral ID pseudonym theme** (Story 7.3, FE-016) — New `neutral_id` theme generating counter-based identifiers (PERSON-001, LIEU-001, ORG-001) with sequential numbering per entity type. Available in CLI (`--theme neutral_id`), GUI settings, and configuration file.
- **Excel (.xlsx) format support** (Story 7.4, FE-015) — Process Excel spreadsheets with cell-aware NER: each cell is independently analyzed, pseudonyms are applied per-cell, and output preserves the multi-sheet .xlsx structure. Requires optional `openpyxl` dependency (`pip install gdpr-pseudonymizer[excel]`). Formulas are read as cached values (not preserved in output).
- **CSV format support** (Story 7.4, FE-015) — Process CSV files with automatic encoding detection (UTF-8/Latin-1 fallback) and delimiter sniffing (via `csv.Sniffer`). Each cell is processed independently through the NER pipeline. Output preserves the .csv format with comma delimiter.
- **Tabular document pipeline** (Story 7.4) — New `TabularDocument`/`CellData` dataclasses, `tabular_reader` and `tabular_writer` modules for structured cell-aware reading and writing of Excel and CSV files. `context_label` field on `DetectedEntity` carries cell reference (e.g., "Sheet1!B3") through the pipeline.
- **NER accuracy — regex expansion & POS disambiguation** (Story 7.5, FE-011/FE-012) — Expanded ORG detection patterns (30 suffixes, 22 prefixes) with 12 new keywords (Syndicat, Chambre, Mutuelle, Coopérative, Ordre, Caisse, Union, Confédération, Agence, Comité, Commission, Ligue). Added spaCy POS-tag disambiguation to geography dictionary matching (PROPN filter prevents false positives on ambiguous names). Added 7 international locations (France, Allemagne, Berlin, Londres, Luxembourg, Madrid, Benelux) to geography dictionary. LOCATION false-negative rate reduced from 27.42% to 12.90%.
- **Quality & compatibility integration tests** (Story 7.6, TD-007) — 15 new integration tests covering keyboard shortcut registry completeness, batch 5-document pipeline, and database threading concurrency. Python 3.13 blocker documented (thinc v9.1.1 lacks cp313 wheels).

### Known Issues

- **Python 3.13 not yet supported** — `thinc` (spaCy's ML backend) does not publish Python 3.13 wheels as of v9.1.1. Since spaCy depends on thinc, the entire NLP stack is blocked. PySide6-Essentials supports 3.13 via stable ABI wheels. The `pyproject.toml` constraint (`>=3.10,<3.14`) already allows 3.13; only the missing thinc wheels prevent it. Will be added once thinc ships cp313 wheels.

### Fixed

- **F1 dialog light-mode readability** — Section headers (Global, Validation, etc.) and table cells were unreadable (dark text on dark background) in light mode. Fixed by adding explicit `QTableWidget`/`QHeaderView` QSS rules to `light.qss`/`dark.qss` and making the `QScrollArea` viewport background transparent so labels inherit the dialog's white background.
- **Tab key navigation clarification** — Tab/Shift+Tab navigate entities only when navigation mode is active (entered via Enter). Outside navigation mode, Tab follows standard Qt focus traversal. The F1 dialog and shortcuts registry now correctly reflect this distinction.

---

## [2.0.0] - 2026-03-03

**GDPR Pseudonymizer v2.0.0 — Desktop GUI, Standalone Executables & Accessibility**

### Added

- **Standalone Executables & Distribution** (Story 6.8) — PyInstaller `--onedir` builds for all desktop platforms:
  - Windows: NSIS installer (`gdpr-pseudo-setup-2.0.0.exe`) with Start Menu shortcuts and uninstaller
  - macOS: DMG disk images for both Apple Silicon (arm64) and Intel (x86_64)
  - Linux: AppImage portable executable
  - CI/CD workflow (`build-executables.yaml`) triggered on `v*` tags, uploads assets to GitHub Release
  - Unified entry point (`scripts/standalone_entry.py`) for frozen bundle detection
  - Code signing infrastructure ready for future certificate integration
  - Bundle size ~896MB uncompressed, <500MB compressed

- **Internationalization & French UI** (Story 6.6) — Complete i18n framework for the GUI:
  - `.qm` compiled translation files for French and English
  - FR/EN language switching in settings with immediate UI update
  - System locale auto-detection on first launch
  - All GUI screens, dialogs, tooltips, and status messages fully translated

- **WCAG 2.1 Level AA Accessibility** (Story 6.7) — Comprehensive accessibility support:
  - Full keyboard navigation across all screens and controls
  - Screen reader support with ARIA-equivalent Qt accessibility labels
  - 4.5:1 minimum contrast ratios verified across all themes
  - High contrast mode theme option
  - Visible focus indicators on all interactive elements
  - Accessibility audit checklist completed

- **Batch Validation Workflow** (Story 6.7.3) — Per-document entity validation during batch processing:
  - Validation toggle checkbox ("Valider les entités par document") on batch selection screen, persisted in config
  - BatchWorker validation pause/resume via QWaitCondition — worker pauses after entity detection, waits for user validation, then finalizes with validated entities
  - ValidationScreen batch mode: "Document X de Y" indicator, Précédent/Suivant navigation (hidden when unavailable), "Annuler le lot" button, "Valider et continuer" / "Valider et terminer" context-aware button text
  - Batch cancel shows proper statuses: "Annulé" for processed docs (output files cleaned up), "Non traité" for unprocessed docs, "Traitement annulé" summary title
  - Pseudonym preview generation per document for validation display
  - Cached validation contexts for prev/next document navigation without re-triggering detection
  - ETA calculation excludes cumulative validation pause time
  - Batch screen reset on re-entry from home screen ("Ouvrir un dossier")
  - 19 unit tests + 2 integration tests; all quality gates pass

- **Database Background Threading** (Story 6.7.2) — All database operations run on background threads for responsive GUI:
  - DatabaseWorker (QRunnable) for list, search, delete, and export operations via QThreadPool
  - Cancel-and-replace strategy for cancellable operations (load, search); non-cancellable operations (delete, export) disable interactive controls
  - Debounced search with persistent QTimer (300ms); threshold-based routing (inline <200 entities, background >200)
  - Thread-safe list passing via shallow copy to search worker
  - ListEntitiesResult dataclass bundles entities + DB metadata in single signal payload
  - Loading indicator (QProgressBar) with accessibility labels and i18n integration
  - Browse button auto-opens database; passphrase dialog pre-selects known DB path
  - Comprehensive error handling with French user-facing messages for all project exception types
  - Performance seed script (`tests/fixtures/seed_large_db.py`) for 1200-entity test databases
  - 38 new tests (22 worker + 16 screen); all quality gates pass

- **Batch Processing & Configuration Management** (Story 6.5) — Batch document processing and database management in the GUI:
  - Batch processing screen with 3-phase workflow (selection → progress → summary):
    - Folder and multi-file selection with file discovery (.txt/.md/.pdf/.docx), excludes `*_pseudonymized*`
    - Output directory field with config default or `{input}/_pseudonymized/` fallback
    - Real-time progress dashboard: overall QProgressBar, per-document QTableWidget with status transitions (En attente → En cours → Traité/Erreur), estimated time remaining
    - Pause/resume and cancel controls with confirmation dialog
    - Summary cards (documents, entities, new/reused, errors) and per-document results table
    - Export batch report as `.txt`
  - Database management screen (Article 17 RGPD compliance):
    - Entity listing with search, type filter (PERSON/LOCATION/ORG), checkbox multi-selection
    - Entity deletion with confirmation dialog and ERASURE audit logging
    - CSV export (entity_id, entity_type, full_name, pseudonym_full, first_seen)
    - Recent databases dropdown (max 5, persisted in config)
    - Database info summary (creation date, entity count, last operation)
  - BatchWorker (QRunnable) with pause/cancel via QMutex/QWaitCondition, continue-on-error mode
  - Settings enhancements: workers spinner (1-8), default theme selector (neutral/star_wars/lotr)
  - `set_context()` navigation pattern for screen-to-screen data passing
  - 40 new tests (31 unit + 2 integration for batch/database, 7 settings tests); 1365+ total tests

- **Visual Entity Validation Interface** (Story 6.4) — Full visual entity review and validation workflow in the GUI:
  - Split processing pipeline: DetectionWorker (NLP detection phase) + FinalizationWorker (pseudonymization phase) for two-phase workflow with validation in between
  - EntityEditor (QTextEdit subclass): color-coded entity highlights by type (PERSON=blue, LOCATION=green, ORG=orange), pseudonym tooltips, binary search O(log n) click detection, context menus (accept/reject/edit/change type/change pseudonym), "Add as Entity" via text selection, keyboard navigation mode (Enter/Tab/Shift+Tab/Delete/Escape), zoom support (Ctrl+/-), hide-rejected toggle
  - EntityPanel sidebar: entities grouped by type with section headers, status icons (pending/accepted/rejected/modified), checkbox multi-selection, bulk actions (accept/reject selection, accept all of type, accept known), pending counter with live updates, "deja connu" badge for known entities, text filter (Ctrl+F)
  - GUIValidationState adapter: wraps core ValidationSession with QUndoStack integration for full undo/redo (Ctrl+Z/Ctrl+Shift+Z), supports individual and composite bulk undo, entity state tracking (pending/confirmed/rejected/modified/added)
  - ValidationScreen with QSplitter layout (65% editor / 35% panel), bidirectional editor-panel sync, toolbar with hide-rejected toggle and find bar, bottom action bar (Retour with confirmation dialog, Finaliser with validation summary), status bar integration
  - First-use contextual hints overlay (3 callout bubbles, dismissible, stored in config)
  - DocumentProcessor public API: `detect_entities()`, `build_pseudonym_previews()`, `finalize_document()` methods for split-phase processing
  - 72 new tests (66 unit + 6 integration) across 7 test files; all quality gates pass

- **Document Processing Workflow** (Story 6.3) — Full single-document pseudonymization pipeline in the GUI:
  - PassphraseDialog with auto-detect of existing `.gdpr-pseudo.db` files, session caching, and "Create new" option
  - ProcessingWorker running in background thread (QRunnable + WorkerSignals bridge) — GUI stays responsive
  - Three-phase progress display: file reading (0-10%), model loading (10-40%), NLP detection (40-100%)
  - spaCy model auto-detection and download with progress indicator (ModelManager + ModelDownloadWorker)
  - Processing screen with entity summary, zero-entity warning, time estimate, and step indicator integration
  - Results screen with pseudonymized document preview, entity type breakdown (PERSON/LOCATION/ORG with color indicators), pseudonym highlighting, and "Enregistrer sous..." save dialog
  - Error handling: corrupt files, unsupported formats, empty documents, password-protected PDFs, incorrect passphrase
  - 45 new GUI tests across 5 test files (122 total GUI tests); all quality gates pass

- **GUI Application Foundation** (Story 6.2) — PySide6-based desktop application shell for v2.0:
  - Main window with menu bar (Fichier, Affichage, Outils, Aide), status bar, and keyboard shortcuts (Ctrl+O, Ctrl+Q, Ctrl+,, F1, F11)
  - Light/dark theme system with QSS stylesheets and persistent preference
  - Home screen with drag-and-drop zone (.txt, .md, .pdf, .docx), recent files list, batch processing card
  - Settings screen with auto-save: theme, language, processing defaults, batch options, shortcuts reference
  - 4-step progress indicator widget (single/batch modes) with custom QPainter rendering
  - Toast notification system, confirmation dialogs (destructive/proceeding/informational)
  - Global exception handler with structlog logging and user-friendly error dialog
  - Application icon set (16/32/48/256/512 PNG + ICO), splash screen
  - `gdpr-pseudo-gui` entry point, PySide6-Essentials ~6.7.0 as optional dep (`pip install gdpr-pseudonymizer[gui]`)
  - 77 GUI unit tests (pytest-qt) across 9 test files; startup time 1.706s (<5s threshold)

### Changed

- **Core Processing Hardening & Security** (Story 6.7.1) — Security and quality improvements to the core processing pipeline:
  - **PII sanitization (SEC-001):** New `_sanitize_error_message()` strips quoted strings and capitalized name sequences (French accent-aware) from exception messages before logging/audit. Applied to all 3 PII leak vectors in `document_processor.py`
  - **Typed exception handling (EXC-001):** Replaced bare `except Exception` with typed catches — `(ValueError, RuntimeError)` in `_build_pseudonym_assigner`, `(OSError, AttributeError, ImportError)` in `_get_model_version` — with `logger.warning` instead of silent fallback
  - **DRY refactoring (DRY-001):** Extracted `_normalize_entity_text()` static method, eliminating 3 identical strip_titles/strip_prepositions code blocks
  - **Per-document entity type counts:** Added `entity_type_counts` field to `ProcessingResult` and `_ResolveResult`, populated during entity resolution
  - 26 new tests (10 sanitization, 10 GUI-phase methods, 4 error cases, 2 integration with real SQLite)

### Fixed

- **Wrong passphrase locks out retry**: Cached passphrase was stored before validation — entering a wrong passphrase with "Mémoriser" checked caused all subsequent attempts to silently reuse the bad passphrase. Fixed by clearing cache on `ValueError` (database screen) and on auth-related worker errors (batch screen).
- **Naive/aware datetime mismatch**: `datetime.now(timezone.utc)` (aware) subtracted from naive DB timestamps caused `TypeError`. Fixed by making naive timestamps aware before subtraction.
- **QTableWidget checkboxes invisible in light mode**: `QTableWidget::indicator` styles were missing from both QSS themes (only `QListWidget::indicator` was styled). Added indicator styles for both light and dark themes.
- **QSpinBox invisible text in light mode**: Workers spinner had no explicit QSS styling, inheriting a dark fill. Added `QSpinBox` to input field selectors in both themes.
- **DATA-001**: Entity type counts in ProcessingWorker now count from detected entities list instead of querying entire DB, showing accurate per-document counts instead of cumulative DB totals
- **THREAD-001**: Added cancellation flags to DetectionWorker and FinalizationWorker; cancel buttons now stop workers early between processing phases
- **QSS theme rendering** — Fixed black stripes in light mode on Settings and Home screens caused by QScrollArea forcing `autoFillBackground(True)` on content widgets when QSS overrides the native palette. Added QProgressBar, QStackedWidget, QFrame, and QScrollArea container styles to both light and dark QSS theme files.
- **Empty-string decrypt crash** (Story 6.7.2): `EncryptionService.decrypt("")` now returns `""` instead of crashing with `InvalidTag` from `AESSIV.decrypt(b"", None)`. Affects databases with raw empty strings in encrypted fields.
- **Silent exception swallowing** (Story 6.7.2): `DatabaseWorker` catch-all handlers now log `repr(e)` and `type(e).__name__` instead of empty `str(e)` for exceptions like `cryptography.exceptions.InvalidTag` that have no message.

### Known Limitations

- **UI-001**: Minor layout issues at 200% DPI scaling (all functionality accessible)

### Breaking Changes

None. v2.0.0 is fully backwards compatible with v1.x. Existing mapping databases, configuration files, and CLI workflows continue to work without modification.

---

## [1.1.0] - 2026-02-15

### Added

- **GDPR Right to Erasure** (Story 5.1) — `delete-mapping` command for GDPR Article 17 compliance. Delete specific entity mappings by name or UUID with passphrase verification, confirmation prompt, and ERASURE audit log entry. New `list-entities` command for erasure workflow (shows entity ID, type, pseudonym, first seen date). Optional `--reason` flag for documenting erasure rationale. `--force` flag to skip confirmation in scripted workflows.
- **Gender-aware pseudonym assignment** (Story 5.2) — Automatically detects French first name gender from a 945-name dictionary (470 male, 457 female, 18 ambiguous) and assigns gender-matched pseudonyms. Female names get female pseudonyms, male names get male pseudonyms, and ambiguous/unknown names fall back to the combined list. Supports compound names (e.g., "Marie-Claire" detected as female via first component).
- **GenderDetector module** (`gdpr_pseudonymizer.pseudonym.gender_detector`) — Standalone gender detection class with lazy-loaded INSEE-sourced French name dictionary.
- **Gender lookup data** (`french_gender_lookup.json`) — Built from neutral.json pseudonym library and french_names.json, licensed under Etalab Open License 2.0 (compatible with MIT).
- **NER accuracy improvements** (Story 5.3) — F1 score improved from 29.74% to 59.97% (+30.23pp) through annotation cleanup, regex pattern expansion, and French geography dictionary.
  - Ground-truth annotation cleanup: removed 118 garbage/duplicate annotations, fixed ORG/PERSON mislabeling, aligned title stripping with detection output (1,855 → 1,737 entities)
  - LastName, FirstName regex pattern for reversed name formats (e.g., "Dubois, Jean-Marc")
  - Expanded ORG detection: 18 suffixes (SA, SARL, SAS, SASU, EURL, SNC, SCM, SCI, GIE, EI, SCOP, SEL, Association, Fondation, Institut, Groupe, Consortium, Fédération) and 10 prefixes (Société, Entreprise, Cabinet, Groupe, Compagnie, Association, Fondation, Institut, Consortium, Fédération)
  - French geography dictionary: 100 cities, 18 regions, 101 departments for standalone location detection
  - PERSON recall: 34.23% → 82.93% (+48.70pp), ORG FN rate: 65.71% → 48.09% (PASS), LOCATION FN rate: 36.59% → 33.06% (improved)
- **French documentation translation** (Story 5.4) — `README.fr.md` with full French translation and language toggle. French user guides: `installation.fr.md`, `tutorial.fr.md`, `faq.fr.md`, `troubleshooting.fr.md`. MkDocs i18n via `mkdocs-static-i18n` plugin with FR/EN toggle on documentation site.
- **PDF/DOCX input format support** (Story 5.5) — Process PDF and DOCX documents directly without manual conversion. Text extraction via `pdfplumber` (PDF) and `python-docx` (DOCX) as optional extras. Install with `pip install gdpr-pseudonymizer[formats]` (or `[pdf]`/`[docx]` individually). Output is always `.txt` (plaintext); format preservation planned for v1.2+. Scanned/image-based PDFs produce a warning; OCR is not supported. Both `process` and `batch` commands accept `.pdf` and `.docx` files with auto-detection from extension.
- **CLI polish & minor enhancements** (Story 5.6):
  - Context cycling dot indicator in validation UI: displays `● ○ ○ ○ ○` dots showing current context position with `[Press X to cycle]` hint. Truncated format (`○ ○ … ● … ○ ○`) for >10 contexts.
  - Batch operations feedback with entity count: after Shift+A/R, displays count of affected entities and total occurrences (e.g., `✓ Accepted all 15 PERSON entities (42 total occurrences)`). Accept uses green highlight, reject uses cyan.
  - CI benchmark regression gate: `pytest-benchmark` entity-detection benchmark added to CI pipeline with `--benchmark-json` artifact upload (30-day retention) and `--benchmark-max-time=60` guard.

### Changed

- Version bumped from 1.0.7 to 1.1.0

---

## [1.0.6] - 2026-02-11

### Fixed

- Bundle data files (detection patterns, name dictionary, pseudonym libraries) inside the package so they are included in pip-installed wheels. Previously these files used CWD-relative paths and were missing from pip installs, causing `FileNotFoundError` on `gdpr-pseudo process`.

---

## [1.0.5] - 2026-02-11

### Added

- Auto-download spaCy model on first use — no more manual `python -m spacy download fr_core_news_lg` step required.

---

## [1.0.4] - 2026-02-11

### Fixed

- Tighten click pin to `<8.2.0` — click 8.2.x also incompatible with typer 0.9.x (`Parameter.make_metavar()` signature change). Previous pin `<8.3.0` was insufficient.

---

## [1.0.3] - 2026-02-11

### Fixed

- Pin `click` to `<8.3.0` — typer 0.9.x is incompatible with click 8.3.x, which caused `TypeError: Secondary flag is not valid for non-boolean flag` on fresh pip installs where pip resolved click to 8.3.1.

---

## [1.0.2] - 2026-02-11

### Fixed

- Remaining typer/click flag pair incompatibilities: `--continue-on-error/--stop-on-error` and `--skip-duplicates/--prompt-duplicates` custom secondary names replaced with standard `--flag/--no-flag` pattern that works across all typer versions.

---

## [1.0.1] - 2026-02-11

### Fixed

- CLI crash on newer typer/click versions: `TypeError: Secondary flag is not valid for non-boolean flag` caused by `--success-only/--failures-only` flag pair with `Optional[bool]` type. Split into two separate boolean flags.
- Release workflow missing spaCy model download, causing test failures in CI.

---

## [1.0.0] - 2026-02-11

**GDPR Pseudonymizer v1.0.0 — First Public Release**

A CLI tool for GDPR-compliant pseudonymization of French text documents using NLP-based entity detection, human-in-the-loop validation, and reversible encrypted mappings. This release completes all four MVP epics: NLP Detection & Validation (Epic 1), Pseudonymization Engine (Epic 2), CLI Polish & Batch Processing (Epic 3), and Launch Readiness (Epic 4).

**Highlights:**
- Hybrid NLP + regex entity detection for French text (PERSON, LOCATION, ORG)
- Human-in-the-loop validation UI with keyboard shortcuts and entity variant grouping
- Themed pseudonym libraries (Neutral, Star Wars, LOTR) for all entity types
- AES-256-SIV encrypted mapping tables with passphrase protection
- Batch processing with multiprocessing support
- 1077+ tests, 86%+ coverage, full CI/CD pipeline

### Added
- **Beta Feedback Integration & Bug Fixes** (Story 4.6)
  - Entity variant grouping in validation UI (FB-001)
  - Selective entity type processing via `--entity-types` flag (FB-003)
  - Expanded organization pseudonym library: 196 entries (FE-006)
- **Performance & Stability Validation** (Story 4.5)
  - NFR validation suite with automated performance benchmarks
  - All NFR targets PASS: NFR1 ~6s (<30s), NFR2 ~5min (<30min), NFR4 ~1GB (<8GB), NFR5 0.56s (<5s), NFR6 <1% (<10%)
  - Stress testing: 100-document batch, 10K+ word documents
- **NER Accuracy Comprehensive Validation** (Story 4.4)
  - 22-test automated accuracy validation suite against 25-document annotated corpus
  - Dedicated CI workflow for accuracy regression detection
- **LOCATION and ORGANIZATION pseudonym libraries** (Story 3.0)
  - 80 locations and 35+ organizations per theme (neutral, Star Wars, LOTR)
  - Collision prevention and 1:1 mapping for all entity types
- **Documentation site** deployed to GitHub Pages (Story 4.3)
- **PyPI release workflow** for automated publishing on git tags
- **Community files**: CONTRIBUTING.md, CODE_OF_CONDUCT.md, SUPPORT.md, SECURITY.md
- **GitHub Issue Templates** for bug reports and feature requests

### Changed
- Faster `--help` display via lazy imports — ~55% import time reduction (FB-007)
- License changed from GPL-3.0 to MIT
- Version bumped from 0.1.0-alpha to 1.0.0

### Fixed
- Entity variant grouping bridging bug — ambiguous single-word names now isolated (FB-001)
- `--entity-types` filter not applied in batch mode (FB-003)

### Refactored
- **Codebase Refactoring & Technical Debt Resolution** (Story 4.6.1)
  - R1: Decoupled core/CLI layer via `ProcessingNotifier` callback protocol
  - R2: Centralized French patterns into `utils/french_patterns.py`
  - R3: Decomposed `process_document()` god method into 9 focused sub-methods
  - R4: Fixed encapsulation violations in `PseudonymManager` ABC
  - R5: Factored Union-Find into reusable `UnionFind` class
  - R6: Extracted shared CLI logic into `cli/validators.py`
  - R7: Removed dead code `SimplePseudonymManager` stub
  - R8: Centralized exceptions under `PseudonymizerError` hierarchy
  - R9: Harmonized logging to `structlog` across all modules

---

## [0.1.0-alpha] - 2026-01-30

**Release Status:** Alpha release for early feedback (not production-ready)

**Alpha Testing:** Seeking 3-5 friendly users for feedback on installation, validation UI, and output quality. Testing period: 1 week. See [ALPHA-INSTALL.md](docs/ALPHA-INSTALL.md) for installation instructions.

### What's New - Epic 2 Complete

#### Core Pseudonymization Features
- ✅ **Pseudonym library system** with 3 themed libraries (neutral, Star Wars, LOTR)
- ✅ **Compositional pseudonymization logic** with component-level matching
  - "Marie Dubois" → "Leia Organa", "Marie" alone → "Leia"
  - Smart handling of partial name matches
- ✅ **French name preprocessing**
  - Title stripping (Dr., M., Mme.)
  - Compound name handling (Jean-Pierre treated as atomic)
- ✅ **Encrypted mapping table** (AES-128-CBC with passphrase protection)
  - PBKDF2 key derivation with 210K iterations
  - Idempotent processing (same document = same mappings)
- ✅ **Audit logging** (GDPR Article 30 compliance)
  - Structured JSON logs with entity types, actions, timestamps
  - Excludes sensitive data (entity values never logged)
- ✅ **Single-document pseudonymization workflow**
  - End-to-end CLI with validation UI
  - Rich terminal interface with keyboard shortcuts
- ✅ **Batch processing architecture** validated
  - Multiprocessing support for parallel document processing
  - Consistent pseudonyms across document sets

#### Critical Bug Fixes
- 🐛 **Story 2.8:** Fixed pseudonym component collision bug
  - Prevented GDPR violation where "Marie" and "Marie Dubois" could map to same pseudonym
  - Ensures strict 1:1 entity-to-pseudonym mapping (GDPR requirement)
  - 18 tests added to prevent regression

#### Validation Workflow (Epic 1)
- ✅ **Rich CLI validation UI** with keyboard shortcuts (`a`/`r`/`?`)
- ✅ **Entity deduplication** (66% time reduction for large documents)
- ✅ **Hybrid detection** (NLP + regex, 35.3% F1 accuracy, +52.2% PERSON detection)
- ✅ **Context display** with entity highlighting
- ✅ **Batch operations** (Accept/Reject All Type)

### Known Limitations

- 🇫🇷 **French language only** - No other languages supported in alpha
- 📝 **Text files only** (.txt, .md) - No PDF, DOCX, or other formats
- ✅ **Validation mandatory** - No automatic mode available (human review required for 100% accuracy)
- 🤖 **AI detection: 40-50% accuracy** - Human validation ensures 100% coverage
- 👤 **PERSON entities only have themed pseudonyms** - LOCATION and ORGANIZATION entities are detected and validated but not pseudonymized with themed names (Epic 3 planned feature - HIGH priority)
- 🪟 **Windows:** spaCy access violations possible (use Linux/macOS/WSL if encountered)
- 🐍 **Python 3.10-3.12 supported** - Python 3.13+ blocked by thinc (spaCy dependency) lacking wheels

### Installation

See [ALPHA-INSTALL.md](docs/ALPHA-INSTALL.md) for detailed instructions.

**Quick start:**
```bash
# Install Poetry (if not installed)
curl -sSL https://install.python-poetry.org | python3 -

# Clone and install
git clone https://github.com/LioChanDaYo/RGPDpseudonymizer.git
cd RGPDpseudonymizer
poetry install

# Install spaCy French model (~571MB)
poetry run python scripts/install_spacy_model.py

# Verify installation
poetry run gdpr-pseudo --help
```

### Testing

- ✅ **802+ tests passing** (86%+ coverage across all modules)
- ✅ **All quality gates pass** (black, ruff, mypy, pytest)
- ✅ **Validated on Python 3.10-3.12** (CI/CD matrix testing)

### Documentation

**Alpha Testing Documentation:**
- [ALPHA-INSTALL.md](docs/ALPHA-INSTALL.md) - Installation guide for alpha testers
- [ALPHA-QUICKSTART.md](docs/ALPHA-QUICKSTART.md) - Quick start tutorial and validation UI walkthrough
- [ALPHA-TESTING-PROTOCOL.md](docs/ALPHA-TESTING-PROTOCOL.md) - Test scenarios and feedback survey

**Project Documentation:**
- [README.md](README.md) - Project overview and quick start
- [docs/prd/](docs/prd/) - Product requirements (Epic 1-2)
- [docs/architecture/](docs/architecture/) - Technical architecture
- [docs/stories/](docs/stories/) - Implementation stories (1.0-2.9)

### Feedback

**How to provide feedback:**
- Complete alpha feedback survey (link in onboarding email)
- Report bugs via [GitHub Issues](https://github.com/LioChanDaYo/RGPDpseudonymizer/issues)
- Feedback via [GitHub Discussions](https://github.com/LioChanDaYo/RGPDpseudonymizer/discussions)

**Feedback deadline:** 1 week after onboarding

### Next Steps

- **Epic 3:** CLI polish & batch processing (Week 11-13)
  - LOCATION and ORGANIZATION pseudonym libraries (HIGH priority)
  - Auto-accept high-confidence entities (reduce validation time)
  - Batch folder processing CLI
  - Performance optimizations
- **Epic 4:** Launch readiness & LLM validation (Week 14)
  - Documentation finalization
  - MVP launch preparation
  - Public beta release

### Contributors

Epic 2 implementation team (Stories 2.0.1 - 2.9):
- Development: James (dev agent) + Claude Sonnet 4.5
- Product Management: John (PM agent) + Claude Sonnet 4.5
- Quality Assurance: QA team
- Product Owner: Sarah

### License

MIT License - See [LICENSE](LICENSE) file for details

---

**Legend:**
- ✅ Added
- 🐛 Fixed
- 🔄 Changed
- ⚠️ Deprecated
- ❌ Removed
- 🔒 Security
