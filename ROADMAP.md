# DataClean AI roadmap

This is a proposed direction, not a commitment to delivery dates.

## Available
- Experimental large CSV streaming cleaner with bounded disk-backed exact deduplication, basic rules and JSON summary. Interactive dashboard limits remain unchanged.
- Individual Excel worksheet selection and same-schema multi-file consolidation with source-manifest export.
- Current-run value-free cleaning audit and before/after issue CSV exports with imported record mapping.
- Opt-in per-column numeric range and permitted-value checks, failure review, recipe persistence and aggregate PDF counts.
- Explicit named workflow checkpoints with portable JSON import/export and restore; no raw records saved.
- Offline CSV and XLSX cleaning, review and exports.
- Local rule-based quality scoring, per-column rules, recipes and offline ML insights.
- Full dataset preview filters, column profiling, and review recommendations.
- Interactive public sample demo.
- Retained replacement review, imported-record mapping and review audit CSV.
- Session-based source-check attestations, review-cleared export and measure reporting.
- Composite key checks across two to five fields, review filter, recipe persistence and PDF metrics.
- Advanced syntax validation, opt-in single-column key checks, column rule scores and aggregate profiling PDF.
- Bounded preview match storage, safer spreadsheet exports, synthetic order case study and dependency-update configuration.

## Next
- Run the native peak-resident-memory benchmark on a real 4 GB Windows laptop and document observed time, memory and system RAM separately. The measurement tool is available; real-device results are still needed.
- Gather feedback from analysts using synthetic or anonymized examples.
- Evaluate multiple configurable key groups and additional validation formats based on analyst feedback.
- Evaluate persistent opt-in review records and source evidence references with privacy safeguards; workflow checkpoints retain settings only.
- Measure real laptop memory, test additional anonymized datasets, and explore file-size-friendly workflows without increasing default limits until measured.

## Principles
- No compulsory paid API, account or cloud upload.
- No automatic deletion of anomalous values.
- Clear distinction between completeness, uniqueness, format validity and factual accuracy.
- Reproducible tests and published limitations.

Have a reproducible problem or workflow idea? Open a GitHub issue with a minimal synthetic example. Never submit sensitive data.

