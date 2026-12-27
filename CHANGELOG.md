# Changelog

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
