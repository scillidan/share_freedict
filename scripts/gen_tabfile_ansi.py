# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
# Usage: uv run scripts/gen_tabfile_ansi.py <input_file> <output_file>

import re
import sys

TAGS = {
    "<small>": "\033[38;5;245m",
    "</small>": "\033[0m",
    '<span style="color:green;">': "\033[32m",
    "</span>": "\033[0m",
    "<br>": r"\n",
}

# <ol>/<li> carry inline styles; plain text uses the existing newlines instead
LIST_TAG = re.compile(r"</?(?:ol|li)(?:\s[^>]*)?>")


def convert_line(line: str) -> str:
    modified_line = LIST_TAG.sub("", line)
    for html_tag, ansi_code in TAGS.items():
        modified_line = modified_line.replace(html_tag, ansi_code)
    return modified_line


def convert(input_file, output_file):
    with (
        open(input_file, "r", encoding="utf-8", newline="") as infile,
        open(output_file, "w", encoding="utf-8", newline="\n") as outfile,
    ):
        outfile.writelines(convert_line(line) for line in infile)


def main():
    if len(sys.argv) != 3:
        print(f"Usage: uv run {sys.argv[0]} <input_file> <output_file>")
        sys.exit(1)

    convert(sys.argv[1], sys.argv[2])
    print(f"Conversion completed: {sys.argv[1]} to {sys.argv[2]}")


if __name__ == "__main__":
    main()
