# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import sys
import unittest
from unittest.mock import patch

import process_memory


class TestProcessMemory(unittest.TestCase):
    def test_native_counter(self):
        peak, label = process_memory.peak_resident_memory()
        self.assertTrue(label)
        if sys.platform == 'win32' or sys.platform.startswith('linux') or sys.platform == 'darwin':
            self.assertIsInstance(peak, int)
            self.assertGreater(peak, 0)

    def test_report_units(self):
        with patch.object(process_memory, 'peak_resident_memory', return_value=(10485760, 'test')):
            report = process_memory.process_memory_report()
        self.assertEqual(report['peak_resident_mib'], 10.0)
        self.assertEqual(report['counter'], 'test')
        self.assertIn('excludes browser', report['scope'])

    def test_unavailable_is_null_not_zero(self):
        with patch.object(process_memory, 'peak_resident_memory', return_value=(None, 'unavailable')):
            self.assertIsNone(process_memory.process_memory_report()['peak_resident_mib'])

    def test_unknown_platform(self):
        with patch.object(process_memory.sys, 'platform', 'unknown'):
            self.assertEqual(process_memory.peak_resident_memory(), (None, 'Unsupported platform'))
