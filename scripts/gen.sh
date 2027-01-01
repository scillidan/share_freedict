#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT"

pyglossary() {
	if [[ "${OS:-}" == Windows_NT ]]; then
		uv venv --allow-existing "$ROOT/.venv"
		uv pip install --python "$ROOT/.venv" -r "$ROOT/requirements.txt"
		"$ROOT/.venv/Scripts/pyglossary.exe" --ui=cmd "$@"
	else
		uv run --no-project --with-requirements "$ROOT/requirements.txt" pyglossary --ui=cmd "$@"
	fi
}

zip_stardict() {
	local stem=$1 zip_name=$2
	local files=("$stem.ifo" "$stem.idx")
	local file
	for file in "${files[@]}"; do
		[[ -f "$file" ]] || {
			echo "packaging stardict: missing $file" >&2
			return 1
		}
	done
	if [[ -f "$stem.dict.dz" ]]; then
		files+=("$stem.dict.dz")
	elif [[ -f "$stem.dict" ]]; then
		files+=("$stem.dict")
	else
		echo "packaging stardict: missing $stem.dict or $stem.dict.dz" >&2
		return 1
	fi
	[[ ! -f "$stem.syn" ]] || files+=("$stem.syn")
	rm -f "$zip_name"
	zip -q -j "$zip_name" "${files[@]}"
}

zip_dictd() {
	local stem=$1 zip_name=$2
	[[ -f "$stem.index" ]] || {
		echo "packaging dictd: missing $stem.index" >&2
		return 1
	}
	[[ -f "$stem.dict.dz" ]] || {
		echo "packaging dictd: missing $stem.dict.dz" >&2
		return 1
	}
	rm -f "$zip_name"
	zip -q -j "$zip_name" "$stem.index" "$stem.dict.dz"
}

