# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Normalize generated FreeDict StarDict metadata in place."""

import argparse
import html
import re
from pathlib import Path


def clean_description(text: str) -> str:
    text = re.sub(r"\x1b\[[0-9;]*m", "", text)
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"</?[a-zA-Z][^>]*>", "", text)
    return " ".join(html.unescape(text).split())


def normalize_ifo(ifo: Path, bookname: str) -> None:
    text = ifo.read_text(encoding="utf-8")
    text = re.sub(r"(?m)^bookname=.*$", f"bookname={bookname}", text)
    head, marker, description = text.rpartition("description=")
    if marker:
        text = f"{head}{marker}{clean_description(description)}"
    ifo.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ifo", type=Path)
    parser.add_argument("bookname")
    args = parser.parse_args()
    normalize_ifo(args.ifo, args.bookname)


if __name__ == "__main__":
    main()
