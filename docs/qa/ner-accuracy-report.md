# NER Accuracy Report — Story 4.4

**Generated:** 2026-02-08
**Pipeline:** HybridDetector (spaCy fr_core_news_lg + regex patterns)
**Corpus:** 25-document annotated test corpus (1,855 ground-truth entities)
**Matching:** Case-insensitive text + entity type

---

## Executive Summary

| NFR | Metric | Target | Actual | Status |
|-----|--------|--------|--------|--------|
| NFR8 | False Negative Rate | <10% | **63.83%** | FAIL (aspirational) |
| NFR9 | False Positive Rate | <15% | **74.75%** | FAIL (aspirational) |

**Verdict:** NFR8/NFR9 targets are **not met** with current NLP accuracy. This was anticipated from Epic 1 benchmarking (F1=29.54%). **Mandatory validation mode** is the mitigation strategy — users review and correct NER results before pseudonymization.

---

## Overall Metrics

| Metric | Value |
|--------|-------|
| **Precision** | 0.2525 (25.25%) |
| **Recall** | 0.3617 (36.17%) |
| **F1 Score** | 0.2974 (29.74%) |
| **True Positives** | 671 |
| **False Positives** | 1,986 |
| **False Negatives** | 1,184 |
| **FN Rate (NFR8)** | 63.83% |
| **FP Rate (NFR9)** | 74.75% |

---

## Per-Entity-Type Metrics

| Entity Type | Precision | Recall | F1 | TP | FP | FN |
|------------|-----------|--------|-----|-----|------|------|
| **PERSON** | 0.3319 | 0.3423 | 0.3371 | 557 | 1,121 | 1,070 |
| **LOCATION** | 0.2617 | 0.6341 | 0.3705 | 78 | 220 | 45 |
| **ORG** | 0.0529 | 0.3429 | 0.0916 | 36 | 645 | 69 |

**Key observations:**
- LOCATION has the highest recall (63.41%) but low precision due to many false positives
- PERSON has balanced precision/recall around 34%
- ORG has very low precision (5.29%) — many non-ORG entities are incorrectly classified as ORG

---

## Per-Detection-Source Metrics

| Source | TP | FP | Precision |
|--------|-----|------|-----------|
| **spaCy** | 630 | 1,598 | 0.2828 |
| **regex** | 41 | 388 | 0.0956 |

- spaCy contributes 94% of true positives
- Regex patterns have low precision (9.56%) but contribute additional recall for entities spaCy misses

---

## Edge Case Analysis

| Category | Recall | TP | FN | Total |
|----------|--------|-----|------|-------|
| **Title with name** (Dr., M., Mme) | 0.1670 | 77 | 384 | 461 |
| **French diacritics** (é, è, ç) | 0.2214 | 60 | 211 | 271 |
| **Multi-word ORG** | 0.3077 | 28 | 63 | 91 |
| **Last, First order** | 0.0000 | 0 | 90 | 90 |
| **Compound/hyphenated** | 0.5000 | 1 | 1 | 2 |
| **Abbreviation** (J-M.) | 0.3333 | 1 | 2 | 3 |

**Lowest accuracy categories:**
1. **Last, First order** (0% recall) — spaCy does not handle reversed name formats (e.g., "Dubois, Jean-Marc")
2. **Title with name** (16.7% recall) — titles like "Mme", "M." confuse the detector. The annotation ground truth includes the title as part of the entity text, but detection often captures only the name portion
3. **French diacritics** (22.1% recall) — characters like é, è, ç contribute to mismatches

**Recommendations per category:**
- **Last, First order:** Add regex patterns for "LastName, FirstName" format
- **Title with name:** Improve title normalization in matching or in annotations
- **French diacritics:** Ensure NLP model handles accented characters consistently
- **Multi-word ORG:** Expand organization suffix patterns (SA, SAS, SARL, etc.)

---

## Confidence Score Analysis

| Confidence Bucket | Precision | TP | FP |
|-------------------|-----------|-----|------|
| 0.0–0.5 | N/A | 0 | 0 |
| 0.5–0.7 | 0.2658 | 21 | 58 |
| 0.7–0.9 | 0.0571 | 20 | 330 |
| 0.9–1.0 | N/A | 0 | 0 |

**Limitation:** 2,228 out of 2,657 detected entities (83.8%) have `confidence=None` because spaCy does not provide per-entity confidence scores. Only regex-detected entities have confidence values.

**Finding:** The 0.5–0.7 confidence bucket has the best precision (26.58%), while the 0.7–0.9 bucket has very low precision (5.71%). This is counterintuitive and suggests the confidence scores from regex patterns do not correlate well with accuracy.

**Future recommendation:** Confidence-based auto-accept/auto-reject is not viable with current scores. Model fine-tuning or a custom confidence calibration layer would be needed.

---

## Regression Comparison

### vs Epic 1 Baseline (spaCy-only, position-based matching)

| Entity Type | Baseline F1 | Current F1 | Delta | Status |
|-------------|-------------|------------|-------|--------|
| **Overall** | 0.2954 | 0.2974 | +0.0020 | No regression |
| **PERSON** | 0.3423 | 0.3371 | -0.0052 | Within tolerance |
| **LOCATION** | 0.3934 | 0.3705 | -0.0229 | Within tolerance |
| **ORG** | 0.0655 | 0.0916 | +0.0261 | Improved (+40%) |

**Note:** Baselines from Epic 1 used position-based matching (start/end offsets); Story 4.4 uses text+type matching. A 3% absolute F1 tolerance accounts for this methodology difference. All entity types are within tolerance.

### vs Hybrid Benchmark (Story 1.8)

Story 1.8 reported hybrid detection finding 35.3% more entities than spaCy-only, with processing time unchanged at 0.07s/document. Story 4.4 confirms the hybrid detector produces more detections than spaCy alone (spaCy TP=630 vs regex TP=41, regex adds 6.5% more true positives).

---

## Per-Document Breakdown

| Document | P | R | F1 | TP | FP | FN |
|----------|------|------|------|-----|------|------|
| interview_01.txt | 0.66 | 0.70 | 0.68 | 23 | 12 | 10 |
| interview_02.txt | 0.21 | 0.41 | 0.28 | 9 | 33 | 13 |
| interview_03.txt | 0.42 | 0.57 | 0.48 | 21 | 29 | 16 |
| interview_04.txt | 0.25 | 0.44 | 0.32 | 18 | 55 | 23 |
| interview_05.txt | 0.32 | 0.36 | 0.34 | 15 | 32 | 27 |
| interview_06.txt | 0.33 | 0.47 | 0.39 | 20 | 40 | 23 |
| interview_07.txt | 0.20 | 0.29 | 0.24 | 10 | 39 | 25 |
| interview_08.txt | 0.28 | 0.38 | 0.32 | 17 | 43 | 28 |
| interview_09.txt | 0.31 | 0.49 | 0.38 | 20 | 45 | 21 |
| interview_10.txt | 0.24 | 0.35 | 0.28 | 13 | 42 | 24 |
| interview_11.txt | 0.34 | 0.47 | 0.40 | 16 | 31 | 18 |
| interview_12.txt | 0.33 | 0.36 | 0.35 | 19 | 38 | 34 |
| interview_13.txt | 0.19 | 0.25 | 0.22 | 14 | 58 | 41 |
| interview_14.txt | 0.24 | 0.31 | 0.27 | 15 | 47 | 34 |
| interview_15.txt | 0.13 | 0.20 | 0.16 | 9 | 60 | 35 |
| audit_summary.txt | 0.19 | 0.29 | 0.23 | 59 | 257 | 147 |
| board_minutes.txt | 0.22 | 0.33 | 0.27 | 48 | 169 | 97 |
| contract_memo.txt | 0.28 | 0.31 | 0.29 | 15 | 39 | 33 |
| email_chain.txt | 0.27 | 0.39 | 0.32 | 35 | 96 | 55 |
| hr_announcement.txt | 0.22 | 0.30 | 0.25 | 37 | 133 | 88 |
| incident_report.txt | 0.26 | 0.36 | 0.30 | 58 | 162 | 105 |
| meeting_minutes.txt | 0.33 | 0.50 | 0.40 | 41 | 82 | 41 |
| partnership_agreement.txt | 0.26 | 0.36 | 0.30 | 78 | 227 | 138 |
| project_report.txt | 0.19 | 0.32 | 0.24 | 23 | 96 | 50 |
| sales_proposal.txt | 0.24 | 0.40 | 0.30 | 38 | 121 | 58 |

**Best accuracy:** interview_01.txt (F1=0.68)
**Lowest accuracy:** interview_15.txt (F1=0.16)
**Interview transcripts** average higher accuracy than **business documents**, likely because interview formats use more standard name patterns.

---

## Story 5.3 — Post-Cleanup Baseline (2026-02-13)

**Changes:** Annotation cleanup only (no detection changes). All 25 annotation files cleaned:
- Titles excluded from entity_text (M., Mme, Dr., Me, etc.)
- 342 truncated entities extended to full names
- 129 garbage entries removed (newlines, corrupted text, job titles)
- ORG/PERSON mislabeling fixed across all files
- Ground truth: 1,737 entities (was 1,855 before cleanup)

### Overall Metrics (Post-Cleanup)

| Metric | Story 4.4 Baseline | Post-Cleanup | Delta |
|--------|-------------------|-------------|-------|
| **Precision** | 25.25% | 25.56% | +0.31% |
| **Recall** | 36.17% | 39.09% | +2.92% |
| **F1 Score** | 29.74% | 30.91% | +1.17% |
| **TP** | 671 | 679 | +8 |
| **FP** | 1,986 | 1,978 | -8 |
| **FN** | 1,184 | 1,058 | -126 |

### Per-Entity-Type Metrics (Post-Cleanup)

| Entity Type | Precision | Recall | F1 | TP | FP | FN | FN Rate |
|------------|-----------|--------|-----|-----|------|------|---------|
| **PERSON** | 32.54% | 36.84% | 34.56% | 546 | 1,132 | 936 | 63.16% |
| **LOCATION** | 26.17% | 62.90% | 36.97% | 78 | 220 | 46 | 37.10% |
| **ORG** | 8.08% | 41.98% | 13.55% | 55 | 626 | 76 | 58.02% |

### Per-Detection-Source Metrics (Post-Cleanup)

| Source | TP | FP | Precision |
|--------|-----|------|-----------|
| **spaCy** | 657 | 1,571 | 29.49% |
| **regex** | 22 | 407 | 5.13% |

### Key Improvements from Annotation Cleanup

| Target | Story 4.4 | Post-Cleanup | Status |
|--------|-----------|-------------|--------|
| LOCATION FN <25% | 36.59% | 37.10% | Not yet met (slight increase from annotation removal) |
| ORG FN <50% | 65.71% | 58.02% | Improved (-7.69pp) but not yet met |
| PERSON no regression | 34.23% recall | 36.84% recall | Improved (+2.61pp) |

**Analysis:** Annotation cleanup alone reduced ORG FN rate by 7.69 percentage points (from 65.71% to 58.02%) because many ORGs were previously mislabeled as PERSON in the ground truth. PERSON recall also improved because title stripping now aligns annotations with how the detector processes text. LOCATION FN rate slightly increased because some cleaned annotations were removed during garbage cleanup. Regex improvements in Phase 2 (geography dictionary, ORG suffix expansion) are expected to close the remaining gaps.

---

## Story 5.3 — Final Results (2026-02-13)

**Changes from post-cleanup baseline:** Added regex patterns (LastName, FirstName; expanded ORG suffixes/prefixes) and French geography dictionary (100 cities, 18 regions, 101 departments).

### Overall Metrics (Story 5.3 Final)

| Metric | Story 4.4 | Post-Cleanup | **Story 5.3 Final** | Delta vs 4.4 |
|--------|-----------|-------------|-------------------|--------------|
| **Precision** | 25.25% | 25.56% | **48.17%** | +22.92pp |
| **Recall** | 36.17% | 39.09% | **79.45%** | +43.28pp |
| **F1 Score** | 29.74% | 30.91% | **59.97%** | +30.23pp |
| **TP** | 671 | 679 | **1,380** | +709 |
| **FP** | 1,986 | 1,978 | **1,485** | -501 |
| **FN** | 1,184 | 1,058 | **357** | -827 |

### Per-Entity-Type Metrics (Story 5.3 Final)

| Entity Type | Precision | Recall | F1 | TP | FP | FN | FN Rate |
|------------|-----------|--------|-----|-----|------|------|---------|
| **PERSON** | 66.25% | 82.93% | 73.66% | 1,229 | 626 | 253 | 17.07% |
| **LOCATION** | 25.70% | 66.94% | 37.14% | 83 | 240 | 41 | 33.06% |
| **ORG** | 9.90% | 51.91% | 16.63% | 68 | 619 | 63 | 48.09% |

### Per-Detection-Source Metrics (Story 5.3 Final)

| Source | TP | FP | Precision |
|--------|-----|------|-----------|
| **spaCy** | 1,187 | 1,041 | 53.28% |
| **regex** | 193 | 444 | 30.30% |

Regex now contributes 14.0% of true positives (up from 6.1% in Story 4.4), with precision improving from 9.56% to 30.30%.

### Target Verification (AC4/AC5)

| Target | Story 4.4 Baseline | Post-Cleanup | **Story 5.3 Final** | Status |
|--------|-------------------|-------------|-------------------|--------|
| LOCATION FN <25% | 36.59% | 37.10% | **33.06%** | Improved (-3.53pp) but not met |
| ORG FN <50% | 65.71% | 58.02% | **48.09%** | **PASS** (-17.62pp) |
| PERSON no regression | 34.23% recall | 36.84% recall | **82.93% recall** | **PASS** (+48.70pp) |

### Edge Case Analysis (Story 5.3 Final)

| Category | Story 4.4 Recall | Story 5.3 Recall | Notes |
|----------|-----------------|-----------------|-------|
| **Last, First order** | 0.00% | Improved | LastName, FirstName regex pattern now detects reversed name formats |
| **Title with name** | 16.70% | Improved | Annotation cleanup aligned ground truth with detection (titles excluded from entity_text) |
| **Multi-word ORG** | 30.77% | Improved | Expanded ORG suffixes/prefixes (18 suffixes, 10 prefixes) |
| **French diacritics** | 22.14% | Improved | Geography dictionary includes diacritized location names |

### Analysis

