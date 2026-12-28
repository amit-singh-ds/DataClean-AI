# Case study: review order identifiers and field formats

Dataset: [quality-keys.csv](../samples/quality-keys.csv) (six synthetic order records; no customer data).

1. Import the CSV. Leave **Keep empty** selected.
2. In Column studio choose **Order ID**, enable **Require unique nonblank values**, then click **Review repeated keys**. Two retained records share O-003, but their other fields differ. Neither is deleted.
3. Leave the Customer ID check off. C-010 appears in two legitimate example orders; repeated customer IDs need not be defects in a transaction-grain table.
4. Select Quantity → Integer. The value 2.5 is flagged. A negative whole number passes the integer check; choose Nonnegative decimal instead to review -1.
5. Select Active → Boolean. The value unknown is flagged; supported text is true/false, yes/no, 1/0 (case-insensitive).
6. Inspect Data profiling and download the PDF report. Compare the before/after rule scores, invalid formats, completeness and repeated key members. Review the original records before deciding on changes.

This is a reproducible synthetic test, not a real customer deployment or evidence of business accuracy. The overall completeness/uniqueness score is unchanged by non-destructive checks.
