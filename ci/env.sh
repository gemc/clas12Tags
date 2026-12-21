#!/usr/bin/env zsh

# enable git describe --tags, needed by meson
function enable_git_describe {
	is_shallow=$(git rev-parse --is-shallow-repository)
	if [ "$is_shallow" = "true" ]; then
		echo "Repository is_shallow: $is_shallow"
		echo " > Fetching all tags"
		git fetch --tags --unshallow
	fi
}

die_with_code()  {
	# Usage:
	#   some_command ... ; die_with_code /path/to/log
	#   some_command ... ; die_with_code /path/to/log "extra message"
	#   die_with_code /path/to/log "msg" 42   # explicit code override (optional)
	#
	# Behavior:
	#   - If last exit code is 0: return 0 (do nothing)
	#   - Otherwise: print error + code, print log (if readable), exit with code

	local log_file="${1:-}"
	local extra_msg="${2:-}"
	local code

	# Optional explicit code override as 3rd arg; otherwise take $?
	if [[ -n "${3:-}" ]]; then
		code="$3"
	else
		code="$?"
	fi

	# If success, do nothing
	((code == 0)) && return 0

	# Error header
	if [[ -n "$extra_msg" ]]; then
		print -u2 -- "ERROR: ${extra_msg} (exit code: ${code})"
	else
		print -u2 -- "ERROR: command failed (exit code: ${code})"
	fi

	# Dump log if provided
	if [[ -n "$log_file" ]]; then
		if [[ -r "$log_file" ]]; then
			print -u2 -- "----- BEGIN LOG: $log_file -----"
			cat -- "$log_file" >&2
			print -u2 -- "----- END LOG: $log_file -----"
		else
			print -u2 -- "NOTE: log file not readable: $log_file"
		fi
	fi

	exit "$code"
}

fail_with_log() {
	local message="$1"
	local log_file="$2"

	echo "$message"
	if [[ -f "$log_file" ]]; then
		cat "$log_file"
	else
		echo "Log file not found: $log_file"
	fi
	exit 1
}

show_gemc_installation() {
	echo "- Content of \$GEMC=$GEMC" | tee $gemc_install_show
	ls -lrt $GEMC | tee -a $gemc_install_show

	echo "- Content of \$GEMC/bin=$GEMC/bin" | tee -a $gemc_install_show
	ls -lrt $GEMC/bin | tee -a $gemc_install_show

	if [ -d $GEMC/lib ]; then
		echo "- Content of \$GEMC/lib=$GEMC/lib" | tee -a $gemc_install_show
		ls -lrt $GEMC/lib | tee -a $gemc_install_show
	fi

	# if on unix, use ldd, if on mac, use otool -L
	if [[ "$(uname)" == "Darwin" ]]; then
		otool -L $GEMC/bin/gemc | tee -a $gemc_install_show
	else
		ldd $GEMC/bin/gemc | tee -a $gemc_install_show
	fi
	echo
	echo "Introspection: Running GEMC" | tee -a $gemc_install_show
	echo $(gemc --version) | tee -a $gemc_install_show

	echo "  To check gemc installation:  cat $gemc_install_show"
}

# Run a command, retrying on failure. Appends output to $log_file. The number of
# attempts is GEMC_TEST_MAX_ATTEMPTS (default 3), so a command is re-run up to that
# many times until it succeeds. Mirrors ../src run_command_with_retry.
retry_command() {
	local label="$1"
	local log_file="$2"
	shift 2

	local max_attempts="${GEMC_TEST_MAX_ATTEMPTS:-3}"

	for (( attempt = 1; attempt <= max_attempts; attempt++ )); do
		echo " > Running ${label} (attempt ${attempt}/${max_attempts}):" "$@" | tee -a "$log_file"
		"$@" >> "$log_file" 2>&1
		local exit_code=$?
		if [ $exit_code -eq 0 ]; then return 0; fi
		if [ $attempt -eq $max_attempts ]; then return $exit_code; fi
		echo " > ${label} failed; retrying (attempt $((attempt + 1))/${max_attempts})" | tee -a "$log_file"
	done
}