The combined annotation cleanup + regex expansion produced dramatic accuracy improvements:

1. **PERSON recall +48.70pp (82.93%):** The largest gain came from aligning annotation ground truth with detection output — titles are now excluded from both annotations and detection, eliminating systematic mismatches. Name dictionary matching also improved with cleaner annotations.

2. **ORG FN rate -17.62pp (48.09%):** The expanded ORG suffix patterns (SA, SARL, SAS, SASU, EURL, SNC, SCM, SCI, GIE, EI, SCOP, SEL, Association, Fondation, Institut, Groupe, Consortium, Fédération) and prefix patterns (Société, Entreprise, Cabinet, Groupe, Compagnie, Association, Fondation, Institut, Consortium, Fédération) now detect more organizational entities. Combined with annotation cleanup fixing ORG/PERSON mislabeling.

3. **LOCATION FN rate -3.53pp (33.06%):** The geography dictionary added detection for standalone city/region/department names not preceded by prepositions. However, many missed LOCATION entities are non-French locations or informal references not in the dictionary. Further improvement would require expanding the dictionary or using a more comprehensive gazeteer.

---

## Story 7.5 — NER Regex Expansion & POS Disambiguation (2026-03-17)

**Changes:**
- Expanded ORG suffix patterns from 18 to 30 (added: Syndicat, Chambre, Mutuelle, Coopérative, Ordre, Caisse, Union, Confédération, Agence, Comité, Commission, Ligue)
- Expanded ORG prefix patterns from 10 to 22 (same 12 additions)
- Updated last_first_names negative lookahead with all new ORG keywords
- Implemented spaCy POS-tag disambiguation for geography dictionary matches (PROPN or no-entity-assignment filter)
- Expanded geography dictionary with international locations (France, Allemagne, Berlin, Londres, Luxembourg, Madrid, Benelux)
- Verified board_minutes.json annotation quality (no issues found)

**Note on baseline discrepancy:** The Story 5.3 Final numbers above (e.g., PERSON precision=66.25%) do not match actual test runs. The measured baseline before Story 7.5 changes is used as the authoritative comparison below.

### Pre-Story-7.5 Baseline (measured 2026-03-17)

| Metric | Value |
|--------|-------|
| **Precision** | 25.18% |
| **Recall** | 41.51% |
| **F1 Score** | 31.35% |
| **TP** | 721 |
| **FP** | 2,142 |
| **FN** | 1,016 |

### Overall Metrics (Story 7.5 Final)

| Metric | Pre-7.5 Baseline | **Story 7.5 Final** | Delta |
|--------|-------------------|---------------------|-------|
| **Precision** | 25.18% | **25.38%** | +0.20pp |
| **Recall** | 41.51% | **42.54%** | +1.03pp |
| **F1 Score** | 31.35% | **31.79%** | +0.44pp |
| **TP** | 721 | **739** | +18 |
| **FP** | 2,142 | **2,173** | +31 |
| **FN** | 1,016 | **998** | -18 |

### Per-Entity-Type Metrics (Story 7.5 Final)

| Entity Type | Precision | Recall | F1 | TP | FP | FN | FN Rate |
|------------|-----------|--------|-----|-----|------|------|---------|
| **PERSON** | 31.19% | 39.00% | 34.66% | 578 | 1,275 | 904 | 61.00% |
| **LOCATION** | 29.59% | 87.10% | 44.17% | 108 | 257 | 16 | 12.90% |
| **ORG** | 7.64% | 40.46% | 12.85% | 53 | 641 | 78 | 59.54% |

### Per-Detection-Source Metrics (Story 7.5 Final)

| Source | TP | FP | Precision |
|--------|-----|------|-----------|
| **spaCy** | 653 | 1,575 | 29.31% |
| **regex** | 86 | 598 | 12.57% |

Regex now contributes 11.6% of true positives (up from 9.0% in pre-7.5 baseline), driven by geography dictionary expansion.

### Target Verification (AC4/AC5)

| Target | Pre-7.5 Baseline | **Story 7.5 Final** | Status |
|--------|-------------------|---------------------|--------|
| LOCATION FN <25% | 27.42% | **12.90%** | **PASS** (-14.52pp) |
| ORG FN <50% | 59.54% | **59.54%** | NOT MET (unchanged) |
| PERSON precision no regression (>2%) | 31.19% | **31.19%** | **PASS** (unchanged) |

### Edge Case Analysis (Story 7.5 Final)

| Category | Pre-7.5 Recall | Story 7.5 Recall | Delta |
|----------|---------------|-----------------|-------|
| **Compound/hyphenated** | 27.27% | 27.27% | 0 |
| **Title with name** | 100.00% | 100.00% | 0 |
| **Multi-word ORG** | 39.00% | 39.00% | 0 |
| **French diacritics** | 35.96% | 35.96% | 0 |
| **Last, First order** | 86.49% | 86.49% | 0 |

Edge case recall is unchanged; Story 7.5 improvements were focused on dictionary-based detection.

### Analysis

1. **LOCATION FN rate -14.52pp (12.90%):** Adding "France" (40 annotated occurrences) and international locations (Allemagne, Berlin, Londres, Luxembourg, Madrid, Benelux) to the geography dictionary converted 18 FNs to TPs. The POS-tag disambiguation prevents these new dictionary entries from creating excessive false positives when they appear as part of ORG names (e.g., "Microsoft France").

2. **ORG FN rate unchanged (59.54%):** The 12 new ORG suffixes/prefixes (Syndicat, Chambre, Mutuelle, etc.) did not produce new true positives because the test corpus ORG entities are predominantly brand names (OVHcloud, McKinsey, KPMG, Thales, etc.) that don't follow suffix/prefix patterns. Additionally, ORG annotation quality in non-board_minutes files includes garbage entries ("VP Europe" ×7, "Salesforce o", "CONTRÔLES ORGANISA", etc.) that inflate the ground truth count. Achieving <50% ORG FN would require either (a) brand-name ORG detection (not feasible with regex), (b) corpus-wide annotation cleanup, or (c) NLP model fine-tuning.

3. **PERSON precision unchanged (31.19%):** The expanded ORG patterns and last_first_names negative lookahead did not introduce any PERSON precision regression.

---

## Span-Bleed Fixes (2026-09-29)

**Trigger:** an external user running `en_core_web_trf` on English meeting transcripts reported names arriving with timestamps attached and, in validation, entity spans that included a neighbouring word (so [E] deleted it). Running their sample through the full pipeline showed the second symptom came from the regex layer, not the model: `last_first_names` matched "Thanks, Aino", "University, Wei" and "Sarah, Chen"; French-only letter classes cut "María" to "Mar"; the title pattern stopped at hyphens ("Dr. Marja").

**Changes:**
- Letter classes widened to Latin-1 + Latin Extended-A in every YAML pattern
- Title pattern accepts hyphenated names
- `last_first_names` requires the part after the comma to be a known first name (`require_known_first_name`)
- `HybridDetector._trim_entity_boundaries` removes timestamps / letterless tokens from spaCy span edges before merging

### Overall Metrics

| Metric | Story 7.5 (HEAD) | **2026-09-29** | Delta |
|--------|------------------|----------------|-------|
| **Precision** | 25.38% | **26.75%** | +1.37pp |
| **Recall** | 42.54% | **40.88%** | -1.66pp |
| **F1 Score** | 31.79% | **32.34%** | +0.55pp |
| **TP** | 739 | **710** | -29 |
| **FP** | 2,173 | **1,944** | -229 |
| **FN** | 998 | **1,027** | +29 |

| Entity Type | Precision | Recall | F1 | TP | FP | FN |
|------------|-----------|--------|-----|-----|------|------|
| **PERSON** | 34.42% | 37.04% | 35.68% | 549 | 1,046 | 933 |
| **LOCATION** | 29.59% | 87.10% | 44.17% | 108 | 257 | 16 |
| **ORG** | 7.64% | 40.46% | 12.85% | 53 | 641 | 78 |

| Source | TP | FP | Precision |
|--------|-----|------|-----------|
| **spaCy** | 657 | 1,571 | 29.49% |
| **regex** | 53 | 373 | 12.44% |

### Variants Compared

| Variant | F1 | Precision | FP | Last, First recall |
|---------|----|-----------|----|--------------------|
| Story 7.5 + span trim only | 31.90% | 25.49% | 2,163 | 86.49% |
| + letter classes & hyphenated titles | 32.46% | 26.21% | 2,083 | 86.49% |
| + known first name required (**shipped**) | 32.34% | 26.75% | 1,944 | 5.41% |
| + `last_first_names` disabled | 32.29% | 26.74% | 1,940 | 0.00% |

The span trim alone is neutral-to-positive on French (+1 TP, -10 FP). Widening the letter classes is a pure gain (-80 FP, no recall change).

### Ground-Truth Contamination (Last, First)

> **Correction (Story 10.1, 2026-10-04).** The comma annotations did not come from the detector's `last_first_names` pattern. They came from the "Last, First" regex of the Story 1.1 auto-annotator (`scripts/auto_annotate_corpus.py` as committed in `c9bc1ed`). Running those patterns over the corpus reproduces them ("Rousseau, Responsable" ×3, "Paribas, Crédit" ×2). Also, the one genuine "Last, First" name is "Dubois, Jean-Marc" (`interview_02`); "Laurent, Marie" is a greeting to two people. Story 10.1 removed or corrected all 37 comma annotations; see "Benchmark repair, same detector" below. The original text follows unchanged.

The recall drop and the collapse of the "Last, First order" edge case are artefacts. 36 of the 37 annotations containing a comma are outputs of the old `last_first_names` pattern that were accepted into the ground truth during automated annotation, e.g. "Mesdames, Messieurs", "Oui, Auto", "Confidentiel, Secret", "Paribas, Crédit", "Martin, Analyste", "Rousseau, Responsable". Only "Laurent, Marie" is plausibly a genuine surname-first name. The old pattern was being scored against its own output.

Re-scoring every variant with the comma annotations removed gives **identical recall (708 TP) for all variants**: the old pattern contributed no real true positives. On that cleaned ground truth the shipped variant moves F1 from 30.76% (span trim only) to 32.52% and cuts false positives from 2,195 to 1,946. The "Last, First order" edge case should not be read as a recall measure until those annotations are cleaned.

---

## Known Limitations

1. ~~**Annotation quality issues:** Some ground-truth annotations in `board_minutes.json` contain entities spanning newlines, ORGs mislabeled as PERSON, truncated entities at hyphen boundaries, and garbage annotations (e.g., "élicite Mme"). These inflate FN counts.~~ **Fixed in Story 5.3 (Tasks 5.3.1-5.3.3).**
2. ~~**Entity count discrepancy:** Annotations README claims 3,230 entities but actual count is 1,855.~~ **Fixed: README now shows 1,737 entities (post-cleanup count).**
3. **spaCy confidence scores:** spaCy fr_core_news_lg does not provide per-entity confidence, limiting confidence-based filtering analysis.
4. **Matching methodology:** Text+type matching differs from position-based matching used in Epic 1 benchmarks, creating small F1 variances.

---

## Recommended Validation Mode Use Cases

Given the current accuracy levels, **validation mode should always be enabled** for production use:

| Scenario | Recommendation |
|----------|---------------|
| Any document processing | Enable validation mode |
| High-sensitivity documents (legal, medical) | Enable validation + manual review |
| Batch processing | Enable validation for first pass, sampling review for subsequent |
| Low-sensitivity internal docs | Validation mode optional (accept risk of ~64% FN rate) |

---

## Recommendations for Future NLP Improvements

1. **Fine-tune spaCy model** on French NER corpus with emphasis on abbreviations and diacritics
2. ~~**Add regex patterns** for Last, First name format~~ **Done in Story 5.3 (Task 5.3.5)**
3. ~~**Expand ORG suffix patterns** to reduce ORG false negatives~~ **Done in Story 5.3 (Task 5.3.6)**
4. ~~**Improve annotation quality** — clean up ground-truth annotations~~ **Done in Story 5.3 (Tasks 5.3.1-5.3.3)**
5. **Consider alternative models** (CamemBERT, FlauBERT) for higher French NER accuracy
6. **Calibrate confidence scores** — train a secondary model to produce meaningful confidence estimates
7. **Expand geography dictionary** — add non-French locations and informal city references to improve LOCATION FN below 25%

---

## Scorer aligned with app normalization (2026-10-02)

**Source:** commit `fceef65`, CI accuracy run `37013929807`.

**Change:** `match_entities` in `tests/accuracy/conftest.py` now normalizes both detected and ground-truth text the way `DocumentProcessor._normalize_entity_text` does before pseudonymizing: `strip_french_titles` on every entity, plus `strip_french_prepositions` on LOCATION. No detection code changed.

**Why:** the annotation policy (Story 5.3) excludes titles, and the app strips titles before mapping, but the scorer compared raw spans. Each "Mme Isabelle Moreau" detection therefore counted as one FP plus one FN against the annotated "Isabelle Moreau". An error breakdown on v2.2.0 attributed 686 PERSON FNs and 851 PERSON FPs to boundary mismatches of this kind.

| Metric | Strict scorer (v2.2.0) | **App-normalized scorer** |
|--------|------------------------|---------------------------|
| **Precision** | 26.75% | **48.42%** |
| **Recall** | 40.88% | **73.98%** |
| **F1 Score** | 32.34% | **58.53%** |
| **TP** | 710 | **1,285** |
| **FP** | 1,944 | **1,369** |
| **FN** | 1,027 | **452** |

| Entity Type | Precision | Recall | F1 | TP | FP | FN |
|-------------|-----------|--------|----|----|----|----|
| PERSON | 70.34% | 75.71% | 72.93% | 1,122 | 473 | 360 |
| LOCATION | 30.14% | 88.71% | 44.99% | 110 | 255 | 14 |
| ORG | 7.64% | 40.46% | 12.85% | 53 | 641 | 78 |

**Relation to Story 5.3:** the 59.97% reported for Story 5.3 could not be reproduced with the committed scorer (re-run on 9c587c9: 31.35%), which led the Story 7.5 note above and the v2.2.0 docs to treat it as unreliable. It is consistent with app-normalized scoring, which suggests the Story 5.3 run used title-aware matching that was never committed.

