# Copyright 2027 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Generate three synthetic portfolio case studies using DataClean AI's CSV engine.

Run from a clone of DataClean AI: python examples/portfolio_cases.py new-output-folder
No external API or real client data. The target folder must not exist.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from large_csv import clean_csv


def datasets():
    sales = [[f"ORD-{i:04}", f"2027-01-{(i-1)%28+1:02}", 
              (" Online " if i%9 == 0 else "Retail"), str(100+i*15)]
             for i in range(1, 121)]
    sales[7][3] = ""
    sales[19][3] = ""
    sales[29][1] = "2027-02-30"
    sales[49][3] = "-100"
    sales += [sales[0].copy(), sales[8].copy(), sales[39].copy()]
    conflict = sales[59].copy()
    conflict[3] = "999"
    sales.append(conflict)

    stock = [[f"SKU-{i:04}", (" West " if i%7 == 0 else "East"),
              f"Item {i:03}", str(i%24), str(10+i%5)]
             for i in range(1, 81)]
    stock[5][3] = ""
    stock[15][3] = "-3"
    stock[25][4] = ""
    stock[35][3] = "unknown"
    stock += [stock[4].copy(), stock[20].copy()]
    conflict = stock[49].copy()
    conflict[3] = "20"
    stock.append(conflict)

    mis = [[f"REC-{i:04}", f"2027-01-{(i-1)%28+1:02}",
            (" North " if i%8 == 0 else "South"),
            "Closed" if i%3 else "Open", str(1+i%10)]
           for i in range(1, 151)]
    mis[10][3] = ""
    mis[20][4] = ""
    mis[30][3] = "Done"
    mis[40][1] = "2027-13-01"
    mis[50][4] = "-1"
    mis += [mis[1].copy(), mis[15].copy(), mis[23].copy(), mis[67].copy()]
    return [
        ("ecommerce-sales", ["Order ID","Order Date","Channel","Amount"], sales,
         "Prepare a sales export without counting guessed amounts as revenue.",
         "order ID", [0], {1:"date",3:"nonnegative"}),
        ("inventory-audit", ["SKU","Warehouse","Product","Stock","Reorder Level"], stock,
         "Remove exact repeats while retaining conflicting warehouse stock records.",
         "SKU + warehouse", [0,1], {3:"nonnegative",4:"nonnegative"}),
        ("mis-reporting", ["Record ID","Report Date","Region","Status","Units"], mis,
         "Prepare reporting data and identify invalid statuses, dates and units.",
         "record ID", [0], {1:"date",3:"status",4:"nonnegative"}),
    ]


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([header, *rows])


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        return next(reader), list(reader)


def valid(value, kind):
    if kind == "status":
        return value in {"Open", "Closed"}
    if kind == "date":
        try:
            return date.fromisoformat(value).isoformat() == value
        except ValueError:
            return False
    return value.isascii() and value.isdigit()


def run(target):
    target.mkdir(parents=True, exist_ok=False)
    summary = []
    for slug, header, rows, goal, key_name, key_cols, rules in datasets():
        folder = target / slug
        folder.mkdir()
        raw, output = folder / "raw.csv", folder / "cleaned.csv"
        write_csv(raw, header, rows)
        result = clean_csv(raw, output, mode="keep")
        h, cleaned = read_csv(output)
        assert h == header
        assert result["input_rows"] == len(rows)
        assert result["output_rows"] == len(cleaned)
        assert len(cleaned) == len(set(map(tuple, cleaned)))
        assert all(v == v.strip() for r in cleaned for v in r)
        assert len(rows)-len(cleaned) == result["duplicates_removed"]
        assert sum(not v for r in cleaned for v in r) == result["output_missing_cells"]
        keys = Counter(tuple(r[i] for i in key_cols) for r in cleaned)
        flags = []
        for record, row in enumerate(cleaned, 1):
            for i, cell in enumerate(row):
                if not cell:
                    flags.append([record, header[i], "missing"])
                elif i in rules and not valid(cell, rules[i]):
                    flags.append([record, header[i], "invalid_" + rules[i]])
            if keys[tuple(row[i] for i in key_cols)] > 1:
                flags.append([record, key_name, "conflicting_key"])
        write_csv(folder / "review-flags.csv", ["Cleaned Record","Column / Key","Issue"], flags)
        assert flags
        counts = Counter(f[2] for f in flags)
        metrics = {
            "case":slug, "goal":goal, "before":len(rows), "after":len(cleaned),
            "removed":result["duplicates_removed"], "trimmed":result["trim_operations"],
            "missing_before":result["input_missing_cells"], "missing_after":result["output_missing_cells"],
            "invalid_cells":sum(v for k,v in counts.items() if k.startswith("invalid_")),
            "conflict_rows":counts["conflicting_key"], "review_flags":len(flags)
        }
        summary.append(metrics)
        title = slug.replace("-", " ").title()
        (folder / "README.md").write_text(f"""# {title}

**Synthetic demonstration — not a client engagement.**

{goal}

| Metric | Result |
|---|---:|
| Input records | {metrics['before']} |
| Retained records | {metrics['after']} |
| Exact duplicates removed after trimming | {metrics['removed']} |
| Whitespace trim operations | {metrics['trimmed']} |
| Missing cells before / after | {metrics['missing_before']} / {metrics['missing_after']} |
| Invalid nonblank cells flagged | {metrics['invalid_cells']} |
| Retained conflicting-key rows | {metrics['conflict_rows']} |
| Review flag entries | {metrics['review_flags']} |

## Deliverables
- raw.csv — fictional input records.
- cleaned.csv — real DataClean AI streaming CSV engine output, with blanks kept.
- cleaned.report.json — real engine summary.
- review-flags.csv — separate demo-script checks on retained records (1-based, excluding header).

Business-rule flags are not proof of independent source verification. No source records were available, so blanks and conflicting records were preserved. The business-rule checks are separate from the streaming engine, not a claim that this mode performs validation. No totals are certified.

""", encoding="utf-8")
    (target / "summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.output)
