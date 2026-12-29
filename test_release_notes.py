# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import unittest
import re
from pathlib import Path
from quality_pdf import REPORT_VERSION
from release_notes import build_notes, validate_footer_version, validate_report_version


class ReleaseNotesTests(unittest.TestCase):
    def test_checked_in_version_consistency(self):
        root = Path(__file__).resolve().parent
        readme = (root / "README.md").read_text(encoding="utf-8")
        version = re.search(r"^\*\*(v[0-9]+\.[0-9]+\.[0-9]+)\*\*", readme, re.MULTILINE)
        self.assertIsNotNone(version)
        tag = version.group(1)
        build_notes(tag, readme, (root / "CHANGELOG.md").read_text(encoding="utf-8"))
        validate_footer_version(tag, (root / "static/index.html").read_text(encoding="utf-8"))
        validate_report_version(tag, REPORT_VERSION)

    def test_current_version_only(self):
        notes = build_notes("v0.8.0", "**v0.8.0**", "# Changelog\n## 0.8.0 — new\n- Current\n## 0.7.0\n- Old")
        self.assertIn("- Current", notes)
        self.assertNotIn("- Old", notes)

    def test_reject_undocumented_or_unsafe_tag(self):
        for tag in ("v0.7.0", "v0.8.00", "v0.8.0; exit 1", "main", "v0.8"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                build_notes(tag, "**v0.8.0**", "## 0.8.0\n- Current")

    def test_footer_version_matches(self):
        validate_footer_version("v0.16.1", '<footer><span>Local</span><small>v0.16.1</small></footer>')

    def test_reject_missing_wrong_or_duplicate_footer_version(self):
        pages = [
            '<main><small>v0.16.1</small></main>',
            '<footer><small>v0.16.0</small></footer>',
            '<footer><small>v0.16.1</small><small>v0.16.1</small></footer>',
            '<footer><small>v0.16.1</small><small>v0.16.0</small></footer>',
        ]
        for page in pages:
            with self.subTest(page=page), self.assertRaises(ValueError):
                validate_footer_version("v0.16.1", page)

    def test_report_version_matches(self):
        validate_report_version("v0.16.1", "v0.16.1")
        with self.assertRaises(ValueError):
            validate_report_version("v0.16.1", "v0.12.0")

    def test_reject_changelog_mismatch(self):
        with self.assertRaises(ValueError):
            build_notes("v0.8.0", "**v0.8.0**", "## 0.9.0\n- Future\n## 0.8.0\n- Old")


if __name__ == "__main__":
    unittest.main()
