"""Offline checks for PR snapshots, image assembly, and usable Environment Modules."""

import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import pr_images


def pull(number=88, repository='contributor/clas12Tags', sha='a' * 40, **extra):
    return {'number': number, 'head': {'repo': {'full_name': repository} if repository else None,
                                     'sha': sha}, **extra}


class SnapshotTests(unittest.TestCase):
    def test_pagination_and_token_are_limited_to_api_requests(self):
        pages = [json.dumps([pull(n) for n in range(1, 101)]), json.dumps([pull(101)])]
        requests = []

        def open_page(request, timeout):
            requests.append(request)
            return io.StringIO(pages.pop(0))

        with patch.dict(os.environ, {'GH_TOKEN': 'test-token'}), \
                patch.object(pr_images, 'urlopen', side_effect=open_page):
            pulls = pr_images.open_pulls('gemc/clas12Tags')
        self.assertEqual(len(pulls), 101)
        self.assertIn('page=2', requests[1].full_url)
        self.assertEqual(requests[0].get_header('Authorization'), 'Bearer test-token')
        self.assertEqual(len(requests), 2)

    def test_forks_drafts_closed_and_deleted_sources(self):
        manifest = pr_images.snapshot('gemc/clas12Tags', [
            pull(91, draft=True), pull(88, draft=False), pull(90, state='closed'), pull(92, repository=None),
        ], '11.4.2')
        self.assertEqual([pr['number'] for pr in manifest['pull_requests']], [88, 92])
        self.assertIsNone(manifest['pull_requests'][-1]['repository'])

    def test_rejects_untrusted_values_in_docker_and_tcl_inputs(self):
        for value in [pull(repository='x/y; echo bad'), pull(sha='HEAD'), pull(number='../88')]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                pr_images.snapshot('gemc/clas12Tags', [value], '11.4.2')
        with self.assertRaises(ValueError):
            pr_images.snapshot('gemc/clas12Tags', [pull(), pull()], '11.4.2')


