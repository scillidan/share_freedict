# share_freedict

[![Release (eng-zho)](https://github.com/scillidan/share_freedict/actions/workflows/release-eng-zho.yml/badge.svg)](https://github.com/scillidan/share_freedict/actions/workflows/release-eng-zho.yml) [![Release (multi-eng)](https://github.com/scillidan/share_freedict/actions/workflows/release-multi-eng.yml/badge.svg)](https://github.com/scillidan/share_freedict/actions/workflows/release-multi-eng.yml) [![Check Pairs](https://github.com/scillidan/share_freedict/actions/workflows/check-pairs.yml/badge.svg)](https://github.com/scillidan/share_freedict/actions/workflows/check-pairs.yml)

Data is from [FreeDict](https://freedict.org/).

## Usage

Only `eng-zho` is released automatically. Need other pairs? Fork this repo, enable Actions, and run `Release (multi-eng)` yourself.

1. Download files from [Releases](https://github.com/scillidan/share_freedict/releases) (`eng-zho-YYYYMMDD`).
2. Use them in GoldenDict (StarDict format), sdcv.
3. See preview screenshot [here](asset/).

## Local build

Build dependencies: `uv`, `just`, Bash, `curl`, `git`, `zip` and `unzip` (`sha256sum` is used to write `SHA256SUMS`). Python build tools come from `requirements.txt`. And macOS is untested; `sha256sum` is usually provided by coreutils.

```sh
# Trust and install the mise-pinned check tools (hk, ruff, shfmt).
mise trust
mise install

# Sync latest upstream eng-zho into download/ (cached by version and TEI edition) and build default formats.
just gen

# Sync only; --pair selects another FreeDict language pair (always latest upstream, never a pinned version).
just sync --pair fra-eng

# Only produce and check Tabfiles in data/; syncs once and records whether the GitHub Release tag is new.
just gen --data

# Build from cached data/ and download/<pair>.version without network sync (syncs only if version cache is missing).
just gen --dist

# Repeat --format to build a subset; allowed values: stardict sdcv dictd yomichan aard2 (no "all").
just gen --dist --format stardict --format dictd

# Build another pair's latest upstream release (version is YYYYMMDD for date releases or X.Y.Z as published).
just gen --pair fra-eng

# Run static checks (hk) and FreeDict conversion/metadata sample checks.
just check

# Re-check a generated HTML Tabfile (allowed tags, tag balance, structure) after edits to gen_tabfile.py.
V=$(cat download/fra-eng.version); uv run --no-project scripts/gen_tabfile.py "download/freedict-fra-eng-$V.raw.txt" "data/freedict-fra-eng-$V.txt" && uv run --no-project scripts/check_tabfile.py "data/freedict-fra-eng-$V.txt"

# Check an ANSI Tabfile has no HTML tags and matches line-by-line conversion from its HTML Tabfile.
uv run --no-project scripts/gen_tabfile_ansi.py "data/freedict-fra-eng-$V.txt" "data/freedict-fra-eng-$V-ansi.txt" && uv run --no-project scripts/check_tabfile_ansi.py "data/freedict-fra-eng-$V-ansi.txt" "data/freedict-fra-eng-$V.txt"
```