main() {
	local pair=eng-zho mode=all
	local formats=()

	while (($#)); do
		case "$1" in
		--data)
			[[ "$mode" == all ]] || {
				echo "choose only one of --data/--dist" >&2
				exit 2
			}
			mode=data
			shift
			;;
		--dist)
			[[ "$mode" == all ]] || {
				echo "choose only one of --data/--dist" >&2
				exit 2
			}
			mode=dist
			shift
			;;
		--pair)
			(($# >= 2)) || {
				echo "--pair requires a value" >&2
				exit 2
			}
			pair=$2
			shift 2
			;;
		--format)
			(($# >= 2)) || {
				echo "--format requires a value" >&2
				exit 2
			}
			case "$2" in
			stardict | sdcv | dictd | yomichan | aard2) formats+=("$2") ;;
			*)
				echo "unsupported format: $2" >&2
				exit 2
				;;
			esac
			shift 2
			;;
		-h | --help)
			echo "Usage: just gen [--data | --dist] [--pair PAIR] [--format FORMAT]..."
			exit 0
			;;
		*)
			echo "unknown argument: $1" >&2
			exit 2
			;;
		esac
	done
	[[ "$pair" =~ ^[a-z]{3}-[a-z]{3}$ ]] || {
		echo "invalid FreeDict pair: $pair" >&2
		exit 2
	}

	is_windows=false
	[[ "${OS:-}" == Windows_NT ]] && is_windows=true

	has_format() {
		local requested=$1 f
		for f in "${formats[@]}"; do
			[[ "$f" == "$requested" ]] && return 0
		done
		return 1
	}

	if ((${#formats[@]} == 0)); then
		formats=(stardict sdcv dictd yomichan)
		[[ "$is_windows" == true ]] || formats+=(aard2)
	fi
	if [[ "$is_windows" == true ]] && has_format aard2; then
		echo "aard2 is not supported on Windows (requires PyICU); omit --format aard2" >&2
		exit 2
	fi

	if [[ "$mode" != dist ]]; then
		bash scripts/sync.sh --pair "$pair" >&2
	elif [[ ! -s "download/$pair.version" ]]; then
		bash scripts/sync.sh --pair "$pair" >&2
	fi
	version=$(cat "download/$pair.version")
	[[ "$version" =~ ^[0-9]{8}$ || "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || {
		echo "invalid cached FreeDict version: $version" >&2
		exit 1
	}

	bookname="FreeDict-$pair"
	prefix="freedict-$pair-$version"
	html="data/$prefix.txt"
	ansi="data/$prefix-ansi.txt"
	raw="download/$prefix.raw.txt"
	source_dir="download/freedict-$pair-$version"
	mkdir -p data dist

	if [[ "$mode" != dist ]]; then
		[[ -d "$source_dir" ]] || {
			echo "missing verified source directory: $source_dir" >&2
			exit 1
		}
		source=$(find "$source_dir" -type f -name '*.tei' -print -quit 2>/dev/null)
		[[ -n "$source" ]] || {
			echo "no TEI source found in $source_dir" >&2
			exit 1
		}
		pyglossary "$source" "$raw" \
			--read-format=FreeDict --write-format=Tabfile --name="$bookname" \
			2>&1 | tee "download/$prefix.tei-to-tabfile.log"
		uv run --no-project scripts/gen_tabfile.py "$raw" "$html"
		uv run --no-project scripts/check_tabfile.py "$html"
	fi

	if [[ "$mode" == data ]]; then
		exit 0
	fi

	[[ -s "$html" ]] || {
		echo "missing $html; run just gen --data first" >&2
		exit 1
	}
	uv run --no-project scripts/check_tabfile.py "$html"
	if has_format sdcv || has_format dictd; then
		uv run --no-project scripts/gen_tabfile_ansi.py "$html" "$ansi"
		uv run --no-project scripts/check_tabfile_ansi.py "$ansi" "$html"
	fi

	tmp=$(mktemp -d "$ROOT/dist/.build.XXXXXX")
	trap 'rm -rf "$tmp"' EXIT
	artifacts=()
	if has_format stardict; then
		stem="$tmp/$prefix-stardict"
		pyglossary "$html" "$stem" --read-format=Tabfile --write-format=Stardict --name="$bookname"
		uv run --no-project scripts/normalize_stardict.py "$stem.ifo" "$bookname"
		uv run --no-project scripts/gen_patch.py "$stem.ifo" "$version"
		zip_stardict "$stem" "dist/$prefix-stardict.zip"
		artifacts+=("$prefix-stardict.zip")
	fi
	if has_format sdcv; then
		stem="$tmp/$prefix-sdcv"
		pyglossary "$ansi" "$stem" --read-format=Tabfile --write-format=Stardict --name="$bookname"
		uv run --no-project scripts/normalize_stardict.py "$stem.ifo" "$bookname"
		uv run --no-project scripts/gen_patch.py "$stem.ifo" "$version"
		zip_stardict "$stem" "dist/$prefix-sdcv.zip"
		artifacts+=("$prefix-sdcv.zip")
	fi
	if has_format dictd; then
		stem="$tmp/$prefix-dictd"
		pyglossary "$ansi" "$stem" --read-format=Tabfile --write-format=DictOrg --write-options=dictzip=true --name="$bookname"
		zip_dictd "$stem" "dist/$prefix-dictd.zip"
		artifacts+=("$prefix-dictd.zip")
	fi
	if has_format yomichan; then
		rm -f "dist/$prefix-yomichan.zip"
		pyglossary "$html" "dist/$prefix-yomichan.zip" --read-format=Tabfile --write-format=Yomichan --name="$bookname"
		artifacts+=("$prefix-yomichan.zip")
	fi
	if has_format aard2; then
		rm -f "dist/$prefix-aard2.slob"
		pyglossary "$html" "dist/$prefix-aard2.slob" --read-format=Tabfile --write-format=Aard2Slob --name="$bookname"
		artifacts+=("$prefix-aard2.slob")
	fi

	(
		cd dist
		sha256sum "${artifacts[@]}" >SHA256SUMS
	)
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
	main "$@"
fi