DetectorDirNotExisting() {
	echo "System directory: $system not existing"
	exit 3
}

log_java_info() {
	echo
	echo
	echo "============= log_java_info ============"
	echo
	echo "Java path: $(command -v java)"
	java -version
	echo "JAVA_HOME=${JAVA_HOME:-<unset>}"
	echo "Groovy:"
	if command -v groovy >/dev/null 2>&1; then
		groovy -version
	else
		echo "groovy not found"
	fi
	echo
	echo "========================================"
	echo
	echo
}

# returns runs to test
runs_for_system() {
	rgm_runs="15016 15043 15108 15165 15178 15318 15356 15434 15458"
	rgm_runs+=" 15534 15566 15637 15643 15671 15732 15733 15734"
	rge_runs="20035 20041 20070 20074 20131 20177 20232 20269 20282 20331 20435 20494 20506 20507 20508 20520"
	rgl_runs="21000 21001 21002 21003"
	rgd_runs="18347 18372 18560 18660 18874 19061 18339 18369 18400"
	rgd_runs+=" 18440 18756 18796 18316 18399 19060 18305 18318 18419"
	rgd_runs+=" 18528 18644 18764 18851 19021"

	if [[ $system == "ec" || $system == "pcal" || $system == "ftof" ]]; then
		echo "11 3029"
	elif [[ $system == "dc" || $system == "alert" || $system == "band" ]]; then
		echo "11"
	elif [[ $system == "bst" ]]; then
		echo "11 20000"
	elif [[ $system == "htcc" || $system == "ctof" || $system == "cnd" || $system == "magnets" ]]; then
		echo "11 3029 4763"
	elif [[ $system == "micromegas" ]]; then
		echo "11 11620 15016 19200"
	elif [[ $system == "ltcc" ]]; then
		echo "11 3029 4763 6150 11323 15016"
	elif [[ $system == "rich" ]]; then
		echo "11 3029 16000"
	elif [[ $system == "ft" ]]; then
		echo "11 5874 6150 11620 16043 20000"
	elif [[ $system == "beamline" ]]; then
		echo "11 3029 5874 6150 11620 16000 16843 18304 20000 21000"
	elif [[ $system == "magnets" ]]; then
		echo "11 3029 4763"
	elif [[ $system == "targets" ]]; then
		echo "11 3029 4763 6150 6608 11093 19200 19300 $rgm_runs $rgd_runs $rge_runs $rgl_runs"
	fi
}

