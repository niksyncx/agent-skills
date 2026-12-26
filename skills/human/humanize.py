#!/usr/bin/env python3
"""
humanize.py - last pass over a draft, for house style.

Fixes what needs no judgement: dashes, curly quotes, ellipses, arrows, bullets,
invisible characters. Lists what does, with line numbers: stock phrases,
templated sentences, and dashes that became commas. Those are for the writer.

Leaves alone: code (fenced or inline), links, email addresses, indentation,
line breaks, and anything between @@markers@@.

  python3 humanize.py < draft.md

The draft comes in on stdin only. The skills pre-approve this script, so it must
not be able to open or write a file. Cleaned text goes to stdout, the list to
stderr.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

LEXICON = json.loads(Path(__file__).with_name("slop.json").read_text(encoding="utf-8"))
STOCK = {e["find"]: e["replace"] for e in LEXICON["phrases"] + LEXICON["words"]}
# Not inside a name: ecosystem.config.js and --robust are not prose.
STOCK_RE = re.compile(
    r"(?<![\w./\\@#$-])(?:%s)(?![\w/\\@-]|[.:=]\w)" % "|".join(
        re.escape(s).replace(r"\ ", r"\s+") for s in sorted(STOCK, key=len, reverse=True)), re.I)
SHAPES = [(re.compile(s["regex"], re.M), s["name"], s["fix"]) for s in LEXICON["structures"]]

KEEP_RE = re.compile(
    r"@@(?P<pad> ?)(?!-\d+(?:,\d+)? \+\d)(?P<marked>\S(?:.*?\S)?)(?P=pad)@@"  # not a diff header
    r"|^[ \t>]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?P<fence>`{3,}|~{3,})[^\n]*\n(?s:.*?)(?:^[ \t>]*(?P=fence)[ \t]*$|\Z)"
    r"|(?P<ticks>`+)(?!`).+?(?<!`)(?P=ticks)(?!`)"
    r"|https?://\S+|www\.\S+", re.M)
KEPT_RE = re.compile("\x00(\\d+)\x00")

PLAIN = {"\u2018": "'", "\u2019": "'", "\u2032": "'", "\u201c": '"', "\u201d": '"',
         "\u2026": "...", "\u00b7": "-", "\u2022": "-", "\u2192": "->"}


def drop_invisible(text, fixed):
    """Remove format characters and turn odd spaces into plain ones."""
    out = []
    for i, ch in enumerate(text):
        kind = unicodedata.category(ch)
        if kind == "Zs" and ch != " ":
            fixed["odd space"] += 1
            ch = " "
        elif kind == "Cf" and not _joins(text, i):
            fixed["invisible character"] += 1
            ch = ""
        out.append(ch)
    return "".join(out)


def _joins(text, i):
    """A joiner between two non-Latin characters is spelling: emoji, Persian, Hindi."""
    return (text[i] in "\u200c\u200d" and 0 < i < len(text) - 1
            and all(ord(c) > 0x24F and unicodedata.category(c) != "Cf" for c in (text[i - 1], text[i + 1])))


def _dash(m):
    """What replaces a dash depends on what stands either side of it on the line."""
    text, start, end = m.string, m.start(), m.end()
    left = text[start - 1] if start and text[start - 1] != "\n" else ""
    right = text[end] if end < len(text) and text[end] != "\n" else ""
    before, after = m[1], m[3]
    if not left or "|" in (left, right):                # bullet, signature, empty table cell
        return f"{before}-{after}"
    if left.isdigit() and right.isdigit():              # 5-10
        return "-"
    if "\u2014" not in m[2] and not (before and after):  # Penang-Ipoh
        return f"{before}-{after}"
    if left in ",;:" or (right and right in ",.;:!?)"):
        return after if left in ",;:" else ""
    return ", " if right else ","


def humanize(text):
    """Return (cleaned text, Counter of fixes, [(line, what, hint)] left to do)."""
    fixed, kept, commas = Counter(), [], []

    def keep(m):
        code = re.sub(r"^(`+)@@(.+)@@(`+)$", r"\1\2\3", m[0])
        kept.append(m["marked"] or drop_invisible(code, fixed))
        return f"\x00{len(kept) - 1}\x00"

    def restore(s):
        return KEPT_RE.sub(lambda m: kept[int(m[1])], s)

    def line(m):
        return restore(m.string[:m.start()]).count("\n") + 1

    def undash(m):
        plain = _dash(m)
        if plain.startswith(","):
            commas.append((line(m), "a dash became a comma", "use a full stop if two sentences now run together"))
        return plain

    text = KEEP_RE.sub(keep, text.replace("\x00", ""))
    text = drop_invisible(text, fixed)
    fixed["dash"] += len(re.findall("[\u2013\u2014]+", text))
    text = re.sub("([ \\t]*)([\u2013\u2014]+)([ \\t]*)", undash, text)
    for ch, plain in PLAIN.items():
        fixed[f"{ch} to {plain}"] += text.count(ch)
        text = text.replace(ch, plain)

    todo = commas
    todo += [(line(m), " ".join(f'"{m[0]}"'.split()), STOCK[" ".join(m[0].lower().split())]) for m in STOCK_RE.finditer(text)]
    todo += [(line(m), name, fix) for shape, name, fix in SHAPES for m in shape.finditer(text)]
    return restore(text).strip("\n") + "\n", +fixed, sorted(todo)


def main():
    if sys.argv[1:] not in ([], ["-"]):
        sys.exit("usage: python3 humanize.py < draft.md")
    text, fixed, todo = humanize(sys.stdin.read())
    sys.stdout.write(text)
    sys.stdout.flush()
    print("\nFixed:", ", ".join(f"{n} x {what}" for what, n in fixed.items()) or "nothing", file=sys.stderr)
    print("Left to you:" if todo else "Left to you: nothing", file=sys.stderr)
    for number, what, hint in todo:
        print(f"  line {number}: {what}  ({hint or 'cut it'})", file=sys.stderr)


if __name__ == "__main__":
    main()
