# Changelog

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