variations_for_run_and_system()  {
	if [[ $1 == "11" ]]; then
		echo "default"
	elif [[ $1 == "3029" ]]; then
		echo "rga_spring2018"
	elif [[ $1 == "4763" || $1 == "4760" ]]; then
		echo "rga_fall2018"
	elif [[ $1 == "5674" ]]; then
		echo "rgk_fall2018"
	elif [[ $1 == "5874" ]]; then
		echo "rgk_winter2018"
	elif [[ $1 == "6150" ]]; then
		echo "rgb_spring2019"
	elif [[ $1 == "6607" ]]; then
		echo "rga_spring2019"
	elif [[ $1 == "11014" ]]; then
		echo "rgb_fall2019"
	elif [[ $1 == "11323" ]]; then
		echo "rgb_spring2020"
	elif [[ $1 == "11620" ]]; then
		echo "rgf_spring2020"
	elif [[ $1 == "12321" ]]; then
		echo "rgf_summer2020"
	elif [[ $1 == "15016" || $1 == "15534" || $1 == "15628" ]]; then
		echo "rgm_fall2021_H"
	elif [[ $1 == "15043" || $1 == "15434" || $1 == "15566" ]]; then
		echo "rgm_fall2021_D"
	elif [[ $1 == "15108" || $1 == "15458" ]]; then
		echo "rgm_fall2021_He"
	elif [[ $1 == "15643" || $1 == "15733" ]]; then
		echo "rgm_fall2021_C_S"
	elif [[ $1 == "15766" || $1 == "15778" ]]; then
		echo "rgm_fall2021_C_L"
	elif [[ $1 == "15671" || $1 == "15734" || $1 == "15789" ]]; then
		echo "rgm_fall2021_Ar"
	elif [[ $1 == "15178" ]]; then
		echo "rgm_fall2021_Cx4"
	elif [[ $1 == "15356" || $1 == "15829" ]]; then
		echo "rgm_fall2021_Ca"
	elif [[ $1 == "15318" ]]; then
		echo "rgm_fall2021_Snx4"
	elif [[ $1 == "15804" ]]; then
		echo "rgm_fall2021_Sn_L"
	elif [[ $1 == "16000" ]]; then
		echo "rgc_summer2022"
	elif [[ $1 == "16843" ]]; then
		echo "rgc_fall2022"
	elif [[ $1 == "17471" ]]; then
		echo "rgc_spring2023"
	elif [[ $1 == "18304" ]]; then
		echo "rgd_fall2023"
	elif [[ $1 == "18347" || $1 == "18372" || $1 == "18560" ||
		$1 == "18660" || $1 == "18874" || $1 == "19061" ]]; then
		echo "rgd_fall2023_CuSn"
	elif [[ $1 == "18339" || $1 == "18369" || $1 == "18400" ||
		$1 == "18440" || $1 == "18440" || $1 == "18440" ]]; then
		echo "rgd_fall2023_CxC"
	elif [[ $1 == "18305" || $1 == "18318" || $1 == "18419" ||
		$1 == "18528" || $1 == "18644" || $1 == "18764" ||
		$1 == "18851" || $1 == "19021" ]]; then
		echo "rgd_fall2023_lD2"
	elif [[ $1 == "18316" || $1 == "18399" || $1 == "19060" ]]; then
		echo "rgd_fall2023_empty"
	elif [[ $1 == "19200" ]]; then
		echo "rgk_fall2023"
	elif [[ $1 == "19300" ]]; then
		echo "rgk_spring2024"
	elif [[ $1 == "20000" ]]; then
		echo "rge_spring2024"
	elif [[ $1 == "20070" ]]; then
		echo "rge_spring2024_Empty_C"
	elif [[ $1 == "20035" || $1 == "20507" ]]; then
		echo "rge_spring2024_Empty_Empty"
	elif [[ $1 == "20269" ]]; then
		echo "rge_spring2024_Empty_Pb"
	elif [[ $1 == "20435" ]]; then
		echo "rge_spring2024_LD2_Al"
	elif [[ $1 == "20021" || $1 == "20131" || $1 == "20508" ]]; then
		echo "rge_spring2024_LD2_C"
	elif [[ $1 == "20177" ]]; then
		echo "rge_spring2024_LD2_Cu"
	elif [[ $1 == "20041" || $1 == "20074" || $1 == "20232" ||
		$1 == "20282" || $1 == "20494" || $1 == "20520" ]]; then
		echo "rge_spring2024_LD2_Pb"
	elif [[ $1 == "20331" ]]; then
		echo "rge_spring2024_LD2_Sn"
	elif [[ $1 == "21000" ]]; then
		echo "rgl_spring2025"
	elif [[ $1 == "21001" ]]; then
		echo "rgl_spring2025_H2"
	elif [[ $1 == "21002" ]]; then
		echo "rgl_spring2025_D2"
	elif [[ $1 == "21003" ]]; then
		echo "rgl_spring2025_He"
	elif [[ $1 == "21003" ]]; then
		echo "rgl_spring2025"
	fi
}


