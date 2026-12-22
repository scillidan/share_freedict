#!/usr/bin/env python3
"""Fast local/CI gate for the shared dictionary build entry points."""

from pathlib import Path
import importlib.util
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
for name in (".justfile", "requirements.txt"):
    if not (ROOT / name).is_file():
        raise SystemExit(f"missing required file: {name}")

build = ROOT / "scripts" / "build.py"
entry = build if build.is_file() else ROOT / "scripts" / "gen.py"
ansi = ROOT / "scripts" / "html_to_ansi.py"
if build.is_file() and not ansi.is_file():
    raise SystemExit("missing required file: scripts/html_to_ansi.py")

sources = sorted((ROOT / "scripts").glob("*.py"))
for path in sources:
    compile(path.read_text(encoding="utf-8"), str(path), "exec")

commands = [[sys.executable, str(entry), "--help"]]
sync = ROOT / "scripts" / "sync.py"
if sync.is_file():
    commands.append([sys.executable, str(sync), "--help"])
for command in commands:
    subprocess.run(command, cwd=ROOT, stdout=subprocess.DEVNULL, check=True)

if build.is_file():
    spec = importlib.util.spec_from_file_location("html_to_ansi", ansi)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sample = (
        "apple\t<small>/ˈapəl/ [ˈapl̩] α ἄ ă</small><br />"
        '<div class="trans">苹果<b>fruit</b><unknown>plain</unknown>'
    )
    result = module.convert(sample)
    assert "/ˈapəl/ [ˈapl̩] α ἄ ă" in result
    assert "苹果\033[1mfruit\033[22mplain" in result
    assert r"\n" in result and "<" not in result and ">" not in result
    assert module.convert(r"literal C:\path\u02c8") == r"literal C:\path\u02c8"
    assert module.convert("&lt;literal&gt;") == "<literal>"

    spec = importlib.util.spec_from_file_location(
        "text_format", ROOT / "scripts" / "text_format.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    prons = module.match_replace(
        '/<font color="gray">ˈapəl</font>/, /<font color="gray">~</font>/'
    )
    assert "/ˈapəl/" in prons and "/~/" not in prons

    spec = importlib.util.spec_from_file_location("build", build)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory() as tmpdir:
        stem = Path(tmpdir) / "sample"
        Path(f"{stem}.ifo").write_text(
            "bookname=FreeDict-eng-zho (en-zh)\n"
            "description=Copyright upstream<br>"
            'Licensed under the \033[4;34m<a href="https://example.com">CC BY-SA 4.0</a>\033[0m\n',
            encoding="utf-8",
        )
        module.normalize_ifo(stem, "FreeDict-eng-zho")
        ifo = Path(f"{stem}.ifo").read_text(encoding="utf-8")
        assert "bookname=FreeDict-eng-zho\n" in ifo
        assert "Copyright upstream Licensed under the CC BY-SA 4.0\n" in ifo
        assert "<" not in ifo and "\033" not in ifo
        assert b"\r" not in Path(f"{stem}.ifo").read_bytes()

print(f"check: {len(sources)} Python entry points OK")
