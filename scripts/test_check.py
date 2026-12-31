#!/usr/bin/env python3
"""Checks for check.py, run the way the Stop hook runs it: JSON in on stdin, exit code out.

    python3 test_check.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("check.py")
ASKED = ("Rename `summer sale.png` before the import. Run 77001 read 1,204 rows, 50 of them empty, for SKU AB-101. "
         "See https://example.com/feed.csv. \"Import stopped \u2014 no SKU (E-40)\" "
         "Row: CD-202,12,129.90,7.5000. Version 1.2.0, 250 ml, 31.5 MYR. Guide: https://example.com/a,1b")
FILLER = " The import now groups rows by style code, so each style becomes one product with its own sizes and prices, " \
         "and nothing else in your profile was changed. The next import runs tonight and we will look at it first thing."
NOTE = ("Status: new products missing, reply due 27 December.\n\nProven:\n- Run `77001` read 1,204 rows (run log).\n\n"
        "Assumed:\n- The file changed. The supplier can confirm.\n\nNext:\n- Aina: ask the supplier.\n- No owner yet: reply to the shop.")


def run(kind, answer, active=False, said=ASKED, transcript=True):
    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder, "t.jsonl")
        if transcript:
            rows = [{"type": "user", "uuid": "a-357-b", "version": "2.1.357", "message": {"content": said}},
                    {"type": "api-request-blob", "content": "It read 357 rows."},
                    {"type": "user", "isMeta": True, "message": {"content": "Stop hook feedback:\nThe rules check found:\n- in nothing you read: 77002"}},
                    {"type": "assistant", "message": {"content": [{"type": "text", "text": "I think it is 9,999."}]}}]
            log.write_text("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in rows), encoding="utf-8")
        hook = {"last_assistant_message": answer, "stop_hook_active": active, "transcript_path": str(log)}
        return subprocess.run([sys.executable, SCRIPT, kind], input=json.dumps(hook), capture_output=True, encoding="utf-8")


PASSES = {
    "clean reply": ("reply", "Run 77001 read 1,204 rows for AB-101." + FILLER),
    "same number without the comma": ("reply", "Run 77001 read 1204 rows." + FILLER),
    "a number worked out from two others": ("note", NOTE.replace("(run log)", "(run log), 50 checked, 1,154 not")),
    "a date": ("reply", "Fixed on 2026-12-26." + FILLER),
    "dash inside a quoted message": ("change", "You may see \"Import stopped \u2014 no SKU (E-40)\"."),
    "an investigation without a Status line": ("investigate", "Not proven yet.\n\nProven:\n- Run 77001 read 1,204 rows (run log).\n\nNext:\n- Ask the supplier."),
    "dash in code": ("change", "It prints `a \u2014 b` now."),
    "note for the sender below the line": ("reply", "Done." + FILLER + "\n\n---\n`row_group` was wrong. [TODO] tell Aina."),
    "200 words in a list": ("reply", "- word word\n1. word word\n" * 50),
    "times and percentages": ("reply", "It ran at 2:29pm (14:29:05) and 100% of the rows went in." + FILLER),
    "a supplier's server": ("note", NOTE + "\nThe file comes from files.example.com, pass: 12 checks."),
    "a masked code": ("reply", "It is about LO-03-****-00016-00 and ****-777." + FILLER),
    "an example with its own numbers": ("change", "Say a lamp costs 8.50 and the file says 11.00."),
    "a range and a list": ("note", NOTE + "\nRows 50-77001, codes AB-101/AB-101,AB-101."),
    "column the customer sees, quoted": ("reply", "Your \"stock_qty\" column is empty. See [the guide](https://example.com/feed.csv)." + FILLER),
    "a size in words": ("reply", "It is a 1204-row file." + FILLER),
    "talk to the user around the reply": ("reply", "I checked `row_group`." + FILLER + "\n\n---\n\nDone." + FILLER + "\n\n---\n\n[TODO] tell Aina."),
    "reply in a quote": ("reply", "I checked `row_group` first.\n\n> Done." + FILLER),
    "clean note": ("note", NOTE),
    "note in a code block": ("note", "Here it is:\n\n```\n" + NOTE + "\n```\nTell me if `x@example.com` should stay."),
    "note with bold labels": ("note", NOTE.replace("Status:", "**Status:**").replace("Next:", "**Next:**").replace("- Aina:", "- **Aina:**")),
    "code and price from a row of the file": ("reply", "SKU CD-202 costs 129.9 and weighs 7.500." + FILLER),
    "the same number written another way": ("note", NOTE + "\nv1.2.0, 250ml, RM31.50, USD1,204.00."),
    "times and dates in other shapes": ("reply", "It ran at 9:00AM, 9.30 am, 2:30pm-4:30pm, 14h30, 14:29:05.123 and on 26.12.2026." + FILLER),
    "link with a comma": ("change", "See https://example.com/a,1b."),
    "link at the end of a question": ("reply", "Is it https://example.com/feed.csv?" + FILLER),
    "names the customer sees": ("reply", "Your \u201cstock_qty\u201d column in \"[EU] Winter\" is empty, see products_export.csv. "
                                         "We wrote to sam_lee@example.com." + FILLER),
    "short reply, long note for the sender": ("reply", "Your feed runs again. The supplier renamed a column and we have set the new name. "
                                                       "The next import is tonight.\n\n---\n`row_group` was wrong." + FILLER),
    "code and dates that only look like a key": ("change", "It uses `token = SecureRandom.hex(32)`. Password: 12-character minimum. "
                                                           "Token: 2026-12-27 is when it ends. Now `password=user.password`."),
    "masked keys": ("note", NOTE + "\nLog: password=[cut] token=*** Bearer [cut] ftp://shopout:[cut]@files\nIt prints the password: `pass=[cut]`"),
    "all kinds of owners, and a list after the note": ("note", NOTE + "\n- @aina: call.\n- \u00c9lodie: write.\n- \u7f8e\u73b2: read.\n"
                                                       "- supplier (Acme): answer.\n1. Aina: check.\n\nBefore you post it, check:\n- the run number"),
    "a short question back": ("reply", "Which `profile_id` is it?"),
    "a question back instead of a note": ("note", "Which run is it? The status of the last one is open."),
}
STOPS = {
    "number from nowhere in an investigation": ("investigate", "Proven:\n- Run 77001 read 8,888 rows.", "8,888"),
    "key in an investigation": ("investigate", "The log has password=Teapot2200blue.", "looks like a key"),
    "long dash": ("change", "The feed stopped \u2014 the token expired.", "line 1: a long dash"),
    "short dash between two sentences": ("change", "The feed stopped \u2013 the token expired.", "a long dash"),
    "key in a log line": ("note", NOTE + "\nLog: api_key=" + "abc123" * 2, "looks like a key"),
    "password in a log line": ("note", NOTE + "\nLog: user=shopout pass=Teapot-2200-blue", "looks like a key"),
    "shop token": ("reply", "Token shpat_" + "0" * 16 + ".", "looks like a key"),
    "bearer token": ("note", NOTE + "\nLog: Authorization: Bearer " + "abc123" * 3, "looks like a key"),
    "password in a Ruby hash": ("change", 'It logs {"password"=>"Teapot2200blue"}.', "looks like a key"),
    "password with other signs": ("change", "It logs password=T@apot#2200!blue.", "looks like a key"),
    "password in a link": ("change", "It opens ftp://shopout:Teapot2200blue@files/a.csv.", "looks like a key"),
    "password without a digit": ("note", NOTE + "\nLog: password=Teapot-blue", "looks like a key"),
    "number from nowhere": ("reply", "Run 77002 failed.", "77002"),
    "end of a longer number": ("reply", "Run 7001 failed.", "7001"),
    "part of a longer number": ("reply", "It read 120 rows.", "120"),
    "problem after a short intro": ("reply", "Here it is.\n\n---\n\nSet `mode`." + FILLER, "backticks"),
    "number only in the session file's own fields": ("reply", "It read 357 rows.", "357"),
    "problem after a long intro": ("reply", "I read the run log, the settings and the last four files. This is what I would send them:\n\n---\n\n"
                                            "Set `mode`." + FILLER, "backticks"),
    "number only Claude said": ("reply", "It is 9,999.", "9,999"),
    "link from nowhere in an explanation": ("change", "See https://example.com/other.", "https://example.com/other"),
    "link from nowhere": ("reply", "See https://example.com/other.", "https://example.com/other"),
    "problem next to a short quote": ("reply", "They wrote:\n\n> Where is it?\n\nSet `mode`." + FILLER, "backticks"),
    "dash in a quoted reply": ("reply", "Here:\n\n> Done \u2014 finally." + FILLER, "a long dash"),
    "too long": ("reply", "word " * 221, "221 words"),
    "a bit long, next to something that must be fixed": ("reply", "Hi [name], " + "word " * 205, "207 words"),
    "backticks": ("reply", "Set `mode`." + FILLER, "backticks"),
    "name from our code": ("reply", "The row_group setting was wrong." + FILLER, "row_group is a name from our code"),
    "column the customer sees, not quoted": ("reply", "Your stock_qty column is empty." + FILLER, "or quote it"),
    "blank for a result": ("reply", "[PENDING: result]" + FILLER, "is a blank"),
    "blank in a short reply": ("reply", "Hi [name], it is fixed.", "is a blank"),
    "blank for a name": ("reply", "Hi [name]," + FILLER, "is a blank"),
    "number in bold": ("reply", "It read **1,205** rows." + FILLER, "1,205"),
    "one wrong number in a range": ("note", NOTE + "\nRows 1204-1777.", "1777"),
    "empty politeness": ("reply", "Thank you for your patience." + FILLER, "says nothing"),
    "status not first": ("note", NOTE.split("\n\n", 1)[1] + "\n\nStatus: open.", "does not come first"),
    "section missing": ("note", NOTE.replace("Assumed:", "Guess:"), "no Assumed section"),
    "log next to the note": ("note", "```\n" + "row skipped " * 25 + "\n```\n" + NOTE.replace("Assumed:", "Guess:"), "no Assumed section"),
    "step before one that starts with Next": ("note", NOTE.replace("- Aina: ask the supplier.", "- Ask the supplier.\n- Next week, Aina: read it."),
                                              "\"Ask the supplier.\" does not start"),
    "numbered step without an owner": ("note", NOTE.replace("- Aina: ask", "1. Ask"), "does not start with who does it"),
    "step without an owner": ("note", NOTE.replace("- Aina: ask", "- Ask"), "does not start with who does it"),
    "shop address": ("note", NOTE + " kedai.myshopify.com", "Mask it"),
    "shop address in an admin link": ("note", NOTE + " admin.shopify.com/store/kedai", "Mask it"),
    "shop address in a note without labels": ("note", "The feed of kedai.myshopify.com stopped.", "Mask it"),
}

failed = []
for name, (kind, answer) in PASSES.items():
    p = run(kind, answer)
    if p.returncode or p.stdout or p.stderr:
        failed.append(f"{name}: should pass, got {p.returncode} {p.stderr or p.stdout}")
for name, (kind, answer, want) in STOPS.items():
    p = run(kind, answer)
    if p.returncode != 2 or want not in p.stderr:
        failed.append(f"{name}: wanted {want!r}, got {p.returncode} {p.stderr or p.stdout}")
    if any(k in p.stderr for k in ("abc123", "0000", "Teapot")):
        failed.append(f"{name}: the key itself was repeated")
p = run("reply", "Run 77002 failed.", active=True)
if p.returncode or "77002" not in json.loads(p.stdout or "{}").get("systemMessage", ""):
    failed.append(f"second round: must end the turn and tell the user, got {p.returncode} {p.stdout}")
p = run("reply", "word " * 220)
if p.returncode or "220 words" not in json.loads(p.stdout or "{}").get("systemMessage", ""):
    failed.append(f"a bit long: must tell the user and not ask for a rewrite, got {p.returncode} {p.stdout}{p.stderr}")
p = run("reply", "Run 77002 failed.", transcript=False)
if p.returncode or p.stderr:
    failed.append(f"no transcript: numbers cannot be compared, so nothing to say, got {p.returncode} {p.stderr}")

total = len(PASSES) + len(STOPS) + 3
print("\n".join(failed))
print(f"{total - len(failed)} of {total} checks passed")
sys.exit(bool(failed))
