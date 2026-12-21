#!/usr/bin/env zsh

# Purpose: runs gemc using all the gcards in clas12-config dev branch

# Container run:
# docker run -it --rm --platform linux/amd64 jeffersonlab/gemc:dev-fedora36 sh
# git clone http://github.com/gemc/clas12Tags /root/clas12Tags && cd /root/clas12Tags
# ./ci/gcard_run_test.sh

source ci/env.sh

Help() {
	# Display Help
	echo
	echo "Syntax: gcard_run_test.sh [-h|g]"
	echo
	echo "Options:"
	echo
	echo "-h: Print this Help."
	echo "-g: gcard to be used"
	echo
}

if [ $# -eq 0 ]; then
	Help
	exit 1
fi

while getopts ":hg:" option; do
	case $option in
		h)
			Help
			exit
			;;
		g)
			gcard="clas12-config/gemc/dev/$OPTARG"
			;;
		\?) # Invalid option
			echo "Error: Invalid option"
			exit 1
			;;
	esac
done

ExperimentNotExisting() {
	gcard=$1
	echo "Gcard: $gcard not existing"
	Help
	exit 3
}


[[ -d clas12-config ]] && echo clas12-config exist || git clone -b dev https://github.com/JeffersonLab/clas12-config
echo " > Gcard: $gcard\n"

if [[ ! -f "$gcard" ]]; then
	ExperimentNotExisting $gcard
fi

echo "Gcard:"
cat $gcard
run_number=$(run_number_for_gcard "$(basename "$gcard")")

# Validate the exact systems selected by this gcard before starting Geant4.
if grep -q 'SQLITE' "$gcard"; then
	python3 ci/check_sqlite_geometry.py "$repo_root/clas12.sqlite" --gcard "$gcard" --run "$run_number" || exit 1
fi

gemc_exe=$GEMC/bin/gemc
echo "GEMC: "$GEMC
echo "Executable is $gemc_exe :"
echo
ls -l $gemc_exe
echo
echo "gemc: " $(which gemc)

nevents=500
gemc_command=(
	"$gemc_exe" -BEAM_P="e-, 4*GeV, 60*deg, 25*deg" -SPREAD_P="0*GeV, 40*deg, 180*deg"
	-USE_GUI=0 -N="$nevents" -PRINT_EVENT=10 -RUNNO="$run_number"
	-G4P_VERBOSITY="${GEMC_GCARD_VERBOSITY:-1}" "$gcard"
)
gemc_runner=()
if [[ "$OSTYPE" == linux* ]]; then
	# Bound stuck geometry construction and allow time for termination before forcing a kill.
	gemc_runner=(timeout --kill-after=30s "${GEMC_GCARD_TIMEOUT:-30m}")
fi
mkdir -p "$log_dir"
gcard_log="$log_dir/$(basename "$gcard" .gcard).log"
echo "Running: ${gemc_runner[*]} ${gemc_command[*]}"
echo "Gcard log: $gcard_log"
"${gemc_runner[@]}" "${gemc_command[@]}" 2>&1 | tee "$gcard_log"
exitCode=${pipestatus[1]}

if [[ $exitCode == 124 || $exitCode == 137 ]]; then
	echo "GEMC exceeded its runtime limit or was killed; inspect the last construction messages in $gcard_log."
fi

if [[ $exitCode != 0 ]]; then
	echo exiting with gemc exitCode: $exitCode
	exit $exitCode
fi

echo "Done - Success!"
