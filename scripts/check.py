#!/usr/bin/env python3
"""
check.py - checks a finished answer against our rules, without a model.

Each skill runs it from a Stop hook: python3 check.py reply|note|change|investigate
The hook's JSON comes in on stdin. Nothing wrong: exit 0, and it cost no tokens.
Something wrong: exit 2, and Claude gets the list and fixes the answer once.
What is still open after that goes to the user, never into another round.
"""
import json
import re
import sys

from humanize import KEEP_RE

# A value next to a name such as token or password. Not a date, "12-character" or a call such as hex(32).
SECRET_RE = re.compile(
    r"(?i:\b[\w-]*(?:api[_-]?key|secret|token|pass(?:w(?:or)?d)?|pwd)[\"'`]?\s*(?:=>|[=:])\s*[\"'`]?)"
    r"(?!\d{4}-\d\d-\d\d|\d+-[a-z]+\b|[\w.:]+\()(?=[^\s\"'`]*\d)[^\s\"'`\[\]<>(){}*]{8,}"
    r"|(?i:\bbearer +)(?=\S*\d)[\w.~+/-]{8,}|://[^\s/:@]+:[^\s/@\[*]+@"
    r"|\b(?:sk|pk|rk)[-_](?:live|test|ant|proj)[-_]\w{8,}|\bshp(?:at|ca|pa|ss)_\w{8,}|\bAKIA[0-9A-Z]{16}\b"
    r"|\bgh[pousr]_\w{20,}|\bxox[abprs]-[\w-]{10,}|\beyJ[\w-]{10,}\.[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY")
# In a reply or a note any password=value is one, in an explanation it is usually code.
PASSWORD = r"(?i:\bpass(?:w(?:or)?d)?[\"'`]?(?:\s*=>\s*|=|:\s*(?=[\"']))[\"'`]?[^\s\"'`\[\]<>(){}*]{4,})"
FACT_RE = re.compile(r"https?://[^\s)>\]`\"']+|(?<![\w.,/*-])[A-Za-z]{0,6}[-_]?\d(?:[\w,.:/]|-(?![a-z]{2}))*(?!\*)")
# Not facts to look up: dates and times, which get converted, and 100, as in 100%.
USUAL_RE = re.compile(r"(?i)\d{4}-\d\d-\d\d(?:T.*)?|\d{1,2}([/.])\d{1,2}\1(?:20)?\d\d|(?:19|20)\d\d|\d{1,2}[:.]\d\d(?::\d\d)?[ap]m|\d{1,2}[:h]\d\d(?::\d\d(?:\.\d+)?)?|100")
A_BIT_LONG = "words, a bit long. The limit is 200"     # worth telling the user, not worth writing the whole reply twice
SECTION = r"(?m)^\W*(Status|Proven|Assumed|Next)\b"


def facts(text):
    """Links and anything with three digits or more, as written. Masked parts such as ***-016 are left out."""
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", text)      # bold is not masking
    text = re.sub(r"(?i)(?<=\d) (?=[ap]m\b)", "", text)
    found = (p.rstrip(".,:;/-?!\u3002\uff0c\uff01\uff1f") for m in FACT_RE.findall(text)
             for p in ([m] if "//" in m else re.split(r"/|,(?!\d{3}(?!\d))|(?:(?<=\d)|(?<=[apAP][mM]))-(?=\d)", m)))
    return {f for f in found if sum(c.isdigit() for c in f) > 2 or "//" in f if not USUAL_RE.fullmatch(f)}


def heard(transcript):
    """What the user typed and what tools returned. Not what Claude wrote, and not this check's own messages."""
    for line in transcript:
        if re.search(r'"type": ?"(?:user|attachment)"', line) and not re.search("The rules check found:|Check these yourself before", line):
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            said = json.dumps(entry.get("attachment") or (entry.get("message") or {}).get("content"), ensure_ascii=False).lower()
            yield re.sub(r'"(?:tool_use_id|tooluseid|data)": "[^"]*"', "", said)      # numbers in these mean nothing


def plain(fact):
    """v1.2.0, 250ml, RM31.50 and 1,204.00 are looked up as 1.2.0, 250, 31.5 and 1204."""
    fact = fact.lower()
    if "//" in fact:
        return fact
    fact = re.sub(r"^(?:v|rm|usd|eur|gbp|myr|sgd|aud)(?=\d)|(?<=\d)[a-z]{1,3}$", "", fact.replace(",", ""))
    return re.sub(r"^(\d+)\.0+$|^(\d+\.\d*[1-9])0+$", r"\1\2", fact)


def unseen(wanted, transcript):
    """Which of these appear in nothing the user typed and no tool returned."""
    left = {f: plain(f) for f in wanted}
    for said in heard(transcript) if left else ():
        said += re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", said)      # 1,204 is 1204, but a row of a file keeps its commas
        left = {f: p for f, p in left.items()
                if p not in said or not re.search(r"(?<!\d)" + re.escape(p) + ("0*" if "." in p else "") + r"(?!\d)", said)}
        if not left:
            break
    return left


def number(fact):
    digits = fact.replace(",", "")
    return float(digits) if re.fullmatch(r"\d+(?:\.\d+)?", digits) else None


def made_up(text, transcript):
    """Facts from nowhere. A sum or a difference of two numbers in the same text is fine."""
    values = {number(f) for f in facts(text) | set(re.findall(r"\b\d+\b", text))} - {None}
    worked_out = {n for a in values for b in values for n in (a + b, a - b) if n not in (a, b)}
    return sorted(f for f in unseen(facts(text), transcript) if number(f) not in worked_out)


