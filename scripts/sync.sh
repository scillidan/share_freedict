#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DOWNLOAD="$ROOT/download"
mkdir -p "$DOWNLOAD"
cd "$ROOT"

pair=eng-zho
while (($#)); do
	case "$1" in
	--pair)
		(($# >= 2)) || {
			echo "--pair requires a value" >&2
			exit 2
		}
		pair=$2
		shift 2
		;;
	-h | --help)
		echo "Usage: just sync [--pair PAIR]"
		exit 0
		;;
	*)
		echo "unknown argument: $1 (sync only accepts --pair; it does not accept a version)" >&2
		exit 2
		;;
	esac
done
[[ "$pair" =~ ^[a-z]{3}-[a-z]{3}$ ]] || {
	echo "invalid FreeDict pair: $pair" >&2
	exit 2
}

PY=python3
command -v "$PY" >/dev/null 2>&1 || PY=python

base_url="https://download.freedict.org/dictionaries/$pair/"
page="$DOWNLOAD/$pair.html"
page_tmp="$DOWNLOAD/.$pair.html.$$.tmp"

curl -fsSL --retry 3 -A 'GitHub-Actions-CI' "$base_url" -o "$page_tmp"
mv -f "$page_tmp" "$page"

versions=$(grep -oP 'href="(\d{4}\.\d{2}\.\d{2}/)"' "$page" | grep -oP '\d{4}\.\d{2}\.\d{2}' | sort -V || true)
versions=${versions:-$(grep -oP 'href="(\d+\.\d+\.\d+/)"' "$page" | grep -oP '\d+\.\d+\.\d+' | sort -V || true)}
versions=${versions:-$(grep -oP "freedict-$pair-\d+\.\d+\.\d+" "$page" | grep -oP '\d+\.\d+\.\d+' | sort -V || true)}
upstream_version=$(printf '%s\n' "$versions" | tail -n 1)
[[ "$upstream_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || {
	echo "invalid or undetected FreeDict version for $pair: $upstream_version" >&2
	exit 1
}
if [[ "$upstream_version" =~ ^[0-9]{4}\.[0-9]{2}\.[0-9]{2}$ ]]; then
	version=${upstream_version//./}
else
	version=$upstream_version
fi

archive_name="freedict-$pair-$upstream_version.src.tar.xz"
archive="$DOWNLOAD/$archive_name"
source_dir="$DOWNLOAD/freedict-$pair-$version"
archive_tmp="$DOWNLOAD/.download.$$.src.tar.xz"
extract_tmp="$DOWNLOAD/.extract-$pair.$$.tmp"
api_tmp="$DOWNLOAD/.release-$pair.$$.json"
trap 'rm -f "$page_tmp" "$archive_tmp" "$api_tmp"; rm -rf "$extract_tmp"' EXIT

tei_edition() {
	"$PY" - "$1" <<'PYEOF'
import re, sys
with open(sys.argv[1], encoding="utf-8-sig", errors="replace") as f:
    head = f.read(65536)
m = re.search(r"<editionStmt>.*?<edition>([^<]*)</edition>", head, re.S)
print(m.group(1).strip() if m else "")
PYEOF
}

check_source_version() {
	local dir=$1 tei edition
	[[ -d "$dir" ]] || return 1
	tei=$(find "$dir" -type f -name '*.tei' -print -quit 2>/dev/null)
	[[ -n "$tei" && -f "$tei" ]] || {
		echo "FreeDict source has no TEI file: ${dir#"$ROOT"/}" >&2
		return 1
	}
	edition=$(tei_edition "$tei")
	[[ -n "$edition" && "$edition" == "$upstream_version" ]] || {
		echo "version mismatch in ${tei#"$ROOT"/}: expected $upstream_version, got '${edition:-<none>}'" >&2
		return 1
	}
}

if check_source_version "$source_dir"; then
	echo "already extracted and verified: ${source_dir#"$ROOT"/}" >&2
else
	downloaded=false
	for url in "${base_url}${upstream_version}/$archive_name" "${base_url}$archive_name"; do
		echo "trying $url" >&2
		if curl -fL --retry 3 -A 'GitHub-Actions-CI' "$url" -o "$archive_tmp"; then
			downloaded=true
			break
		fi
		rm -f "$archive_tmp"
	done
	[[ "$downloaded" == true ]] || {
		echo "failed to download $pair $upstream_version" >&2
		exit 1
	}

	rm -rf "$extract_tmp"
	mkdir -p "$extract_tmp"
	7z x "$archive_tmp" -o"$extract_tmp" -y >/dev/null || {
		echo "failed to extract xz archive for $pair $upstream_version" >&2
		exit 1
	}
	inner_tar=$(find "$extract_tmp" -maxdepth 2 -type f -name '*.tar' -print -quit)
	[[ -n "$inner_tar" ]] || {
		echo "archive contains no .tar member: $archive_name" >&2
		exit 1
	}
	7z x "$inner_tar" -o"$extract_tmp" -y >/dev/null || {
		echo "failed to extract inner tar for $pair $upstream_version" >&2
		exit 1
	}

	tei=$(find "$extract_tmp" -type f -name '*.tei' -print -quit)
	[[ -n "$tei" ]] || {
		echo "extracted archive has no TEI file for $pair" >&2
		exit 1
	}
	edition=$(tei_edition "$tei")
	[[ "$edition" == "$upstream_version" ]] || {
		echo "downloaded TEI version mismatch for $pair: expected $upstream_version, got '${edition:-<none>}'" >&2
		exit 1
	}

	extracted_root=""
	for candidate in "$extract_tmp"/*/; do
		[[ -d "$candidate" ]] || continue
		if [[ -n $(find "$candidate" -name '*.tei' -type f -print -quit) ]]; then
			extracted_root=${candidate%/}
			break
		fi
	done
	[[ -n "$extracted_root" ]] || extracted_root=$(dirname "$tei")

	check_source_version "$extracted_root"
	rm -rf "$source_dir"
	mv "$extracted_root" "$source_dir"
	mv -f "$archive_tmp" "$archive"
fi

repo=${GITHUB_REPOSITORY:-}
if [[ -z "$repo" ]]; then
	remote=$(git -C "$ROOT" remote get-url origin 2>/dev/null || true)
	repo=$(printf '%s\n' "$remote" | sed -E 's#.*github\.com[:/]##; s#\.git$##')
fi
tag="$pair-$version"
new_release=true
if [[ -z "$repo" ]]; then
	echo "cannot determine GitHub repository for Release check" >&2
	exit 1
fi
api=(curl -sS -L --retry 3 -H 'Accept: application/vnd.github+json')
if [[ -n "${GH_TOKEN:-}" ]]; then
	api+=(-H "Authorization: Bearer $GH_TOKEN")
fi
if ! http_code=$("${api[@]}" -o "$api_tmp" -w '%{http_code}' "https://api.github.com/repos/$repo/releases/tags/$tag"); then
	echo "GitHub Release query failed (network/timeout error)" >&2
	exit 1
fi
if [[ "$http_code" == "404" ]]; then
	echo "No GitHub Release tag $tag exists yet; a first release is allowed." >&2
elif [[ "$http_code" == "200" ]]; then
	latest=$("$PY" - "$api_tmp" <<'PYEOF' 2>/dev/null || true
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    data = json.load(f)
tag = data.get("tag_name") if isinstance(data, dict) else None
print(tag if isinstance(tag, str) and tag else "")
PYEOF
	)
	[[ -n "$latest" && "$latest" == "$tag" ]] || {
		echo "invalid or mismatched GitHub Release JSON for tag $tag (HTTP 200)" >&2
		exit 1
	}
	new_release=false
	echo "GitHub Release tag $tag already exists; skipping release." >&2
else
	echo "GitHub Release query failed with HTTP $http_code" >&2
	exit 1
fi

version_tmp="$DOWNLOAD/.$pair.version.$$.tmp"
printf '%s\n' "$version" >"$version_tmp"
mv -f "$version_tmp" "$DOWNLOAD/$pair.version"
release_tmp="$DOWNLOAD/.$pair.new-release.$$.tmp"
printf '%s\n' "$new_release" >"$release_tmp"
mv -f "$release_tmp" "$DOWNLOAD/$pair.new-release"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
	{
		printf 'pair=%s\n' "$pair"
		printf 'version=%s\n' "$version"
		printf 'upstream_version=%s\n' "$upstream_version"
		printf 'new_release=%s\n' "$new_release"
	} >>"$GITHUB_OUTPUT"
fi
printf '%s\n' "$version"