class ImageTests(unittest.TestCase):
    def test_assembly_uses_pinned_heads_and_copies_only_installations_and_logs(self):
        manifest = pr_images.snapshot('gemc/clas12Tags', [pull(), pull(91, sha='b' * 40)], '11.4.2')
        text = pr_images.dockerfile(manifest)
        self.assertIn('FROM ghcr.io/gemc/g4install:11.4.2-almalinux-10 AS pr-base', text)
        self.assertIn('contributor/clas12Tags ' + 'a' * 40, text)
        self.assertIn('COPY --from=pr-88 /opt/gemc-pr-results/pr-88/status', text)
        final = text.split('FROM pr-base AS final\n', 1)[1]
        self.assertIn('COPY --from=pr-91 /opt/gemc-prs/pr-91/', final)
        self.assertNotIn('/work/source', final)
        self.assertNotIn('GH_TOKEN', text)
        self.assertNotIn('GITHUB_TOKEN', text)
        # Parse every generated multiline RUN with a real shell, including the failure wrappers.
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if not line.startswith('RUN '):
                continue
            command = line[4:]
            while command.endswith('\\'):
                index += 1
                command += '\n' + lines[index]
            subprocess.run(['bash', '-n'], input=command, text=True, check=True, capture_output=True)

    def test_empty_snapshot_and_unavailable_sources_still_produce_an_image(self):
        for pulls in [[], [pull(repository=None)], [pull(draft=True)]]:
            text = pr_images.dockerfile(pr_images.snapshot('gemc/clas12Tags', pulls, '11.4.2'))
            self.assertIn('FROM pr-base AS final', text)
            self.assertNotIn('COPY --from=pr-', text)

    def test_stage_failure_is_recorded_without_aborting_other_builds(self):
        manifest = pr_images.snapshot('gemc/clas12Tags', [pull()], '11.4.2')
        text = pr_images.dockerfile(manifest).split('FROM pr-base AS pr-88\n', 1)[1]
        command = text.split('\n\nFROM pr-base AS final', 1)[0].removeprefix('RUN ')
        for code in [0, 1]:
            with self.subTest(exit_code=code), tempfile.TemporaryDirectory() as temporary:
                folder = Path(temporary)
                install, results, source = folder / 'install', folder / 'results', folder / 'source'
                source.mkdir()
                fake_bin = folder / 'bin'
                fake_bin.mkdir()
                timeout = fake_bin / 'timeout'
                timeout.write_text('#!/bin/sh\nshift\nexec "$@"\n')
                timeout.chmod(0o755)
                builder = folder / 'build.sh'
                builder.write_text('mkdir -p "$3"\ntouch "$3/partial"\necho fixture-build\nexit ' + str(code))
                script = command.replace(str(pr_images.PREFIX), str(install))
                script = script.replace(str(pr_images.RESULTS), str(results))
                script = script.replace('/usr/local/libexec/build_pr_image.sh', str(builder))
                script = script.replace('/work/source', str(source))
                env = dict(os.environ, PATH=str(fake_bin) + ':' + os.environ['PATH'])
                subprocess.run(['bash', '-e', '-c', script], env=env, check=True, capture_output=True)
                self.assertEqual((results / 'pr-88/status').read_text().strip(),
                                 'success' if code == 0 else 'failed')
                self.assertFalse(source.exists())
                self.assertEqual((install / 'pr-88/partial').exists(), code == 0)

    def test_offline_prepare_creates_only_the_generated_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            response = folder / 'pulls.json'
            response.write_text(json.dumps([pull()]))
            output = folder / 'context'
            subprocess.run([
                'python3', pr_images.__file__, 'prepare', '--repository', 'gemc/clas12Tags',
                '--geant4', '11.4.2', '--pulls-file', str(response), '--output', str(output),
            ], check=True, capture_output=True, text=True)
            self.assertEqual({p.name for p in output.iterdir()},
                             {'Dockerfile', 'manifest.json', 'pr_images.py', 'build_pr_image.sh'})
            self.assertEqual(json.loads((output / 'manifest.json').read_text())['pull_requests'][0]['sha'],
                             'a' * 40)


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='gemc-pr-test-')
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.prefix = self.folder / 'installations'
        self.results = self.folder / 'results'
        self.modules = self.folder / 'modules/gemc'

    def install(self, number, status='success'):
        result = self.results / f'pr-{number}'
        result.mkdir(parents=True)
        (result / 'status').write_text(status + '\n')
        if status == 'success':
            install = self.prefix / f'pr-{number}'
            (install / 'bin').mkdir(parents=True)
            binary = install / 'bin/gemc'
            binary.write_text('#!/bin/sh\nexit 0\n')
            binary.chmod(0o755)
            (install / 'experiments/clas12').mkdir(parents=True)

    def finalize(self, pulls):
        manifest = pr_images.snapshot('gemc/clas12Tags', pulls, '11.4.2')
        return pr_images.finalize(manifest, self.prefix, self.results, self.modules)

    def test_failed_and_unavailable_prs_have_no_modules_and_closed_prs_are_removed(self):
        self.install(88)
        self.install(91, 'failed')
        manifest = self.finalize([pull(), pull(91), pull(92, repository=None)])
        self.assertEqual([pr['status'] for pr in manifest['pull_requests']],
                         ['success', 'failed', 'unavailable'])
        self.assertEqual([p.name for p in self.modules.iterdir()], ['pr-88'])
        self.assertEqual(json.loads((self.prefix / 'pr-88/pr.json').read_text())['sha'], 'a' * 40)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            pr_images.report(manifest)
        self.assertIn('gemc/pr-88', output.getvalue())
        self.assertNotIn('gemc/pr-91', output.getvalue())
        self.finalize([])
        self.assertFalse(list(self.modules.iterdir()))

    def test_incomplete_success_is_rejected(self):
        self.install(88)
        (self.prefix / 'pr-88/bin/gemc').unlink()
        with self.assertRaises(ValueError):
            self.finalize([pull()])

    def test_failed_snapshot_is_reported_after_publication_and_empty_snapshot_passes(self):
        self.install(88, 'failed')
        manifest = self.finalize([pull()])
        path = self.folder / 'manifest.json'
        path.write_text(json.dumps(manifest))
        result = subprocess.run(['python3', pr_images.__file__, 'check', '--manifest', str(path)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('omitted', result.stderr)
        path.write_text(json.dumps(self.finalize([])))
        result = subprocess.run(['python3', pr_images.__file__, 'check', '--manifest', str(path)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)

    def test_module_load_switch_and_unload_select_matching_data(self):
        init = next((p for p in [Path('/opt/homebrew/opt/modules/init/bash'),
                                Path('/usr/share/Modules/init/bash'), Path('/etc/profile.d/modules.sh')]
                     if p.is_file()), None)
        if init is None:
            self.skipTest('Environment Modules is not installed')
        self.install(88)
        self.install(91)
        self.finalize([pull(), pull(91, sha='b' * 40)])
        geant4 = self.folder / 'toolchain/geant4'
        geant4.mkdir(parents=True)
        (geant4 / '11.4.2').write_text('#%Module\n')
        manifest = pr_images.snapshot('gemc/clas12Tags', [pull()], '11.4.2')
        final = pr_images.dockerfile(manifest).split('FROM pr-base AS final\n', 1)[1]
        startup = next(line.removeprefix('RUN ') for line in final.splitlines()
                       if line.startswith('RUN printf '))
        startup = startup.replace(str(pr_images.MODULES.parent), str(self.modules.parent))
        startup = startup.replace('/usr/local/bin/additional-entrycommands.sh',
                                  str(self.folder / 'additional-entrycommands.sh'))
        subprocess.run(['bash', '-c', startup], check=True, capture_output=True, text=True)
        script = '''
set -e
. "$1"
module purge
module use "$2/toolchain"
module load geant4/11.4.2
. "$2/additional-entrycommands.sh"
module load gemc/pr-88
test "$(command -v gemc)" = "$2/installations/pr-88/bin/gemc"
test "$GEMC" = "$2/installations/pr-88"
test "$GEMC_DATA_DIR" = "$GEMC"
test "$GEMC_PR_SHA" = aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
module switch gemc/pr-88 gemc/pr-91
test "$(command -v gemc)" = "$2/installations/pr-91/bin/gemc"
test "$GEMC" = "$2/installations/pr-91"
test "$GEMC_PR_SHA" = bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb
module unload gemc/pr-91
test -z "${GEMC_PR_SHA:-}"
'''
        subprocess.run(['bash', '-c', script, 'check', str(init), str(self.folder)],
                       check=True, capture_output=True, text=True)


if __name__ == '__main__':
    unittest.main()
