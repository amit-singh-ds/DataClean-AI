# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Validate a documented version and build its release notes before publishing."""
from pathlib import Path
import re
import sys
from quality_pdf import REPORT_VERSION


def validate_footer_version(version, page):
    """Require exactly one documented version in the application footer."""
    footers = re.findall(r"<footer\b[^>]*>(.*?)</footer\s*>", page, flags=re.IGNORECASE | re.DOTALL)
    versions = [match for footer in footers for match in
                re.findall(r"<small\b[^>]*>\s*(v[0-9]+\.[0-9]+\.[0-9]+)\s*</small\s*>", footer, flags=re.IGNORECASE)]
    if versions != [version]:
        raise ValueError("Application footer must document exactly the requested version.")


def validate_report_version(version, report_version):
    if report_version != version:
        raise ValueError("PDF report version must match the requested release.")


def build_notes(version, readme, changelog):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Version must match vX.Y.Z.")
    if f"**{version}**" not in readme:
        raise ValueError("README does not document this version.")
    # Require the topmost version, not a previous release.
    lines = changelog.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("## ")), -1)
    if start < 0 or not re.match(rf"^## {re.escape(version[1:])}(?:\s|$)", lines[start]):
        raise ValueError("CHANGELOG top entry must match this version.")
    stop = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    body = "\n".join(lines[start:stop]).strip()
    return body + """

### Getting started

- [Try the public synthetic-data demo](https://amit-singh-ds.github.io/DataClean-AI/).
- Download Source code (zip), extract it and follow START-HERE.md. Windows: run START.cmd.
- [Share reproducible feedback using synthetic data](https://github.com/amit-singh-ds/DataClean-AI/issues/5).

The full app processes files locally. Review cleaning decisions before using results in business reporting.
"""


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python release_notes.py vX.Y.Z")
    try:
        notes = build_notes(sys.argv[1], Path("README.md").read_text(encoding="utf-8"),
                            Path("CHANGELOG.md").read_text(encoding="utf-8"))
        validate_footer_version(sys.argv[1], Path("static/index.html").read_text(encoding="utf-8"))
        validate_report_version(sys.argv[1], REPORT_VERSION)
        print(notes)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
