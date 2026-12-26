#!/usr/bin/env python3
"""
check.py - checks a finished answer against our rules, without a model.

Each skill runs it from a Stop hook: python3 check.py reply|note|change|human
The hook's JSON comes in on stdin. Nothing wrong: exit 0, and it cost no tokens.
Something wrong: exit 2, and Claude gets the list and fixes the answer once.
What is still open after that goes to the user, never into another round.
"""
import json
import re
import sys

from humanize import KEEP_RE, SHAPES, STOCK_RE

SECRET_RE = re.compile(
    r"(?i:\b[\w-]*(?:api[_-]?key|secret|token|pass(?:w(?:or)?d)?|pwd)[\"'`]?\s*[=:]\s*[\"'`]?)(?![\[<*])(?=\S*\d)[\w./+-]{8,}"
    r"|\b(?:sk|pk|rk)[-_](?:live|test|ant|proj)[-_]\w{8,}|\bshp(?:at|ca|pa|ss)_\w{8,}|\bAKIA[0-9A-Z]{16}\b"
    r"|\bgh[pousr]_\w{20,}|\bxox[abprs]-[\w-]{10,}|\beyJ[\w-]{10,}\.[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY")
FACT_RE = re.compile(r"https?://[^\s)>\]`\"']+|(?<![\w.,/*-])[A-Za-z]{0,6}[-_]?\d(?:[\w,.:/]|-(?![a-z]{2}))*(?!\*)")
# Not facts to look up: dates and times, which get converted, and 100, as in 100%.
USUAL_RE = re.compile(r"\d{4}-\d\d-\d\d(?:T.*)?|\d{1,2}/\d{1,2}/\d{2,4}|(?:19|20)\d\d|\d{1,2}[:.]\d\d(?::\d\d)?[ap]m|\d{1,2}:\d\d(?::\d\d)?|100")
SECTION = r"(?m)^\W*(Status|Proven|Assumed|Next)\b"


def facts(text):
    """Links and anything with three digits or more, as written. Masked parts such as ***-016 are left out."""
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", text)      # bold is not masking
    found = (p.rstrip(".,:;/-") for m in FACT_RE.findall(text)
             for p in ([m] if "//" in m else re.split(r"/|,(?!\d{3}(?!\d))|(?<=\d)-(?=\d)", m)))
    return {f for f in found if sum(c.isdigit() for c in f) > 2 or "//" in f if not USUAL_RE.fullmatch(f)}


def unseen(wanted, transcript):
    """Which of these appear in nothing the user typed and no tool returned."""
    left = {f: f.replace(",", "").lower() for f in wanted}
    for line in transcript:
        if not left:
            break
        if '"type":"assistant"' not in line:
            line = line.replace(",", "").lower()
            left = {f: s for f, s in left.items()
                    if s not in line or not re.search(r"(?<!\d)" + re.escape(s) + r"(?!\d)", line)}
    return left


def number(fact):
    digits = fact.replace(",", "")
    return float(digits) if re.fullmatch(r"\d+(?:\.\d+)?", digits) else None


def made_up(text, transcript):
    """Facts from nowhere. A sum or a difference of two numbers in the same text is fine."""
    values = {number(f) for f in facts(text) | set(re.findall(r"\b\d+\b", text))} - {None}
    odd = unseen(facts(text), transcript)
    return sorted(f for f in odd if number(f) is None or not any(
        a + b == number(f) or a - b == number(f) for a in values for b in values if number(f) not in (a, b)))


def last_prompt(transcript):
    """What the user typed last."""
    for line in reversed(transcript):
        if '"type":"user"' in line:
            entry = json.loads(line)
            content = (entry.get("message") or {}).get("content")
            if isinstance(content, list):
                content = "\n".join(b.get("text", "") for b in content if b.get("type") == "text")
            if content and not entry.get("isMeta") and not entry.get("isCompactSummary"):
                return content
    return ""


def lines_with(pattern, text):
    return [(text[:m.start()].count("\n") + 1, m[0]) for m in re.finditer(pattern, text)]


