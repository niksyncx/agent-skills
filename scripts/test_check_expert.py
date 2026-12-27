#!/usr/bin/env python3
"""Checks for check_expert.py, run the way the hooks run it: JSON in on stdin, exit code out.

    python3 scripts/test_check_expert.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("check_expert.py")
DOCS, TOOL, SEEN = "https://docs.test/bulk", "https://www.tool.test/kit/", "https://only.test/in-results"
PROMPT = ("Make the nightly import finish in under ten minutes for a file of 200,000 rows. Start from app/jobs/import_job.rb and the "
          "last ten run logs. Use bulk upsert in batches, as in " + DOCS + ". Do not change the columns. "
          "It works when a benchmark on [sample file] shows the time and the row counts match before and after.")
GOOD = f"""**Words experts use**

| You said | Expert word | Means | Search for |
|---|---|---|---|
| slow | [N+1 queries]({DOCS}) | one trip to the database for each row | rails n+1 import |
| save all | [bulk upsert]({DOCS}#how) | add or update many rows at once | upsert_all batch size |

**How experts do it**

| Way | Right when | Cost | Source |
|---|---|---|---|
| Batches (standard) | the file fits the job | small change | [docs]({DOCS}) |
| Ready-made kit | many feeds | new dependency | [kit]({TOOL}) |

I would pick batches, the change is small.

```text
{PROMPT}
```

Which way do you want, 1 or 2?"""

SHUT = "https://shut.test/page"


def run(answer="", active=False, transcript=True, box=(), **more):
    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder, "t.jsonl")
        if transcript:
            tool = lambda i, name, **given: {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": i, "name": name, "input": given}]}}
            back = lambda i, text: {"message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "content": text}]}}
            rows = [{"message": {"role": "user", "content": "/expert import slow"}},
                    tool("a", "WebSearch", query="slow import"), back("a", f"{SEEN} talks about sharding"),
                    tool("b", "WebFetch", url=DOCS), back("b", "Avoid an N+1 query. Use a bulk \"upsert\"."),
                    tool("c", "Agent", prompt="read the kit page"), back("c", f"I read {TOOL} and it does staging tables."),
                    tool("d", "WebFetch", url=SHUT), back("d", "The server returned HTTP 403 Forbidden.\n\nThe response body was not retrieved."),
                    {"type": "system", "content": "no message here"}, "not a dict", *box]
            log.write_text("".join(json.dumps(r) + "\n" for r in rows) + "{broken\n", encoding="utf-8")
        hook = {"hook_event_name": "Stop", "last_assistant_message": answer, "stop_hook_active": active, "transcript_path": str(log), **more}
        return subprocess.run([sys.executable, SCRIPT], input=json.dumps(hook), capture_output=True, encoding="utf-8")


def search(tool="WebSearch", **given):
    return run(hook_event_name="PreToolUse", tool_name=tool, tool_input=given)


def limit(tool, given, searches=0, pages=0, later=False, args="faster", name="expert", **more):
    """A call after so many finished ones, in the /expert turn or in a later one."""
    done = [("WebSearch", {"query": "x"})] * searches + [("WebFetch", {"url": DOCS})] * pages
    rows = [{"type": "user", "promptId": "1", "message": {"content": f"<command-name>/{name}</command-name>\n<command-args>{args}</command-args>"}}]
    for n, (name, asked) in enumerate(done):
        rows += [{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": n, "name": name, "input": asked}]}},
                 {"type": "user", "promptId": "1", "message": {"content": [{"type": "tool_result", "tool_use_id": n, "content": "ok"}]}}]
    rows += [{"type": "user", "promptId": "2", "message": {"content": "way 1"}}] * later
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "t.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        hook = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given, "transcript_path": f"{folder}/t.jsonl", **more}
        return subprocess.run([sys.executable, SCRIPT], input=json.dumps(hook), capture_output=True, encoding="utf-8")


PASSES = {
    "good answer": GOOD,
    "small job": "Small job, no research needed: change the label in `Settings.jsx` from Save to Update. Go ahead?",
    "word from a subagent's page": GOOD.replace(f"[bulk upsert]({DOCS}#how)", f"[staging table]({TOOL})"),
    "two words in one cell": GOOD.replace("[bulk upsert]", "[Bulk Upserts / N+1 query]"),
    "addresses that are nobody's": GOOD.replace("Do not change", "Clone git@github.com:rails/rails.git, mail a@example.com, open http://localhost:3000. Do not change"),
}
STOPS = {
    "word without a link": (GOOD.replace(f"[bulk upsert]({DOCS}#how)", "bulk upsert"), "needs a link in every row"),
    "link only seen in search results": (GOOD.replace(TOOL, SEEN), f"did not open: {SEEN}"),
    "link to a page that refused": (GOOD.replace(TOOL, SHUT), f"did not open: {SHUT}"),
    "word nobody wrote": (GOOD.replace("[bulk upsert]", "[hyperloading]"), "nothing you read: hyperloading"),
    "a phrase put together from the page": (GOOD.replace("[bulk upsert]", "[upsert query]"), "nothing you read: upsert query"),
    "one way only": (GOOD.replace(f"| Ready-made kit | many feeds | new dependency | [kit]({TOOL}) |\n", ""), "at least two"),
    "a prompt nobody reads to the end": (GOOD.replace(PROMPT, PROMPT * 6), "Keep what changes the result"),
    "no prompt": (GOOD.replace(PROMPT, "import it faster"), "prompt is missing"),
    "a role in the prompt": (GOOD.replace("Make the nightly", "You are a senior Rails engineer. Make the nightly"), "gives Claude a role"),
    "no question": (GOOD.replace("Which way do you want, 1 or 2?", "I will start with 1."), "does not end by asking"),
    "nothing but talk": ("I looked into it and batches are best.", "table of expert words"),
    "a key": (GOOD.replace("[sample file]", "api_key=abc123def456"), "a key is in the answer"),
    "a shop": (GOOD.replace("[sample file]", "not-a-real-shop.myshopify.com"), "a shop's address"),
    "a customer in a small job": ("Small job, no research needed: tell sam@tea.test it is done. Go ahead?", "an email"),
}

if __name__ == "__main__":
    failed = []
    for name, answer in PASSES.items():
        r = run(answer)
        if r.returncode or r.stdout or r.stderr:
            failed.append(f"should pass: {name}: {r.stdout}{r.stderr}")
    for name, (answer, expected) in STOPS.items():
        r = run(answer)
        if r.returncode != 2 or expected not in r.stderr or "Traceback" in r.stderr:
            failed.append(f"should stop: {name}: {r.returncode} {r.stderr}")
    r = run(STOPS["no question"][0], active=True)
    if r.returncode or "does not end" not in json.loads(r.stdout)["systemMessage"]:
        failed.append(f"a second round must only tell the user: {r}")
    box = {"message": {"role": "assistant", "content": [{"type": "tool_use", "id": "e", "name": "mcp__ccd_turn__wrap_up", "input": {"ask": "Which way?"}}]}}
    typed = {"message": {"role": "user", "content": "<command-name>/expert</command-name>"}}
    if run(STOPS["no question"][0], box=[box]).returncode or run(STOPS["no question"][0], box=[box, typed]).returncode != 2:
        failed.append("the question may stand in the app's box, but not in the box of an earlier request")
    if run(GOOD.replace(TOOL, SEEN), transcript=False).returncode:
        failed.append("without a transcript, links cannot be checked")
    if run("Waiting for the pages.", background_tasks=[{"type": "subagent", "status": "running"}]).returncode:
        failed.append("an answer that is still waiting for a subagent is not checked")
    for asked, code in ((search(query="shopify stock sync batch size"), 0), (search(query="why is not-a-real-shop.myshopify.com out of stock"), 2),
                        (search(query="who is sam@tea.test"), 2), (search("WebFetch", url="https://user:pa55word@files.test/a.csv"), 2),
                        (search("WebFetch", url="https://not-a-real-shop.myshopify.com/products.json"), 0)):
        if asked.returncode != code or "Traceback" in asked.stderr:
            failed.append(f"search guard: {asked}")
    ask, page, helper = {"query": "x"}, {"url": DOCS}, {"prompt": f"Read {DOCS} and {TOOL}"}
    for name, r, code in (("fifth search", limit("WebSearch", ask, searches=4), 0), ("sixth search", limit("WebSearch", ask, searches=5), 2),
                          ("page after five searches", limit("WebFetch", page, searches=5), 0), ("ninth page", limit("WebFetch", page, pages=8), 2),
                          ("ninth page through a helper", limit("Agent", helper, pages=8), 2), ("helper without pages", limit("Agent", {"prompt": "read the code"}, pages=8), 0),
                          ("third quick search", limit("WebSearch", ask, searches=2, args="quick faster"), 2), ("sixth deep search", limit("WebSearch", ask, searches=5, args="Deep faster"), 0),
                          ("deep has an end too", limit("WebFetch", page, pages=35, args="deep faster"), 2), ("typed with the plugin name", limit("WebSearch", ask, searches=5, name="syncx:expert"), 2), ("inside the helper", limit("WebFetch", page, pages=8, agent_id="h"), 0), ("after the pick", limit("WebSearch", ask, searches=9, later=True), 0)):
        if r.returncode != code or "Traceback" in r.stderr:
            failed.append(f"search limit: {name}: {r}")
    print("\n".join(failed) or f"ok, {len(PASSES) + len(STOPS) + 21} checks")
    sys.exit(bool(failed))
