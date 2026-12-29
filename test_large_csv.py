# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
"""Streaming cleaner: correctness, resource boundaries and output safety."""
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import large_csv
from large_csv import clean_csv


class LargeCSVTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.source = self.root / 'input.csv'
        self.output = self.root / 'out.csv'
        self.report = self.root / 'out.report.json'

    def tearDown(self):
        self.directory.cleanup()

    def write(self, raw):
        self.source.write_bytes(raw)

    def rows(self):
        with self.output.open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.reader(stream))

    def assert_no_outputs(self):
        self.assertFalse(self.output.exists())
        self.assertFalse(self.report.exists())
        self.assertFalse(any(self.root.glob('.dataclean-*')))

    def test_trim_and_dedup(self):
        raw = b'ID,City\n 001 ,Pune\n001,Pune\n002,\n003,Delhi\n'
        self.write(raw)
        stats = clean_csv(self.source, self.output)
        self.assertEqual(self.rows(), [['ID','City'],['001','Pune'],['002',''],['003','Delhi']])
        self.assertEqual((stats['input_rows'], stats['output_rows'], stats['duplicates_removed']), (4,3,1))
        self.assertEqual(stats['input_missing_cells'], 1)
        self.assertEqual(stats['output_missing_cells'], 1)
        self.assertEqual(stats['trim_operations'], 1)
        self.assertEqual(stats['output_bytes'], self.output.stat().st_size)
        self.assertEqual(json.loads(self.report.read_text(encoding='utf-8')), stats)
        self.assertEqual(self.source.read_bytes(), raw)
        self.assertFalse(any(self.root.glob('.dataclean-*')))

    def test_fill_and_drop(self):
        self.write(b'ID,City\na,\na,Unknown\nb,  \n')
        stats = clean_csv(self.source, self.output, mode='fill')
        self.assertEqual(self.rows(), [['ID','City'],['a','Unknown'],['b','Unknown']])
        self.assertEqual(stats['fill_operations'], 2)
        self.assertEqual(stats['duplicates_removed'], 1)
        self.output.unlink()
        self.report.unlink()
        stats = clean_csv(self.source, self.output, mode='drop')
        self.assertEqual(stats['incomplete_rows_removed'], 2)
        self.assertEqual(self.rows(), [['ID','City'],['a','Unknown']])

    def test_keep_rules(self):
        self.write(b'a,b\n x ,y\n x ,y\n')
        with patch('large_csv.make_index', side_effect=AssertionError('No index expected')):
            stats = clean_csv(self.source, self.output, trim=False, dedup=False)
        self.assertEqual(self.rows()[1:], [[' x ','y'],[' x ','y']])
        self.assertEqual(stats['duplicates_removed'], 0)

    def test_exact_duplicate_encoding_and_unicode(self):
        raw = 'a,b\n"a,b",c\na,"b,c"\n"a,b",c\n"पुणे\nशहर",x\n'
        self.write(raw.encode())
        stats = clean_csv(self.source, self.output)
        self.assertEqual(stats['duplicates_removed'], 1)
        self.assertEqual(self.rows()[1:], [['a,b','c'],['a','b,c'],['पुणे\nशहर','x']])

    def test_formula_guard(self):
        self.write(b'=header,n\n=1+1,-23.4\n@cmd,+4\n')
        stats = clean_csv(self.source, self.output)
        self.assertEqual(self.rows(), [["'=header",'n'],["'=1+1",'-23.4'],["'@cmd",'+4']])
        self.assertEqual(stats['formula_guarded_cells'], 3)

    def test_malformed_input_never_publishes_partial_csv(self):
        for raw in (b'a,b\nx,y\nshort\n', b'a,b\nx,y\n"unfinished\n',
                    b'a,a\nx,y\n', b'a\n', b'a\n\xff\n'):
            self.write(raw)
            with self.assertRaises(ValueError):
                clean_csv(self.source, self.output)
            self.assert_no_outputs()

    def test_never_overwrites_output_report_or_input(self):
        self.write(b'a\nx\n')
        self.output.write_bytes(b'original')
        with self.assertRaises(ValueError):
            clean_csv(self.source, self.output)
        self.assertEqual(self.output.read_bytes(), b'original')
        self.output.unlink()
        self.report.write_text('original', encoding='utf-8')
        with self.assertRaises(ValueError):
            clean_csv(self.source, self.output)
        self.assertEqual(self.report.read_text(encoding='utf-8'), 'original')
        with self.assertRaises(ValueError):
            clean_csv(self.source, self.source)
        self.assertEqual(self.source.read_bytes(), b'a\nx\n')

    def test_row_cell_byte_and_output_caps(self):
        self.write(b'a,b\nx,y\nz,w\n')
        for setting, limit in [('MAX_ROWS',1),('MAX_CELLS',3),('MAX_INPUT_BYTES',5),('MAX_OUTPUT_BYTES',9)]:
            with patch.object(large_csv, setting, limit):
                with self.assertRaises(ValueError):
                    clean_csv(self.source, self.output)
            self.assert_no_outputs()

    def test_logical_record_and_field_caps(self):
        self.write(b'a,b\n"1234\n5678",x\n')
        with patch('large_csv.MAX_RECORD_CHARS', 10):
            with self.assertRaisesRegex(ValueError, 'record limit'):
                clean_csv(self.source, self.output)
        self.assert_no_outputs()
        self.write(b'a\n123456\n')
        with patch('large_csv.MAX_FIELD_CHARS', 5):
            with self.assertRaises(ValueError):
                clean_csv(self.source, self.output)
        self.assert_no_outputs()

    def test_disk_index_failure_cleans_up(self):
        self.write(b'a\n'+b'x'*10000+b'\n')
        with patch('large_csv.MAX_DB_BYTES', 8192):
            with self.assertRaisesRegex(ValueError, 'index failed'):
                clean_csv(self.source, self.output)
        self.assert_no_outputs()

    def test_zero_retained_rows_is_header_only(self):
        self.write(b'a,b\n1,\n2,\n')
        result = clean_csv(self.source, self.output, mode='drop')
        self.assertEqual(result['output_rows'], 0)
        self.assertEqual(self.rows(), [['a','b']])

    def test_fallback_output_creation_and_rollback(self):
        self.write(b'a\nx\n')
        with patch('large_csv.os.link', side_effect=OSError('No hard links')):
            clean_csv(self.source, self.output)
        self.assertEqual(self.rows(), [['a'],['x']])
        self.output.unlink()
        self.report.unlink()
        with patch('large_csv.os.link', side_effect=OSError('No hard links')), patch(
                'large_csv.shutil.copyfileobj', side_effect=OSError('Disk full')):
            with self.assertRaises(OSError):
                clean_csv(self.source, self.output)
        self.assert_no_outputs()

    def test_publish_conflict_preserves_existing_file(self):
        self.write(b'a\nx\n')
        original = large_csv.publish_file
        def inject(temp, path):
            if path == self.report:
                path.write_text('other process', encoding='utf-8')
            return original(temp, path)
        with patch('large_csv.publish_file', side_effect=inject):
            with self.assertRaises(FileExistsError):
                clean_csv(self.source, self.output)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.report.read_text(encoding='utf-8'), 'other process')
        self.assertFalse(any(self.root.glob('.dataclean-*')))


if __name__ == '__main__':
    unittest.main()
