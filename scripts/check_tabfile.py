# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Validate FreeDict HTML Tabfile structure and explicit LF bytes."""

import argparse
from pathlib import Path
from typing import NamedTuple


class Issue(NamedTuple):
    line: int
    category: str
    detail: str


def read_lf(path: Path) -> str:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def split_raw_lines(text: str) -> list[str]:
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def base_issues(text: str, *, allow_ansi: bool = False) -> list[Issue]:
    issues = []
    entries = 0
    for number, line in enumerate(split_raw_lines(text), 1):
        if "\r" in line:
            issues.append(Issue(number, "crlf", "carriage return (CR) in line"))
        if line.startswith("#"):
            continue
        fields = line.split("\t")
        if len(fields) != 2:
            issues.append(
                Issue(
                    number,
                    "entry-fields",
                    f"expected 2 tab-separated fields, got {len(fields)}",
                )
            )
            continue
        if not all(field.strip() for field in fields):
            issues.append(
                Issue(number, "entry-empty", "headword or definition is blank")
            )
        else:
            entries += 1
        if not allow_ansi and "\x1b" in line:
            issues.append(Issue(number, "ansi-escape", "ANSI ESC in HTML Tabfile"))
    if entries == 0:
        issues.append(Issue(1, "no-entries", "Tabfile has no dictionary entries"))
    return sorted(issues, key=lambda issue: issue.line)


def format_issues(issues: list[Issue], path=None) -> str:
    if path is not None:
        return "\n".join(
            f"{path}:{issue.line}: [{issue.category}] {issue.detail}"
            for issue in issues
        )
    return "\n".join(
        f"line {issue.line}: [{issue.category}] {issue.detail}" for issue in issues
    )


def find_issues(text: str) -> list[Issue]:
    issues = list(base_issues(text))
    for number, line in enumerate(split_raw_lines(text), 1):
        for tag in ("<font", "</font>"):
            pos = line.lower().find(tag)
            if pos != -1:
                issues.append(
                    Issue(
                        number,
                        "font-tag",
                        f"unformatted {tag} near {line[max(0, pos - 10) : pos + 20]!r}",
                    )
                )
                break
    return sorted(issues, key=lambda issue: issue.line)


def check(text: str) -> None:
    issues = find_issues(text)
    if issues:
        raise ValueError(format_issues(issues))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tabfile", type=Path)
    args = parser.parse_args()
    try:
        text = read_lf(args.tabfile)
        check(text)
    except (OSError, UnicodeError, ValueError) as error:
        raise SystemExit(f"{args.tabfile}: {error}") from error
    print(f"OK: {args.tabfile}")


if __name__ == "__main__":
    main()