def for_the_reader(answer):
    """The part that gets pasted: a long code block or quote, or else the first long part between --- lines."""
    quote = "\n".join(re.findall(r"(?m)^> ?(.*)$", answer))
    parts = re.findall(r"(?ms)^```\w*\n(.*?)^```", answer) + [quote] + re.split(r"(?m)^-{3,}[ \t]*$", answer)
    return next((p.strip() for p in parts if len(p.split()) >= 40), answer.strip())


def problems(kind, answer, transcript):
    body = for_the_reader(answer) if kind in ("reply", "note") else answer
    blank = lambda m: re.sub(r"[^\n]", "~", m[0])
    prose = re.sub(r'"[^"\n]+"|\u201c[^\u201d\n]+\u201d|(?m:^>.*$)', blank, KEEP_RE.sub(blank, body))   # not code, links or quotes
    out = [f"line {n}: a long dash. Use a full stop or a comma" for n, _ in lines_with("\u2014|(?<= )\u2013(?= )", prose)]
    out += [f"line {n}: this looks like a key or token. Put [cut] in its place" for n, _ in lines_with(SECRET_RE, answer)]
    odd = made_up(SECRET_RE.sub("", body), transcript)      # never repeat a key
    if kind == "change":
        odd = [f for f in odd if "//" in f]                 # an example may bring its own numbers
    if odd:
        out.append(f"in nothing you read or were told: {', '.join(odd)}. Correct it, or keep it if you worked it out")

    if kind == "reply" and len(body.split()) >= 40:
        words = len(body.split())
        if words > 200:
            out.append(f"{words} words. The limit is 200")
        if "`" in body:
            out.append("backticks. A mail client shows them as they are")
        shown = re.sub(r'https?://\S+|"[^"\n]+"', blank, body)
        out += [f"line {n}: {w} is a name from our code. Say what it does, or quote it if the customer sees it" for n, w in lines_with(r"\b[a-z]+(?:_[a-z0-9]+)+\b", shown)]
        out += [f"line {n}: {w} is a blank. Fill it in or say it in plain words" for n, w in lines_with(r"\[[^\]\n]{2,60}\](?!\()", body)]
        out += [f"line {n}: \"{w}\" says nothing. Cut it" for n, w in lines_with(r"(?i)thanks? (?:you )?for your patience|i(?:'ve| have) escalated", body)]

    if kind == "note" and len(set(re.findall(SECTION, body))) > 1:
        if re.findall(SECTION, body)[0] != "Status":
            out.append("the Status line does not come first")
        out += [f"no {s} section" for s in ("Proven", "Assumed", "Next") if s not in re.findall(SECTION, body)]
        steps = re.findall(r"(?m)^[-*] +(.+)$", re.split(r"(?m)^\W*Next\b", body)[-1])
        out += [f"Next: \"{s[:50]}\" does not start with who does it, or No owner yet" for s in steps if not re.match(r"\W*[A-Z][\w .,'&/()-]{1,40}\W{0,3}:", s)]
        out += [f"line {n}: a shop's address or an email. Mask it" for n, _ in lines_with(r"[\w.+-]+@[\w-]+\.\w+|\b[\w-]+\.myshopify\.com", body)]

    if kind == "human":
        draft = last_prompt(transcript)
        long_words = lambda t: set(re.findall(r"[a-z]{5,}", t.lower()))
        if len(long_words(body) & long_words(draft)) < len(long_words(body)) / 3:
            return []                       # the answer is not the cleaned text, that went into a command
        kept = facts(draft) | set(re.findall(r"`[^`\n]+`", draft))
        lost = sorted(k for k in kept if k.replace(",", "") not in answer.replace(",", ""))
        if lost:
            out.append(f"in the draft but not in your answer: {', '.join(lost)}")
        out += [f"line {n}: \"{w}\" is a stock phrase" for n, w in lines_with(STOCK_RE, prose) if " " in w]   # single words can be right
        out += [f"line {n}: {name}. {fix}" for shape, name, fix in SHAPES for n, _ in lines_with(shape, prose)]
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
    if hook.get("stop_hook_active"):
        print(json.dumps({"systemMessage": f"Check these yourself before using the text:\n{text}"}))
    else:
        print(f"The rules check found:\n{text}\nFix only these and give the whole text again. Do not mention the check.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
