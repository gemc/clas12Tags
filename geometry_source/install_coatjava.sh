#!/bin/zsh

# print help if -h is given
if [[ $1 == "-h" ]]; then
	echo "Usage: install_coatjava.sh [-d] [-t tag]"
	echo "  -d: use coatjava development version (github main)"
	echo "  -t tag: use coatjava tag version"
	echo "  -g github_url: use a custom github url"
	echo "  -l use latest tag"
	exit 0
fi


log_file="$PWD/build_coatjava.log"
ci_dir="${0:A:h:h}/ci"
echo START_INSTALL_COATJAVA $(date)

rm -f -- coat*jar(N) jcsg*jar(N) vecmath*jar(N)

# development. Set to no to use coatjava distribution instead
USEDEVEL="no"
githubRepo="https://github.com/JeffersonLab/coatjava"

REPO="JeffersonLab/coatjava"

# if the -g option is given, set the github url accordingly
# if the -t option is given, set the coatjava tag accordingly
if [[ $1 == "-g" ]]; then
	githubRepo=$2
	USEDEVEL="yes"
	echo "Requested Coatjava Repository: $githubRepo"
elif [[ $1 == "-t" ]]; then
	COATJAVA_TAG=$2
	USEDEVEL="no"
	tag_gz="$githubRepo/archive/refs/tags/$COATJAVA_TAG"".tar.gz"
	echo "Requested Coatjava Tag: $COATJAVA_TAG"
elif [[ $1 == "-l" || $# -eq 0 ]]; then
	echo "Fetching latest release from $REPO..."
	# HTTP 403 is not retried by --retry alone. Keep five attempts, with longer delays
	# and a bounded retry window; curl also honors the server's Retry-After header.
	curl_options=(--fail --silent --show-error --retry 4 --retry-all-errors --retry-delay 30
		--retry-max-time 300 --connect-timeout 15 --max-time 60)
	if [[ -n "${GH_TOKEN:-${GITHUB_TOKEN:-}}" ]]; then
		curl_options+=(--header "Authorization: Bearer ${GH_TOKEN:-$GITHUB_TOKEN}")
	fi
	release_dir=$(mktemp -d) || exit 1
	LATEST_RELEASE=
	# A file lets curl discard partial responses before retrying instead of appending JSON.
	if curl "${curl_options[@]}" --output "$release_dir/release.json" \
		--dump-header "$release_dir/headers" "https://api.github.com/repos/$REPO/releases/latest"; then
		if ! LATEST_RELEASE=$(python3 -c \
			'import json, sys; print(json.load(open(sys.argv[1])).get("tag_name") or "")' \
			"$release_dir/release.json"); then
			LATEST_RELEASE=
		fi
	else
		echo "Warning: fetching the latest Coatjava release failed. HTTP and rate-limit headers:" >&2
		grep -iE '^(HTTP/|x-ratelimit-(limit|remaining|reset):|retry-after:)' \
			"$release_dir/headers" >&2
	fi
	rm -rf -- "$release_dir"
	if [[ -z "$LATEST_RELEASE" ]]; then
		COATJAVA_TAG=${COATJAVA_FALLBACK_TAG:-}
		if [[ -z "$COATJAVA_TAG" ]]; then
			echo "Error: no release tag returned by $REPO and COATJAVA_FALLBACK_TAG is not set." >&2
			exit 1
		fi
		echo "Warning: using configured Coatjava fallback tag: $COATJAVA_TAG" >&2
	else
		COATJAVA_TAG=$LATEST_RELEASE
		echo "Requested Latest Coatjava Release: $LATEST_RELEASE"
	fi
	USEDEVEL="no"
	tag_gz="$githubRepo/archive/refs/tags/$COATJAVA_TAG"".tar.gz"
fi


install_dir=coatjava
src_dir=coatjava_src

rm -rf $install_dir $src_dir

if [[ $USEDEVEL == "yes" ]]; then
	echo
	echo "Cloning $githubRepo and building coatjava"
	echo
	git clone $githubRepo $src_dir || exit 1
else
	git clone -b $COATJAVA_TAG --depth 1 $githubRepo $src_dir || exit 1
fi

# recent versions of Git refuse to touch a repository whose on-disk owner
# doesn’t match the UID that is running the command
# mark the workspace (and any nested path) as safe
echo "Marking workspace as safe for Git"
git config --global --add safe.directory '*'

cd $src_dir || exit 1
maven_options=(--batch-mode --no-snapshot-updates -T1)
echo "Running coatjava build with options: --lfs --no-progress $maven_options" | tee -a "$log_file"
setopt PIPE_FAIL
./build-coatjava.sh --lfs --no-progress "${maven_options[@]}" 2>&1 | tee -a "$log_file"
if [[ $? -ne 0 ]]; then
	echo "Error: coatjava build failed. Log:"
	cat "$log_file"
	# Keep the cause visible in BuildKit's short failure summary.
	grep -m 1 -A 3 -F '[ERROR]' "$log_file" >&2
	exit 1
fi
cp coatjava/lib/clas/* .. || exit 1
cp -r coatjava ../$install_dir || exit 1
echo END_INSTALL_COATJAVA $(date) >> "$log_file"
