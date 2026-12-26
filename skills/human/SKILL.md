---
name: human
description: >-
  Last pass over a draft before anyone else reads it. Takes out em dashes, curly
  quotes and invisible characters, and lists stock AI phrases and templated
  sentences to reword. Use when the user says humanize, "does this sound like
  AI", "remove the em dashes" or "de-slop this", and before showing any Syncx
  customer reply, investigation write-up, release note, help-centre article, PR
  description or marketing post.
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/skills/human/humanize.py" *)
hooks:
  Stop:
    - hooks:
        - type: command
          command: python3 "${CLAUDE_PLUGIN_ROOT}/skills/human/check.py" human
          once: true
---

# human

Make the draft read as if a colleague wrote it, and change nothing it says.

- Say the point first. Cut sentences that only announce, sum up or reassure. Put
  stock phrases in plain words.
- Keep every fact, number, name, condition and quoted message exactly as it is.
  Never add a figure or an example to make it sound better.
- When a sentence is vague because a detail is missing, leave it and tell the user
  what is missing.
- No em dashes. A full stop usually reads better than a comma.
- Plain, not chatty.

Write the text once, as your answer. Anything you want to tell the user goes below
it, under a `---` line.

## When the text goes into a command

A commit message or a PR body does not need to be shown first. Send it through the
script on its way, so you write it once:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/human/humanize.py" <<'DRAFT' | git commit -F -
the message
DRAFT
```

The script turns dashes into commas, straightens quotes and takes out invisible
characters. It leaves code, links, indentation and line breaks alone. Put `@@`
around other text that must stay exactly as written: `@@it's not just slow@@`.

## If someone asks whether a text will be flagged as AI

Say that nobody can promise that. This applies our house style and nothing more.
