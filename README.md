# clas12Tags

[![ASCII vs SQLite][badge-ascii-sqlite]][workflow-ascii-sqlite]
[![Test][badge-test]][workflow-test]
[![Deploy][badge-deploy]][workflow-deploy]
[![CodeQL Advanced][badge-codeql]][workflow-codeql]
[![Clas12-Config GCards][badge-gcards]][workflow-gcards]
[![Detectors][badge-detectors]][workflow-detectors]
[![Tracking Efficiency][badge-tracking]][workflow-tracking]
[![Time Per Track][badge-time-per-track]][workflow-time-per-track]
[![Valgrind-Profile][badge-valgrind]][workflow-valgrind]
[![Nightly Dev Release][badge-dev-release]][workflow-dev-release]
[![Binary Tarballs][badge-binary]][workflow-binary]
[![HIPO Reference][badge-hipo]][workflow-hipo]
[![PR Docker Image][badge-pr-image]][workflow-pr-image]

`clas12Tags` is the GEMC2 reference implementation for CLAS12. It contains the source code, detector geometry,
and configuration databases used to simulate CLAS12 experiments at Jefferson Lab.

The repository provides:

- tagged CLAS12 geometry databases in ASCII and SQLite formats
- the geometry source used to generate those databases
- detector steering cards (gcards) for debugging and validation
- the GEMC2 C++ source and Perl API

The `experiments` directory contains the development version of the CLAS12 detector geometry database, generated
with the latest tagged Coatjava release.

<p align="center">
  <img src="clas12.png?raw=true" alt="CLAS12 detector rendering" width="600">
  <br>
  <em>Figure&nbsp;1: The CLAS12 detector simulation. The electron beam travels left&nbsp;→&nbsp;right.</em>
</p>

<br/>

## Highlights

- Run-dependent CLAS12 detector geometry and variations
- ASCII and SQLite geometry databases
- Geometry generation through the Coatjava geometry service
- Local detector gcards for focused development and validation
- Meson-based GEMC2 build and test suite
- CI-tested container images for Linux `amd64` and `arm64`
- Validation against the CLAS12-config production and development gcards

<br/>

## Quickstart at JLab

Load the gemc meson module. This will load geant4 and put the installed gemc in your path.

```shell
module load gemc/meson

gemc /scigroup/cvmfs/hallb/clas12/sw/noarch/clas12-config/dev/gemc/dev/rga_fall2018.gcard \
  -N=100 -USE_GUI=0
```

Use a tagged GEMC installation instead of `dev` for production work, and select CLAS12-config gcards matching
that GEMC version.

<br/>

## Installation from source

### Prerequisites

The C++ build requires:

- Meson 1.10.1 or newer and a C++17 compiler
- Geant4 11.3.2 or newer
- CLHEP 2.4.7.1 or newer
- Xerces-C 3.2.5 or newer
- Qt 6, OpenGL, SQLite, Expat, and zlib

At Jefferson Lab, this is accomplished by loading the `gemc/meson` and the `python` modules.

```shell
module load gemc/meson python
```

