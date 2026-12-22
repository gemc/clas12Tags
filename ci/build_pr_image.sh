#!/usr/bin/env bash
# Runs inside one disposable Docker build stage, without publishing credentials.
set -eo pipefail

repository=$1
revision=$2
install_prefix=$3
fields_dir=$4
geant4_version=$5

export DOCKER_ENTRYPOINT_SOURCE_ONLY=1
. /usr/local/bin/docker-entrypoint.sh
module load "geant4/$geant4_version"

mkdir -p /work/source
cd /work/source
git init
git remote add origin "https://github.com/$repository.git"
git fetch --depth 1 origin "$revision"
git checkout --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$revision"
git lfs install --local
git lfs pull
git submodule update --init --recursive

# Each revision generates its own geometry. Only field maps and the Geant4 toolchain are shared.
./create_geometry.sh
meson setup source/build source --prefix="$install_prefix" --buildtype=release \
  -Duse-fields-location="$fields_dir"
meson compile -C source/build -j 2
meson install -C source/build
test -x "$install_prefix/bin/gemc"
test -d "$install_prefix/experiments/clas12"
test -d "$install_prefix/api"
cp clas12.sqlite "$install_prefix/"
ln -s "$fields_dir" "$install_prefix/fields"
meson test -C source/build --suite clas12 --no-rebuild --num-processes 1 --print-errorlogs
# Check the installed executable after removing the checkout, so build-tree dependencies cannot hide.
cd "$install_prefix"
rm -rf /work/source
"$install_prefix/bin/gemc" --version
