# DataClean AI — three reproducible portfolio case studies

**Synthetic demonstrations by Amit Kumar Singh.** All inputs are fictional and contain no real client records. These are not paid engagements, client testimonials, production audits, or a claim of factual accuracy.

The actual DataClean AI streaming CSV engine performs trimming, exact-row deduplication, and conservative missing-value handling. A separate demonstration script flags invalid calendar dates, negative or noninteger quantities, unsupported statuses, and conflicting keys where applicable. It does not claim those rules are built into streaming mode.

## Results

| Case | Input rows | Retained rows | Exact duplicates removed | Missing cells retained | Invalid cells flagged | Conflicting-key rows |
|---|---:|---:|---:|---:|---:|---:|
| E-commerce sales | 124 | 121 | 3 | 2 | 2 | 2 |
| Inventory audit | 83 | 81 | 2 | 2 | 2 | 2 |
| MIS reporting | 154 | 150 | 4 | 2 | 3 | 0 |
| Total | 361 | 352 | 9 | 6 | 7 | 4 |

The duplicate counts are after whitespace trimming. The six missing cells and four conflicting-key rows remain in the output. Seventeen review flag entries were produced; these are issue entries, not necessarily distinct records. No source values were invented, and no financial totals were certified.

## E-commerce sales data cleaning

**Objective:** Prepare an order export for downstream review without counting estimates as revenue.

The source includes 124 fictional order records, repeated rows, whitespace, missing amounts, an invalid date, a negative amount and a conflicting order ID. The engine retains 121 records and removes three exact duplicates. A review file identifies two missing cells, two invalid cells and two rows sharing a conflicting ID. The invalid negative amount remains a review item (the demo assumes nonnegative amounts; a real refund policy may differ).

## Inventory data quality audit

**Objective:** Prepare a stock spreadsheet without merging conflicting stock quantities by assumption.

The 83 fictional inventory records include repeated rows, whitespace, missing stock and reorder values, a negative stock value, an invalid stock text value and an SKU/warehouse conflict. The engine retains 81 rows. The review flags identify two missing cells, two invalid cells and both conflicting-key rows. The analyst must reconcile these exceptions with a trusted stock source.

## Excel-compatible MIS reporting and validation

**Objective:** Prepare CSV records for import into Excel and identify issues before publishing an MIS report.

The 154 fictional records include repeated rows, missing status and unit values, an unsupported status, an impossible date and a negative unit count. The engine retains 150 rows, removing four exact duplicates. Five review flag entries remain. This is a data preparation demonstration, not a completed Excel workbook or a real business KPI report.

## Reproduce locally

From the DataClean AI repository root, with Python 3.10 or later:

```bash
python examples/portfolio_cases.py portfolio-output
python -m unittest -v test_large_csv
```

Use a new output folder name on each run. This example requires no third-party library or paid API; it imports DataClean AI's standard-library streaming engine. Every case folder contains fictional raw CSV, cleaned CSV, JSON engine statistics, a row-level review CSV, and an explanatory README. Each generated file is kept separately from the original input.

The script asserts expected row conservation, unique output rows, whitespace removal, missing-value counts and the presence of review flags. The engine's existing 13-test suite was also run successfully. These checks establish deterministic behavior on examples, not independent data accuracy.

For services and scope discussions: https://dataclean-ai-services.netlify.app/

