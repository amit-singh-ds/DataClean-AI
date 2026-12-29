# Sales reconciliation — a reproducible synthetic case

This is a fictional monthly sales export with 14 imported records. It is not a client engagement, actual revenue, or evidence of real-world adoption. The data and a separate one-row fictional source reference were created for this exercise.

## Business question

Can an analyst prepare a sales extract for review without accidentally deleting separate line items, treating a statistical estimate as revenue, or hiding conflicting records?

### Files

- [Raw sales export](../samples/sales-review.csv)
- [Conservative rules](../samples/sales-review-recipe.json)
- [Fictional source reference](../samples/sales-source-reference.csv) (compare manually; do not import as the sales dataset)

### Step 1 — Import and diagnose

1. Open the full offline application using START.cmd.
2. Import the raw sales export, then choose **Load rules** and select the conservative recipe.
3. Inspect the quality score, column validation and composite key panel. The recipe trims whitespace, removes identical full rows, keeps missing values, checks integer line numbers and year-first dates, permits only Completed/Pending status, checks amounts from 0 to 10,000, and configures Order ID + Line as the composite key.
4. Compare the results with the expected snapshot below.

| Metric | Imported | Conservative result |
|---|---:|---:|
| Records | 14 | 11 |
| Missing cells | 3 | 3 |
| Extra exact duplicate rows | 1 | 0 |
| Quality score | 89.5 | 95.5 |

Three records are removed across two duplicate passes: imported records 2 and 14 after trimming/exact comparison, and record 5 after date normalization creates a match. Record 4 is retained with its date normalized. Record numbers exclude the header.

### Step 2 — Resolve what can be resolved, flag the rest

- ORD-001 lines 1 and 2 are distinct valid line items. Keep both.
- ORD-007 line 1 occurs twice with different amounts (500 and 550). Both remain in the output: a conflicting business key is not an identical row. Investigate which transaction is valid.
- ORD-006 amount 12,000 exceeds the configured business threshold. It remains present and must be investigated, rather than deleted simply for exceeding that threshold.
- ORD-005 status "complete" is outside the exact permitted list. ORD-008 has an invalid calendar date. ORD-009 has a missing line number. ORD-004 has a missing city. Review them against their sources.

Download **Cleaning audit** and **Quality issues**. The first reconciles the three removals and the retained normalized date. The second identifies the remaining flags and their imported record positions without cell values. Both are review aids.

### Step 3 — Do not mistake a fill for verified revenue

The selected Amount column includes 15,500 in observed numeric values after cleaning. This sum is **not actual or certified revenue**: it still includes the conflicting ORD-007 lines and threshold exception. If you apply Median to Amount, the estimate is 400; it is derived from the initial observed table, before the final duplicate pass. The displayed included total still excludes that unchecked amount.

For the source-check exercise, independently open the separate fictional source reference. It lists ORD-003 line 1 at 375, not 400. In the sidebar select **Fill with a value**, enter 375, then switch the global missing rule back to **Keep empty** (the app may hide the entry field). Alternatively, update a copy of the recipe JSON: set settings.fill to "375" and set settings.rules["5"].method to "fill"; leave mode as "keep". Load the edited recipe. Use the per-column Fill with a value rule for Amount only, preserving other blanks. In Data preview > After, locate ORD-003 line 1, compare with the reference, and choose Confirm source for that exact replacement.

| State | Included numeric total |
|---|---:|
| Missing amount kept blank | 15,500 |
| Median estimate, unchecked | 15,500 |
| Source reference value 375, unchecked | 15,500 |
| Source reference value, manually checked | 15,875 |

Other unresolved exceptions still need review. The source check is a user assertion, not independent authentication. The review-cleared export only excludes missing cells and unconfirmed replacements; it does not certify validation compliance, correct duplicates, or resolve the outstanding key conflict.

### Step 4 — Deliver the review package

Export cleaned CSV/XLSX, PDF, cleaning audit, quality issues and the review audit. Save the rule recipe for the next month. Do not upload any real customer datasets, source records, or reports to a public repository.

The synthetic case demonstrates why a quality score can improve without factual accuracy being established. The analyst's role is to reconcile the reported exceptions before issuing a business report.

## Reproducible tests

Run from the repository root:

```sh
python -m unittest -v test_sales_case
```

The integration tests exercise the local API, both audit exports, numeric verification, XLSX and PDF output, and recipe round-tripping. These are synthetic acceptance tests, not external user validation or a production revenue audit.
