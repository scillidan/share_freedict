# share_freedict

[![Release (eng-zho)](https://github.com/scillidan/share_freedict/actions/workflows/release-eng-zho.yml/badge.svg)](https://github.com/scillidan/share_freedict/actions/workflows/release-eng-zho.yml) [![Release (multi-eng)](https://github.com/scillidan/share_freedict/actions/workflows/release-multi-eng.yml/badge.svg)](https://github.com/scillidan/share_freedict/actions/workflows/release-multi-eng.yml)

Data is from [FreeDict](https://freedict.org/).

## Usage

1. Download files from [Releases](https://github.com/scillidan/share_freedict/releases).
2. Use them in GoldenDict (StarDict).
3. See preview screenshot [here](asset/).

### Local build

Run `just setup`, then build from an upstream source or Tabfile with `just gen`. Output defaults to `dist/`; add `--format "stardict;sdcv"` for a smaller build. Run `just check` for the same lightweight gate used by Actions.

```sh
just gen eng-zho/eng-zho.tei --version 20261222 --name FreeDict-eng-zho \
  --prefix freedict-eng-zho-20261222 --read-format FreeDict
```

The multi-eng Action reuses this command for every language pair.