# return a run number for the real run number supported, otherwise return 11
# currently supported:
# rgk 23/24
# rge: 20000
run_number_for_gcard() {
	local gcard_name=$1

	case $gcard_name in
		rgk_winter2023*)
			echo 19200
			;;
		rgk_spring2024*)
			echo 19300
			;;
		rge_spring2024*)
			echo 20000
			;;
		rgd_fall2023_liq_sol-up*)
			# Reproduce the OSG SQLite run while retaining 18305 for the other RGD cards.
			echo 18339
			;;
		rgd_fall2023*)
			echo 18305
			;;
		*)
			echo 11
			;;
	esac
}

check_sqlite_geometry() {
	local system runs native_targets
	local -a expected
	# The comparison matrix lists selected snapshots. Also check every transition present in the DB.
	for system in alert band beamline bst cnd dc ec ftof htcc ltcc magnets micromegas pcal rich; do
		runs=$(runs_for_system)
		expected+=(--expect "$system" ${=runs})
	done
	# Require a baseline even for systems with no matching TEXT comparison schedule.
	for system in ft mucal murt target beamline_cad ctof_cad dc_cad htcc_cad ltcc_cad magnets_cad \
		rich_cad target_cad; do
		expected+=(--expect "$system" 11)
	done
	# These target variations have no CAD, as defined in geometry_source/targets/targets.pl.
	native_targets=$(perl -I"$repo_root/geometry_source" -Mclas12_configuration_string -e '
		print join " ", map { clas12_runs_for_variations($_) }
			qw(rgc_summer2022 rgc_fall2022 rgc_spring2023 rgl_spring2025_H2 rgl_spring2025_D2 rgl_spring2025_He)
	') || return 1
	python3 "$repo_root/ci/check_sqlite_geometry.py" "$1" "${expected[@]}" \
		--run "$(run_number_for_gcard rgd_fall2023_liq_sol-up.gcard)" --native-targets ${=native_targets}
}

# Used only when the latest Coatjava release cannot be retrieved. CI may override this tag.
export COATJAVA_FALLBACK_TAG=${COATJAVA_FALLBACK_TAG:-14.2.4}

# show environment
# export

repo_root=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
if [[ -z "${AUTOBUILD}" ]]; then
	echo "\nNot in container"
	log_dir=${log_dir:-$repo_root/logs}
	default_gemc=$repo_root/install
	default_artifact_dir=$repo_root/_artifacts
else

	echo "\nIn docker container"
	if [[ -n "${GITHUB_WORKFLOW}" ]]; then
		echo "GITHUB_WORKFLOW: ${GITHUB_WORKFLOW}"
	fi
	echo

	# recent versions of Git refuse to touch a repository whose on-disk owner
	# doesn’t match the UID that is running the command
	# mark the workspace (and any nested path) as safe
	echo "Marking workspace as safe for Git"
	git config --global --add safe.directory '*'
	enable_git_describe
	log_dir=${log_dir:-/root/clas12Tags/logs}
	default_gemc=$SIM_HOME/clas12Tags/dev
	default_artifact_dir=/cvmfs/jlab.opensciencegrid.org/geant4
fi

mkdir -p $log_dir
setup_log=$log_dir/setup.log
compile_log=$log_dir/build.log
install_log=$log_dir/install.log
gemc_install_show=$log_dir/show_install.log
test_log=$log_dir/test.log
geo_log=$log_dir/geo.log
touch $setup_log $compile_log $install_log $gemc_install_show $test_log $geo_log

export GEMC=${GEMC:-$default_gemc}
export PYTHONPATH=${PYTHONPATH:-}:$GEMC/api
export PKG_CONFIG_PATH=${PKG_CONFIG_PATH:-}:$GEMC/lib/pkgconfig
export PATH=${PATH}:$GEMC/bin
export LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-}:$GEMC/lib
export ARTIFACT_DIR=${ARTIFACT_DIR:-$default_artifact_dir}

echo "GEMC=$GEMC"
echo "ARTIFACT_DIR=$ARTIFACT_DIR"

# detect cores and cap at 16
cores=$(getconf _NPROCESSORS_ONLN 2>/dev/null || nproc)
jobs=$((cores < 16 ? cores : 16))

echo
