# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Set FreeDict StarDict description with bookname, internal version and metadata."""

import argparse
import re
from pathlib import Path

from normalize_stardict import clean_description

VERSION_RE = re.compile(r"[0-9]{8}|[0-9]+\.[0-9]+\.[0-9]+")


def patch_ifo(ifo: Path, version: str) -> None:
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"invalid FreeDict internal version: {version!r}")
    text = ifo.read_text(encoding="utf-8")
    bookname = ""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("bookname="):
            bookname = line.split("=", 1)[1].strip()
    if not bookname:
        raise ValueError(f"missing bookname= in {ifo}")

    body = ""
    for index, line in enumerate(lines):
        if line.startswith("description="):
            value = clean_description(line.split("=", 1)[1])
            prefix = f"{bookname} {version}"
            body = re.sub(r"^" + re.escape(bookname) + r"\s+\S+\s+\|\s+", "", value)
            lines[index] = (
                f"description={prefix} | {body}" if body else f"description={prefix}"
            )
            break
    else:
        lines.append(f"description={bookname} {version}")
    ifo.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ifo", type=Path)
    parser.add_argument("version")
    args = parser.parse_args()
    try:
        patch_ifo(args.ifo, args.version)
    except (OSError, UnicodeError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
