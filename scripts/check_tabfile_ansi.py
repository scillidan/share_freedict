# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Validate FreeDict ANSI Tabfile and its exact conversion from HTML."""

import argparse
import re
from pathlib import Path

from check_tabfile import (
    Issue,
    base_issues,
    format_issues,
    read_lf,
    split_raw_lines,
)
from gen_tabfile_ansi import convert_line

SGR = re.compile(r"\x1b\[[0-?]*[ -/]*m")
CONVERTED_TAGS = (
    "<small>",
    "</small>",
    '<span style="color:green;">',
    "<br>",
)


def find_issues(text: str) -> list[Issue]:
    issues = list(base_issues(text, allow_ansi=True))
    for number, line in enumerate(split_raw_lines(text), 1):
        for tag in CONVERTED_TAGS:
            if tag in line:
                issues.append(
                    Issue(
                        number, "unconverted-tag", f"unconverted {tag} in ANSI Tabfile"
                    )
                )
                break
        if re.search(r"</?(?:ol|li)(?:\s|>)", line):
            issues.append(
                Issue(number, "list-tag", "unstripped <ol>/<li> tag in ANSI Tabfile")
            )
        stripped = SGR.sub("", line)
        pos = stripped.find("\x1b")
        if pos != -1:
            issues.append(
                Issue(
                    number,
                    "ansi-escape",
                    f"malformed or non-SGR ANSI escape in {stripped[max(0, pos - 10) : pos + 20]!r}",
                )
            )
    return sorted(issues, key=lambda issue: issue.line)


def check_ansi(text: str) -> None:
    issues = find_issues(text)
    if issues:
        raise ValueError(format_issues(issues))


def compare_html(html_text: str, ansi_text: str) -> list[Issue]:
    issues = []
    html_lines = split_raw_lines(html_text)
    ansi_lines = split_raw_lines(ansi_text)
    if len(html_lines) != len(ansi_lines):
        issues.append(
            Issue(
                min(len(html_lines), len(ansi_lines)) + 1,
                "line-count",
                f"HTML has {len(html_lines)} lines, ANSI has {len(ansi_lines)}",
            )
        )
    for number, (html_line, ansi_line) in enumerate(zip(html_lines, ansi_lines), 1):
        expected = convert_line(html_line)
        if expected != ansi_line:
            issues.append(
                Issue(number, "conversion", "ANSI line does not match HTML conversion")
            )
    if html_text.endswith("\n") != ansi_text.endswith("\n"):
        issues.append(
            Issue(
                max(1, len(html_lines)),
                "eof-newline",
                "HTML and ANSI differ in trailing newline at EOF",
            )
        )
    return issues


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tabfile", type=Path)
    parser.add_argument("html_tabfile", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        text = read_lf(args.tabfile)
        issues = find_issues(text)
        if args.html_tabfile:
            issues += compare_html(read_lf(args.html_tabfile), text)
        issues.sort(key=lambda issue: issue.line)
    except (OSError, UnicodeError) as error:
        raise SystemExit(f"{error}") from error
    if issues:
        raise SystemExit(format_issues(issues, args.tabfile))
    print(f"OK: {args.tabfile}")


if __name__ == "__main__":
    main()
