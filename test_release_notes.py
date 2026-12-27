# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import unittest
from release_notes import build_notes


class ReleaseNotesTests(unittest.TestCase):
    def test_current_version_only(self):
        notes = build_notes("v0.8.0", "**v0.8.0**", "# Changelog\n## 0.8.0 — new\n- Current\n## 0.7.0\n- Old")
        self.assertIn("- Current", notes)
        self.assertNotIn("- Old", notes)

    def test_reject_undocumented_or_unsafe_tag(self):
        for tag in ("v0.7.0", "v0.8.00", "v0.8.0; exit 1", "main", "v0.8"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                build_notes(tag, "**v0.8.0**", "## 0.8.0\n- Current")

    def test_reject_changelog_mismatch(self):
        with self.assertRaises(ValueError):
            build_notes("v0.8.0", "**v0.8.0**", "## 0.9.0\n- Future\n## 0.8.0\n- Old")


if __name__ == "__main__":
    unittest.main()
