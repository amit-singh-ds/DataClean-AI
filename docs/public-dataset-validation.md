# Public dataset validation: record identity before deduplication

**Run date:** 29 December 2026 · **Application:** v0.17.1 · **Environment:** Linux, Python 3.12.16 (Flask test client; not a Windows/browser benchmark).

This is an independent input dataset, not a customer engagement, a user testimonial, or an evaluation of factual accuracy.

## Dataset and reproducibility

Source: [seaborn-data/titanic.csv](https://github.com/mwaskom/seaborn-data/blob/master/titanic.csv), Git blob `5ca531f5d70ce01e61bd7cf8b9f02b016dad4cd0`. The CSV is not bundled or redistributed here. Download from the upstream source and verify the SHA-256 digest:

`81787d320d7f7b03df935e91de8bd19e11d45c5bbcab86ef4d4a76dc91b7d4f2`

The 17 Python runtime source files used for the test were retrieved from the v0.17.1 release tag and checked against their Git blob hashes. Python's standard CSV reader independently confirmed the input dimensions, blank cells and repeated full-row tuples.

## Observed results

| Measure | Original | Preserve rows and blanks | Exact-row deduplication simulation |
| --- | ---: | ---: | ---: |
| Rows | 891 | 891 | 784 |
| Columns | 15 | 15 | 15 |
| Missing cells | 869 | 869 | 692 |
| Excess identical rows | 107 | 107 | 0 |
| Quality score | 82.3 | 82.3 | 94.1 |

The table contains no unique passenger identifier. Identical values across the available columns do **not** establish that two rows refer to the same person. The deduplication simulation therefore demonstrates a risk rather than a recommended action. The conservative workflow preserves all records and blanks until a trustworthy key or original source can be reviewed. Never treat a higher completeness/uniqueness score as proof of accuracy.

The missing entries include 177 ages, 688 deck values and two entries each in embarkation code and town. No values were fabricated.

## Export validation

All requests returned HTTP 200 with the conservative settings (trim on, remove duplicates off, missing values keep).

- CSV and XLSX: re-imported with exact header and all 891 original rows, including blank cells.
- PDF: checked PDF header and EOF marker; no visual rendering was evaluated in this run.
- Cleaning audit, quality issues and review audit CSVs: decoded and parsed successfully. This is a structural check, not a validation of every reported issue.
- The SHA-256 of the original local input was unchanged after export.

## Repeat locally

Use the v0.17.1 release folder with dependencies installed. Save the upstream CSV outside the repository as `titanic.csv`, then from the release folder run the following Python snippet (adjust the path). This uses Flask's local test client rather than a public web endpoint.

```python
import csv
import io
import hashlib
from pathlib import Path
from app import app
from engine import read_table

raw = Path("../titanic.csv").read_bytes()
assert hashlib.sha256(raw).hexdigest() == (
    "81787d320d7f7b03df935e91de8bd19e11d45c5bbcab86ef4d4a76dc91b7d4f2"
)
header, rows = read_table(raw, "titanic.csv")
reference = list(csv.reader(io.StringIO(raw.decode("utf-8"))))
assert (header, rows) == (reference[0], reference[1:])
client = app.test_client()

def process(kind="", dedup="0"):
    response = client.post(
        "/process", headers={"X-Local": "1"},
        data={"file": (io.BytesIO(raw), "titanic.csv"),
              "trim": "1", "dedup": dedup, "mode": "keep",
              "kind": kind},
    )
    assert response.status_code == 200
    return response

safe = process().json
assert safe["before"] == safe["after"]
assert (safe["after"]["rows"], safe["after"]["missing"],
        safe["after"]["duplicates"]) == (891, 869, 107)
simulation = process(dedup="1").json
assert simulation["after"]["rows"] == 784
assert simulation["after"]["duplicates"] == 0
for kind in ("csv", "xlsx"):
    payload = process(kind).data
    assert read_table(payload, "cleaned." + kind) == (header, rows)
pdf = process("pdf").data
assert pdf.startswith(b"%PDF") and b"%%EOF" in pdf[-100:]
for kind in ("audit", "issues", "review"):
    assert list(csv.reader(io.StringIO(
        process(kind).data.decode("utf-8-sig")
    )))
print("Public dataset checks passed")
```

This is one exploratory, reproducible validation run. More external datasets and independent tester feedback remain welcome.