For local installations, we suggest using the
[g4install repository](https://github.com/gemc/g4install) to install the Geant4 toolchain, but that is not
required. A valid Geant4 installation, with `geant4-config` in the user path, is sufficient.

<br/>


### Build  and install

Setup from within `source`. Here we use a `build` directory for the build. Replace the `--prefix` path with
the desired installation path.

```shell
cd source
meson setup build --prefix=<clas12Tags-install-path>
meson install -C build -q
```

This installs (quietly with `-q` ) the executable, public GEMC headers and libraries, APIs, and field maps. 

Use these independent options to reuse existing library installations and magnetic field maps:

| Meson option | Path to supply |
| ----- | --- |
| `-Duse-ccdb-location=<dir>` | CCDB installation prefix |
| `-Duse-hipo-location=<dir>` | HIPO installation prefix |
| `-Duse-clas12-cmag-location=<dir>` | clas12-cmag installation prefix |
| `-Duse-fields-location=<dir>` | Directory containing the CLAS12 magnetic field maps |

For example, to reuse all four:

```shell
meson setup build --prefix=<clas12Tags-install-path> \
  -Duse-ccdb-location=/absolute/path/to/ccdb \
  -Duse-hipo-location=/absolute/path/to/hipo \
  -Duse-clas12-cmag-location=/absolute/path/to/clas12-cmag \
  -Duse-fields-location=/absolute/path/to/magfield
```

Each option defaults to empty and can be set independently.  
A supplied library path must be absolute.

By default the magnetic field maps are taken from the `magfield` git-lfs subproject
([code.jlab.org/hallb/clas12/magfield](https://code.jlab.org/hallb/clas12/magfield)) and installed under
`<prefix>/fields`; a working `git-lfs` (run `git lfs install` once) is therefore required for the clone to
fetch the actual map data.
<br/>

### Tests

Meson tests are provided to execute the various subsystem gcards. Bundled subproject tests are excluded by
default, so an unqualified test command runs only the CLAS12 tests:

```shell
meson test -C build
```

To run only one detector suite:

```shell
meson test -C build --suite ec
```


To list all available tests:

```shell
meson test -C build --list
```

<br/>

### Run the installed GEMC

The installation places the executable in `<prefix>/bin`, the APIs in `<prefix>/api`, geometry and gcards in
`<prefix>/experiments`, the SQLite geometry database at `<prefix>/clas12.sqlite`, and magnetic field maps in
`<prefix>/fields`. GEMC derives its data and field locations from the executable. For the GEMC executable
itself, the only GEMC-specific runtime setup is adding it to `PATH`:

```shell
export PATH="<clas12Tags-install-path>/bin:$PATH"
```

The `GEMC_DATA_DIR`, `FIELD_DIR` and `GEMC` environment variables are no longer required to run GEMC, but can still be
used to override the default locations of the geometry databases and field maps locations.

  
<br/>

## Generating CLAS12 geometry


### Requirements and environment

Geometry generation requires Maven, OpenJDK 17 or newer, Groovy, a GEMC installation, and a CCDB connection.
At JLab, this is accomplished by loading the `jdk` and `groovy` modules.

<br/>

### Create geometry databases

`create_geometry.sh` generates one detector or all detectors and installs the results under
`experiments/clas12`:

```text
Usage: create_geometry.sh [coatjava release options] [detector]

Coatjava options (optional; at most one of -l|-t|-g):
  -l                 use the latest tag (default)
  -t <tag>           use a specific tag, such as 12.0.4t
  -g <github_url>    use a custom GitHub repository
  -c <connection>    use a custom CCDB_CONNECTION
  -h                 show help

Detectors:
  alert band beamline bst cnd ctof dc ddvcs ec fluxDets ft ftof
  ftofShield htcc ltcc magnets micromegas pcal rich rtpc targets
  murt upstream
```

The script installs, if not already present, the selected Coatjava release under `geometry_source` when needed, runs the requested
geometry services, writes the ASCII databases to `experiments/clas12/<detector>`, and creates or updates
`clas12.sqlite`.

> [!WARNING]
> The latest Coatjava tag is the supported default. Other tags may not work with the current geometry source.

Examples:

- `./create_geometry.sh cnd` installs the latest Coatjava release (if needed) and generates the CND ASCII and
  SQLite geometry.
- `./create_geometry.sh` generates every supported CLAS12 detector.
- `./create_geometry.sh -t 12.0.4t bst` generates BST with Coatjava tag `12.0.4t`.
- `./create_geometry.sh -c "sqlite:////absolute/path/to/ccdb.sqlite" cnd` uses a local CCDB snapshot.

<br/>

### Develop one detector locally

If `create_geometry.sh` has not already installed Coatjava, install it and initialize the SQLite geometry
database:

```shell
cd geometry_source
./install_coatjava.sh -l
../api/perl/sqlite.py -n ../clas12.sqlite
```

Then run the detector geometry script. For example:

```shell
cd ftof
./ftof.pl config.dat
```

The detector directory receives the ASCII geometry and material files, and the repository-level
`clas12.sqlite` is updated with the detector geometry.

Each detector directory contains two kinds of gcard:

- `<detector>_text_<variation>.gcard` loads an ASCII database for a particular variation.
- `<detector>_sqlite.gcard` loads the run-dependent geometry from `clas12.sqlite`.

These focused gcards load only their detector, not the other CLAS12 systems.

### Compare generated SQLite content

The SQLite database is tracked with Git LFS. Regeneration can change its binary representation even when
the geometry and materials are unchanged. Compare table content while ignoring row IDs and row order:

```shell
cp clas12.sqlite /tmp/clas12-before.sqlite
./create_geometry.sh cnd
python3 api/perl/db_diff.py /tmp/clas12-before.sqlite clas12.sqlite
```

The command reports removed and added rows in `geometry` and `materials`. It exits with 0 for identical
content, 1 for changes, and 2 for errors. Use `--tables geometry materials cad mirrors` to include CAD
placements and mirror definitions; CAD mesh file contents must be compared separately.

<br/>


## Documentation

Useful resources:

- [GEMC documentation][gemc-documentation]
- [CLAS12 simulation forum][simulation-forum]
- [CLAS12-config steering cards][clas12-config]
- [CLAS12 Software Center][clas12-software-center]
- [CCDB Viewer][ccdb-viewer]
- [GEMC3 migration and documentation][gemc3-home]
- [CLAS12 systems for GEMC3][clas12-systems]
- [GEMC roadmap][roadmap]

<br/>

## Container images

Images are published to the GitHub Container Registry after every successful push to `main`:

```text
ghcr.io/gemc/clas12tags:<gemc-tag>-<os>-<os-version>[-<arch>]
```

The current development matrix uses Geant4 11.4.2 and the following image tags:

| Image | Tag example |
| --- | --- |
| Ubuntu 24.04 | `ghcr.io/gemc/clas12tags:dev-ubuntu-24.04` |
| Ubuntu 26.04 | `ghcr.io/gemc/clas12tags:dev-ubuntu-26.04` |
| Fedora 44 | `ghcr.io/gemc/clas12tags:dev-fedora-44` |
| AlmaLinux 9.4 | `ghcr.io/gemc/clas12tags:dev-almalinux-9.4` |
| AlmaLinux 10 | `ghcr.io/gemc/clas12tags:dev-almalinux-10` |
| Debian 13 | `ghcr.io/gemc/clas12tags:dev-debian-13` |
| Arch Linux | `ghcr.io/gemc/clas12tags:dev-archlinux-latest` |

Multi-architecture manifests combine `amd64` and `arm64`, except for Arch Linux, which is `amd64` only. Append
`-amd64` or `-arm64` to select an architecture-specific image.

Start an interactive shell:

```shell
docker run -it --rm ghcr.io/gemc/clas12tags:dev-almalinux-9.4 bash
```

On Apple Silicon, request the x86-64 variant when needed:

```shell
docker run -it --rm --platform linux/amd64 ghcr.io/gemc/clas12tags:dev-almalinux-9.4 bash
```

Mount a local input/output directory:

```shell
docker run -it --rm -v ~/mywork:/root/mywork ghcr.io/gemc/clas12tags:dev-almalinux-9.4 bash
```

The containers are built from:

```text
ghcr.io/gemc/g4install:<geant4-tag>-<os>-<os-version>
```

### Nightly image for open pull requests

The [PR Docker Image workflow][workflow-pr-image] builds one `amd64` AlmaLinux 10 image nightly at 03:40 UTC.
It also supports **Run workflow** from `main` for an immediate refresh. The image contains a separate compiled
GEMC installation for each successfully built open PR, including fork PRs and drafts:

```text
ghcr.io/gemc/clas12tags:prs-almalinux-10
```

Download the current image and start an interactive shell. On Apple Silicon, Docker runs this image through
its `amd64` emulation:

```shell
docker pull --platform linux/amd64 ghcr.io/gemc/clas12tags:prs-almalinux-10
docker run --rm -it --platform linux/amd64 ghcr.io/gemc/clas12tags:prs-almalinux-10 bash -li
```

Inside the container, select one of the listed modules. For example, when PRs 88 and 91 are available:

```shell
module avail gemc
module load gemc/pr-88
module whatis gemc/pr-88
echo "$GEMC_PR_SHA"

cd "$GEMC/experiments/clas12/dc"
gemc dc_text_default.gcard -N=100 -USE_GUI=0

module switch gemc/pr-88 gemc/pr-91
cd "$GEMC/experiments/clas12/dc"
```

The modulefiles are generated inside the image's `g4install/modules/gemc` directory. Each module selects that
PR's executable, Python API, and regenerated geometry; `GEMC` points to its installation. The installations
share one Geant4 toolchain and one set of CLAS12 field maps. Source checkouts and build trees are discarded.

Each nightly run records the exact PR head commit in `/opt/gemc-prs/manifest.json` and in `module whatis`.
PR builds run sequentially to limit memory use. New commits become available after the next nightly or manual
refresh, and closed PRs disappear from the rebuilt image.

A failed or unavailable PR is listed in the workflow summary and has no module. Successful PRs are still
published in the rolling image, then the workflow reports failure to flag the omitted builds. The
`nightly-pr-image-report` artifact contains the manifest, summary, and compressed build logs; the image itself
is distributed through GHCR. Logs are also available at `/opt/gemc-pr-results/pr-<number>/build.log` inside the
image. With no open PRs, the image contains the shared toolchain and field maps with no GEMC PR modules.

<br/>

## Off-site simulations

CLAS12 GEMC simulations can run on the Open Science Grid through the
[CLAS12 Simulation Submission Portal][simulation-portal].

<br/>

## Release and CI workflow

Merges to `main` run the validation workflows and produce artifacts containing the executable and geometry
databases. A periodic job installs successful builds at Jefferson Lab:

- `/scigroup/cvmfs` on the ifarm is normally updated 2–8 hours after a merge passes CI and the merge queue.
- `/cvmfs/oasis.opensciencegrid.org` is normally synced another 4–8 hours after the Jefferson Lab
  installation.

CI also refreshes the GitHub `dev` prerelease nightly, which is then installed in /scigroup.

Pull requests are reviewed and enter the merge queue after the required checks pass. The current build matrix
covers Ubuntu, Fedora, AlmaLinux, Debian, and Arch Linux on supported `amd64` and `arm64` runners. Validation
also includes Coatjava geometry generation, local gcards, CLAS12-config gcards, track comparisons, and geometry
consistency checks.

### Pull request checks

- [Test][workflow-test] builds the supported Linux matrix and runs the CLAS12 Meson test suites.
- [CodeQL Advanced][workflow-codeql] analyzes C/C++, Python, and GitHub Actions on pull requests and pushes to
  main.
- [Clas12-Config GCards][workflow-gcards] runs the CLAS12-config development gcards with 1,000 events each.
- [Detectors][workflow-detectors] runs the current geometry-source gcards with 1,000 events each.
- [Tracking Efficiency][workflow-tracking] generates events, simulates and reconstructs them, and reports
  tracking efficiencies.
- [Time Per Track][workflow-time-per-track] benchmarks event-processing time for fixed track multiplicities and
  generator samples.

### After successful validation

- [Deploy][workflow-deploy] publishes container images after Test succeeds for a push to main, or when run
  manually.
- [Binary Tarballs][workflow-binary] attaches installation tarballs after Deploy succeeds and tests them on the
  Linux matrix. Manual runs test existing tarballs.
- [HIPO Reference][workflow-hipo] publishes rolling detector reference samples with and without magnetic fields
  after Deploy succeeds, or when run manually.

### Scheduled checks

- [PR Docker Image][workflow-pr-image] publishes one AlmaLinux 10 image with selectable modules for open PRs
  nightly, or when run manually from main.
- [ASCII vs SQLite][workflow-ascii-sqlite] compares affected detectors nightly; manual runs compare all
  detectors.
- [Valgrind-Profile][workflow-valgrind] profiles runtime costs with Callgrind nightly and supports manual or
  reusable-workflow runs.
- [Nightly Dev Release][workflow-dev-release] refreshes the dev tag and prerelease notes nightly or when run
  manually.

<br/>

## Profiling

The [Time Per Track workflow][workflow-time-per-track] runs the RGA Spring 2019 configuration with 1, 2, 3, 5,
10, 15, and 20 tracks per event. Events are sampled from the CLAS12 Monte Carlo generators `clasdis`, `dvcsgen`,
`clas12-elspectro`, `gibuu`, `genKandOnePione`, `onepigen`, and `twopeg`.

The two CLASDIS samples are:

- `clasdis_all`, generated without additional options
- `clasdis_acc`, generated with `--t 15 35` to restrict the electron polar angle to 15–35 degrees

![Time per track for various configurations](ci/tracks_profile.png?raw=true)

<br/>

## Utilities

### Change a material

`SWITCH_MATERIALTO` replaces a material everywhere. For example, replace liquid hydrogen with vacuum:

```xml
<option name="SWITCH_MATERIALTO" value="G4_lH2, G4_Galactic"/>
```

`CHANGEVOLUMEMATERIALTO` changes one named volume. For example, change the `lh2` target cell to vacuum:

```xml
<option name="CHANGEVOLUMEMATERIALTO" value="lh2, G4_Galactic"/>
```

### Remove a detector or volume

Remove or comment out a `<detector>` element to remove an entire system. To disable one volume and its
daughters, set its existence flag. For example, disable the forward micromegas:

```xml
<detector name="FMT">
    <existence exist="no" />
</detector>
```

<br/>

## Citation

If you use GEMC in scientific work, cite:

- [*Nuclear Instruments and Methods in Physics Research Section A* 959, 163422 (2020)][nim-paper]
- [*EPJ Web of Conferences* 295, 05005 (2024)][epj-paper]

<br/>

## Author

Maurizio Ungaro — [Google Scholar][author-scholar], [GitHub][author-github], [INSPIRE][author-inspire],
[ungaro@jlab.org](mailto:ungaro@jlab.org)

[badge-ascii-sqlite]: https://github.com/gemc/clas12Tags/actions/workflows/ascii_sqlite_comparison.yml/badge.svg
[badge-test]: https://github.com/gemc/clas12Tags/actions/workflows/test.yml/badge.svg
[badge-deploy]: https://github.com/gemc/clas12Tags/actions/workflows/deploy.yml/badge.svg
[badge-codeql]: https://github.com/gemc/clas12Tags/actions/workflows/codeql.yml/badge.svg
[badge-gcards]: https://github.com/gemc/clas12Tags/actions/workflows/clas12_config_gcards.yml/badge.svg
[badge-detectors]: https://github.com/gemc/clas12Tags/actions/workflows/detectors.yml/badge.svg
[badge-tracking]: https://github.com/gemc/clas12Tags/actions/workflows/tracking_efficiency.yml/badge.svg
[badge-time-per-track]: https://github.com/gemc/clas12Tags/actions/workflows/time_per_track.yml/badge.svg
[badge-valgrind]: https://github.com/gemc/clas12Tags/actions/workflows/valgrind_profile.yml/badge.svg
[badge-dev-release]: https://github.com/gemc/clas12Tags/actions/workflows/dev_release.yml/badge.svg
[badge-binary]: https://github.com/gemc/clas12Tags/actions/workflows/binary_tarballs.yml/badge.svg
[badge-hipo]: https://github.com/gemc/clas12Tags/actions/workflows/hipo_reference.yml/badge.svg
[badge-pr-image]: https://github.com/gemc/clas12Tags/actions/workflows/pr-docker-image.yml/badge.svg

[workflow-ascii-sqlite]: https://github.com/gemc/clas12Tags/actions/workflows/ascii_sqlite_comparison.yml
[workflow-test]: https://github.com/gemc/clas12Tags/actions/workflows/test.yml
[workflow-deploy]: https://github.com/gemc/clas12Tags/actions/workflows/deploy.yml
[workflow-codeql]: https://github.com/gemc/clas12Tags/actions/workflows/codeql.yml
[workflow-gcards]: https://github.com/gemc/clas12Tags/actions/workflows/clas12_config_gcards.yml
[workflow-detectors]: https://github.com/gemc/clas12Tags/actions/workflows/detectors.yml
[workflow-tracking]: https://github.com/gemc/clas12Tags/actions/workflows/tracking_efficiency.yml
[workflow-time-per-track]: https://github.com/gemc/clas12Tags/actions/workflows/time_per_track.yml
[workflow-valgrind]: https://github.com/gemc/clas12Tags/actions/workflows/valgrind_profile.yml
[workflow-dev-release]: https://github.com/gemc/clas12Tags/actions/workflows/dev_release.yml
[workflow-binary]: https://github.com/gemc/clas12Tags/actions/workflows/binary_tarballs.yml
[workflow-hipo]: https://github.com/gemc/clas12Tags/actions/workflows/hipo_reference.yml
[workflow-pr-image]: https://github.com/gemc/clas12Tags/actions/workflows/pr-docker-image.yml

[g4install]: https://github.com/gemc/g4install
[gemc-documentation]: https://gemc.jlab.org/gemc/html/index.html
[simulation-forum]: https://clas12.discourse.group/c/simulation/9
[clas12-config]: https://github.com/JeffersonLab/clas12-config
[clas12-software-center]: https://clasweb.jlab.org/wiki/index.php/CLAS12_Software_Center#tab=Communications
[ccdb-viewer]: https://clasweb.jlab.org/cgi-bin/ccdb/objects
[gemc3-home]: https://gemc.github.io/home/
[clas12-systems]: https://github.com/gemc/clas12-systems
[roadmap]: https://github.com/orgs/gemc/projects/1/views/4
[simulation-portal]: https://gemc.jlab.org/web_interface/index.php
[nim-paper]: https://inspirehep.net/literature/1780020
[epj-paper]: https://doi.org/10.1051/epjconf/202429505005
[author-scholar]: https://scholar.google.com/citations?user=zkWYILYAAAAJ&hl=en
[author-github]: https://github.com/maureeungaro
[author-inspire]: https://inspirehep.net/authors/1322331
