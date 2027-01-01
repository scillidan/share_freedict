# share_freedict

[![Release (eng-zho)](https://github.com/scillidan/share_freedict/actions/workflows/release-eng-zho.yml/badge.svg)](https://github.com/scillidan/share_freedict/actions/workflows/release-eng-zho.yml) [![Release (multi-eng)](https://github.com/scillidan/share_freedict/actions/workflows/release-multi-eng.yml/badge.svg)](https://github.com/scillidan/share_freedict/actions/workflows/release-multi-eng.yml)

Data is from [FreeDict](https://freedict.org/).

## Usage

1. Download files from [Releases](https://github.com/scillidan/share_freedict/releases) (`eng-zho-YYYYMMDD` or combined `multi-eng-YYYYMMDD`).
2. Use them in GoldenDict (StarDict format), sdcv.
3. See preview screenshot [here](asset/).

### Local build

Build dependencies: `uv`, `just`, Bash, `curl`, `git`, `zip` and `unzip` (`sha256sum` is used to write `SHA256SUMS`). Python build tools come from `requirements.txt`. And macOS is untested; `sha256sum` is usually provided by coreutils.

```sh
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
```
