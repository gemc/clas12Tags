#!/usr/bin/env python3
"""Prepare the nightly PR image and describe its installed GEMC modules."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sys
from urllib.request import Request, urlopen


PREFIX = Path('/opt/gemc-prs')
RESULTS = Path('/opt/gemc-pr-results')
MODULES = Path('/opt/software/modules/gemc')
REPOSITORY = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*')
SHA = re.compile(r'[0-9a-f]{40}')


def open_pulls(repository):
    """Read all open PRs, including drafts, without exposing the token to a build."""
    pulls = []
    for page in range(1, 1001):
        url = f'https://api.github.com/repos/{repository}/pulls?state=open&per_page=100&page={page}'
        headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'gemc-nightly-pr-image'}
        if os.environ.get('GH_TOKEN'):
            headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
        with urlopen(Request(url, headers=headers), timeout=60) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise ValueError('Expected a list of pull requests')
        pulls.extend(batch)
        if len(batch) < 100:
            return pulls
    raise ValueError('Pull request pagination exceeded 1000 pages')


def snapshot(repository, pulls, geant4):
    """Select open, non-draft PRs for the nightly image."""
    if not REPOSITORY.fullmatch(repository):
        raise ValueError('Invalid GitHub repository')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', geant4):
        raise ValueError('Invalid Geant4 tag')
    records = []
    seen = set()
    for pull in pulls:
        if pull.get('state', 'open') != 'open' or pull.get('draft', False):
            continue
        number = pull['number']
        if type(number) is not int or number <= 0 or number in seen:
            raise ValueError('Invalid or duplicate pull request number')
        seen.add(number)
        head = pull.get('head') or {}
        source = (head.get('repo') or {}).get('full_name')
        sha = head.get('sha', '')
        if source is not None and not REPOSITORY.fullmatch(source):
            raise ValueError('Invalid PR source repository')
        if not SHA.fullmatch(sha):
            raise ValueError('Invalid PR head SHA')
        records.append({'number': number, 'repository': source, 'sha': sha,
                        'url': f'https://github.com/{repository}/pull/{number}'})
    return {'repository': repository, 'geant4': geant4,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'pull_requests': sorted(records, key=lambda pr: pr['number'])}


def dockerfile(manifest):
    # Reuse the main branch's existing Java/Coatjava setup; fork scripts run only inside their build stage.
    from dockerfile_creator import additional_software, coatjava_deps, docker_header, remote_entrypoint_addon

    text = docker_header('almalinux', '10', manifest['geant4']).replace(' AS final', ' AS pr-base', 1)
    text += coatjava_deps('almalinux') + additional_software('almalinux')
    text += f'''
RUN git clone --depth 1 https://code.jlab.org/hallb/clas12/magfield.git {PREFIX}/fields \\
 && git -C {PREFIX}/fields lfs pull \\
 && test -n "$(find {PREFIX}/fields -maxdepth 1 -name '*.dat' -print -quit)" \\
 && ! grep -l '^version https://git-lfs.github.com/spec/' {PREFIX}/fields/*.dat \\
 && rm -rf {PREFIX}/fields/.git
COPY build_pr_image.sh /usr/local/libexec/build_pr_image.sh
'''
    stages = []
    for pr in manifest['pull_requests']:
        if pr['repository'] is None:
            continue
        name = f'pr-{pr["number"]}'
        result = RESULTS / name
        install = PREFIX / name
        text += f'\nFROM pr-base AS {name}\n'
        if stages:
            # Bound RAM use by making PR builds run sequentially, even with a parallel BuildKit worker.
            text += f'COPY --from={stages[-1]} {RESULTS}/{stages[-1]}/status /tmp/previous-pr-status\n'
        args = [pr['repository'], pr['sha'], str(install), str(PREFIX / 'fields'), manifest['geant4']]
        command = ' '.join(shlex.quote(arg) for arg in args)
        text += f'''RUN mkdir -p {result} {install} \\
 && if timeout 60m bash /usr/local/libexec/build_pr_image.sh {command} \\
      > {result}/build.log 2>&1; then \\
      printf 'success\\n' > {result}/status; \\
    else \\
      rm -rf {install} && mkdir -p {install}; \\
      printf 'failed\\n' > {result}/status; \\
      tail -n 60 {result}/build.log; \\
    fi \\
 && rm -rf /work/source
'''
        stages.append(name)
    text += '\nFROM pr-base AS final\n'
    for name in stages:
        text += f'COPY --from={name} {PREFIX}/{name}/ {PREFIX}/{name}/\n'
        text += f'COPY --from={name} {RESULTS}/{name}/ {RESULTS}/{name}/\n'
    text += f'''COPY manifest.json {PREFIX}/manifest.json
COPY pr_images.py /usr/local/libexec/pr_images.py
RUN python3 /usr/local/libexec/pr_images.py finalize --manifest {PREFIX}/manifest.json
RUN printf 'module use {MODULES.parent}\\n' >> {remote_entrypoint_addon()}
CMD ["bash", "-li"]
'''
    return text


def modulefile(pr, geant4, prefix):
    # Only validated repository names, numeric PR IDs, and SHA hashes enter Tcl code.
    return f'''#%Module
module-whatis {{CLAS12 GEMC PR #{pr['number']} at {pr['sha']} ({pr['repository']})}}
conflict gemc
prereq geant4/{geant4}
set root {{{prefix}}}
prepend-path PATH $root/bin
prepend-path PYTHONPATH $root/api
prepend-path LD_LIBRARY_PATH $root/lib
prepend-path PKG_CONFIG_PATH $root/lib/pkgconfig
setenv GEMC $root
setenv GEMC_DATA_DIR $root
setenv FIELD_DIR {{{prefix.parent / 'fields'}}}
setenv GEMC_PR_NUMBER {pr['number']}
setenv GEMC_PR_SHA {pr['sha']}
'''


def finalize(manifest, prefix=PREFIX, results=RESULTS, modules=MODULES):
    modules.mkdir(parents=True, exist_ok=True)
    results.mkdir(parents=True, exist_ok=True)
    for old in modules.glob('pr-*'):
        if re.fullmatch(r'pr-[0-9]+', old.name):
            old.unlink()
    for pr in manifest['pull_requests']:
        name = f'pr-{pr["number"]}'
        install = prefix / name
        result = results / name
        result.mkdir(exist_ok=True)
        status = result / 'status'
        if pr['repository'] is None:
            status.write_text('unavailable\n')
            (result / 'build.log').write_text('The PR source repository is unavailable.\n')
        pr['status'] = status.read_text().strip()
        if pr['status'] not in ['success', 'failed', 'unavailable']:
            raise ValueError(f'Unknown build status for PR #{pr["number"]}')
        if pr['status'] == 'success':
            if not (install / 'bin/gemc').is_file() or not (install / 'experiments').is_dir():
                raise ValueError(f'Incomplete installation for PR #{pr["number"]}')
            pr['module'] = 'gemc/' + name
            (modules / name).write_text(modulefile(pr, manifest['geant4'], install))
            (install / 'pr.json').write_text(json.dumps(pr, indent=2) + '\n')
    return manifest


def report(manifest):
    print('### Nightly PR image\n')
    print(f"Snapshot: {manifest['created_at']}\n")
    if not manifest['pull_requests']:
        print('No open non-draft pull requests; '
              'the image contains the shared toolchain and no GEMC PR modules.')
        return
    print('| PR | Head commit | Module | Build |')
    print('| --- | --- | --- | --- |')
    for pr in manifest['pull_requests']:
        module = f"`{pr['module']}`" if 'module' in pr else 'unavailable'
        print(f"| [#{pr['number']}]({pr['url']}) | `{pr['sha'][:12]}` | {module} | {pr['status']} |")
    print(f'\nFull commit hashes and source repositories: `{PREFIX}/manifest.json`.')
    print(f'Build logs: `{RESULTS}/pr-<number>/build.log` and the workflow logs artifact.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest='command', required=True)
    prepare = subparsers.add_parser('prepare')
    prepare.add_argument('--repository', required=True)
    prepare.add_argument('--geant4', required=True)
    prepare.add_argument('--output', type=Path, required=True)
    prepare.add_argument('--pulls-file', type=Path, help='Use a local API response for offline validation')
    for name in ['finalize', 'report', 'check']:
        command = subparsers.add_parser(name)
        command.add_argument('--manifest', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        if not REPOSITORY.fullmatch(args.repository):
            parser.error('Invalid GitHub repository')
        pulls = json.loads(args.pulls_file.read_text()) if args.pulls_file else open_pulls(args.repository)
        manifest = snapshot(args.repository, pulls, args.geant4)
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        (args.output / 'Dockerfile').write_text(dockerfile(manifest))
        shutil.copyfile(__file__, args.output / 'pr_images.py')
        shutil.copyfile(Path(__file__).with_name('build_pr_image.sh'), args.output / 'build_pr_image.sh')
        print(f"Prepared {len(manifest['pull_requests'])} open PRs at pinned head commits.")
    else:
        manifest = json.loads(args.manifest.read_text())
        if args.command == 'finalize':
            args.manifest.write_text(json.dumps(finalize(manifest), indent=2) + '\n')
        elif args.command == 'report':
            report(manifest)
        elif any(pr['status'] != 'success' for pr in manifest['pull_requests']):
            print('Some PR builds failed or were unavailable; their modules were omitted.', file=sys.stderr)
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
