"""Offline regression checks for overlapping run mappings and LTCC database generation."""

import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]


class ConfigurationTests(unittest.TestCase):
    def resolve(self, run=15016, variation='default', supported=(), seed=0):
        configuration = {'variation': variation, 'run_number': run, 'supported_variations': supported}
        command = ['perl', '-I' + str(REPO / 'geometry_source'), '-Mclas12_configuration_string',
                   '-MJSON::PP', '-e',
                   'print clas12_configuration_string(decode_json($ARGV[0]));', json.dumps(configuration)]
        env = dict(os.environ, PERL_HASH_SEED=str(seed), PERL_PERTURB_KEYS='0')
        return subprocess.run(command, env=env, capture_output=True, text=True, timeout=10)

    def test_target_alias_and_rgm_detector_selection_do_not_depend_on_hash_seed(self):
        for supported in (['rga_spring2019'], ['rgm_fall2021_H']):
            for seed in range(24):
                with self.subTest(supported=supported, seed=seed):
                    result = self.resolve(supported=supported, seed=seed)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, supported[0])

    def test_ambiguous_and_unsupported_mappings_fail(self):
        for supported in ([], ['default'], ['rga_spring2019', 'rgm_fall2021_H']):
            with self.subTest(supported=supported):
                result = self.resolve(supported=supported)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Run 15016 does not resolve to one supported variation', result.stderr)

    def test_unambiguous_explicit_and_custom_variations_keep_their_meaning(self):
        for run, variation, expected in [(19300, 'default', 'rgk_spring2024'),
                                         (11, 'default', 'default'),
                                         (999999, 'default', 'default'),
                                         (15016, 'rga_spring2019', 'rga_spring2019'),
                                         (15016, 'transverse', 'transverse')]:
            with self.subTest(run=run, variation=variation):
                result = self.resolve(run=run, variation=variation)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected)


class LTCCGenerationTests(unittest.TestCase):
    def test_sqlite_matches_text_and_has_no_orphaned_cad_for_both_hash_seeds(self):
        with tempfile.TemporaryDirectory(prefix='gemc-ltcc-run-') as temporary:
            for seed in (0, 1):
                with self.subTest(seed=seed):
                    root = Path(temporary) / str(seed)
                    folder = root / 'geometry_source/ltcc'
                    folder.mkdir(parents=True)
                    (root / 'api').mkdir()
                    (root / 'api/perl').symlink_to(REPO / 'api/perl')
                    (root / 'geometry_source/clas12_configuration_string.pm').symlink_to(
                        REPO / 'geometry_source/clas12_configuration_string.pm')
                    source = REPO / 'geometry_source/ltcc'
                    for path in source.iterdir():
                        if path.suffix == '.pl':
                            (folder / path.name).symlink_to(path)
                        elif path.is_file() and path.suffix in ('.dat', '.txt'):
                            shutil.copyfile(path, folder / path.name)
                    (folder / 'cad').symlink_to(source / 'cad')
                    database = root / 'clas12.sqlite'
                    subprocess.run([sys.executable, str(REPO / 'api/perl/sqlite.py'), '-n', str(database)],
                                   check=True, capture_output=True, text=True, timeout=30)
                    env = dict(os.environ, GEMC=str(root), PERL_HASH_SEED=str(seed), PERL_PERTURB_KEYS='0')
                    result = subprocess.run(['perl', 'ltcc.pl', 'config.dat'], cwd=folder, env=env,
                                            capture_output=True, text=True, timeout=120)
                    self.assertEqual(result.returncode, 0, result.stderr[-4000:])
                    text = folder / 'ltcc__geometry_rgm_fall2021_H.txt'
                    with sqlite3.connect(database) as connection:
                        run = connection.execute(
                            "SELECT max(run) FROM geometry WHERE system='ltcc' "
                            "AND variation='default' AND run<=19300").fetchone()[0]
                        self.assertEqual(run, 15016)
                        count = connection.execute(
                            "SELECT count(*) FROM geometry WHERE system='ltcc' "
                            "AND variation='default' AND run=?", (run,)).fetchone()[0]
                        self.assertEqual(count, len(text.read_text().splitlines()))
                        names = {row[0] for row in connection.execute(
                            "SELECT name FROM geometry WHERE system='ltcc' "
                            "AND variation='default' AND run=?", (run,))}
                        self.assertIn('ltccS3', names)
                        cad = list(connection.execute(
                            "SELECT name, mother FROM cad WHERE system='ltcc_cad' "
                            "AND variation='default' AND run=?", (run,)))
                        self.assertTrue(cad)
                        self.assertEqual([(name, mother) for name, mother in cad if mother not in names], [])
                    comparison = subprocess.run(
                        [sys.executable, str(REPO / 'api/perl/db_compare.py'), str(text),
                         str(database), 'ltcc', str(run), 'default'],
                        capture_output=True, text=True, timeout=30)
                    self.assertEqual(comparison.returncode, 0, comparison.stdout + comparison.stderr)
                    self.assertIn('All lines match the database.', comparison.stdout)


if __name__ == '__main__':
    unittest.main()
