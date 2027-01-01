# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Fixed positive/negative samples for FreeDict-specific build rules."""

import sys
import tempfile
from pathlib import Path

import gen_tabfile
import gen_tabfile_ansi
from check_tabfile import check as check_html
from check_tabfile_ansi import check_ansi, compare_html
from gen_patch import patch_ifo
from gen_tabfile import format as format_line
from gen_tabfile import match_remove, match_replace
from gen_tabfile_ansi import convert_line
from normalize_stardict import normalize_ifo


def expect_value_error(fn, label: str) -> None:
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f"expected failure: {label}")


def main() -> None:
    # match_remove: div boundaries become <br> and bare div tags are removed.
    assert match_remove("<div>a</div>") == "<br>a<br>"
    assert match_remove("<br><div>a</div>") == "<br>a<br>"
    # Gray pronunciation list: wrap plain prons, keep [..], drop ~ placeholders.
    assert (
        match_replace('/<font color="gray">bəˈnɑː</font>/') == "<small>/bəˈnɑː/</small>"
    )
    assert (
        match_replace(
            '/<font color="gray">bə</font>/, /<font color="gray">~</font>/, /<font color="gray">[bə]</font>/'
        )
        == "<small>/bə/ [bə]</small>"
    )
    assert match_replace('/<font color="gray">~</font>/') == ""
    # Grammar color spans and inline ol/li compaction.
    assert (
        match_replace('<font class="grammar" color="green">n</font>')
        == '<span style="color:green;">n</span>'
    )
    assert (
        match_replace("<ol><li><br>one</li><li>two</li></ol><br>")
        == '<ol style="padding-left: 0; margin: 0;list-style: none;"><li style="margin: 0; padding: 0;">one</li><li style="margin: 0; padding: 0;">two</li></ol>'
    )

    # Whole-line formatting: entities, literal \n, leading <br>, repeated spaces.
    assert format_line("word\t<br><br>a  b\\nc &amp; d\n") == "word\ta b<br>c & d"
    assert format_line("  header line  \n") == "header line"

    # Combined text_format -> html2ansi contract: literal \n, SGR, no ol/li.
    combined = format_line(
        'hello\t<font class="grammar" color="green">n</font><br>'
        '/<font color="gray">~</font>/ /<font color="gray">həˈləʊ</font>/<br>body'
    )
    ansi = convert_line(combined)
    assert ansi == ("hello\t\x1b[32mn\x1b[0m\\n\x1b[38;5;245m/həˈləʊ/\x1b[0m\\nbody"), (
        repr(ansi)
    )
    assert convert_line('<ol style="x"><li style="y">a<br>b</li></ol>') == r"a\nb"

    # Valid HTML and ANSI structures (including FreeDict's literal <a:..> and div.trans).
    valid_html = '# comment metadata\nhello\t<span style="color:green;">n</span><br><div class="trans">释义</div> <a:UK>\n'
    valid_ansi = convert_line(valid_html)
    check_html(valid_html)
    check_ansi(valid_ansi)
    assert not compare_html(valid_html, valid_ansi), "round-trip comparison failed"

    # HTML negatives.
    for bad, label in [
        ("", "empty file"),
        ("##name\tFreeDict\n", "metadata-only file"),
        ("# only metadata", "comment-only file"),
        ("word\tonly\nextra\tfield\there\n", "extra tab field"),
        ("\tdefinition\n", "blank headword"),
        ("word\t  \n", "blank meaning"),
        ("word\tmeaning\r\n", "CR byte"),
        ("word\tbad\x1b[32mtext\n", "ESC in HTML"),
        ('word\t<font color="gray">x</font>\n', "leftover font tag"),
    ]:
        expect_value_error(lambda b=bad: check_html(b), label)

    # ANSI negatives.
    for bad, label in [
        ("word\t<small>/x/</small>\n", "unconverted small"),
        ('word\t<span style="color:green;">n\n', "unconverted green span"),
        ("word\tstill<br>tag\n", "unconverted br"),
        ('word\t<li style="x">item</li>\n', "unconverted li"),
        ("word\tbad\x1b]0;title\x07\n", "non-SGR escape"),
    ]:
        expect_value_error(lambda b=bad: check_ansi(b), label)
    assert compare_html("a\tb\n", "a\tc\n"), "mismatched HTML/ANSI must be reported"
    assert compare_html("a\tb\n", "a\tb\n\n"), (
        "trailing newline mismatch must be reported"
    )

    # IFO normalization and versioned description.
    with tempfile.TemporaryDirectory() as tmp:
        ifo = Path(tmp) / "test.ifo"
        ifo.write_bytes(
            b"StarDict's dict ifo file\r\nversion=3.0.0\r\n"
            b"bookname=FreeDict-eng-zho (en-zh)\r\n"
            b'description=Publisher: <a href="https://example.org">Org</a><br>\x1b[32mFree license\x1b[0m\r\n'
        )
        normalize_ifo(ifo, "FreeDict-eng-zho")
        patch_ifo(ifo, "20261207")
        raw = ifo.read_bytes()
        assert b"\r" not in raw and raw.endswith(b"\n")
        text = raw.decode("utf-8")
        assert "bookname=FreeDict-eng-zho\n" in text
        assert (
            "description=FreeDict-eng-zho 20261207 | Publisher: Org Free license\n"
            in text
        )
        # Re-running is idempotent and works for semver pair versions too.
        patch_ifo(ifo, "20261207")
        assert ifo.read_bytes() == raw
        patch_ifo(ifo, "0.4.1")
        assert (
            "description=FreeDict-eng-zho 0.4.1 | Publisher: Org Free license\n"
            in ifo.read_text(encoding="utf-8")
        )
        expect_value_error(lambda: patch_ifo(ifo, "bad version"), "bad version")

    # File-level LF contract of both generators.

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "raw.txt"
        html_out = Path(tmp) / "html.txt"
        ansi_out = Path(tmp) / "ansi.txt"
        src.write_bytes(b"word\t<small>/x/</small><br>body\n")
        old_argv = sys.argv
        try:
            sys.argv = ["gen_tabfile.py", str(src), str(html_out)]
            gen_tabfile.main()
            sys.argv = ["gen_tabfile_ansi.py", str(html_out), str(ansi_out)]
            gen_tabfile_ansi.main()
        finally:
            sys.argv = old_argv
        assert b"\r" not in html_out.read_bytes()
        assert b"\r" not in ansi_out.read_bytes()
        check_html(html_out.read_text(encoding="utf-8"))
        check_ansi(
            ansi_out.read_text(encoding="utf-8"),
        )

    print("OK: FreeDict conversion, tabfile and IFO checks passed")


if __name__ == "__main__":
    main()
