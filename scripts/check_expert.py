#!/usr/bin/env python3
"""
check_expert.py - checks an /expert answer without a model. SKILL.md runs it from two hooks, their JSON comes in on stdin.

PreToolUse: stops a search that would send a key, an email or a shop's address out, and any search over the
      limit of the level. Later turns in the same chat have no limit.
Stop: nothing wrong, exit 0, no tokens used. Something wrong, exit 2, and Claude fixes the answer once.
      What is still open after that goes to the user, never into another round.
"""
import json
import re
import sys

KEY = (r"(?i:\b[\w-]*(?:api[_-]?key|secret|token|passw(?:or)?d|pwd)[\"'`]?\s*[=:]\s*[\"'`]?)(?=[^\s\"'`]*\d)[^\s\"'`\[\]<>(){}*]{8,}"
       r"|(?i:\bbearer +)(?=\S*\d)[\w.~+/-]{8,}|://[^\s/:@]+:[^\s/@\[*]+@|\bshp(?:at|ca|pa|ss)_\w{8,}|\bAKIA[0-9A-Z]{16}\b"
       r"|\b(?:sk|pk|rk)[-_](?:live|test|ant|proj)[-_]\w{8,}|\bgh[pousr]_\w{20,}|\bxox[abprs]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY")
EMAIL = r"(?<![\w.+-])(?!git@)[\w.+-]+@(?!example\.)[\w-]+\.[a-z]{2,}"
SHOP = r"\b(?!example\.)[\w-]+\.myshopify\.com|admin\.shopify\.com/store/[\w-]+"
LINK = r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)"
URL = r"https?://[^\s)>\]|`\"']+"
SKIPPED = r"(?i)small job, no research needed"
LEVELS = {"quick": (2, 3, 150), "normal": (5, 8, 250), "deep": (25, 35, 500)}     # searches, pages, words in the prompt: as in SKILL.md


def private(text, shops=True):
    return [name for name, pattern in (("a key", KEY), ("an email", EMAIL), ("a shop's address", SHOP if shops else r"(?!)"))
            if re.search(pattern, text)]


def plain(url):
    return re.sub(r"^https?://(?:www\.)?", "", url.lower()).split("#")[0].rstrip("/.,;:")


def read_transcript(path):
    """What Claude opened (every tool's input and every subagent's report) and what it read. A search result is neither, nor is a page that
    refused. Last: whether the desktop app shows the question in its own box."""
    names, opened, read, asked = {}, [], [], False
    try:
        lines = open(path or "", encoding="utf-8", errors="replace")
    except OSError:
        return None
    with lines:
        for line in lines:
            try:
                message = json.loads(line).get("message") or {}
            except (ValueError, AttributeError):
                continue
            blocks = message.get("content") or []
            for b in [{"type": "text", "text": blocks}] if isinstance(blocks, str) else blocks:
                if b.get("type") == "tool_use":
                    names[b.get("id")] = b.get("name", ""), json.dumps(b.get("input"), ensure_ascii=False)
                    asked = asked or b.get("name", "").endswith("__wrap_up") and bool((b.get("input") or {}).get("ask"))
                elif b.get("type") == "tool_result":
                    name, given = names.get(b.get("tool_use_id"), ("", ""))
                    text = json.dumps(b.get("content"), ensure_ascii=False)
                    if name == "WebSearch" or b.get("is_error") or name == "WebFetch" and "The server returned HTTP " in text[:120]:
                        continue
                    read.append(text)
                    opened.append(given + text if name in ("Agent", "Task") else given)
                elif b.get("type") == "text" and message.get("role") == "user":
                    read.append(b.get("text", ""))
                    asked = asked and "<command-name>" not in read[-1]
                    if "<agent-message" in read[-1]:
                        opened.append(read[-1])
    return "\n".join(opened).lower(), "\n".join(read).lower(), asked


def looked(path):
    """The level, and the finished searches and pages in this /expert turn. None in any other turn, a typed message starts a new one."""
    turn, now, level, calls, searches, pages = None, None, "normal", {}, 0, 0
    try:
        lines = open(path or "", encoding="utf-8", errors="replace")
    except OSError:
        return None
    with lines:
        for line in lines:
            try:
                entry = json.loads(line)
                content = (entry.get("message") or {}).get("content") or ""
            except (ValueError, AttributeError):
                continue
            if entry.get("type") == "user":
                now = entry.get("promptId") or now
                if isinstance(content, str) and re.search(r"<command-name>/(?:[\w-]+:)?expert</command-name>", content):
                    turn, searches, pages = now, 0, 0
                    first = re.search(r"<command-args>\s*(\w+)", content)
                    level = first[1].lower() if first and first[1].lower() in LEVELS else "normal"
            for b in content if isinstance(content, list) else []:
                if b.get("type") == "tool_use":
                    calls[b.get("id")] = b.get("name"), b.get("input") or {}
                elif b.get("type") == "tool_result" and not b.get("is_error"):
                    tool, given = calls.get(b.get("tool_use_id"), ("", {}))
                    searches += tool == "WebSearch"
                    pages += links_in(tool, given)
    return (level, searches, pages) if turn and turn == now else None


