"""Offline regression checks for geometry and material content comparison."""

import contextlib
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest

import db_diff


class DatabaseDiffTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.before = Path(temporary.name) / 'before.sqlite'
        self.after = Path(temporary.name) / 'after.sqlite'
        for path in (self.before, self.after):
            with sqlite3.connect(path) as connection:
                connection.execute('CREATE TABLE geometry (id INTEGER PRIMARY KEY, name TEXT, pos TEXT)')
                connection.execute('CREATE TABLE materials (id INTEGER PRIMARY KEY, name TEXT, density TEXT)')
                connection.executemany('INSERT INTO geometry VALUES (?, ?, ?)',
                                       [(1, 'a', '0*mm'), (2, 'b', '1*mm')])
                connection.execute("INSERT INTO materials VALUES (1, 'air', '0.001')")

    def run_diff(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = db_diff.main([str(self.before), str(self.after)])
        return status, output.getvalue()

    def test_ids_order_and_storage_changes_are_ignored(self):
        with sqlite3.connect(self.after) as connection:
            connection.execute('DELETE FROM geometry')
            connection.executemany('INSERT INTO geometry VALUES (?, ?, ?)',
                                   [(101, 'b', '1*mm'), (102, 'a', '0*mm')])
            connection.execute('UPDATE materials SET id=99')
        self.assertNotEqual(self.before.read_bytes(), self.after.read_bytes())
        status, output = self.run_diff()
        self.assertEqual(status, 0)
        self.assertIn('geometry: unchanged (2 rows)', output)
        self.assertIn('materials: unchanged (1 rows)', output)

    def test_geometry_and_material_changes_are_reported(self):
        with sqlite3.connect(self.after) as connection:
            connection.execute("UPDATE geometry SET pos='2*mm' WHERE name='a'")
            connection.execute("UPDATE materials SET density='0.002'")
        status, output = self.run_diff()
        self.assertEqual(status, 1)
        for table in ('geometry', 'materials'):
            self.assertIn(f'{table}: 1 removed, 1 added', output)
        for value in ('0*mm', '2*mm', '0.001', '0.002'):
            self.assertIn(value, output)

    def test_duplicate_rows_are_counted(self):
        with sqlite3.connect(self.after) as connection:
            connection.execute("INSERT INTO geometry VALUES (3, 'a', '0*mm')")
        status, output = self.run_diff()
        self.assertEqual(status, 1)
        self.assertIn('geometry: 0 removed, 1 added', output)

    def test_missing_database_is_an_error_and_is_not_created(self):
        self.after.unlink()
        status, output = self.run_diff()
        self.assertEqual(status, 2)
        self.assertIn('Error:', output)
        self.assertFalse(self.after.exists())

    def test_missing_table_is_an_error(self):
        with sqlite3.connect(self.after) as connection:
            connection.execute('DROP TABLE materials')
        status, output = self.run_diff()
        self.assertEqual(status, 2)
        self.assertIn('missing content table materials', output)

    def test_empty_table_column_changes_are_detected(self):
        for path in (self.before, self.after):
            with sqlite3.connect(path) as connection:
                connection.execute('DELETE FROM materials')
        with sqlite3.connect(self.after) as connection:
            connection.execute('ALTER TABLE materials ADD COLUMN components TEXT')
        status, output = self.run_diff()
        self.assertEqual(status, 1)
        self.assertIn('+ columns: components, density, name', output)


if __name__ == '__main__':
    unittest.main()
