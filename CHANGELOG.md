# Changelog

## 0.17.1 — Excel round-trip reliability and Windows verification

- Fix XLSX imports when a dimensionless worksheet omits trailing blank cells, including a blank selected numeric column exported by DataClean AI. Preserve missing values while keeping CSV and extra-field validation strict ([PR #26](https://github.com/amit-singh-ds/DataClean-AI/pull/26)).
- Add three regression tests; all 164 tests passed on the maintainer's Windows laptop (Python 3.14.3). Re-import of the previously failing sample workbook retained 10 rows, four missing cells and a score of 92.0.
- Document measured Windows benchmarks for the 20,000-row dashboard and separate 250,000-row streaming workflow, and the maintainer-reported successful export with Wi-Fi disconnected. Measurements exclude browser and other processes and are not performance guarantees.

## 0.17.0 — Worksheet selection, consolidation and large CSV mode

- Select individual Excel worksheets without changing the original workbook. Switching sheets clears cleaning history, checkpoints and source confirmations; exports contain the selected sheet only.
- Consolidate up to five matching CSV/XLSX files (5 MiB combined). Align reordered columns by exact trimmed header names, reject unmatched schemas, and remove duplicates across the combined dataset. Export a source manifest mapping imported record ranges to files. Batch XLSX imports use the first worksheet.
- Add an experimental offline, standard-library large CSV cleaner and Windows launcher, with a bounded disk-backed exact deduplication index, basic trim/missing-value rules and CSV/JSON output. Supports up to 100 MiB, 250,000 rows and 5,000,000 cells, whichever limit applies first; requires free temporary disk space. This separate mode does not include the dashboard, ML, Excel/PDF exports, or full interactive audit.
- Keep the interactive dashboard limits unchanged. Add synthetic benchmark tooling, worksheet and batch provenance safeguards, output overwrite protection and 31 new regression cases across the three feature changes. Linux synthetic streaming benchmark processed 250,000 rows in 3.363 seconds with 16.0 MiB process peak RSS; physical 4 GB Windows performance had not yet been measured at the original release.

## 0.16.1 — Windows benchmark and sales reconciliation

- Add a one-click Windows synthetic performance benchmark after initial setup; report native peak process resident memory on Windows, Linux and macOS, with an explicit unavailable fallback.
- Include a reproducible fictional sales reconciliation case with sample files, conservative rules, audit exports and source-check walkthrough. No real customer data or claimed real-world adoption.
- Verify that the application footer version matches the requested release, alongside the README and top CHANGELOG entry.
- Keep input limits, offline processing, validation and export behavior unchanged. Process memory excludes the browser and other applications; a real 4 GB Windows laptop measurement is still needed.

## 0.16.0 — bounded resource usage

- Bound logical text size during importing and missing-value filling, including repeated workbook strings; reject oversized column labels.
- Limit CSV export buffers and multipart form parts; return clear oversized-request errors and add defensive response headers.
- Skip duplicate tracking when disabled; retain existing API, offline operation and cleaning rules for supported files.
- Add regression coverage for import, imputation, export and request limits.

## 0.15.0 — traceable cleaning and quality reports

- Export a value-free current-run cleaning audit identifying changed retained cells and explicit removal reasons for initial duplicates, missing-value rules and final duplicates.
- Export before/after quality issues for missing values, invalid formats, custom constraints, repeated keys, duplicate rows and composite keys; no raw cell values in either new report.
- Add dashboard downloads, documentation and tests; retain existing export behavior, limits and scoring. Reports are snapshots, not persistent audit history.

## 0.14.0 — custom business validation

- Add opt-in inclusive decimal ranges and exact permitted-value lists per column. No automatic data changes or row deletion.
- Show before/after custom failures, review failing cells in paginated preview, and incorporate nonblank failures in the column rule score and PDF summary.
- Preserve constraints in Undo/Redo, recipes and workflows; retain older recipe compatibility and the existing overall quality score.
- Add bounded validation and regression coverage.

## 0.13.0 — portable cleaning workflow checkpoints

- Save up to ten named checkpoints of successfully applied cleaning settings, restore a checkpoint through existing recipe validation, and remove temporary checkpoints.
- Export/import a bounded JSON workflow with strict schema and per-checkpoint validation; require matching column names and order. Import never applies rules automatically or stores dataset records.
- Validate workflows without running cleaning or ML analysis, preserve current recipe compatibility, and add seven regression tests.

## 0.12.0 — composite key validation

- Configure one exact composite key using two to five distinct columns; compare completeness, repeated groups, repeated members and passing-key scores before and after cleaning.
- Review duplicate combinations in the paginated data preview without deleting records or changing the overall quality score.
- Preserve composite configuration in recipes and Undo/Redo, and include an aggregate PDF page. Older recipes remain valid.
- Add regression coverage for tuple collisions, incomplete keys, strict input validation and export behavior.

## 0.11.0 — advanced validation, key review and profiling reports

- Add integer, nonnegative decimal and boolean syntax checks, plus opt-in exact single-column unique-key checks with before/after counts and repeated-key preview highlights.
- Add non-destructive column rule scores and review recommendations for invalid formats or repeated identifier-like values; preserve existing quality score and exports.
- Extend PDF reporting with column completeness, distinct/single-occurrence counts, validation scores and repeated-key counts.
- Bound preview match storage to two pages; keep existing input caps, local processing and recipe compatibility for older recipes.
- Add a synthetic order case study, regression tests, security policy and weekly dependency-update configuration.

## 0.10.1 — spreadsheet export integrity and bounded downloads

- Keep unsupported numeric Excel replacements as literal text instead of coercing non-finite, scientific-notation or precision-sensitive values to floating point; keep blank measure cells empty.
- Extend the CSV formula-prefix guard and encode rows directly into the output byte buffer.
- Skip unused quality profiling for ordinary file and recipe downloads; add opt-in CSV/XLSX timings to the synthetic benchmark and run them in Windows/Linux CI.
- Add six regression tests covering spreadsheet literals, Unicode/CSV escaping, numeric replacements and unnecessary profile work. No input limits, cleaning rules or quality score formulas changed.

## 0.10.0 — user source checks and review reporting

- Let users confirm or revoke an exact retained replacement after checking a source outside the app. Session decisions are bounded and tied to source bytes, record position, method and value.
- Filter pending checks; distinguish observed numeric values, user-confirmed replacements, unconfirmed replacements, blanks and invalid values in measure totals.
- Add review-cleared CSV, updated review audit statuses and a dedicated PDF reporting page. Normal data exports and quality score remain unchanged.
- Add API regression tests and browser smoke coverage; no automatic source verification or persistent ledger.

## 0.9.0 — retained replacement review

- Trace retained rows to imported data-record numbers through trimming, both duplicate-removal passes and row deletion.
- Mark filled cells as unverified, count affected retained rows and remaining blanks, and distinguish fill operations on removed rows.
- Add review and replacement filters, a full-result review audit CSV, and retained review summary in the PDF report.
- Keep the original dataset unchanged and avoid representing estimates as verified facts.
- Add regression tests for source-record mapping, final duplicate collisions, deleted rows, filtering, paging, formula-safe audit export and PDF summaries; add browser smoke coverage.

## 0.8.0 — local data profiling

- Compare exact nonblank, missing, distinct and single-occurrence counts for every column before and after cleaning.
- Inspect the five most frequent values and completeness with bounded display lengths.
- Review prioritized, rule-based recommendations for gaps, whitespace and constant or unique fields without automatic mutations.
- Link each column directly to Column studio for undoable cleaning.
- Skip ML training and profiling for CSV, Excel, recipe and preview requests; PDF retains existing insights.
- Add regression tests, browser smoke test and reproducible 200,000-cell synthetic benchmark.

## 0.7.0 — web demonstration

- Add an interactive, dependency-free browser demo based on the bundled synthetic datasets.
- Compare the demo with the Python cleaning implementation across 72 combinations and test CSV export.
- Keep private file uploads and advanced analytics in the full local application.

## 0.7.0

- Review full Before and After tables with 50-row pages and source-table row numbers.
- Search all columns or one column and filter missing cells, exact duplicate-group members, and invalid formats.
- Add explicit decimal-number syntax checks for mixed-format columns.
- Preserve whole-dataset exports and score calculation regardless of preview filters.
- Skip ML training when loading cleaned preview pages and add regression tests for search, pagination and filters.

## 0.6.0

- Save and reload versioned JSON cleaning recipes for repeatable analysis on datasets with the same column names and order.
- Validate recipe size, schema, settings and numeric compatibility on the local server. Recalculate derived statistics for each dataset.
- Apply valid recipes as a single undoable action, with a clear error for incompatible inputs.
- Add API regression tests for recipe round trips, compatibility, privacy and malformed inputs.

## 0.5.0

- Added offline isolation forest review, distribution and correlation charts, and median imputation suggestions.
- Added column-specific missing-value and format rules, undo/redo, and audit reports in the preceding releases.