def links_in(tool, given):
    return 1 if tool == "WebFetch" else len(set(re.findall(URL, given.get("prompt") or ""))) if tool == "Agent" else 0


def tables(text):
    """Each table as its rows, without the heading and the line under it."""
    found = re.findall(r"(?m)(?:^[ \t]*\|.*\n?)+", text)
    return [[r for r in t.strip().splitlines() if not re.fullmatch(r"[\s|:-]+", r)][1:] for t in found]


def same(text):
    """Case, plurals, dashes and marks do not matter."""
    return " " + " ".join(re.sub(r"(?<=\w{3})(?:ies|e?s|e|y)$", "", w) for w in re.findall(r"[^\W_]+", text.lower())) + " "


def unseen(term, read):
    """A cell can name two words, as in 'available / on hand'."""
    return any(part.strip() and part not in read for part in map(same, re.split(r"[/,()]|\b(?:and|or)\b", term)))


def problems(answer, transcript, level="normal"):
    out = [f"{what} is in the answer. Write [key], [email] or [shop]" for what in private(answer)]
    if re.search(SKIPPED, answer):
        return out
    fences = re.findall(r"(?ms)^[ \t]*(`{3,}|~{3,})[^\n]*\n(.*?)^[ \t]*\1", answer)
    prompt = max((body for _, body in fences), key=len, default="")
    outside = answer.replace(prompt, "") if prompt else answer
    words, ways = (tables(outside) + [[], []])[:2]
    terms = [re.search(LINK, row) for row in words]
    if len(words) < 2 or None in terms:
        out.append("the table of expert words needs a link in every row, to the page where you read the word")
    if len(ways) < 2 or not re.search(URL, "".join(ways)):
        out.append("the table of ways needs at least two that differ, with a source")
    if len(prompt.split()) < 40:
        out.append("the rewritten prompt is missing, or not in a code block")
    limit = LEVELS[level][2]
    if len(prompt.split()) > limit * 1.2:
        out.append(f"the prompt has {len(prompt.split())} words. Keep what changes the result, {limit} at most")
    if re.search(r"(?i)\b(?:you are|act as|acting as) (?:an?|the) [^.\n]{0,40}(?:expert|senior|engineer|specialist|professional|writer|developer)", prompt):
        out.append("the prompt gives Claude a role. Cut that sentence, the words and the proof do the work")
    if "?" not in outside.strip()[-400:] and not (transcript and transcript[2]):
        out.append("it does not end by asking which way to take")
    if transcript:
        opened, read = transcript[0], same(transcript[1])
        asked = {u.rstrip(".,;:") for u in re.findall(URL, answer) if not re.match(r"https?://(?:localhost|127\.|[\w.]*example\.)", u)}
        never = sorted(u for u in asked if plain(u) not in opened)
        if never:
            out.append(f"links to pages you did not open: {', '.join(never)}. Open them, or drop what they are for")
        missing = [m[1].strip("*`") for m in terms if m and unseen(m[1], read)]
        if missing:
            out.append(f"expert words that are in nothing you read: {', '.join(missing)}. Drop them, or open a page that uses them")
    return out


def main():
    hook = json.load(sys.stdin)
    if hook.get("hook_event_name") == "PreToolUse":
        tool, asked = hook.get("tool_name"), hook.get("tool_input") or {}
        found = private(asked.get("query") or asked.get("url") or "", shops="query" in asked)
        if found:
            print(f"This would send {' and '.join(found)} out. Search again without it.", file=sys.stderr)
            sys.exit(2)
        level, searches, pages = not hook.get("agent_id") and looked(hook.get("transcript_path")) or (None, 0, 0)
        if level and (searches >= LEVELS[level][0] if tool == "WebSearch" else links_in(tool, asked) and pages >= LEVELS[level][1]):
            print("That is enough searching for one request. Write the answer with what you have read.", file=sys.stderr)
            sys.exit(2)
        return
    if any(t.get("type") == "subagent" for t in hook.get("background_tasks") or []):
        return                              # not finished yet, only waiting
    path = hook.get("transcript_path")
    found = problems(hook.get("last_assistant_message") or "", read_transcript(path), (looked(path) or ["normal"])[0])
    if not found:
        return
    text = "\n".join(f"- {p}" for p in found)
    if hook.get("stop_hook_active"):
        print(json.dumps({"systemMessage": f"Check these yourself before you use the prompt:\n{text}"}))
    else:
        print(f"The /expert check found:\n{text}\nFix only these and give the whole answer again. Do not mention the check.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
