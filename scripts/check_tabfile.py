# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Validate FreeDict HTML Tabfile structure and explicit LF bytes."""

import argparse
import re
from pathlib import Path
from typing import NamedTuple

# Tag-like HTML (tag name without ':'; colon pseudo-labels like <a:UK> and <<US>> stay text).
HTML_TAG = re.compile(r"(?<!<)</?[A-Za-z][A-Za-z0-9]*(?=[\s/>])[^<>]*>")
VOID_TAGS = {"br"}
ALLOWED_TAGS = frozenset(
    {
        "<br>",
        "<small>",
        "</small>",
        '<span style="color:green;">',
        "</span>",
        '<ol style="padding-left: 0; margin: 0;list-style: none;">',
        "</ol>",
        '<li style="margin: 0; padding: 0;">',
        "</li>",
    }
)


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


def unbalanced_tag(tag_names: list[tuple[str, bool]]) -> bool:
    stack: list[str] = []
    for name, closing in tag_names:
        if name in VOID_TAGS:
            continue
        if not closing:
            stack.append(name)
        elif not stack or stack.pop() != name:
            return True
    return bool(stack)


def find_issues(text: str) -> list[Issue]:
    issues = list(base_issues(text))
    for number, line in enumerate(split_raw_lines(text), 1):
        if line.startswith("#"):
            continue
        reported = set()
        stack_tags = []
        for match in HTML_TAG.finditer(line):
            tag = match.group(0)
            name = re.match(r"</?([A-Za-z][A-Za-z0-9]*)", tag).group(1).lower()
            stack_tags.append((name, tag.startswith("</")))
            if tag not in ALLOWED_TAGS and tag not in reported:
                reported.add(tag)
                issues.append(
                    Issue(
                        number,
                        "html-tag",
                        f"HTML tag {tag!r} not handled by replacement table near {line[max(0, match.start() - 15) : match.end() + 25]!r}",
                    )
                )
        if unbalanced_tag(stack_tags):
            issues.append(
                Issue(
                    number, "unbalanced-tag", "unclosed or misnested HTML tag in line"
                )
            )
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