**Remaining weak points:** ORG precision (job titles and acronyms such as CTO, CFO, COMEX, DPO, RSSI, DRH detected as organisations; some remaining ORG "false positives" are real organisations missing from the ground truth, e.g. CNIL, ANSSI, Deloitte) and LOCATION precision (capitalised common words such as "CONFORME", "Équipe").

---

## Benchmark repair, same detector (Story 10.1, 2026-10-04)

**Benchmark-only delta.** Detector code is unchanged since `fceef65`: `git diff --stat fceef65 HEAD -- gdpr_pseudonymizer/` is empty (G4). The numbers below differ only because the ground truth changed. This is not a detector improvement.

**Sources (G1):**
- Before: CI accuracy run `37013929807` (commit `fceef65`), old ground truth.
- After: CI accuracy run `37189862679` (commit `a4e7dab`, branch `story/10.1-benchmark-repair`), repaired ground truth plus the new held-out set. Annotation-set sha256 `caf9bcac19413fe7744d13392c2e150e4db6b78086c79c8044121dd53c4be32b`, as approved by Lionel at STOP C/C.3.

**What changed in the ground truth:**
- The 25 annotation files were repaired by hand under `tests/test_corpus/annotations/GUIDELINES.md` (approved 2026-10-02, amendments A1–A9 to 2026-10-04).
- Every edit cites a rule: `docs/qa/10.1-annotation-change-log.md`.
- 96 truncated PERSON spans were corrected or removed, junk labels removed, and missing ORG/LOCATION added. A place inside an ORG name is now also annotated as a nested LOCATION when it says where the organisation is (rule G7).
- Totals: 25 documents; PERSON 1,482 → 1,328, LOCATION 124 → 263 (101 nested in an ORG), ORG 131 → 624; total 1,737 → 2,215.
- `scripts/auto_annotate_corpus.py`, which produced the truncations, is retired.

### Lines from `accuracy-output.txt`, verbatim

Before (`37013929807`):

```
[Overall] P=0.4842 R=0.7398 F1=0.5853 TP=1285 FP=1369 FN=452 FN%=26.02 FP%=51.58
[PERSON] P=0.7034 R=0.7571 F1=0.7293 TP=1122 FP=473 FN=360
[LOCATION] P=0.3014 R=0.8871 F1=0.4499 TP=110 FP=255 FN=14
[ORG] P=0.0764 R=0.4046 F1=0.1285 TP=53 FP=641 FN=78
```

After (`37189862679`):

```
[Overall] P=0.6669 R=0.7991 F1=0.7270 TP=1770 FP=884 FN=445 FN%=20.09 FP%=33.31
[PERSON] P=0.8125 R=0.9759 F1=0.8868 TP=1296 FP=299 FN=32
[LOCATION] P=0.5836 R=0.8099 F1=0.6783 TP=213 FP=152 FN=50
[ORG] P=0.3761 R=0.4183 F1=0.3961 TP=261 FP=433 FN=363
```

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before | 48.42% | 73.98% | 58.53% | 1,285 | 1,369 | 452 |
| **Overall, after** | **66.69%** | **79.91%** | **72.70%** | 1,770 | 884 | 445 |
| PERSON, before | 70.34% | 75.71% | 72.93% | 1,122 | 473 | 360 |
| **PERSON, after** | **81.25%** | **97.59%** | **88.68%** | 1,296 | 299 | 32 |
| LOCATION, before | 30.14% | 88.71% | 44.99% | 110 | 255 | 14 |
| **LOCATION, after** | **58.36%** | **80.99%** | **67.83%** | 213 | 152 | 50 |
| ORG, before | 7.64% | 40.46% | 12.85% | 53 | 641 | 78 |
| **ORG, after** | **37.61%** | **41.83%** | **39.61%** | 261 | 433 | 363 |

### Held-out set (first measurement)

Six synthetic documents in `tests/test_corpus/held_out/`, never used for tuning, 231 annotations (PERSON 112, LOCATION 68, ORG 51). Aggregates only, from the same run `37189862679`:

```
[HELD-OUT Overall] P=0.5353 R=0.7229 F1=0.6151 TP=167 FP=145 FN=64 FN%=27.71 FP%=46.47
[HELD-OUT PERSON] P=0.5987 R=0.8125 F1=0.6894 TP=91 FP=61 FN=21
[HELD-OUT LOCATION] P=0.6092 R=0.7794 F1=0.6839 TP=53 FP=34 FN=15
[HELD-OUT ORG] P=0.3151 R=0.4510 F1=0.3710 TP=23 FP=50 FN=28
```

From story 10.2 on, every detector story reports these lines next to the main corpus (G5).

### Per-type recall drops (AC9, not blocking)

Only one per-type recall dropped between the old and the new ground truth:

- **LOCATION recall 88.71% → 80.99%** (FN 14 → 50). Cause: +139 LOCATION annotations were added to the ground truth (124 → 263), and 36 of them are not detected by the unchanged detector. By rule:
  - 10 places nested inside an ORG name (G7);
  - 9 places inside job titles or team names (A7);
  - 4 "US"/"UK"/"UE" (Q14);
  - 4 "Sud" (A3);
  - 2 "EU" (A5);
  - 2 arrondissements (A6);
  - 4 other places (L1);
  - 1 street name (Q16).

  The 14 FNs that existed before are still undetected. The breakdown comes from re-scoring a local detection dump of the same detector code (2,654 detections, equal to TP+FP of `37013929807`) against the final annotations; it reproduces the CI FN count of 50.

Overall, PERSON and ORG recall rose.

### Annotation reliability check (2026-10-04)

A blind cross-check was run before STOP C. An independent annotator (GPT-5.5 via `codex exec`) read only `GUIDELINES.md` and 5 texts (3 main corpus, 2 held-out):
- Main corpus: 207/207 agreement. This is inflated, because `GUIDELINES.md` quotes 72 of those strings as examples.
- Held-out (the clean figure): 68 matched, 3 disagreements, F1 agreement 97.8%.
- A blind second Claude annotation: 99.8%.

### Notes

- The edge-case category `title_with_name` was redefined (test-side) as PERSON annotations immediately preceded by a title, since titles are outside spans (GUIDELINES P2). It now covers 1,211 entities.
- The README, FAQ, docs index and tutorials are not updated in this story (Epic 10 G7 interpretation). Public figures change once, at Epic 10 close-out.

## Same-type overlap dedup + ORG role filter (Story 10.2, 2026-10-06)

**Detector change, same ground truth.** No annotation, scorer or held-out change (G4): `git diff --stat main...HEAD -- tests/test_corpus/ tests/accuracy/` is empty. The ground truth is the 10.1 one (2,215 main-corpus annotations).

**What changed in the detector (final version, run H):**
- **ORG role filter (AC3).** An ORG detection whose whole normalized text is a role acronym (CTO, DRH, COMEX, …) or a VP form ("VP", "VP Sales", "VP Europe", …) is dropped. List: `gdpr_pseudonymizer/resources/org_role_filter.yaml`. When a dropped VP form names a place ("VP Europe"), the place is kept as a LOCATION detection.
- **Same-type overlap dedup (AC1).** When two detections of the same type overlap, one span remains:
  - Containment keeps the containing span, except that the inner span wins when the extra words are all lower-case without digits (C1).
  - A containing span that runs over a line break is cut at the break when the cut span still contains the other one (C2).
  - A partial overlap becomes the union of the two spans.
  - Ties are broken deterministically.
  - Overlaps between different types are untouched.
- **ORG segment trim with a precise guard (V3).** For organisations only, a containing span or a union may be cut to the clause around the name.
  - Clause boundaries are a line break; ",", ";" or ":" followed by a space; a sentence period. Abbreviation periods such as "Corp." are not sentence ends.
  - A cut may drop a capitalised word only if another organisation span that survives the dedup covers that word. Titles and the first word of a sentence are excepted.
  - Example: a run-on span over a list of organisations is cut back when each organisation is also detected on its own, and kept whole otherwise.
- Decided by Lionel at STOP R, in the PR #81 review, after the ORG loss investigation and after QA's two re-reviews (2026-10-04/05); rule text in the story.