def lines_with(pattern, text):
    return [(text[:m.start()].count("\n") + 1, m[0]) for m in re.finditer(pattern, text)]


def labels(text):
    return re.findall(SECTION, text)


def for_the_reader(kind, answer):
    """The part that gets pasted, without what Claude says to the user before or after it."""
    blocks = re.findall(r"(?ms)^```\w*\n(.*?)^```", answer) + ["\n".join(re.findall(r"(?m)^> ?(.*)$", answer))]
    parts = [p for p in re.split(r"(?m)^-{3,}[ \t]*$", answer) if p.strip()] or [answer]
    if kind in ("change", "investigate"):
        return answer
    if kind == "note":
        return max(blocks + parts + [answer], key=lambda p: len(set(labels(p)))) if labels(answer) else answer
    # Between --- lines: an intro, the reply, notes for the sender. With one line only, the reply comes first, unless that is just "Here it is:"
    intro = len(parts) > 2 or len(parts) == 2 and (len(parts[0].split()) < 15 or parts[0].rstrip().endswith(":"))
    return next((b for b in blocks if len(b.split()) >= 40), parts[intro]).strip()


def next_steps(note):
    """The list under Next, up to the first line that is not part of it."""
    steps = []
    for line in re.split(r"(?m)^(?![-*] )\W*Next\b.*$", note)[-1].splitlines():
        step = re.match(r"(?:[-*]|\d+[.)]) +(.+)", line)
        if step:
            steps.append(step[1])
        elif line.strip() and not line[0].isspace():
            break
    return steps


def problems(kind, answer, transcript):
    body = for_the_reader(kind, answer)
    blank = lambda m: re.sub(r"[^\n]", "~", m[0])
    quoted = r'"[^"\n]+"|\u201c[^\u201d\n]+\u201d'
    prose = re.sub(quoted + r"|(?m:^>.*$)", blank, KEEP_RE.sub(blank, body))   # not code, links or quotes
    out = [f'line {n}: a long dash. Use a full stop or a comma, or "to" for a range' for n, _ in lines_with("\u2014|(?<= )\u2013(?= )", prose)]
    keys = SECRET_RE if kind == "change" else re.compile(f"{SECRET_RE.pattern}|{PASSWORD}")
    out += [f"line {n}: this looks like a key or token. Put [cut] in its place" for n, _ in lines_with(keys, answer)]
    odd = made_up(keys.sub("", body), transcript)           # never repeat a key
    if kind == "change":
        odd = [f for f in odd if "//" in f]                 # an example may bring its own numbers
    if odd:
        out.append(f"in nothing you read or were told: {', '.join(odd)}. Correct it, or keep it if you worked it out or saw it in a picture")

    if kind == "reply":
        shown = re.sub(r"https?://\S+|\S+@\S+|[\w-]+\.(?:csv|tsv|txt|xml|json|xlsx?|zip)\b|" + quoted, blank, body)
        out += [f"line {n}: {w} is a blank. Fill it in or say it in plain words" for n, w in lines_with(r"\[[^\]\n]{2,60}\](?!\()", shown)]
    if kind == "reply" and len(body.split()) >= 40:
        words = len(re.sub(r"(?m)^\s*(?:[-*+]|\d+[.)])\s", "", body).split())     # list markers are not words
        if words > 200:
            out.append(f"{words} {A_BIT_LONG if words <= 220 else 'words. The limit is 200'}")
        if "`" in body:
            out.append("backticks. A mail client shows them as they are")
        out += [f"line {n}: {w} is a name from our code. Say what it does, or quote it if the customer sees it" for n, w in lines_with(r"\b[a-z]+(?:_[a-z0-9]+)+\b", shown)]
        out += [f"line {n}: \"{w}\" says nothing. Cut it" for n, w in lines_with(r"(?i)thanks? (?:you )?for your patience|i(?:'ve| have) escalated", body)]

    if kind == "note":
        out += [f"line {n}: a shop's address or an email. Mask it" for n, _ in
                lines_with(r"[\w.+-]+@[\w-]+\.\w+|\b[\w-]+\.myshopify\.com|admin\.shopify\.com/store/[\w-]+", body)]
    if kind == "note" and len(set(labels(body))) > 1:
        if labels(body)[0] != "Status":
            out.append("the Status line does not come first")
        out += [f"no {s} section" for s in ("Proven", "Assumed", "Next") if s not in labels(body)]
        out += [f"Next: \"{s[:50]}\" does not start with who does it, or No owner yet" for s in next_steps(body)
                if not re.match(r"\W*\w[\w .,'&/()@-]{0,40}\W{0,3}[:\uff1a]", s)]
    return out


def main():
    hook = json.load(sys.stdin)
    try:
        with open(hook.get("transcript_path") or "", encoding="utf-8", errors="replace") as f:
            transcript = f.readlines()
    except OSError:
        transcript = None
    answer = hook.get("last_assistant_message") or ""
    found = problems(sys.argv[1], answer, transcript or [])
    if transcript is None:                  # nothing to compare numbers with
        found = [p for p in found if not p.startswith("in nothing you read")]
    if not found:
        return
    text = "\n".join(f"- {p}" for p in found)
    if hook.get("stop_hook_active") or all(p.endswith(A_BIT_LONG) for p in found):
        print(json.dumps({"systemMessage": f"Check these yourself before using the text:\n{text}"}))
    else:
        print(f"The rules check found:\n{text}\nFix only these and give the whole text again. Do not mention the check.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
