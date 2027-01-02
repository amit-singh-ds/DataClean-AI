# DataClean AI

Clean CSV and Excel files locally, compare changes and export an audit report. DataClean AI helps analysts review duplicate rows, missing cells, date formats and unusual numeric values before loading a dataset into Excel or Power BI.

**v0.17.1** · Python 3.12 · Flask · Apache-2.0 · Maintained by Amit Kumar Singh

[Windows setup in Hinglish](START-HERE.md) · [Contributing](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Apache License 2.0](LICENSE)

![DataClean AI showing the quality score, missing cells and cleaning activity](docs/dashboard.png)

## Help test DataClean AI

Try the sample demo in your browser, or test the full offline application with synthetic data. Share reproducible bugs, usability feedback or a workflow suggestion in the [community testing thread](https://github.com/amit-singh-ds/DataClean-AI/issues/5). Honest feedback is welcome; no star or fork is required.

[Public dataset validation: when identical rows should be preserved](docs/public-dataset-validation.md) — an exploratory test on a publicly available CSV, with reproducible results and conservative cleaning rules.

### Reproducible portfolio demonstrations

[Explore three synthetic case studies](docs/portfolio-cases.md): e-commerce sales, inventory data quality and Excel-compatible MIS reporting. Together, these demos process 361 fictional records with the local streaming CSV engine, remove nine exact duplicates after trimming, and preserve unresolved missing values and conflicting keys for review. The separate demonstration script adds business-rule flags; these are not paid client projects or evidence of external adoption.

Run `python examples/portfolio_cases.py portfolio-output` from the repository root (use a new output folder) to generate raw and cleaned CSV files, JSON statistics and review flags. No paid API is needed.

## Interactive browser demo

[**Try the live browser demo**](https://amit-singh-ds.github.io/DataClean-AI/) · [Watch/download the full application walkthrough (MP4)](docs/DataClean-AI-v0.8.0-Demo.mp4)

The static sample demo in `docs/demo/` runs without a Python installation or an API key. Open `docs/demo/index.html` in a browser, choose a synthetic dataset, change cleaning rules, compare the quality metrics and download the cleaned CSV.

The demo is deliberately limited to bundled synthetic data and basic cleaning controls. The full offline application handles your own CSV/XLSX files, advanced column rules, machine learning and PDF/Excel exports. The JavaScript demo is regression-tested against the Python cleaning engine across 72 sample rule combinations.

## Try it in two minutes

1. Install Python 3.12, extract the source and double-click **START.cmd** on Windows. The first run needs internet for dependencies. The app then works offline without an API key.
2. Choose **ML insights → Try ML demo**. This loads 40 synthetic orders. Row 32 contains an unusually high amount of 8,400.
3. Choose **Smart Clean**. The missing amount becomes 1,069, the median of 39 observed amounts. The flagged value stays in the dataset.
4. Compare **Before** and **After**. Choose **Amount** under Numeric column for Excel totals, or export the PDF for a review meeting.

The local isolation forest flags unusual observations. Smart Clean applies a separate median rule. Neither the flag nor the completeness score can establish whether a value is correct.

## Quick start

Use Python 3.12. On Windows extract the repository and double-click START.cmd. The first launch creates a virtual environment and downloads dependencies. Subsequent launches run offline. Alternatively, from the repository root on macOS/Linux run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

The browser opens a random loopback port. Stop with Ctrl+C. Use only on your own machine with trusted files. No database or cloud upload. Browser downloads and temporary files may persist locally. Do not expose this development server to a network.

## Large CSV mode (offline, experimental)

For CSV inputs too large for the interactive dashboard, double-click **LARGE-CSV.cmd** on Windows or run:

```sh
python large_csv.py "raw.csv" "cleaned.csv" --missing keep
```

The separate streaming workflow requires only Python 3.10+ and the standard library. It reads one bounded CSV record at a time and uses an exact temporary SQLite index on disk for duplicate removal. Default rules trim whitespace, keep missing cells, and retain the first duplicate after cleaning. Use `--missing drop` or `--missing fill --fill Unknown`, `--keep-duplicates` or `--keep-whitespace` if needed. No input files are altered; existing output CSVs or sibling `.report.json` files are never overwritten. The JSON summary reports basic counts, not a factual-quality score or source verification.

Limits: one UTF-8 CSV, 100 MiB input, 250,000 rows, 5,000,000 cells, 100 columns, 65,536 characters per field, 1 Mi characters per logical record, 256 MiB output and 512 MiB temporary database. Free disk space is required in the output folder. Temporary local files are deleted on normal completion or handled errors; interrupted power or process termination may leave temporary data. Use trusted files and a private output directory. This mode does not provide the dashboard, ML, column-specific recipes, interactive audit, Excel or PDF exports, or multi-file consolidation. The default dashboard limits are unchanged. Run `python benchmark_large.py` to reproduce a 250,000-row, 2.5-million-cell synthetic CSV benchmark, or use `--rows 25000` for a smaller test. On one Linux development run (Python 3.12.16), 250,000 rows took 3.363 seconds, removed 249 injected duplicates and reached 16.0 MiB peak resident process memory. These measurements exclude the browser and other processes, are not a Windows 4 GB laptop test, and are not a general performance guarantee.

## Validation and key review · 0.11.0

In **Column studio**, select a field and choose the new Integer, Nonnegative decimal (no minus sign), or Boolean syntax checks. The checks retain invalid values for inspection. Boolean accepts true/false, yes/no and 1/0 case-insensitively. The integer check accepts signed whole numbers, including leading zeros; nonnegative decimals accept optional plus and no minus or exponent. These are syntax checks, not evidence of factual accuracy.

Enable **Require unique nonblank values** only for fields that must identify each row. This checks exact, case-sensitive text in the selected table; whitespace is significant unless the trim rule removed it. A repeated key flags every nonblank group member, even when other columns differ. Blank keys do not form a duplicate group. The original duplicate-row removal rule remains separate. Use **Review repeated keys** or the corresponding Data preview filter to inspect one selected key or all configured keys. The check is non-destructive and is saved in cleaning recipes; recipes without it continue to load.

**Composite key validation (v0.12.0):** in the Composite keys panel choose two to five distinct columns that jointly identify a record (for example, Order ID and Line Number), then Apply key. Compare complete/incomplete keys, duplicate members, duplicate groups and key score before/after. Review repeated combinations highlights every selected key field in each matching row. The tuple comparison is exact and case-sensitive; any blank component makes a key incomplete rather than repeated. No row is removed by this check. The key is included in recipes, Undo/Redo and PDF reports; existing recipes without it still work. The single-column rule score and overall quality score are unchanged.


Data profiling shows the before/after rule score (100 × nonblank cells passing configured checks ÷ row count), invalid format counts and repeated key members. Cells failing both checks count once in the score. Text-only checks measure completeness. Empty tables have no rule score. The overall quality score remains unchanged; neither score establishes factual accuracy. Review-cleared CSV still means no blanks or unchecked fills, not a validation-pass export.

The PDF includes a separate column profiling summary with completeness, distinct/single-occurrence counts, rule scores, invalid format counts and repeated-key members; it omits raw frequency values. New review suggestions flag configured key repetitions, possible identifier-like repetitions and final invalid formats without applying rules. See the [synthetic order case study](docs/validation-case-study.md).

Preview paging now retains only the requested page and last page of matching rows rather than a list of every match. File caps are unchanged. Dependencies have weekly update checks configured; see [Security policy](SECURITY.md).

## Safer spreadsheet exports · 0.10.1

The selected numeric Excel column now converts only supported plain decimal values (at most 15 digits, without leading-zero codes). Non-finite values, exponents, precision-sensitive strings and other unsupported replacements remain **literal text** instead of being rounded, erased or interpreted as formulas. Blank measure cells remain empty. Excel totals omit text cells; the separate reportable total may include user-confirmed decimals up to its independent 32-character limit. Review both before relying on a total.

CSV exports apply an apostrophe guard to formula-like prefixes, including common full-width variants and leading tab, carriage-return or line-feed characters. Plain signed decimal values remain unchanged; this guard is not a guarantee about the behavior of every spreadsheet application. Prefer XLSX to preserve literal strings and inspect the file before use.

CSV output is encoded directly into a byte buffer and ordinary CSV/XLSX and recipe downloads skip unused before/after quality calculations. The 5 MiB, 20,000-row and 200,000-cell input limits remain unchanged.

## User source checks and reporting · 0.10.0

![Synthetic demonstration of a user-confirmed replacement and included total](docs/source-checks.png)

Open **Data preview → After**, then **Show review rows**. A filled cell offers **Confirm source**. Confirm only after comparing that exact replacement with a trustworthy original record outside the app. **Undo check** revokes a decision; use the **With filled replacements (After)** filter to revisit confirmed cells. A pending row contains any blank or unchecked replacement; a review-cleared row has neither. These are completion indicators, not proof of factual accuracy.

Select a **Numeric column** (for example, Amount) in the sidebar to show its included total. The total sums observed numeric values plus user-checked numeric replacements, and explicitly excludes blank, unchecked and invalid values. Other columns do not influence that measure total. Do not call it certified revenue: original observed values, anomaly flags and source evidence still require analyst judgment. Values must be plain decimal strings up to 32 characters for this total; arithmetic uses decimal rather than binary floating point.

**Review-cleared CSV** exports only rows with no blanks or unchecked replacements (header only when none qualify). Regular CSV and Excel exports are unchanged. **Review audit CSV** records `filled_user_confirmed`, `filled_unverified` or `missing`; the PDF adds a separate reporting page showing counts and the selected measure total. The audit is a user assertion, not independently verified evidence.

Checks are retained in the browser tab during the current import session only, with a limit of 2,000 confirmation decisions. They are bound to the input bytes, file format, source-record position, column, missing-value method and exact replacement. They do not transfer to a changed file or changed replacement; a previous decision can reappear if the exact prior result is restored. Uploading a file, choosing a sample or reloading the page clears session decisions. Export the audit before ending a session. No source documents, notes, user identities or decisions are persisted by the server. Saved cleaning recipes do not include decisions.

## Review retained replacements · 0.9.0 (historical overview)

![Review status with a median-filled amount visibly marked, source record number and review audit export](docs/review-status.png)

A complete dataset is not necessarily an accurate one. In **Data preview → After**, the Review status panel counts retained rows with a filled or missing value, separately reporting how many cells were replaced and how many remain blank. A row with both is counted once. Each replacement starts marked **Filled**, including median, mean, mode and custom substitutes; no replacement is automatically treated as source-verified. Unchanged observed values are not automatically verified either.

The **Source** column is the one-based imported data-record position, excluding the header and skipped empty records, not a physical CSV line or worksheet row. Both rounds of duplicate removal retain the first matching entry and preserve its source position; deleted rows are excluded from review totals. Fill operations on removed rows are reported separately. Use **Show review rows** or the **With filled replacements (After)** filter to inspect the relevant rows. Switching to Before shows source data; no replacements appear there.

**Review audit CSV** exports one row per retained filled or blank cell across the full cleaned table, with cleaned position, imported record position, column number/name, status, method and replacement. In v0.9.0 the only statuses were `filled_unverified` and `missing`; v0.10.0 additionally records user-confirmed replacements. Review the original records before counting an estimate as actual sales revenue. The regular CSV/XLSX exports remain data-only and PDF includes the retained review counts. Preview filtering does not change exports. The audit CSV may contain imported data: keep it private when working with real datasets.

This feature responds to [community feedback](https://github.com/amit-singh-ds/DataClean-AI/issues/7). Version 0.9.0 was benchmarked on a synthetic 200,000-cell CSV (Linux, Python 3.12.16): 1.047 seconds without tracing and 34.45 MiB of peak traced Python allocations (7.235 seconds with tracing). These are development-environment observations, not total process memory or a real 4 GB Windows measurement.

## Profile every column · 0.8.0

![Data profiling showing completeness, distinct counts, value frequencies and review recommendations](docs/data-profiling.png)

Choose **Data profiling** to compare the original and cleaned tables. Each column shows nonblank cells, missing cells, completeness, exact distinct values and how many distinct values occur exactly once. Values are case-sensitive and whitespace is significant; whitespace-only cells count as missing. Select a column to inspect its five most frequent nonblank values (each display value is limited to 100 characters).

Review recommendations are deterministic rules based on the current cleaned result, including all-missing and high-missingness columns, possible numeric gaps, remaining whitespace, constants and all-unique fields. They do not establish accuracy, infer true values, remove columns or apply imputation. Use **Review in Column studio** to make an informed, undoable change.

### Performance benchmark

Run `python benchmark.py` for a synthetic 20,000-row, 10-column CSV (200,000 cells, the current supported cell limit). It exercises the full local processing endpoint, including profiling and ML analytics. Run `python benchmark.py --exports` to additionally time CSV and Excel downloads at the same size. Run `python benchmark.py --memory` separately to trace peak Python allocations. On the development Linux environment with Python 3.12.16, the run took 1.041 seconds without tracing; peak traced Python allocations were 32.30 MiB (7.096 seconds with tracing). This is not total process RSS or a Windows/4 GB laptop measurement. Results depend on data, hardware and selected rules. No performance guarantee is implied.

The benchmark also reports the native peak resident memory of its Python process: Windows peak working set, Linux/macOS `ru_maxrss`, expressed in MiB. This includes process startup and optional exports, excludes the browser and other processes, and is not equivalent to total system RAM. The counter is `null` when unavailable. Windows users can double-click `BENCHMARK.cmd` after the first setup (stop the app first), then copy the synthetic result for community feedback. Run without `--memory` for normal timing; tracing adds overhead. A maintainer-reported 4 GB Windows laptop benchmark is documented below.

#### Windows laptop benchmark (29 December 2026)

Measured by the maintainer on a Windows laptop with 4 GB RAM (reported hardware), Python 3.14.3, and the v0.17.0 source plus the Excel round-trip fix in [PR #26](https://github.com/amit-singh-ds/DataClean-AI/pull/26). The local automated suite passed all 164 tests before the measurements. Both benchmarks use generated synthetic data, not customer files; these are single-machine observations, not a performance guarantee.

| Metric | Dashboard processing benchmark | Separate streaming CSV benchmark |
| --- | ---: | ---: |
| Input rows | 20,000 | 250,000 |
| Input cells | 200,000 | 2,500,000 |
| Input bytes | 1,060,980 | 13,263,727 |
| Processing time | 8.833 s (with memory tracing) | 6.660 s |
| Traced Python peak allocations | 37.57 MiB | Not measured |
| Native peak resident process memory | 158.45 MiB | 28.63 MiB |
| CSV export | 0.718 s; 1,047,649 bytes | Included in streaming processing |
| XLSX export | 6.492 s; 807,611 bytes | Not supported in streaming mode |
| Streaming duplicates removed | Not applicable | 249 |
| Streaming output rows | Not applicable | 249,751 |
| Streaming output bytes | Not applicable | 13,083,937 |

Reproduce from the project folder in an existing Windows virtual environment:

```powershell
.\.venv\Scripts\python.exe benchmark.py --rows 20000 --memory --exports
.\.venv\Scripts\python.exe benchmark_large.py --rows 250000
```

Offline smoke check (29 December 2026): the maintainer reported successfully downloading an export from the local application after disconnecting Wi-Fi. This confirms that observed workflow on the tested laptop after dependency installation; other network conditions and features were not independently measured.

The native memory metric is Windows PeakWorkingSetSize over each benchmark process lifetime (including imports and, for the dashboard benchmark, optional exports). It does not include the browser, a separate running local server, or other processes and must not be interpreted as whole-system RAM usage. Memory tracing adds timing overhead. The streaming benchmark uses the separate bounded CSV workflow with an on-disk duplicate index; its 250,000-row limit is not the dashboard upload limit.

CSV/XLSX exports, recipes and preview paging skip model training and profiling; PDF reports retain the existing analytical summary. The original v0.8.0 profile view was not included in PDF exports; v0.11.0 adds aggregate profiling pages, without listing frequent raw values.

## Review the full dataset · 0.7.0

![Data review showing missing-value filter on 133 synthetic monthly orders](docs/dataset-review.png)

Open Data preview to inspect any page of the original or cleaned table. Search by case-insensitive text or number substrings across all columns or a selected column. Combine search with a review filter for missing cells, duplicate-group members, or invalid field formats. Use Previous/Next to navigate 50 rows at a time. The row numbers are one-based positions within the currently selected Before or After table, so they can change when cleaning removes rows.

For mixed numeric fields, select **Number · decimal** in Column studio to flag values that are not plain decimal strings (currency symbols and grouping separators are not accepted). Empty cells are handled separately. Like email, phone and date checks, these are syntax checks and do not establish factual accuracy. Choose **With invalid formats** to review affected rows, including invalid replacement values in the After table.

Preview filters never remove data and do not alter exports or the quality score. Duplicate-group review includes every member of an exactly matching row group. It differs from the dashboard duplicate count, which counts extra copies only. Preview requests are processed locally without keeping a cached dataset on the server. Cleaned-page requests recompute the cleaning rules and skip model training; this trades a little repeated processing for bounded memory and privacy.

## Resource safeguards · 0.16.0

Imports and intermediate cleaning tables now allow at most 8 Mi characters (8,388,608 Unicode code points, not bytes), counting repeated strings and the header. Column names are limited to 256 characters after trimming. CSV exports stop at 64 MiB, including audit exports; no partial file is sent. Oversized requests return a JSON error. If long-text mode filling exceeds the budget, keep gaps empty or split the dataset. No values are silently truncated. These safeguards reduce resource amplification, but are not an absolute memory guarantee.

## Audit reports · 0.15.0

The Audit reports section downloads two local CSV files. Cleaning audit reconciles each changed retained cell (trimmed, filled, normalized) and removed record (initial duplicate, missing-value rule, final duplicate). Imported record numbers refer to parsed data records, not physical spreadsheet or CSV line numbers. Cleaned record numbers are populated only for retained rows. Removed records receive a single removal event; interim changes to removed cells are not reported.

Quality issues lists before/after missing cells, invalid formats, exact repeated configured keys, custom constraint failures, full duplicate-row group members, and incomplete/repeated composite keys. Multiple issues on one cell or row are joined with semicolons. This does not include ML anomaly scores, unverified replacements (use Review audit), or factual correctness. Both files omit cell values, truncate column labels to 120 characters, and preserve column numbers; labels and record positions may still be sensitive. CSV formula-like text is escaped. A header-only export means no events of that report type. Reports are current-run snapshots, not a persistent or tamper-evident audit ledger; save copies explicitly if needed.

## Business validation · 0.14.0

In Column studio, apply an inclusive decimal range (one or both bounds) or an exact, case-sensitive permitted list (up to 20 entries, 100 characters each) to any column. For example, require Amount between 0 and 10000, or Status to be Pending or Completed. Range checks accept bounded plain decimal text, not currency symbols or scientific notation. Blanks are counted separately. The before/after failure counts, filtered preview, column rule score and PDF summary reflect these constraints without modifying records or the overall quality score. One constraint per column; clearing the constraint leaves other column rules intact. Use Undo/Redo or save a recipe/workflow to reuse settings. Custom permitted values may be sensitive; never publish private recipes.

## Portable cleaning workflows · 0.13.0

In **Workflows**, give the current successful rules a name and choose **Save checkpoint**. Save up to ten checkpoints, then **Download workflow** to keep the session's rule history in a JSON file (256 KiB maximum). Later, import the original or another compatible dataset and **Import workflow**. The file must match the column names and order, and every checkpoint is validated against the current dataset. Choose Restore to apply one checkpoint; Undo/Redo still works.

Only explicit checkpoints are saved, not every session operation. Workflow JSON contains settings (including custom replacement text), column labels, names and user-device timestamps. It contains no imported records, source checks, statistics, or filenames. Timestamps are descriptive, not independently verified audit evidence. The app uses a randomly allocated local server port, so browser storage is deliberately not used for cross-launch persistence. Download the workflow yourself before closing; import replaces the temporary checkpoint list after confirmation. Imported workflows never automatically apply cleaning rules. Keep any sensitive replacement text private.

## Reuse cleaning recipes · 0.6.0

Repeat a monthly reporting workflow without selecting the same rules every time.

1. Import a dataset and configure the sidebar and Column studio rules (for example, use the median for blank amounts).
2. Select **Save rules** in the sidebar to download `cleaning-recipe.json`.
3. Import another file with the same column names and order, then select **Load rules** and choose the JSON file.
4. Review the recalculated quality metrics and preview. Undo returns to the previous rules.

Recipes use a versioned JSON format. They include column names, selected options, and the configured replacement text. They contain no imported records, learned values or statistics. Mean, median, mode and anomaly analysis are recalculated using the new dataset. The app rejects incompatible schemas, unsupported versions, invalid numeric settings and files over 64 KiB. Keep recipe files private if their headers or replacement text contain sensitive information. No account, paid API or network connection is needed after setup.

## ML insights · 0.5.0

![ML review on synthetic orders](docs/ml-insights.png)

Select ML insights → Try ML demo. This loads 40 synthetic orders and resets the current rules and undo history. Of 39 observed amounts, order 032 (8400) is flagged. Smart Clean offers the observed median 1069 for the single blank. It applies a column rule and respects current duplicate settings. Undo restores the prior rules. Export to see the summary, column audit and numeric review in one PDF.

- The standard-library implementation in insights.py trains a univariate isolation forest locally for the selected measure. It builds 32 random partition trees with seed 42, sampling up to 128 observations per tree. Scores are 2 raised to the negative average corrected path length divided by the expected path length of a random search tree. Values at or above 0.65 are flagged. This is an exploratory threshold, not a probability. Small samples can be unstable. Constant columns or fewer than eight observations skip training.
- Training and scoring use the same observed records after initial trimming and duplicate removal, before fill and drop. Up to five examples appear. Row numbers reference that intermediate table. The model does not delete records. Column studio separately uses IQR. The two detectors may differ.
- Choose a numeric column to recompute the histogram, model and Pearson coefficients. Hover or focus on bins for boundaries. The last interval includes its upper endpoint. Pearson correlation uses complete observed pairs with at least three records and nonzero variance. Correlation does not imply causation. The PDF lists up to seven comparisons.
- Smart Clean uses a deterministic median rule independent of model scores. Use it only if imputation makes sense for the selected measure. The quality score measures completeness and uniqueness only.

## Dashboard

Use the sun or moon button to change the theme. Drop a file on the file strip or select Import file. Choose cleaning rules in the sidebar. Select Before or After above the missing cells chart to toggle each series. Counts remain visible for comparison. The Review button points to the relevant control based on empty cells, duplicates and replacement rules. It never changes your data. Compare rows under Data preview and use PDF report, CSV or Excel to export.

## Column studio

![Column studio with synthetic records](docs/column-studio.png)

Import samples/audit.csv. Open Column studio and choose Amount → Median, City → Most frequent, Date → Day first. Choose Amount in the sidebar for numeric Excel export. The missing amount becomes 130. The 9000 outlier remains, with one email, one phone and one invalid date flagged. Try Undo and Redo. The browser keeps up to 50 rule changes for the current file. Importing another file resets the rules and history.

### Calculation order and limits

- Trim and optionally remove repeated rows before computing statistics. A second duplicate pass follows transformations. Counts refer to the step where a change happened.
- Auto checks use common English column names. Review inferred formats. Choose Text to disable date or contact checks. Email and phone checks are syntax hints only. Phone accepts 7–15 digits with optional leading plus, spaces, brackets, periods and hyphens.
- Recognized dates become YYYY-MM-DD. Year-first dates are accepted by default in date columns. Choose day-first or month-first explicitly for local dates. Invalid and ambiguous dates are retained for review.
- Numeric summaries use observed values. IQR flags lie outside Q1 − 1.5 × IQR and Q3 + 1.5 × IQR using inclusive quartiles with at least four observations. Outliers stay in calculations. Example row numbers refer to the first eight flags in the pre-fill table, excluding headers.
- Missing rules override the sidebar per column. Mean is rounded to four decimals. Median uses the middle value or midpoint. A tied mode leaves blanks unchanged. Review imputed values before analysis. Rows dropped by any column rule are excluded from the final table.
- The score only measures completeness and uniqueness. The PDF adds a column audit with eight fields per page. Header labels in this lightweight PDF use up to 28 ASCII characters, with unsupported characters shown as question marks. CSV and Excel retain Unicode.

## Monthly sales reconciliation walkthrough

Try the [synthetic sales case](docs/sales-reconciliation-case.md) with a ready-to-import dataset, reusable rules and a separate fictional source reference. It demonstrates duplicate removal, unresolved business keys, non-destructive validation, unverified estimates and manually checked replacements. The case is covered by end-to-end tests and is not a real client engagement.

## Reproducible portfolio example

Import samples/orders.csv or samples/orders.xlsx. Both contain synthetic order data. Switch between Before and After and inspect blanks in the column chart. Each change recomputes from the original. Export a full cleaned CSV or Excel workbook and a multi-page PDF report.

| Metric | Original | Trim + remove repeats | Also fill with Unknown |
|---|---:|---:|---:|
| Rows | 12 | 10 | 10 |
| Extra identical rows | 2 | 0 | 0 |
| Empty cells | 4 | 4 | 0 |
| Quality | 77.8 | 92 | 100 |

The default retains missing values. For analysis, keep missing amounts blank until you know the correct replacement. A placeholder can raise the score while reducing analytical usefulness. Repeated transactions may be legitimate. Disable duplicate removal when necessary.

## Excel totals

Under Numeric column select Amount before exporting the sample. The local rule suggests plain decimal columns with up to 15 digits, excluding common ID labels and leading-zero codes. Check the suggestion manually. One selected column is exported as Excel numbers. Fill skips its missing values in all formats. Drop still removes incomplete records. With Unknown and Amount selected, three cells are filled, one amount remains blank, the score is 98 and the nine known amounts sum to 9,560. The PDF includes aggregate and column checks.

## Method

1. Trim header edges on import. Optionally trim outer whitespace in values.
2. Keep whitespace-only and empty cells as missing, replace them with one chosen literal across all columns, or drop incomplete rows. Strings such as NA and NULL are ordinary text.
3. Optionally retain the first occurrence of each case-sensitive, full-row match. Fill can create new matches. Change counts reflect the step when the action occurred.
4. Score each table independently as 100 × populated cell fraction × distinct row fraction, rounded to one decimal. Empty results have no score. This metric cannot establish validity, fairness or factual accuracy.

## Scope and limits

- **Multi-file consolidation:** select or drop 2–5 CSV/XLSX files with the same trimmed, case-sensitive column names. Different column order is aligned to the first file; missing or extra columns are rejected rather than guessed. Files are appended in the displayed order, then normal cleaning applies across the combined dataset. Each XLSX contributes its first worksheet only; use single-file mode to select other worksheets. The source manifest CSV maps combined imported record ranges back to each file, including its filename and whether the first worksheet was used. The original files stay unchanged. The combined row, cell, byte and logical-text limits apply to the entire batch. No relational joins or whole-workbook preservation.
- UTF-8 comma-separated CSV with optional BOM, or a selected worksheet of XLSX (first by default). Use the Excel worksheet selector to clean one sheet at a time. Switching sheets resets the current rules, checkpoints and source confirmations; exports contain only the selected sheet, not the full original workbook. Blank CSV lines are skipped. Use unique, nonblank headers and rectangular data. No XLS, macros or formula processing. Paste formulas as values first.
- 5 MiB total input across up to five files, 24 MiB expanded workbook per XLSX, 100 columns, 20,000 data rows, 200,000 data cells, 256 characters per trimmed column name and 8 Mi logical table characters during import and cleaning, whichever comes first. CSV exports are limited to 64 MiB. Preview shows up to 50 rows per page and searches all imported rows. Column bars use the original row count as a common scale. These caps target modest hardware. Memory usage varies by file.
- Values are processed as text. Workbook styles, types, formatting and other sheets are discarded. Store IDs as text before import. Excel output defaults to text cells. Convert numeric measures explicitly before calculating. CSV uses a conservative apostrophe guard for formula-like prefixes and leading tab/CR/LF. Prefer XLSX to preserve literal strings. Inspect results before opening in other software.
- engine.py handles parsing, cleaning and scoring. app.py serves the local API and creates exports. static/ uses plain browser JavaScript and CSS. No bundler.

## Development

Run `python -m unittest -v` in the activated environment. Optional browser smoke test requires `python -m pip install playwright`, then `python -m playwright install chromium` and `python smoke.py`. It writes a local screenshot in docs/ and a sample report in the project root. Browser tooling is unnecessary for normal use.

## Developer

Developed by **[Amit Kumar Singh](https://github.com/amit-singh-ds)**, a Data Science and Artificial Intelligence graduate based in Pune, India. This project grew out of a practical data quality problem. Analysts need a way to check what a cleaning rule changed before using a dataset for reporting.

[Original repository](https://github.com/amit-singh-ds/DataClean-AI) · [Report a reproducible issue](https://github.com/amit-singh-ds/DataClean-AI/issues)

## Optional professional services

The application remains free and open source under Apache-2.0. For businesses that prefer hands-on spreadsheet cleanup, data quality review, or assistance designing a repeatable workflow, the maintainer offers separate, optional [DataClean AI Services](https://dataclean-ai-services.netlify.app/). Paid services are not required to install or use the software, and the service website does not accept dataset uploads. For bugs and community contributions, use the GitHub issue tracker.

## License

This distribution is licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for attribution. Earlier MIT-licensed copies retain their original terms.

