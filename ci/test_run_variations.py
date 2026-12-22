"""Offline regression checks for run mappings and SQLite geometry dependencies."""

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


class SQLiteGeometryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / 'clas12.sqlite'
        self.db = sqlite3.connect(self.database)
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE geometry(system, variation, run, name, mother, type);
            CREATE TABLE cad(system, variation, run, name, mother);
        """)

    def check(self, *options, error=None):
        self.db.commit()
        result = subprocess.run([sys.executable, str(REPO / 'ci/check_sqlite_geometry.py'),
                                 str(self.database), '--run', '18339', *options],
                                capture_output=True, text=True, timeout=10)
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)

    def test_older_cad_cannot_use_obsolete_future_or_other_variation_mothers(self):
        self.db.executescript("""
            INSERT INTO cad VALUES ('ltcc_cad', 'default', 11, 'nose', 'ltccS3');
            INSERT INTO geometry VALUES ('ltcc', 'default', 11, 'ltccS3', 'root', 'Box'),
                                        ('ltcc', 'default', 15016, 'ltccTrap', 'root', 'Box'),
                                        ('ltcc', 'other', 15016, 'ltccS3', 'root', 'Box'),
                                        ('ltcc', 'default', 20000, 'ltccS3', 'root', 'Box');
        """)
        self.check(error="RUNNO=18339 ltcc_cad run 11 volume nose has missing mother 'ltccS3'")
        self.db.execute("INSERT INTO geometry VALUES ('ltcc','default',15016,'ltccS3','root','Box')")
        self.check()
        self.check('--expect', 'ltcc', '3029', error='Missing expected ltcc snapshot at run 3029')

    def test_geometry_uses_cad_parent_and_checks_later_cad_changes(self):
        self.db.executescript("""
            INSERT INTO geometry VALUES ('rich','default',11,'mirror','panel','Box');
            INSERT INTO cad VALUES ('rich_cad','default',11,'panel','root');
        """)
        self.check()
        self.db.execute("INSERT INTO cad VALUES ('rich_cad','default',20000,'replacement','root')")
        self.check(error="RUNNO=20000 rich run 11 volume mirror has missing mother 'panel'")

    def test_copy_replica_and_boolean_dependencies(self):
        for shape in ('CopyOf base', 'ReplicaOf: base', 'Operation:@ left - base'):
            with self.subTest(shape=shape):
                self.db.execute("DELETE FROM geometry")
                self.db.execute("INSERT INTO geometry VALUES ('dc','default',11,'left','root','Box')")
                self.db.execute("INSERT INTO geometry VALUES ('dc','default',11,'child','root',?)", (shape,))
                relation = 'operand' if shape.startswith('Operation') else 'source'
                self.check(error=f"missing {relation} 'base'")

    def test_cycle_across_factories(self):
        self.db.executescript("""
            INSERT INTO geometry VALUES ('dc','default',11,'child','root','CopyOf support');
            INSERT INTO cad VALUES ('dc_cad','default',11,'support','child');
        """)
        self.check(error='cyclic geometry dependencies')

    def test_gcard_limits_systems_and_rejects_missing_selected_system(self):
        self.db.executescript("""
            INSERT INTO geometry VALUES ('target','default',11,'old','root','Box'),
                                        ('target','default',16000,'new','root','Box');
            INSERT INTO cad VALUES ('target_cad','default',11,'rod','old');
        """)
        self.check('--native-targets', '16000')
        card = self.database.with_suffix('.gcard')
        card.write_text('<gcard><detector name="target" factory="SQLITE"/></gcard>')
        self.check('--gcard', str(card))
        card.write_text('<gcard><detector name="target_cad" factory="SQLITECAD"/></gcard>')
        self.check('--gcard', str(card), error="missing mother 'old'")
        card.write_text('<gcard><detector name="absent" factory="SQLITE"/></gcard>')
        self.check('--gcard', str(card), error='missing system absent')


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
                    env = dict(os.environ, PERL_HASH_SEED=str(seed), PERL_PERTURB_KEYS='0')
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