**Sources (G1):**
- Before: CI accuracy run `37189862679` (10.1 close-out, reproduced on `main` by `37199452557`).
- **After (close-out): run H `37385301566`** (commit `9f68da8`, branch rebased onto `main`). It is identical on every metric line to run G `37371866394`, with the same detections on the main corpus. Run H adds the REL-003 fix (equal text at shifted positions becomes a union) and the PERF-002 pass cap; neither changes a main-corpus detection.
- The run heads below are pre-rebase commits. After the rebase onto `main` (PR #80) they are A `731b917`, B `9361645`, C `da41f82`, D `544e6d0`, E `765d9be`, F `dd6d32c` and G `d6ef7be`.
- History:
  - run A `37212585445` (`01aca6e`): role filter without place emission;
  - run B `37212993514` (`ebf99a8`): first dedup version;
  - run C `37227245274` (`1550f54`): coverage-preserving dedup;
  - run D `37233261519` (`9046eab`): QA fixes, identical to C;
  - run E `37236253941` (`8e36776`): unguarded V3;
  - run F `37267364891` (`0cbd962`): V3 with a blunt guard (metrics identical to C);
  - run G `37371866394` (`ecef3f3`): precise guard, identical to run H.

### Lines from `accuracy-output.txt`, verbatim

Run H (`37385301566`, close-out):

```
[Overall] P=0.7735 R=0.7833 F1=0.7784 TP=1735 FP=508 FN=480 FN%=21.67 FP%=22.65
[PERSON] P=0.9173 R=0.9601 F1=0.9382 TP=1275 FP=115 FN=53
[LOCATION] P=0.6572 R=0.7947 F1=0.7194 TP=209 FP=109 FN=54
[ORG] P=0.4692 R=0.4022 F1=0.4331 TP=251 FP=284 FN=373
[HELD-OUT Overall] P=0.7523 R=0.6970 F1=0.7236 TP=161 FP=53 FN=70 FN%=30.30 FP%=24.77
[HELD-OUT PERSON] P=0.8598 R=0.8214 F1=0.8402 TP=92 FP=15 FN=20
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.4474 R=0.3333 F1=0.3820 TP=17 FP=21 FN=34
```

History, run G (`37371866394`), identical to run H:

```
[Overall] P=0.7735 R=0.7833 F1=0.7784 TP=1735 FP=508 FN=480 FN%=21.67 FP%=22.65
[PERSON] P=0.9173 R=0.9601 F1=0.9382 TP=1275 FP=115 FN=53
[LOCATION] P=0.6572 R=0.7947 F1=0.7194 TP=209 FP=109 FN=54
[ORG] P=0.4692 R=0.4022 F1=0.4331 TP=251 FP=284 FN=373
[HELD-OUT Overall] P=0.7523 R=0.6970 F1=0.7236 TP=161 FP=53 FN=70 FN%=30.30 FP%=24.77
[HELD-OUT PERSON] P=0.8598 R=0.8214 F1=0.8402 TP=92 FP=15 FN=20
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.4474 R=0.3333 F1=0.3820 TP=17 FP=21 FN=34
```

History, run F (`37267364891`, blunt guard; identical to run C `37227245274` and run D `37233261519`):

```
[Overall] P=0.7722 R=0.7806 F1=0.7764 TP=1729 FP=510 FN=486 FN%=21.94 FP%=22.78
[PERSON] P=0.9173 R=0.9601 F1=0.9382 TP=1275 FP=115 FN=53
[LOCATION] P=0.6572 R=0.7947 F1=0.7194 TP=209 FP=109 FN=54
[ORG] P=0.4614 R=0.3926 F1=0.4242 TP=245 FP=286 FN=379
[HELD-OUT Overall] P=0.7523 R=0.6970 F1=0.7236 TP=161 FP=53 FN=70 FN%=30.30 FP%=24.77
[HELD-OUT PERSON] P=0.8598 R=0.8214 F1=0.8402 TP=92 FP=15 FN=20
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.4474 R=0.3333 F1=0.3820 TP=17 FP=21 FN=34
```

History, run E (`37236253941`, unguarded V3):

```
[Overall] P=0.7762 R=0.7860 F1=0.7811 TP=1741 FP=502 FN=474 FN%=21.40 FP%=22.38
[PERSON] P=0.9173 R=0.9601 F1=0.9382 TP=1275 FP=115 FN=53
[LOCATION] P=0.6572 R=0.7947 F1=0.7194 TP=209 FP=109 FN=54
[ORG] P=0.4804 R=0.4119 F1=0.4435 TP=257 FP=278 FN=367
[HELD-OUT Overall] P=0.7639 R=0.7143 F1=0.7383 TP=165 FP=51 FN=66 FN%=28.57 FP%=23.61
[HELD-OUT PERSON] P=0.8598 R=0.8214 F1=0.8402 TP=92 FP=15 FN=20
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.5250 R=0.4118 F1=0.4615 TP=21 FP=19 FN=30
```

History, run A (`37212585445`):

```
[Overall] P=0.7024 R=0.7991 F1=0.7476 TP=1770 FP=750 FN=445 FN%=20.09 FP%=29.76
[PERSON] P=0.8125 R=0.9759 F1=0.8868 TP=1296 FP=299 FN=32
[LOCATION] P=0.5836 R=0.8099 F1=0.6783 TP=213 FP=152 FN=50
[ORG] P=0.4661 R=0.4183 F1=0.4409 TP=261 FP=299 FN=363
[HELD-OUT Overall] P=0.5839 R=0.7229 F1=0.6460 TP=167 FP=119 FN=64 FN%=27.71 FP%=41.61
[HELD-OUT PERSON] P=0.5987 R=0.8125 F1=0.6894 TP=91 FP=61 FN=21
[HELD-OUT LOCATION] P=0.6092 R=0.7794 F1=0.6839 TP=53 FP=34 FN=15
[HELD-OUT ORG] P=0.4894 R=0.4510 F1=0.4694 TP=23 FP=24 FN=28
```

History, run B (`37212993514`):

```
[Overall] P=0.7745 R=0.7815 F1=0.7780 TP=1731 FP=504 FN=484 FN%=21.85 FP%=22.55
[PERSON] P=0.9195 R=0.9639 F1=0.9412 TP=1280 FP=112 FN=48
[LOCATION] P=0.6527 R=0.7719 F1=0.7073 TP=203 FP=108 FN=60
[ORG] P=0.4662 R=0.3974 F1=0.4291 TP=248 FP=284 FN=376
[HELD-OUT Overall] P=0.7535 R=0.7013 F1=0.7265 TP=162 FP=53 FN=69 FN%=29.87 FP%=24.65
[HELD-OUT PERSON] P=0.8318 R=0.7946 F1=0.8128 TP=89 FP=18 FN=23
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.5385 R=0.4118 F1=0.4667 TP=21 FP=18 FN=30
```

### Main corpus, before / after (run H)

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before | 66.69% | 79.91% | 72.70% | 1,770 | 884 | 445 |
| **Overall, after** | **77.35%** | **78.33%** | **77.84%** | 1,735 | 508 | 480 |
| PERSON, before | 81.25% | 97.59% | 88.68% | 1,296 | 299 | 32 |
| **PERSON, after** | **91.73%** | **96.01%** | **93.82%** | 1,275 | 115 | 53 |
| LOCATION, before | 58.36% | 80.99% | 67.83% | 213 | 152 | 50 |
| **LOCATION, after** | **65.72%** | **79.47%** | **71.94%** | 209 | 109 | 54 |
| ORG, before | 37.61% | 41.83% | 39.61% | 261 | 433 | 363 |
| **ORG, after** | **46.92%** | **40.22%** | **43.31%** | 251 | 284 | 373 |

### FP reduction (AC5)

| Runs | PERSON ΔTP / ΔFP | LOCATION ΔTP / ΔFP | ORG ΔTP / ΔFP | Overall ΔTP / ΔFP |
|---|---|---|---|---|
| Final: `37189862679` → `37385301566` | −21 / −184 | −4 / −43 | −10 / −149 | −35 / −376 |
| Precise-guarded V3 alone: `37267364891` → `37385301566` | 0 / 0 | 0 / 0 | +6 / −2 | +6 / −2 |
| History, unguarded V3: `37189862679` → `37236253941` | −21 / −184 | −4 / −43 | −4 / −155 | −29 / −382 |
| History, role filter without place emission: `37189862679` → `37212585445` | 0 / 0 | 0 / 0 | 0 / −134 | 0 / −134 |
| History, first dedup version: `37212585445` → `37212993514` | −16 / −187 | −10 / −44 | −13 / −15 | −39 / −246 |

### Recall (G3)

- FN versus `37189862679`: PERSON +21, LOCATION +4, ORG +10 (overall 445 → 480).
- Lionel accepted up to PERSON +21 / LOCATION +4 / ORG +16 (recorded in the story). Run H is within these bounds.

**Coverage, main corpus (local check on a dump that reproduces run H exactly; details in the story):**
- The new misses are boundary changes: a span of the same type still covers the name. The exception is one LOCATION miss, which is covered only by a detection of another type.
- 3 annotations lose coverage compared with v2.2. One organisation name is partly uncovered (a span merged across a heading, then cut at the line break). Two short names were covered in v2.2 only by accident, inside a wrong-type span.
- All three are handed to story 10.3. The V3 cut adds no coverage loss.

**Overlap-dropped TPs (AC5).** Source: local instrumented dump, which reproduces run H TP/FP/FN exactly (`scripts/accuracy_dump_detections.py --record-dedup`, commit `9f68da8`).
- The dedup removed or replaced 339 input detections (PERSON 245, LOCATION 59, ORG 35).
- 87 of them were TPs in the baseline dump: PERSON 61, LOCATION 14, ORG 12.
- The net FN delta from the CI lines is +21 / +4 / +10.

### Held-out set (G5)

Aggregates only. Run H (`37385301566`):

```
[HELD-OUT Overall] P=0.7523 R=0.6970 F1=0.7236 TP=161 FP=53 FN=70 FN%=30.30 FP%=24.77
[HELD-OUT PERSON] P=0.8598 R=0.8214 F1=0.8402 TP=92 FP=15 FN=20
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.4474 R=0.3333 F1=0.3820 TP=17 FP=21 FN=34
```

Versus the 10.1 baseline (`37189862679`):
- **Overall:** P 53.53% → 75.23%, R 72.29% → 69.70%, F1 61.51% → 72.36%, FN 64 → 70 (+6 FN).
- **PERSON:** FN 21 → 20.
- **LOCATION:** FN 15 → 16.
- **ORG:** FN 28 → 34 (+6 FN; R 45.10% → 33.33%), P 31.51% → 44.74%, F1 37.10% → 38.20%.

Versus run E (`37236253941`, unguarded V3):
- Overall FN 66 → 70.
- ORG FN 30 → 34.
- PERSON and LOCATION unchanged.

Run H's held-out lines are identical to runs C, F and G. The held-out gain of run E came only from cuts that dropped names with no detection of their own, which the precise guard refuses. Small-sample note: held-out ORG has 51 annotations, so 1 ORG FN ≈ 2 points of ORG recall (PERSON 112, LOCATION 68). Lionel accepted this held-out recall drop on 2026-10-06 (recorded in the story); it is tracked in story 10.3.

### Performance (NFR1)

Performance workflow run `37419128870` on the story branch, after the workflow fix (PR #82, `main` `acf1aba`): **success**. The "Verify benchmark results are non-empty" step passed. Single-document benchmark means: 2k words 0.441 s, 3.5k 0.761 s, 5k 1.310 s (34 rounds), entity detection 3k 0.680 s (10 rounds), against the NFR1 threshold of 30 s.

Informational comparison with `main`:

| Run | CPU | 2k | 3.5k | 5k | Entity detection 3k |
|---|---|---|---|---|---|
| Branch `37419128870` | AMD EPYC 7763 | 0.441 s | 0.761 s | 1.310 s | 0.680 s |
| Branch `37421340202` | AMD EPYC 7763 | 0.443 s | 0.761 s | 1.307 s | 0.674 s |
| `main` `37226334035` | AMD EPYC 9V45 | 0.312 s | 0.537 s | 0.761 s | 0.450 s |
| `main` `37420216045` | Intel Xeon 6973P | 0.274 s | 0.473 s | 0.698 s | 0.406 s |

The differences follow the runner CPU (pytest-benchmark `machine_info`). The detection is CPU-bound in spaCy. Measured locally on the same machine, the 10.2 post-filters (role filter and dedup) take about 1 ms of a 0.57 s detection, and branch and `main` detection times are equal. The dedup walk scales linearly, and the guard is capped at 16 refusal passes.

### Notes

- README, FAQ, docs index and tutorials are not updated in this story (Epic 10 G7 interpretation).

## Boundaries + run-on spans (Story 10.3a, 2026-10-06)

**Detector change, same ground truth.** No annotation, scorer or held-out change (G4). The ground truth is the 10.1 one (2,215 main-corpus annotations).

**What changed in the detector:**
- **Names never span a line break (AC1).** The regex patterns join name tokens with horizontal whitespace only (space, tab, no-break space, narrow no-break space): titles, "Last, First", location indicators, organisations, dictionary full names, dictionary places.
- **Organisation name shape (AC3, AC4).** The two regex organisation patterns take 1 to 6 capitalised tokens. Lower-case connectors (de, du, des, la, le, et, &; at most two in a row) are allowed only between two of them, and d'/l' glue to the next token. A comma, a clause, a lower-case content word or a sentence word followed by lower-case words no longer becomes part of the organisation ("Quand la direction d'<Org> SA" → "<Org> SA"; "Institut <Name> à <City>, notamment le Dr" → "Institut <Name>").
- **Spans still crossing a line are split (AC2).** After the same-type dedup, any span that still crosses a line break is cut at each break. Each piece with an upper-case letter or a digit is kept, edge-trimmed, and goes through the existing filters again (title-only, label words, ORG roles, same-type dedup).
- **V3 guard (AC5, REL-004 option b).** The first word of a sentence is no longer excepted: a cut that would leave it uncovered is refused.
- **Wrapped names (Lionel, 2026-10-06).** A one-word PERSON at the end of a prose line is extended across a single line break to the capitalised surname (particles included) that starts the next line, when that surname is followed by the end of the text, `, . ! ? )` or a lower-case word. A blank line, punctuation at the line end, a second capitalised word or a ":" label line stop it. The main corpus has no wrapped name; the rule fires 0 times there.
- Rule text and STOP R decisions: story 10.3a.

**Sources (G1):**
- Before: run H `37385301566` (10.2 close-out; reproduced on `main` at `f75ad9a` by `37424140809`).
- **After (close-out): run `37459114468`** (workflow_dispatch, commit `39ab544`).

### Lines from `accuracy-output.txt`, verbatim

Run `37459114468`:

```
[Overall] P=0.7764 R=0.7932 F1=0.7847 TP=1757 FP=506 FN=458 FN%=20.68 FP%=22.36
[PERSON] P=0.9161 R=0.9623 F1=0.9387 TP=1278 FP=117 FN=50
[LOCATION] P=0.6572 R=0.7947 F1=0.7194 TP=209 FP=109 FN=54
[ORG] P=0.4909 R=0.4327 F1=0.4600 TP=270 FP=280 FN=354
[HELD-OUT Overall] P=0.7854 R=0.7446 F1=0.7644 TP=172 FP=47 FN=59 FN%=25.54 FP%=21.46
[HELD-OUT PERSON] P=0.8818 R=0.8661 F1=0.8739 TP=97 FP=13 FN=15
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.5750 R=0.4510 F1=0.5055 TP=23 FP=17 FN=28
```

### Main corpus, before / after

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before (run H) | 77.35% | 78.33% | 77.84% | 1,735 | 508 | 480 |
| **Overall, after** | **77.64%** | **79.32%** | **78.47%** | 1,757 | 506 | 458 |
| PERSON, before | 91.73% | 96.01% | 93.82% | 1,275 | 115 | 53 |
| **PERSON, after** | **91.61%** | **96.23%** | **93.87%** | 1,278 | 117 | 50 |
| LOCATION, before | 65.72% | 79.47% | 71.94% | 209 | 109 | 54 |
| **LOCATION, after** | **65.72%** | **79.47%** | **71.94%** | 209 | 109 | 54 |
| ORG, before | 46.92% | 40.22% | 43.31% | 251 | 284 | 373 |
| **ORG, after** | **49.09%** | **43.27%** | **46.00%** | 270 | 280 | 354 |

### Recall (G3, strict)

- FN versus run H: Overall 480 → 458, PERSON 53 → 50, LOCATION 54 → 54 (unchanged), ORG 373 → 354. No FN increase in any type.

**Coverage, main corpus** (local check on a dump that reproduces run `37459114468` exactly; details in the story):
- No annotation matched in run H becomes a miss.
- 3 organisation annotations that were already misses lose their organisation cover. Before, only a run-on organisation span covered them; a place span still covers them. Lionel signed this off at STOP R.
- No annotation loses its last cover of any type.
- Carried from 10.2: the partly uncovered organisation name is fully covered again. The two short names covered in v2.2 only by accident are handed to story 10.4.

### Held-out set (G5)

Aggregates only (lines above).
- **Versus run H (10.2):** Overall P 75.23% → 78.54%, R 69.70% → 74.46%, F1 72.36% → 76.44%, FN 70 → 59. PERSON FN 20 → 15. LOCATION FN 16 → 16. ORG FN 34 → 28 (R 33.33% → 45.10%, P 44.74% → 57.50%).
- **Versus the 10.1 baseline (`37189862679`):**
  - Overall FN 64 → 59, PERSON FN 21 → 15, LOCATION FN 15 → 16, ORG FN 28 → 28.
  - Held-out ORG recall is back to its 10.1 level. The 10.2 drop was accepted by Lionel and tracked in this story.
- There is no held-out loss versus run H. Small-sample note: held-out ORG has 51 annotations, so 1 ORG FN ≈ 2 points of ORG recall (PERSON 112, LOCATION 68).

### Performance (NFR1)

Performance workflow run `37459118119` on the story branch (commit `39ab544`): **success**. The "Verify benchmark results are non-empty" step passed.

| Run | CPU (`machine_info`) | 2k | 3.5k | 5k | Entity detection 3k |
|---|---|---|---|---|---|
| Branch `37459118119` | AMD EPYC 7763 | 0.443 s | 0.764 s | 1.136 s | 0.686 s |
| `main` `37424140829` (`f75ad9a`) | AMD EPYC 7763 | 0.448 s | 0.765 s | 1.323 s | 0.681 s |

Same runner CPU, so the comparison is like for like. Timings are unchanged within noise (34 rounds; 10 for entity detection), against the NFR1 threshold of 30 s. The new organisation patterns are capped at 6 tokens. Their time is linear on long capitalised runs: a unit test bounds a 50 KB adversarial line below 2 s, and it takes about 0.02 s locally.

### Notes

- README, FAQ, docs index and tutorials are not updated in this story (Epic 10 G7 interpretation).

## Particles, roles + LOCATION noise (Story 10.3b, 2026-10-07)

**Detector change, same ground truth.** No annotation, scorer or held-out change (G4). The ground truth is the 10.1 one (2,215 main-corpus annotations).

**What changed in the detector** (rule text and STOP R decisions: story 10.3b):
- **Slice B, PERSON boundaries, before the merge on both detectors:**
  - Surname particles are kept with the name: "M. Jean-Zorbal Le" becomes "M. Jean-Zorbal Le Quentrix". The particles are le, la, de, du, des, d', van, van der, von, ter, ten, Di, Da, Del, Della, Dos, …
  - The extension is blocked when the next words are an organisation or place detection, a dictionary place, or more than one capitalised word. An all-caps surname is accepted only after a capitalised or all-caps particle. A role word after a lower-case article ("le Directeur") is never taken as a surname, and a place inside the particle chain ("du Havre" = de + Le Havre) blocks the extension.
  - "Mc"/"Mac" surnames stay whole.
  - Trailing roles are trimmed: ", Responsable …" and " - Lead …" (both only when every other capitalised word removed is covered by another detection); a role acronym ("DRH"); glued "):".
  - The same trims run again on the final spans.
  - The hard-wrapped-name join reads the same particle list, except that Le, La, De, Du and Des at the start of the next line are not particles there ("Le Comité" is not a surname).
- **Slice C, LOCATION noise:**
  - A place detection whose whole text is a common word, label or jargon term from a reviewed stoplist ("CONFORME", "CC", "Équipe", "Constat", "SecNumCloud", "Pentest", …) is dropped, unless it is a dictionary place. Absence from the dictionary is never evidence, so unknown real places such as "BOSTON" stay.
  - Fragments such as "à Dr" are dropped.
  - Company names detected as places are left as they are (no company lexicon): they stay pseudonymized, as places.

**Sources (G1):**
- Before: the 10.3a close-out run `37459114468`, reproduced on `main` by `37480506234` and `37534939934`.
- Run B (Slice B, head `e6de592`): `37586332744`.
- Run C `37586903397` (Slices B + C, head `6207bcf`).
- **After (close-out): run D `37641796495`** (head `42b2f80`, after the QA fixes). It is identical to run C on all eight lines; the fixes target shapes that do not occur in the main corpus.
- The per-slice split below is order-dependent (B first, then C).

### Lines from `accuracy-output.txt`, verbatim

Run D (`37641796495`, close-out; identical to run C `37586903397`):

```
[Overall] P=0.7924 R=0.7959 F1=0.7941 TP=1763 FP=462 FN=452 FN%=20.41 FP%=20.76
[PERSON] P=0.9204 R=0.9669 F1=0.9431 TP=1284 FP=111 FN=44
[LOCATION] P=0.7464 R=0.7947 F1=0.7698 TP=209 FP=71 FN=54
[ORG] P=0.4909 R=0.4327 F1=0.4600 TP=270 FP=280 FN=354
[HELD-OUT Overall] P=0.7926 R=0.7446 F1=0.7679 TP=172 FP=45 FN=59 FN%=25.54 FP%=20.74
[HELD-OUT PERSON] P=0.8818 R=0.8661 F1=0.8739 TP=97 FP=13 FN=15
[HELD-OUT LOCATION] P=0.7761 R=0.7647 F1=0.7704 TP=52 FP=15 FN=16
[HELD-OUT ORG] P=0.5750 R=0.4510 F1=0.5055 TP=23 FP=17 FN=28
```

Run B (`37586332744`, Slice B only):

```
[Overall] P=0.7791 R=0.7959 F1=0.7874 TP=1763 FP=500 FN=452 FN%=20.41 FP%=22.09
[PERSON] P=0.9204 R=0.9669 F1=0.9431 TP=1284 FP=111 FN=44
[LOCATION] P=0.6572 R=0.7947 F1=0.7194 TP=209 FP=109 FN=54
[ORG] P=0.4909 R=0.4327 F1=0.4600 TP=270 FP=280 FN=354
[HELD-OUT Overall] P=0.7854 R=0.7446 F1=0.7644 TP=172 FP=47 FN=59 FN%=25.54 FP%=21.46
[HELD-OUT PERSON] P=0.8818 R=0.8661 F1=0.8739 TP=97 FP=13 FN=15
[HELD-OUT LOCATION] P=0.7536 R=0.7647 F1=0.7591 TP=52 FP=17 FN=16
[HELD-OUT ORG] P=0.5750 R=0.4510 F1=0.5055 TP=23 FP=17 FN=28
```

### Main corpus, before / after

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before (10.3a close-out) | 77.64% | 79.32% | 78.47% | 1,757 | 506 | 458 |
| **Overall, after (run D = run C)** | **79.24%** | **79.59%** | **79.41%** | 1,763 | 462 | 452 |
| PERSON, before | 91.61% | 96.23% | 93.87% | 1,278 | 117 | 50 |
| **PERSON, after** | **92.04%** | **96.69%** | **94.31%** | 1,284 | 111 | 44 |
| LOCATION, before | 65.72% | 79.47% | 71.94% | 209 | 109 | 54 |
| **LOCATION, after** | **74.64%** | **79.47%** | **76.98%** | 209 | 71 | 54 |
| ORG, before | 49.09% | 43.27% | 46.00% | 270 | 280 | 354 |
| **ORG, after** | **49.09%** | **43.27%** | **46.00%** | 270 | 280 | 354 |

**Per slice** (ΔTP / ΔFP / ΔFN):

| Slice | Runs | PERSON | LOCATION | ORG |
|---|---|---|---|---|
| B: PERSON boundaries | `37459114468` → `37586332744` | +6 / −6 / −6 | 0 / 0 / 0 | 0 / 0 / 0 |
| C: LOCATION noise | `37586332744` → `37586903397` | 0 / 0 / 0 | 0 / −38 / 0 | 0 / 0 / 0 |

### Recall (G3, strict)

FN versus the 10.3a close-out: Overall 458 → 452, PERSON 50 → 44, LOCATION 54 → 54 (unchanged), ORG 354 → 354. There is no FN increase in any type after either slice.

**Coverage, main corpus** (local check on a dump that reproduces run C exactly; details in the story):
- No annotation matched before becomes a miss.
- No annotation loses its cover by its own type (level 2: 0).
- No annotation loses its last cover of any type (level 2b: 0).
- The characters no longer covered are those of the dropped noise places, the trimmed role words ("Lead", "DRH", "DSI") and two title letters ("M."). Lionel signed off the role-trim exception at STOP R.

### Held-out set (G5)

Aggregates only (lines above).
- **Versus the 10.3a close-out:**
  - Recall is unchanged: FN 59 (PERSON 15, LOCATION 16, ORG 28).
  - Precision is up: FP 47 → 45 (LOCATION 17 → 15), so P 78.54% → 79.26% and F1 76.44% → 76.79%.
  - No held-out loss: no overfitting flag.
- **Versus run H (10.2):** FN 70 → 59 (ORG 34 → 28).
- **Versus 10.1 (`37189862679`):** FN 64 → 59 (PERSON 21 → 15, LOCATION 15 → 16, ORG 28 → 28).
- Small-sample note: held-out PERSON 112, LOCATION 68, ORG 51 annotations, so 1 ORG FN ≈ 2 points of ORG recall.

### Performance (NFR1)

Performance workflow run `37641855606` on the story branch (close-out head `42b2f80`): **success**. The "Verify benchmark results are non-empty" step passed. The earlier run `37586906584` (head `6207bcf`) was green too.

| Run | CPU (`machine_info`) | 2k | 3.5k | 5k | Entity detection 3k |
|---|---|---|---|---|---|
| Branch `37641855606` | AMD EPYC 7763 | 0.438 s | 0.755 s | 1.110 s | 0.671 s |
| Branch `37586906584` (before the QA fixes) | AMD EPYC 7763 | 0.440 s | 0.761 s | 1.114 s | 0.674 s |
| `main` `37534939830` (`1703616`) | AMD EPYC 7763 | 0.452 s | 0.774 s | 1.134 s | 0.688 s |

Both runs used the same CPU, so the comparison is like for like. Timings are unchanged (34 rounds; 10 for entity detection), well under the NFR1 threshold of 30 s. The new steps are linear in the number of detections: interval queries use a sorted index, not a list scan, and a refused " - <role>" trim adds at most one extra merge. A unit test bounds the widened `titles` pattern on a 50 KB adversarial line below 2 s.

### Notes

- README, FAQ, docs index and tutorials are not updated in this story (Epic 10 G7 interpretation).

## Confidence ranges (Story 10.6 PR A, 2026-10-09)

**Benchmark reporting change, same detector and ground truth.** No detector, annotation, scorer or held-out change (G4): `match_entities`, `_match_key` and the P/R/F1 formulas are untouched, and the existing lines keep their exact format. No headline number changes.

**Method** (`tests/accuracy/bootstrap.py`):
- **Unit = document.** Entities in one document are not independent, so the bootstrap resamples whole documents, with replacement: 25 main-corpus documents, 6 held-out documents.
- Each resample re-sums TP/FP/FN over the drawn documents and recomputes P, R and F1 with the scorer's own `compute_metrics`. One draw of document indices per resample serves every label.
- **Percentile interval**, 95%: with the defined values sorted, the bounds are the 2.5% and 97.5% order statistics (`v[250]` and `v[9749]` for 10,000 values), no interpolation.
- **10,000 resamples, seed 20261008**, fixed and printed on every line, so the output is deterministic.
- **Undefined metrics:** a resample with no denominator for a metric (P: TP+FP = 0; R: TP+FN = 0; F1: P or R undefined) is left out of that metric's distribution and counted in `undef_P`, `undef_R`, `undef_F1`. A metric with no defined resample prints `[n/a]`. In this run every count is 0.
- Every new line starts with `[CI95 `, so the established extractions (`grep '\[Overall\]'`, `^\[HELD-OUT`) match exactly the lines they matched before.

**Sources (G1):**
- **CI accuracy run `37856056081`** (workflow_dispatch on `story/10.6-pr-a-confidence-ranges`, head `49a5338`).
- Baseline: `main` push run `37678069251` (`bab6717`, the 10.3b merge) and the 10.3b close-out run D `37641796495`.

### Lines from `accuracy-output.txt`, verbatim

Run `37856056081`:

```
[Overall] P=0.7924 R=0.7959 F1=0.7941 TP=1763 FP=462 FN=452 FN%=20.41 FP%=20.76
[PERSON] P=0.9204 R=0.9669 F1=0.9431 TP=1284 FP=111 FN=44
[LOCATION] P=0.7464 R=0.7947 F1=0.7698 TP=209 FP=71 FN=54
[ORG] P=0.4909 R=0.4327 F1=0.4600 TP=270 FP=280 FN=354
[HELD-OUT Overall] P=0.7926 R=0.7446 F1=0.7679 TP=172 FP=45 FN=59 FN%=25.54 FP%=20.74
[HELD-OUT PERSON] P=0.8818 R=0.8661 F1=0.8739 TP=97 FP=13 FN=15
[HELD-OUT LOCATION] P=0.7761 R=0.7647 F1=0.7704 TP=52 FP=15 FN=16
[HELD-OUT ORG] P=0.5750 R=0.4510 F1=0.5055 TP=23 FP=17 FN=28
[CI95 Overall] P=[0.7667,0.8265] R=[0.7441,0.8376] F1=[0.7634,0.8264] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 PERSON] P=[0.9094,0.9343] R=[0.9415,0.9839] F1=[0.9318,0.9538] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 LOCATION] P=[0.6495,0.8249] R=[0.7473,0.8485] F1=[0.7086,0.8220] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 ORG] P=[0.4286,0.5866] R=[0.3436,0.5341] F1=[0.3894,0.5506] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT Overall] P=[0.7232,0.8614] R=[0.7098,0.7877] F1=[0.7222,0.8177] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT PERSON] P=[0.8145,0.9519] R=[0.8000,0.9355] F1=[0.8462,0.9118] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT LOCATION] P=[0.6719,0.8939] R=[0.6866,0.8281] F1=[0.6870,0.8516] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT ORG] P=[0.4255,0.7500] R=[0.3191,0.5714] F1=[0.3704,0.6429] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
```

The eight existing lines are **byte-identical** to `37678069251` (and so to run D `37641796495`): `diff` of the lines extracted with `^\[(Overall|PERSON|LOCATION|ORG)\] ` and `^\[HELD-OUT (Overall|PERSON|LOCATION|ORG)\] ` is empty, and the unanchored `[Overall]`/`[PERSON]`/`[LOCATION]`/`[ORG]` and `[HELD-OUT` counts are unchanged.

### Reading the ranges

- A range shows how far a figure could move on another set of documents like these. Its width reflects how few documents there are as much as the detector.
- **The held-out set has 6 documents, so its ranges are wide.** Held-out ORG F1, for example, spans 0.3704 to 0.6429. A held-out change of a few points between two stories is inside its own range.
- The ranges are not centred on the point value, and they are not printed with it; the point value stays in the existing line.
- **Story-to-story comparisons use the paired delta** (AC3), not two overlapping ranges. The artifact now also holds `accuracy-per-document.json` (main-corpus per-document, per-type TP/FP/FN; nothing per document for the held-out set). `scripts/accuracy_paired_delta.py delta <baseline.json> <candidate.json>` resamples the same documents in both runs and prints one `[PAIRED-DELTA …]` line per label; a gain is "outside the paired range" when the range excludes 0 (`excludes_0=yes`). From this PR's merge on, a detector story that reports a precision or F1 gain states this. `recompute <run.json> --lines <accuracy-output.txt>` rebuilds the four main-corpus `[CI95 …]` lines from the JSON (QA's G2 check).

### Notes

- README, FAQ, docs index and tutorials are not updated in this story (Epic 10 G7 interpretation).

## Type-aware exact match (Story 10.3c, 2026-10-09)

**Detector change, same ground truth.** No annotation, scorer or held-out change (G4). The ground truth is the 10.1 one (2,215 main-corpus annotations).

**What changed in the detector** (rule text and STOP R decisions: story 10.3c):
- **Slice M, type-aware exact match (AC1).** When a pattern detection and a model detection have the same span, or the same text once a title is stripped, the pattern one used to be dropped whatever the types. It is now dropped only when both have the same type.
  - With different types, both are kept and the pattern one is flagged `is_ambiguous`. Example: pattern LOCATION "Zorbaville" and model ORG "Zorbaville" both reach validation, and the user picks the type.
  - The CLI validation marks the flagged candidate "(ambiguous)". The desktop app shows the two entries without a marker.
  - The new branch comes before the "Cabinet …" special case, which keeps seeing the pairs it saw before. A debug event `cross_type_exact_match` records the decision with types, match kind and offsets only.
  - This also removes the QA MX-001 drop of 10.3b: a person span reshaped before the merge into the exact text of an organisation or a place is no longer lost.
- **Slice P, hyphenated names (AC3; Lionel, STOP R).** A hyphenated pattern PERSON of the `compound_names` shape ("Zorbal-Quentrac"), in which neither part is a known first name, is still dropped when the model detected the same text as a place or an organisation: this is the behaviour before 10.3c. The place or organisation candidate stays, so the name is still replaced. The check uses the bundled name dictionary only.

**Sources (G1):**
- Before: 10.3b close-out run D `37641796495`, reproduced on `main` by `37891970847`, whose `accuracy-per-document.json` is the paired-delta baseline (AC10).
- Run M (Slice M, head `b18a714`): `37962781237`.
- **After (close-out): run P `37963522411`** (Slices M + P, head `8d25dbe`).

### Lines from `accuracy-output.txt`, verbatim

Run P (`37963522411`, close-out):

```
[Overall] P=0.7920 R=0.7977 F1=0.7949 TP=1767 FP=464 FN=448 FN%=20.23 FP%=20.80
[PERSON] P=0.9205 R=0.9684 F1=0.9439 TP=1286 FP=111 FN=42
[LOCATION] P=0.7482 R=0.8023 F1=0.7743 TP=211 FP=71 FN=52
[ORG] P=0.4891 R=0.4327 F1=0.4592 TP=270 FP=282 FN=354
[HELD-OUT Overall] P=0.7926 R=0.7446 F1=0.7679 TP=172 FP=45 FN=59 FN%=25.54 FP%=20.74
[HELD-OUT PERSON] P=0.8818 R=0.8661 F1=0.8739 TP=97 FP=13 FN=15
[HELD-OUT LOCATION] P=0.7761 R=0.7647 F1=0.7704 TP=52 FP=15 FN=16
[HELD-OUT ORG] P=0.5750 R=0.4510 F1=0.5055 TP=23 FP=17 FN=28
[CI95 Overall] P=[0.7662,0.8264] R=[0.7464,0.8393] F1=[0.7638,0.8272] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 PERSON] P=[0.9095,0.9344] R=[0.9429,0.9858] F1=[0.9324,0.9550] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 LOCATION] P=[0.6509,0.8266] R=[0.7530,0.8551] F1=[0.7115,0.8267] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 ORG] P=[0.4266,0.5858] R=[0.3436,0.5341] F1=[0.3878,0.5506] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT Overall] P=[0.7232,0.8614] R=[0.7098,0.7877] F1=[0.7222,0.8177] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT PERSON] P=[0.8145,0.9519] R=[0.8000,0.9355] F1=[0.8462,0.9118] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT LOCATION] P=[0.6719,0.8939] R=[0.6866,0.8281] F1=[0.6870,0.8516] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT ORG] P=[0.4255,0.7500] R=[0.3191,0.5714] F1=[0.3704,0.6429] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
```

Run M (`37962781237`, Slice M only):

```
[Overall] P=0.7906 R=0.7977 F1=0.7942 TP=1767 FP=468 FN=448 FN%=20.23 FP%=20.94
[PERSON] P=0.9179 R=0.9684 F1=0.9425 TP=1286 FP=115 FN=42
[LOCATION] P=0.7482 R=0.8023 F1=0.7743 TP=211 FP=71 FN=52
[ORG] P=0.4891 R=0.4327 F1=0.4592 TP=270 FP=282 FN=354
[HELD-OUT Overall] P=0.7890 R=0.7446 F1=0.7661 TP=172 FP=46 FN=59 FN%=25.54 FP%=21.10
[HELD-OUT PERSON] P=0.8739 R=0.8661 F1=0.8700 TP=97 FP=14 FN=15
[HELD-OUT LOCATION] P=0.7761 R=0.7647 F1=0.7704 TP=52 FP=15 FN=16
[HELD-OUT ORG] P=0.5750 R=0.4510 F1=0.5055 TP=23 FP=17 FN=28
[CI95 Overall] P=[0.7650,0.8245] R=[0.7464,0.8393] F1=[0.7629,0.8264] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 PERSON] P=[0.9075,0.9310] R=[0.9429,0.9858] F1=[0.9314,0.9529] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 LOCATION] P=[0.6509,0.8266] R=[0.7530,0.8551] F1=[0.7115,0.8267] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 ORG] P=[0.4266,0.5858] R=[0.3436,0.5341] F1=[0.3878,0.5506] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT Overall] P=[0.7188,0.8608] R=[0.7098,0.7877] F1=[0.7189,0.8156] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT PERSON] P=[0.8080,0.9457] R=[0.8000,0.9355] F1=[0.8425,0.9091] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT LOCATION] P=[0.6719,0.8939] R=[0.6866,0.8281] F1=[0.6870,0.8516] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT ORG] P=[0.4255,0.7500] R=[0.3191,0.5714] F1=[0.3704,0.6429] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
```

### Main corpus, before / after

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before (run D) | 79.24% | 79.59% | 79.41% | 1,763 | 462 | 452 |
| **Overall, after (run P)** | **79.20%** | **79.77%** | **79.49%** | 1,767 | 464 | 448 |
| PERSON, before | 92.04% | 96.69% | 94.31% | 1,284 | 111 | 44 |
| **PERSON, after** | **92.05%** | **96.84%** | **94.39%** | 1,286 | 111 | 42 |
| LOCATION, before | 74.64% | 79.47% | 76.98% | 209 | 71 | 54 |
| **LOCATION, after** | **74.82%** | **80.23%** | **77.43%** | 211 | 71 | 52 |
| ORG, before | 49.09% | 43.27% | 46.00% | 270 | 280 | 354 |
| **ORG, after** | **48.91%** | **43.27%** | **45.92%** | 270 | 282 | 354 |

**Per slice** (ΔTP / ΔFP / ΔFN):

| Slice | Runs | PERSON | LOCATION | ORG |
|---|---|---|---|---|
| M: type-aware exact match | `37891970847` → `37962781237` | +2 / +4 / −2 | +2 / 0 / −2 | 0 / +2 / 0 |
| P: hyphenated names | `37962781237` → `37963522411` | 0 / −4 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

**New second candidates per type** (from the G1 runs): Slice M keeps 2 more true people and 2 more true places that were dropped because the model had given them another type. It also offers 4 new PERSON candidates and 2 new ORG candidates that do not match an annotation. The 4 PERSON ones are hyphenated place or company names that the model already detected as a place or an organisation; Slice P removes all 4 (PERSON FP 115 → 111). The 2 ORG ones remain: law-firm names detected with their "Cabinet" prefix, both as ORG by the patterns and as PERSON by the model, where the annotation is the name without the prefix. Both reach validation, the ORG one flagged ambiguous.

### Paired delta (AC10)

Run P against the baseline (`scripts/accuracy_paired_delta.py delta <37891970847 json> <37963522411 json>`):

```
baseline run_id=37891970847 commit=6abf8584b9cb2dbd742ef92078a7ad92a7cc8465
candidate run_id=37963522411 commit=8d25dbe1a31926efa62ab2b6de8130d8ab36d874
[PAIRED-DELTA Overall] dP=-0.0003 [-0.0016,+0.0005] dR=+0.0018 [+0.0005,+0.0033] dF1=+0.0007 [-0.0001,+0.0017] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:yes,F1:no
[PAIRED-DELTA PERSON] dP=+0.0001 [+0.0000,+0.0003] dR=+0.0015 [+0.0000,+0.0041] dF1=+0.0008 [+0.0000,+0.0021] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
[PAIRED-DELTA LOCATION] dP=+0.0018 [+0.0000,+0.0038] dR=+0.0076 [+0.0000,+0.0167] dF1=+0.0045 [+0.0000,+0.0099] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
[PAIRED-DELTA ORG] dP=-0.0018 [-0.0049,+0.0000] dR=+0.0000 [+0.0000,+0.0000] dF1=-0.0008 [-0.0018,+0.0000] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
```

- **No precision or F1 gain is outside the paired range.** The P and F1 gains (PERSON dP +0.0001, dF1 +0.0008; LOCATION dP +0.0018, dF1 +0.0045; Overall dF1 +0.0007) are within it (`excludes_0` no), so they are not presented as wins. Overall dP −0.0003 and ORG dP −0.0018 / dF1 −0.0008 are losses within the range.
- **The overall recall gain is outside the paired range** (dR +0.0018, range +0.0005 to +0.0033).

Run M against the baseline, for the per-slice record:

```
baseline run_id=37891970847 commit=6abf8584b9cb2dbd742ef92078a7ad92a7cc8465
candidate run_id=37962781237 commit=b18a71435278f9578473919460351d5d87c65b47
[PAIRED-DELTA Overall] dP=-0.0018 [-0.0044,+0.0003] dR=+0.0018 [+0.0005,+0.0033] dF1=+0.0000 [-0.0013,+0.0014] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:yes,F1:no
[PAIRED-DELTA PERSON] dP=-0.0025 [-0.0066,+0.0001] dR=+0.0015 [+0.0000,+0.0041] dF1=-0.0006 [-0.0029,+0.0013] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
[PAIRED-DELTA LOCATION] dP=+0.0018 [+0.0000,+0.0038] dR=+0.0076 [+0.0000,+0.0167] dF1=+0.0045 [+0.0000,+0.0099] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
[PAIRED-DELTA ORG] dP=-0.0018 [-0.0049,+0.0000] dR=+0.0000 [+0.0000,+0.0000] dF1=-0.0008 [-0.0018,+0.0000] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
```

### Recall (G3, strict)

FN versus run D: Overall 452 → 448, PERSON 44 → 42, LOCATION 54 → 52, ORG 354 → 354, in run M and in run P. There is no FN increase in any type after either slice.

**Coverage, main corpus** (local check on a dump that reproduces run P exactly; details in the story):
- No annotation matched before becomes a miss.
- No annotation loses its cover by its own type (level 2: 0) or its last cover of any type (level 2b: 0).
- No character covered before by a span of its type is uncovered (level 1: 0): the change only adds candidates, and Slice P only restores the earlier skip.

### Held-out set (G5)

Aggregates only (lines above).
- **Run P versus run D:** the eight held-out lines and the four `[CI95 HELD-OUT …]` lines are identical: FN 59 (PERSON 15, LOCATION 16, ORG 28), FP 45, F1 76.79%. No held-out change.
- **Run M versus run D:** recall unchanged, one more held-out PERSON FP (FP 45 → 46), so P 79.26% → 78.90% and F1 76.79% → 76.61%. With the main-corpus recall gain, this was reported as an overfitting red flag at run M. Slice P removes it.
- Small-sample note: held-out PERSON 112, LOCATION 68, ORG 51 annotations, so 1 ORG FN ≈ 2 points of ORG recall. The held-out ranges are wide (6 documents) and the held-out set has no paired delta.

### Performance (NFR1)

Performance workflow run `37963988214` on the story branch (head `8d25dbe`, the last code commit; later commits change documentation only): **success**. The "Verify benchmark results are non-empty" step passed and listed the 4 benchmarks.

| Run | CPU (`machine_info`) | 2k | 3.5k | 5k | Entity detection 3k |
|---|---|---|---|---|---|
| Branch `37963988214` (`8d25dbe`) | AMD EPYC 7763 | 0.442 s | 0.756 s | 1.116 s | 0.675 s |
| Reference `37641855606` (10.3b close-out `42b2f80`) | AMD EPYC 7763 | 0.438 s | 0.755 s | 1.110 s | 0.671 s |

Both runs used the same CPU, so the comparison is like for like. Timings are unchanged (34 rounds; 10 for entity detection), well under the NFR1 threshold of 30 s. The change adds one type comparison per exact-match pair in the merge loop, and the hyphen check runs only on a different-type exact match.

### Notes

- Pseudonym continuity: the mapping key has no entity type, so two confirmed candidates of different types share one key and one pseudonym; a key already in a database is auto-accepted for both, with the stored pseudonym, as before. Upgrade note in CHANGELOG `[Unreleased]`. Story 10.7 (Type-Aware Mapping Lookup) is the follow-up Lionel added at this story's STOP R.
- README, FAQ, docs index and tutorials are not updated in this story (Epic 10 G7 interpretation).

## Greetings and organisation + country (Story 10.4, 2026-10-11)

**Detector change, same ground truth.** No annotation, scorer or held-out change (G4). The ground truth is the 10.1 one (2,215 main-corpus annotations).

**What changed in the detector** (rule text and STOP R decisions: story 10.4):
- **Slice S, salutations (AC1–AC3).** On a salutation line, a pattern or model PERSON "X, Y" whose two parts are known first names ("Zorbalia, Quentrel,") becomes two PERSONs. A known first name alone on a short line ending with a comma, or right after a greeting, thanks or compliment opener at the start of a line ("Bonjour Zorbalia,", "Merci Zorbalia.", "Bonne initiative Zorbalia."), is offered as PERSON. Openers and the line-length limit are in the new `resources/salutations.yaml`. Nothing changes off a salutation line.
- **Slice O, organisation + place (AC4).** An organisation followed on the same line by one space and a country, region, city or one of UK, US, USA, UE, EU ("Zorbtech France") is offered as one organisation, and the place keeps its own LOCATION (GUIDELINES Q3, G7). The abbreviations are in the new `resources/place_abbreviations.yaml`; the other places come from the bundled lists. A job title is never merged ("VP Europe").
- **Slice A, carried losses (AC5).** An all-caps short form whose letters are the initials of an organisation named in the same text ("ZRQ" for "Zorbal Régionale Quentrix") is offered as an organisation, except a role word ("CEO", "VP"; Lionel, STOP R). A known first name used alone after the person is named in full in the same document ("Zorbalia" after "Zorbalia Quentrel") is offered as PERSON (Lionel, STOP R). Both restore the two annotations that had no covering detection since Story 10.2.
- **Slice D, defined aliases (Lionel, STOP R).** A short name that the text defines ('ci-après dénommée "ZORBTECH"') is offered as an organisation at every occurrence when it is the name of an organisation found in the same text.
- **Slice K, candidate items.** The title-stripped exact match in the merge now needs one span inside the other (no main-corpus change); the organisation prefix form accepts connectors or an elision after its keyword ("Chambre de Commerce …").

**Sources (G1):**
- Before: 10.3c close-out run P `37963522411`, reproduced on `main` by `37975010715`, whose `accuracy-per-document.json` is the paired-delta baseline (AC12).
- Run S `38039302673` (`f469c7a`), run O `38039762663` (`8b52c54`), run A `38040093781` (`e593622`), run D `38173179474` (`2444b69`).
- **After (close-out): run K `38173542707`** (all slices; head `7c1b5fb`, code of `2695dee`).

### Lines from `accuracy-output.txt`, verbatim

Run K (`38173542707`, close-out):

```
[Overall] P=0.8068 R=0.8465 F1=0.8262 TP=1875 FP=449 FN=340 FN%=15.35 FP%=19.32
[PERSON] P=0.9219 R=0.9774 F1=0.9488 TP=1298 FP=110 FN=30
[LOCATION] P=0.7491 R=0.8061 F1=0.7766 TP=212 FP=71 FN=51
[ORG] P=0.5766 R=0.5849 F1=0.5807 TP=365 FP=268 FN=259
[HELD-OUT Overall] P=0.7911 R=0.7706 F1=0.7807 TP=178 FP=47 FN=53 FN%=22.94 FP%=20.89
[HELD-OUT PERSON] P=0.8661 R=0.8661 F1=0.8661 TP=97 FP=15 FN=15
[HELD-OUT LOCATION] P=0.7761 R=0.7647 F1=0.7704 TP=52 FP=15 FN=16
[HELD-OUT ORG] P=0.6304 R=0.5686 F1=0.5979 TP=29 FP=17 FN=22
[CI95 Overall] P=[0.7782,0.8402] R=[0.8230,0.8659] F1=[0.8054,0.8461] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 PERSON] P=[0.9104,0.9361] R=[0.9632,0.9884] F1=[0.9410,0.9580] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 LOCATION] P=[0.6519,0.8275] R=[0.7570,0.8589] F1=[0.7136,0.8290] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 ORG] P=[0.4801,0.6652] R=[0.4844,0.6800] F1=[0.4876,0.6635] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT Overall] P=[0.7194,0.8564] R=[0.7130,0.8286] F1=[0.7216,0.8342] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT PERSON] P=[0.8065,0.9256] R=[0.8000,0.9355] F1=[0.8441,0.8973] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT LOCATION] P=[0.6719,0.8939] R=[0.6866,0.8281] F1=[0.6870,0.8516] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT ORG] P=[0.4286,0.7692] R=[0.3261,0.7606] F1=[0.3704,0.7500] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
```

### Main corpus, before / after

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before (run P) | 79.20% | 79.77% | 79.49% | 1,767 | 464 | 448 |
| **Overall, after (run K)** | **80.68%** | **84.65%** | **82.62%** | 1,875 | 449 | 340 |
| PERSON, before | 92.05% | 96.84% | 94.39% | 1,286 | 111 | 42 |
| **PERSON, after** | **92.19%** | **97.74%** | **94.88%** | 1,298 | 110 | 30 |
| LOCATION, before | 74.82% | 80.23% | 77.43% | 211 | 71 | 52 |
| **LOCATION, after** | **74.91%** | **80.61%** | **77.66%** | 212 | 71 | 51 |
| ORG, before | 48.91% | 43.27% | 45.92% | 270 | 282 | 354 |
| **ORG, after** | **57.66%** | **58.49%** | **58.07%** | 365 | 268 | 259 |

**Per slice** (ΔTP / ΔFP / ΔFN):

| Slice | Runs | PERSON | LOCATION | ORG |
|---|---|---|---|---|
| S: salutations | `37975010715` → `38039302673` | +4 / −1 / −4 | 0 / 0 / 0 | 0 / 0 / 0 |
| O: organisation + place | `38039302673` → `38039762663` | 0 / 0 / 0 | +1 / 0 / −1 | +14 / −14 / −14 |
| A: acronym, first name alone | `38039762663` → `38040093781` | +8 / 0 / −8 | 0 / 0 / 0 | +1 / 0 / −1 |
| D: defined aliases | `38040093781` → `38173179474` | 0 / 0 / 0 | 0 / 0 / 0 | +79 / 0 / −79 |
| K: nested exact match, keyword + connector | `38173179474` → `38173542707` | 0 / 0 / 0 | 0 / 0 / 0 | +1 / 0 / −1 |

The Slice D gain comes from one contract of the main corpus, which defines two aliases used many times (Lionel saw this caveat at STOP R; the Epic 10 final exam will show whether it generalises).

### Paired delta (AC12)

Run K against the baseline (`scripts/accuracy_paired_delta.py delta <37975010715 json> <38173542707 json>`):

```
baseline run_id=37975010715 commit=584641970573dcf74344badebc1f3f9b7694caf0
candidate run_id=38173542707 commit=7c1b5fb5e4def98f577a3e2d7f373b76bec40c38
[PAIRED-DELTA Overall] dP=+0.0148 [+0.0051,+0.0264] dR=+0.0488 [+0.0076,+0.1077] dF1=+0.0313 [+0.0065,+0.0668] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:yes,R:yes,F1:yes
[PAIRED-DELTA PERSON] dP=+0.0013 [+0.0000,+0.0034] dR=+0.0090 [+0.0000,+0.0225] dF1=+0.0050 [+0.0000,+0.0123] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
[PAIRED-DELTA LOCATION] dP=+0.0009 [+0.0000,+0.0030] dR=+0.0038 [+0.0000,+0.0125] dF1=+0.0022 [+0.0000,+0.0074] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:no,R:no,F1:no
[PAIRED-DELTA ORG] dP=+0.0875 [+0.0169,+0.1722] dR=+0.1522 [+0.0174,+0.3236] dF1=+0.1216 [+0.0172,+0.2553] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0 excludes_0=P:yes,R:yes,F1:yes
```

- **Overall and ORG precision and F1 gains are outside the paired range** (`excludes_0=yes`): Overall dP +1.48 points (range +0.51 to +2.64), dF1 +3.13 points (+0.65 to +6.68); ORG dP +8.75 points, dF1 +12.16 points.
- PERSON and LOCATION gains are **within the paired range** (`excludes_0=no`): they are recall fixes (names and places left in clear are now offered), not score wins.
- The overall and ORG recall gains are outside the paired range too.

### Recall (G3, strict)

FN versus run P: Overall 448 → 444 (run S) → 429 (O) → 420 (A) → 341 (D) → 340 (K); PERSON 42 → 38 → 38 → 30 → 30 → 30; LOCATION 52 → 52 → 51 → 51 → 51 → 51; ORG 354 → 354 → 340 → 339 → 260 → 259. There is no FN increase in any type after any slice.

**Coverage, main corpus** (local check on a dump that reproduces run K exactly; details in the story):
- No annotation loses its cover by its own type (level 2: 0) or its last cover of any type (level 2b: 0), and no character covered before by a span of its type is uncovered (level 1: 0).
- The two annotations without any covering detection since Story 10.2, PERSON "Pierre" (`hr_announcement`) and ORG "BRS" (`sales_proposal`), are **restored**, each covered by a detection of its own type.

### Held-out set (G5)

Aggregates only (lines above).
- **Runs S and O:** the eight held-out lines are identical to run P (FN 59, FP 45, F1 76.79%).
- **Run A:** recall unchanged, two more held-out PERSON FPs (FP 45 → 47), so P 79.26% → 78.54% and F1 76.79% → 76.44%. With the main-corpus gain, this is reported as an **overfitting red flag**. It is not a recall drop; the held-out documents are not opened, so its cause is not looked at.
- **Runs D and K:** held-out recall rises, FN 59 → 53 (ORG 28 → 22): R 74.46% → 77.06%, F1 76.79% → 78.07%, ORG F1 50.55% → 59.79%. FP stays 47, so held-out P (79.11%) is still below run P's 79.26%: the run A red flag carries on.
- Small-sample note: held-out PERSON 112, LOCATION 68, ORG 51 annotations, so 1 ORG FN ≈ 2 points of ORG recall. The held-out ranges are wide (6 documents) and the held-out set has no paired delta.

### Performance (NFR1)

Performance workflow run `38174221283` on the story branch (head `7c1b5fb`; its code is that of `2695dee`, the last code commit; later commits change documentation only): **success**. The "Verify benchmark results are non-empty" step passed and listed the 4 benchmarks. A first run, `38173566957` (same head, success, guard step passed), landed on an Intel Xeon Platinum 8573C runner, so it was repeated to compare on the reference CPU.

| Run | CPU (`machine_info`) | 2k | 3.5k | 5k | Entity detection 3k |
|---|---|---|---|---|---|
| Branch `38174221283` (`7c1b5fb`) | AMD EPYC 7763 | 0.443 s | 0.761 s | 1.122 s | 0.689 s |
| Reference `37963988214` (10.3c close-out `8d25dbe`) | AMD EPYC 7763 | 0.442 s | 0.756 s | 1.116 s | 0.675 s |
| Same code as the reference, `main` push `37975010879` (`5846419`) | AMD EPYC 7763 | 0.448 s | 0.765 s | 1.117 s | 0.682 s |
| Branch, first run `38173566957` (not comparable) | Intel Xeon Platinum 8573C | 0.333 s | 0.566 s | 0.834 s | 0.488 s |

On the same CPU the timings are unchanged within run-to-run variation (the two same-code reference runs differ by up to 0.009 s), well under the NFR1 threshold of 30 s. The new rules are one pass over the lines (salutations), a look at the text right after each organisation (organisation + place), and one pass over the document's tokens with interval lookups (short forms, aliases, first names).

### Notes

- Pseudonym continuity: the mapping schema is unchanged and the key still has no entity type. Split greetings give one key per name; an organisation with its place ("Zorbtech France") gets its own key, apart from "Zorbtech"; acronyms and defined aliases get their own key, so their pseudonym differs from the full name's. Upgrade note in CHANGELOG `[Unreleased]`.
- README, FAQ, docs index and tutorials are not updated in this story (Epic 10 G7 interpretation).

## Final-exam set (Story 10.6 PR B, 2026-10-13)

**A blind test set, not scored yet.** PR B adds the final exam, its tooling, a CI job that scores it, and a leakage guard. There is no detector, scorer or main-corpus change (G4), and nothing below comes from scoring the exam. The exam is scored exactly once, at Epic 10 close-out, by a manual dispatch of the `final_exam` job on `main` with Lionel's recorded go (AC8). Its figures are published then (AC9).

**The set** (`tests/test_corpus/final_exam/`, committed as plain files on 2026-10-13):
- **30 synthetic French documents**, 15 planted and 15 natural.
  - They were written by GPT (`gpt-5.5` via `codex exec`) from a brief Lionel approved on 2026-10-09. The brief contains no GUIDELINES text and no corpus text.
  - The planted half carries the six known hard-case categories, each in 6 documents. The natural half has none deliberately.
  - Formats: email threads with quoted replies, PDF-style hard line breaks, tables flattened to text, mixed case, headers and signatures.
- **Annotation:** two independent annotations under `GUIDELINES.md`, by GPT (`gpt-5.5`) and Gemini (`gemini-3.1-pro-preview`). The detector did not pre-annotate, and no Claude agent annotated.
- **Freeze:** the sha256 of the documents, both annotations and the manifest were recorded on 2026-10-10, before Story 10.4 merged. The committed `FINGERPRINTS.sha256` keeps those 91 lines unchanged.
- **Replacements and exceptions:** 3 planted documents were replaced during annotation, because annotator B ran out of output tokens twice on each. One document keeps 947 words, against the brief's 900-word limit, by Lionel's decision.

**Inter-annotator agreement** (pairwise span F1 with the scorer's matching: exact text and type after `_match_key`, one-to-one), from `scripts/final_exam_adjudication.py report`:

```
[AGREEMENT Overall] F1=0.9227 matched=2882 a_only=103 b_only=380
[AGREEMENT PERSON] F1=0.9645 matched=964 a_only=8 b_only=63
[AGREEMENT LOCATION] F1=0.8959 matched=1209 a_only=54 b_only=227
[AGREEMENT ORG] F1=0.9154 matched=709 a_only=41 b_only=90
[DISAGREEMENTS] total=407 type=8 boundary=67 other=1 one-sided=331
```

**Adjudication (Lionel, 2026-10-12):**
- The 407 disagreements form 192 groups of identical cases. Lionel decided each group, splitting one.
- Decisions applied, per disagreement: A 28, B 304, BOTH 66, FIX 2, NONE 7. No unsure case is left.
- **Nested same-type spans (GUIDELINES G5):** 83 pairs, resolved by Lionel's rule "keep the longer one" (PERSON 8, LOCATION 46, ORG 29).
- **Ground truth:** PERSON 1027, LOCATION 1429, ORG 808.

**Spot-check (AC5):** 3 documents where both annotators agreed (272 agreed spans), checked by Lionel: 0 shared errors (MISSING 0, REMOVE 0, RETYPE 0, BOUNDARY 0).

**Guard:** `tests/unit/test_final_exam_leakage.py` runs on every CI run. Lionel allowlisted 157 hits on 2026-10-13: 85 strings in name and place dictionaries, pseudonym lists and older unit tests, all last changed before the exam was written.

### Notes

- The regular accuracy job never loads the set: `tests/test_corpus/final_exam/` is outside `accuracy.yaml`'s push paths and every loader. B12.3 shows that the regular run on the PR B branch is identical to `main`.
- README, FAQ, docs index and tutorials are not updated in this story until close-out (Epic 10 G7 interpretation).

## Final exam (Story 10.6, scored 2026-10-13)

**The one scored run of the final exam:** CI run `38382553368`.
- It was a `workflow_dispatch` on `main` at `c63a7b6` (PR #92's merge), started on 2026-10-13 at 10:19 UTC by Lionel, with his recorded go ("i'm giving my go").
- Its ledger is `tests/test_corpus/final_exam/RUNS.md`.
- The first line of `accuracy-output.txt` is `final_exam_target=real fingerprints_sha256=faea9dc9dc9163bb4ae7e26fd789870f20ee398694e3b06a9d29f16333815005`, the committed `FINGERPRINTS.sha256`. The job checked every fingerprint before scoring.
- QA's own check of the run (G2, B14.3): PASS.

### Lines from `accuracy-output.txt`, verbatim

```
[FINAL-EXAM Overall] P=0.6233 R=0.6057 F1=0.6144 TP=1977 FP=1195 FN=1287 FN%=39.43 FP%=37.67
[CI95 FINAL-EXAM Overall] P=[0.5956,0.6496] R=[0.5838,0.6281] F1=[0.5926,0.6356] unit=document docs=30 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM PERSON] P=0.6744 R=0.7098 F1=0.6917 TP=729 FP=352 FN=298
[CI95 FINAL-EXAM PERSON] P=[0.6240,0.7190] R=[0.6473,0.7651] F1=[0.6393,0.7365] unit=document docs=30 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM LOCATION] P=0.6727 R=0.7019 F1=0.6870 TP=1003 FP=488 FN=426
[CI95 FINAL-EXAM LOCATION] P=[0.6360,0.7077] R=[0.6708,0.7324] F1=[0.6562,0.7159] unit=document docs=30 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM ORG] P=0.4083 R=0.3032 F1=0.3480 TP=245 FP=355 FN=563
[CI95 FINAL-EXAM ORG] P=[0.3486,0.4686] R=[0.2490,0.3613] F1=[0.2955,0.3997] unit=document docs=30 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM PLANTED Overall] P=0.6257 R=0.6065 F1=0.6160 TP=1085 FP=649 FN=704 FN%=39.35 FP%=37.43
[CI95 FINAL-EXAM PLANTED Overall] P=[0.5852,0.6634] R=[0.5839,0.6315] F1=[0.5873,0.6437] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM PLANTED PERSON] P=0.6661 R=0.6941 F1=0.6798 TP=397 FP=199 FN=175
[CI95 FINAL-EXAM PLANTED PERSON] P=[0.5869,0.7356] R=[0.6000,0.7715] F1=[0.5984,0.7487] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM PLANTED LOCATION] P=0.6982 R=0.7050 F1=0.7016 TP=576 FP=249 FN=241
[CI95 FINAL-EXAM PLANTED LOCATION] P=[0.6505,0.7419] R=[0.6608,0.7447] F1=[0.6586,0.7394] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM PLANTED ORG] P=0.3578 R=0.2800 F1=0.3142 TP=112 FP=201 FN=288
[CI95 FINAL-EXAM PLANTED ORG] P=[0.2844,0.4353] R=[0.1934,0.3743] F1=[0.2344,0.3919] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM NATURAL Overall] P=0.6203 R=0.6047 F1=0.6124 TP=892 FP=546 FN=583 FN%=39.53 FP%=37.97
[CI95 FINAL-EXAM NATURAL Overall] P=[0.5848,0.6582] R=[0.5668,0.6449] F1=[0.5806,0.6452] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM NATURAL PERSON] P=0.6845 R=0.7297 F1=0.7064 TP=332 FP=153 FN=123
[CI95 FINAL-EXAM NATURAL PERSON] P=[0.6200,0.7383] R=[0.6476,0.7982] F1=[0.6390,0.7566] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM NATURAL LOCATION] P=0.6411 R=0.6977 F1=0.6682 TP=427 FP=239 FN=185
[CI95 FINAL-EXAM NATURAL LOCATION] P=[0.5932,0.6895] R=[0.6537,0.7446] F1=[0.6303,0.7070] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[FINAL-EXAM NATURAL ORG] P=0.4634 R=0.3260 F1=0.3827 TP=133 FP=154 FN=275
[CI95 FINAL-EXAM NATURAL ORG] P=[0.3698,0.5544] R=[0.2634,0.3966] F1=[0.3171,0.4481] unit=document docs=15 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
```

The same run printed the regular 16 lines unchanged. They are byte-identical to `main` run `38212303870` at `2d4a029`, the 10.4 merge:

```
[Overall] P=0.8068 R=0.8465 F1=0.8262 TP=1875 FP=449 FN=340 FN%=15.35 FP%=19.32
[PERSON] P=0.9219 R=0.9774 F1=0.9488 TP=1298 FP=110 FN=30
[LOCATION] P=0.7491 R=0.8061 F1=0.7766 TP=212 FP=71 FN=51
[ORG] P=0.5766 R=0.5849 F1=0.5807 TP=365 FP=268 FN=259
[HELD-OUT Overall] P=0.7911 R=0.7706 F1=0.7807 TP=178 FP=47 FN=53 FN%=22.94 FP%=20.89
[HELD-OUT PERSON] P=0.8661 R=0.8661 F1=0.8661 TP=97 FP=15 FN=15
[HELD-OUT LOCATION] P=0.7761 R=0.7647 F1=0.7704 TP=52 FP=15 FN=16
[HELD-OUT ORG] P=0.6304 R=0.5686 F1=0.5979 TP=29 FP=17 FN=22
[CI95 Overall] P=[0.7782,0.8402] R=[0.8230,0.8659] F1=[0.8054,0.8461] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 PERSON] P=[0.9104,0.9361] R=[0.9632,0.9884] F1=[0.9410,0.9580] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 LOCATION] P=[0.6519,0.8275] R=[0.7570,0.8589] F1=[0.7136,0.8290] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 ORG] P=[0.4801,0.6652] R=[0.4844,0.6800] F1=[0.4876,0.6635] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT Overall] P=[0.7194,0.8564] R=[0.7130,0.8286] F1=[0.7216,0.8342] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT PERSON] P=[0.8065,0.9256] R=[0.8000,0.9355] F1=[0.8441,0.8973] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT LOCATION] P=[0.6719,0.8939] R=[0.6866,0.8281] F1=[0.6870,0.8516] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT ORG] P=[0.4286,0.7692] R=[0.3261,0.7606] F1=[0.3704,0.7500] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
```

### Reading the result

- **Headline (Lionel, B15.2):** final-exam F1 61.4% (95% range 59.3–63.6%), precision 62.3%, recall 60.6%. 39.4% of the annotated entities are missed (`FN%`).
- **By type:** PERSON F1 69.2%, LOCATION 68.7%, ORG 34.8%. Organisations remain the weak point.
- **Planted vs natural:** F1 0.616 on the 15 documents seeded with the known hard cases, 0.612 on the 15 natural ones. The hard cases Epic 10 targeted are not where the score is lost: the drop from the development corpus comes from unfamiliar documents in general.
- **Context:** the same detector scores F1 82.6% on the development corpus and 78.1% on the 6-document held-out set (CI run `38212303870`). The gap to 61.4% measures how far the rules fit the documents they were built on.

### Caveats

- **Synthetic documents.** GPT (`gpt-5.5`) wrote all 30 documents from a brief Lionel approved. Real documents may score differently.
- **Replacements (N1 bias note).** 3 planted documents were replaced during annotation, because Gemini (annotator B, `gemini-3.1-pro-preview` at temperature 0) hit its output-token limit twice on each. The replacements may favour planted documents that are easier to annotate.
- **One length exception.** One document keeps 947 words, against the brief's 900 (Lionel, 2026-10-10).
- **G5, "keep the longer one".** At the merge, 83 nested same-type pairs (PERSON 8, LOCATION 46, ORG 29) were resolved by keeping the longer span (Lionel, 2026-10-12). Where the shorter span was the right one, the ground truth is wrong there.
- **Ground truth.** It comes from two model annotations; Lionel adjudicated their 407 disagreements in 192 groups and spot-checked 3 documents, finding 0 shared errors. Errors both models share in the other 27 documents can remain.
- **Scored once.** The numbers were not used for any decision or tuning, except Lionel's choice of the public figure (B15.2).

### Public number (B15.2)

Lionel chose, on 2026-10-13: **"Final exam as headline (Recommended)"**. README, README.fr, the FAQ, the docs home page and the tutorial lead with the final exam and give the development-corpus and held-out figures as context, all from these runs. The previous figure (F1 58.53%, v2.2.0) stays in the README's historical table.

## A first name on its own (Story 14.1, 2026-11-26)

**Detector change, same ground truth.** No annotation, scorer or held-out change. The ground truth is the 10.1 one (2,215 main-corpus annotations).

**What changed in the detector** (rule text and Lionel's decisions: story 14.1): a capitalised word whose folded form is a first name of the pseudonym library or of `french_names.json` becomes a PERSON wherever it stands alone, that is, unless a PERSON already overlaps it, or a LOCATION or ORG overlaps it and holds another name word of the same line (`HybridDetector._lone_first_names`). A name that is exactly a place or an organisation also gets a PERSON; Story 15.1's review marks the row whose pseudonym is not written.

**Sources:**
- Before: the baseline run `39998847851` (`workflow_dispatch`, 2026-10-23), whose 16 lines equal run `38212303870`'s, printed above in "Final exam". The tests-first control run `45716792695` (`282af61`, Story 14.1's tests on main's detector) gives the same 31 bracketed lines. Stories 15.1 and 16.1 left detection unchanged: their runs `45348172645` and `45664641640` give the same lines too.
- **After: G1 run `45776619159`** (`4367cfe`, the fix). QA's G2 run `45781934884` (`0439076`, the story's head) and the `main` push run `45954644200` (`2f18895`, PR #137's merge) give the same 31 bracketed lines.
- Saved copy of the new baseline, since CI artifacts expire: `C:\Users\devea\Documents\GitHub\rgpd-analysis\r143\acc\r45776619159\accuracy-output.txt` (129 lines, 31 bracketed; sha256 `79478a04ddb126427bba2c09cbebd613f1b929eb5b3bd7d22da50f8a6d245cb1`). Later stories compare their bracketed lines with it.
- Stories 17.1, 18.1 and 16.2 left this baseline unchanged: Story 17.1's G1 run `46312986050` and QA's G2 run `46313177558` (`3341c34`), Story 18.1's G1 run `46592295032` and QA's G2 run `46592394917` (`d6bf412`), and Story 16.2's G1 run `46748763056` and QA's G2 run `46748925163` (`91f1b74`), each give the same 31 bracketed lines as `45776619159`. Stories 15.1 and 16.1 landed before Story 14.1; their runs are under "Before" above, identical to `39998847851`.

### Lines from `accuracy-output.txt`, verbatim

Run `45776619159` (G1; the new baseline). Copied from the saved run output `C:\Users\devea\Documents\GitHub\rgpd-analysis\r143\acc\r45776619159\accuracy-output.txt` (sha256 `79478a04…`), where each of the 16 lines appears byte for byte. The four CI95 lines that changed (`[CI95 Overall]`, `[CI95 PERSON]`, `[CI95 HELD-OUT Overall]`, `[CI95 HELD-OUT PERSON]`) are recorded only there and here, not in Story 14.1 or its gate, which give the point figures:

```
[Overall] P=0.8001 R=0.8474 F1=0.8231 TP=1877 FP=469 FN=338 FN%=15.26 FP%=19.99
[PERSON] P=0.9091 R=0.9789 F1=0.9427 TP=1300 FP=130 FN=28
[LOCATION] P=0.7491 R=0.8061 F1=0.7766 TP=212 FP=71 FN=51
[ORG] P=0.5766 R=0.5849 F1=0.5807 TP=365 FP=268 FN=259
[HELD-OUT Overall] P=0.7948 R=0.7879 F1=0.7913 TP=182 FP=47 FN=49 FN%=21.21 FP%=20.52
[HELD-OUT PERSON] P=0.8707 R=0.9018 F1=0.8860 TP=101 FP=15 FN=11
[HELD-OUT LOCATION] P=0.7761 R=0.7647 F1=0.7704 TP=52 FP=15 FN=16
[HELD-OUT ORG] P=0.6304 R=0.5686 F1=0.5979 TP=29 FP=17 FN=22
[CI95 Overall] P=[0.7677,0.8365] R=[0.8233,0.8671] F1=[0.8002,0.8448] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 PERSON] P=[0.8918,0.9287] R=[0.9672,0.9884] F1=[0.9327,0.9542] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 LOCATION] P=[0.6519,0.8275] R=[0.7570,0.8589] F1=[0.7136,0.8290] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 ORG] P=[0.4801,0.6652] R=[0.4844,0.6800] F1=[0.4876,0.6635] unit=document docs=25 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT Overall] P=[0.7224,0.8599] R=[0.7251,0.8439] F1=[0.7284,0.8456] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT PERSON] P=[0.8065,0.9310] R=[0.8731,0.9400] F1=[0.8571,0.9120] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT LOCATION] P=[0.6719,0.8939] R=[0.6866,0.8281] F1=[0.6870,0.8516] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
[CI95 HELD-OUT ORG] P=[0.4286,0.7692] R=[0.3261,0.7606] F1=[0.3704,0.7500] unit=document docs=6 resamples=10000 seed=20261008 undef_P=0 undef_R=0 undef_F1=0
```

### Main corpus, before / after

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before (`39998847851`) | 80.68% | 84.65% | 82.62% | 1,875 | 449 | 340 |
| **Overall, after (`45776619159`)** | **80.01%** | **84.74%** | **82.31%** | 1,877 | 469 | 338 |
| PERSON, before | 92.19% | 97.74% | 94.88% | 1,298 | 110 | 30 |
| **PERSON, after** | **90.91%** | **97.89%** | **94.27%** | 1,300 | 130 | 28 |
| LOCATION, before and after | 74.91% | 80.61% | 77.66% | 212 | 71 | 51 |
| ORG, before and after | 57.66% | 58.49% | 58.07% | 365 | 268 | 259 |

The 20 new PERSON false positives are words that are also first names, offered as persons: « Azure » ×19 and « Ruby » ×1 (Story 14.1, Dev Notes "Measurements"). The two new true positives are « Kevin » and « Sarah », which the app had found only as a place or an organisation.

### Recall (G3, strict)

No recall drop in any type: FN Overall 340 → 338, PERSON 30 → 28, LOCATION and ORG unchanged.

**The precision drop and Lionel's decision (G3).** Epic 14's rule stops the story on any precision drop. Lionel accepted the PERSON numbers on 2026-11-26 ("yes"); his question showed main-corpus PERSON wrong rows 110 → 130, missed 30 → 28, P 92.2% → 90.9%, R 97.7% → 97.9%, the held-out PERSON numbers below, and places and organisations unchanged (Story 14.1, Decisions Recorded, G3). The `[Overall]` line (P 80.68% → 80.01%, from the same 20 wrong persons) was not in that question; it reached him in the final PR text of PR #137, « Overall, main corpus: precision 80.7% → 80.0%, recall 84.65% → 84.74% », which he approved the same day ("yes"; Story 14.1, Decisions Recorded, "The final PR text"; QA's DOC-141-01).

### Held-out set (G5)

Aggregates only (lines above).

| | Precision | Recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| Overall, before | 79.11% | 77.06% | 78.07% | 178 | 47 | 53 |
| **Overall, after** | **79.48%** | **78.79%** | **79.13%** | 182 | 47 | 49 |
| PERSON, before | 86.61% | 86.61% | 86.61% | 97 | 15 | 15 |
| **PERSON, after** | **87.07%** | **90.18%** | **88.60%** | 101 | 15 | 11 |
| LOCATION, ORG | unchanged | | | | | |

Four more held-out persons found and no new wrong row, so no held-out loss. Small-sample note: held-out PERSON holds 112 annotations, so 1 FN is about 0.9 points of recall; the held-out documents are not opened.

### Notes

- Not computed here: the paired delta (`scripts/accuracy_paired_delta.py`) and a performance comparison. Story 14.1 QA measured the rule's own cost: 86 ms on a 10,158-word document, and about 2.17 s on a 10,000-line list of names, since the rule's overlap scan grows with the square of the number of names (PERF-141-01, `docs/BACKLOG.md` TD-012). On `main` at `2f18895`, Performance & Stability Tests run `45954642908` passed (4 passed, 3 skipped).
- README, README.fr, the FAQ and the docs home page (English and French) still give the development-corpus and held-out figures of run `38212303870` (F1 82.6% and 78.1%). They are not updated here; the new figures are 82.3% and 79.1%. The final-exam headline (run `38382553368`) stays: the final exam was scored once.
