#!/usr/bin/env python3
"""Checks for humanize.py, run the way people run it: draft in on stdin, text out.

    python3 test_humanize.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("humanize.py")


def run(draft):
    p = subprocess.run([sys.executable, SCRIPT, "-"], input=draft, capture_output=True, encoding="utf-8")
    return p.stdout.rstrip("\n"), p.stderr


UNCHANGED = {
    "dotfile at a line start": ".env is read first.",
    "dotfile inside a sentence": "Copy the .env file, then restart.",
    "decimal with no zero": "About .5 percent of rows failed.",
    "comma at a line end": "We updated price, stock,\nand barcode on every row.",
    "nested bullets": "- feeds\n  - price\n    - currency\n- images",
    "numbered sub-list": "1. Open the feed\n   1. Pick a column\n   2. Save",
    "two-space line break": "first line  \nsecond line",
    "aligned table": "| SKU    | Qty |\n| ------ | --- |\n| AB_12  |   4 |",
    "fenced code": "```python\nif ready:\n    leverage(feed)  # robust, seamless\n```",
    "dash and quotes in fenced code": "```\nprint(\u201ca \u2014 b\u201d)\n```",
    "dash and quotes in inline code": "Send `a \u2014 \u201cb\u201d` as it is.",
    "dash in a link": "See https://example.com/Penang\u2013Ipoh for more.",
    "fence inside a list": "1. ```yaml\n   mode: a \u2014 b\n   ```\n2. Wait",
    "diff in a fence": "```diff\n@@ -1,2 +1,2 @@\n-a\n+b\n```",
    "diff header in prose": "The hunk @@ -1,2 +1,2 @@ is the only one.",
    "Ruby class variables": "Both @@count and @@total are reset.",
    "fence that never closes": "```\n  a  ,b \u2014 c",
    "inline code": "Set `robust` to `a ? b : c` first.",
    "space before punctuation": "Use color: red !important on it.",
    "emoji shortcode": "Import done :white_check_mark: for all rows.",
    "joined emoji": "Fixed by \U0001f469\u200d\U0001f4bb today.",
    "Persian joiner": "\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645",
    "word with a second meaning": "The SKU needs an underscore and the banner a landscape image.",
    "blank lines": "one\n\n\ntwo",
}

FIXED = {
    "em dash": ("The feed stopped \u2014 the token expired.", "The feed stopped, the token expired."),
    "em dash, no spaces": ("The feed stopped\u2014the token expired.", "The feed stopped, the token expired."),
    "em dash at a line end": ("The feed stopped \u2014\nthe token expired.", "The feed stopped,\nthe token expired."),
    "em dash bullets": ("\u2014 price\n\u2014 stock", "- price\n- stock"),
    "empty table cell": ("| Price | \u2014 |", "| Price | - |"),
    "em dash before a comma": ("The feed\u2014, stopped.", "The feed, stopped."),
    "number range": ("Rows 5\u201310 failed.", "Rows 5-10 failed."),
    "spaced number range": ("Rows 5 \u2013 10 failed.", "Rows 5-10 failed."),
    "en dash between names": ("The Penang\u2013Ipoh feed failed.", "The Penang-Ipoh feed failed."),
    "stray control characters": ("a\x000\x00b", "a0b"),
    "spaced en dash": ("The feed stopped \u2013 the token expired.", "The feed stopped, the token expired."),
    "curly quotes": ("It\u2019s \u201cdone\u201d\u2026", "It's \"done\"..."),
    "invisible characters": ("SK\u200bU\u00a0AB\u2060_12", "SKU AB_12"),
    "invisible character in code": ("Run `npm\u200b install`.", "Run `npm install`."),
    "email next to a dash": ("Mail ops@example.com \u2014 now.", "Mail ops@example.com, now."),
    "marked text": ("They wrote @@it\u2019s not slow \u2014 it\u2019s broken@@ twice.",
                    "They wrote it\u2019s not slow \u2014 it\u2019s broken twice."),
    "marked name in inline code": ("The `@@row_group@@` field.", "The `row_group` field."),
    "marked text with spaces inside": ("Keep @@ a \u2014 b @@ here.", "Keep a \u2014 b here."),
    "marked text with a dot": ("Set @@core.hooksPath@@ to (@@.githooks@@) now.",
                               "Set core.hooksPath to (.githooks) now."),
    "marker that never closes": ("@@one \u2014 two", "@@one, two"),
}

LISTED = {
    "stock phrase": ("ok\n\nWe delve into feeds.", "line 3", "delve into"),
    "phrase across a line break": ("In today's\nfast-paced world we sync.", "line 1", "In today's fast-paced world"),
    "line number after a fence": ("```\na\nb\n```\nA robust feed.", "line 5", "robust"),
    "dash that became a comma": ("ok\n\nUpload it again \u2014 the old one stays.", "line 3", "a dash became a comma"),
    "templated sentence": ("It's not just slow, it's broken.", "line 1", "It's not just X"),
}

NOT_LISTED = {
    "file name": "Edit ecosystem.config.js and robust.yml.",
    "option or path": "Pass --robust, or open docs/robust and #robust.",
    "link or email": "https://example.com/?q=robust, robust@example.com, a@robust.example",
    "code": "`robust` and ```delve into```",
    "fenced code": "```\na robust feed\n```",
    "dash in a range": "Rows 5\u201310 failed.",
    "marked words": "They wrote @@a robust tapestry@@.",
}

failed = []
for name, draft in UNCHANGED.items():
    out, _ = run(draft)
    if out != draft:
        failed.append(f"{name}: {draft!r} became {out!r}")
for name, (draft, want) in FIXED.items():
    out, _ = run(draft)
    if out != want:
        failed.append(f"{name}: wanted {want!r}, got {out!r}")
for name, (draft, line, phrase) in LISTED.items():
    _, notes = run(draft)
    if not any(line in n and phrase in n for n in notes.splitlines()):
        failed.append(f"{name}: {phrase!r} on {line} is missing from {notes!r}")
for name, draft in NOT_LISTED.items():
    _, notes = run(draft)
    if "  line " in notes:
        failed.append(f"{name}: {draft!r} was listed: {notes!r}")

# The skills pre-approve this script, so it must refuse to open or write a file.
with tempfile.TemporaryDirectory() as folder:
    target = Path(folder, "draft.md")
    for args in ([str(target)], ["-", "-o", str(target)]):
        p = subprocess.run([sys.executable, SCRIPT, *args], input="x", capture_output=True, encoding="utf-8")
        if p.returncode == 0 or target.exists():
            failed.append(f"arguments {args} were accepted")

total = len(UNCHANGED) + len(FIXED) + len(LISTED) + len(NOT_LISTED) + 2
print("\n".join(failed))
print(f"{total - len(failed)} of {total} checks passed")
sys.exit(bool(failed))
