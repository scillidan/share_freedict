# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
# Usage: uv run scripts/gen_tabfile.py <input_file> <output_file>

import re
import sys
from html import unescape


def match_remove(text):
    # Drop all div wrappers (bare or class=...) and keep their text separated by <br>.
    text = re.sub(r"</?div\b[^>]*>", "<br>", text, flags=re.IGNORECASE)
    return re.sub(r"(?:<br>\s*)+", "<br>", text, flags=re.IGNORECASE)


def match_replace(text):
    # Usage/label badges already wrap text in [..]; drop the badge wrapper.
    text = re.sub(
        r'<span\b[^>]*\bclass\s*=\s*["\'](?:usage|label)["\'][^>]*>(.*?)</span>',
        r"\1",
        text,
        flags=re.IGNORECASE,
    )
    # Replace /<font color="gray"></font>/... with <small>...</small>

    def replace_prons(match):
        content = match.group(0)
        prons = re.findall(
            r'/<font\s+color\s*=\s*["\']gray["\']\s*>(.*?)</font>/',
            content,
            flags=re.IGNORECASE,
        )
        if not prons:
            return content
        formatted_prons = []
        for pron in prons:
            # Upstream uses gray "~" as a placeholder for a repeated pronunciation.
            if pron == "~":
                continue
            if pron.startswith("[") and pron.endswith("]"):
                formatted_prons.append(pron)
            else:
                formatted_prons.append(f"/{pron}/")
        return f"<small>{' '.join(formatted_prons)}</small>" if formatted_prons else ""

    text = re.sub(
        r'(?:/<font\s+color\s*=\s*["\']gray["\']\s*>.*?</font>/\s*[,\s]*)+',
        replace_prons,
        text,
        flags=re.IGNORECASE,
    )
    # Replace <font class="grammar" color="green"> with <span style="color:green;">
    text = re.sub(
        r'<font class="grammar" color="green">',
        '<span style="color:green;">',
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(
        r'^\s*<br>\s*<font style="color:green;">',
        '<span style="color:green;">',
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"</font>", "</span>", text, flags=re.IGNORECASE)
    # Make <ol><li></li></ol> compact
    text = text.replace(
        "<ol>", '<ol style="padding-left: 0; margin: 0;list-style: none;">'
    )
    text = text.replace("<li>", '<li style="margin: 0; padding: 0;">')
    text = re.sub(r"</ol>\s*<br>", "</ol>", text, flags=re.IGNORECASE)
    text = re.sub(
        r'<li\s+style\s*=\s*["\']margin:\s*0;\s*padding:\s*0;["\']>\s*(<br>\s*)+',
        '<li style="margin: 0; padding: 0;">',
        text,
        flags=re.IGNORECASE,
    )
    # Replace literal \n with <br>
    text = text.replace("\\n", "<br>")
    # Normalize <br/> variants and replace repeated <br> with a single <br>
    text = re.sub(r"(?:<br\s*/?>\s*)+", "<br>", text, flags=re.IGNORECASE)
    # Replace repeated ' ' with ' '
    text = re.sub(r" {2,}", " ", text)
    return text


def format(line):
    if "\t" not in line:
        return line.strip()
    parts = line.split("\t", 1)
    word = parts[0]
    meaning = parts[1].strip()

    meaning = match_remove(meaning)
    meaning = match_replace(meaning)
    meaning = unescape(meaning)
    # Escaped &lt;br/&gt; only becomes <br/> after unescape; normalize it here too.
    meaning = re.sub(r"(?:<br\s*/?>\s*)+", "<br>", meaning, flags=re.IGNORECASE)
    meaning = meaning.strip()
    # Remove <br> if it appears at the start of the meaning
    meaning = re.sub(r"^<br>", "", meaning)
    # Remove multiple consecutive <br> tags at the start
    meaning = re.sub(r"^(<br>)+", "", meaning)
    meaning = meaning.strip()

    return f"{word}\t{meaning}"


def main():
    if len(sys.argv) != 3:
        print(f"Usage: uv run {sys.argv[0]} <input_file> <output_file>")
        sys.exit(1)

    input_file, output_file = sys.argv[1], sys.argv[2]
    with open(input_file, "r", encoding="utf-8", newline="") as f:
        results = [format(line) for line in f]
    with open(output_file, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(results))


if __name__ == "__main__":
    main()
