---
name: "explain-change"
description: "Explain a code change, diff, branch or PR as plain text a reader can follow. Use when the user asks what a change does, to walk through a diff or PR, to write a PR body or review note, or to hand a change to someone who did not write it. Text only, no HTML, no files."
hooks:
  Stop:
    - hooks:
        - type: command
          command: python3 "${CLAUDE_PLUGIN_ROOT}/skills/human/check.py" change
          once: true
---

# Explain change

Teach the change, do not narrate the diff. Output is text in the reply. No
HTML file, no artifact, no `/tmp` deliverable.

## Investigate before writing

1. **Find the change.** Working tree, `git diff`, a branch, a PR, or files the
   user pasted. Ambiguous? Pick the most likely one and say which in the first
   line. Do not stop to ask.
2. **Read around it.** Callers, tests, config, data models, docs. Trace the old
   path and the new path far enough to describe behaviour, not edits.
3. **Only claim what the source shows.** Anything inferred gets marked as
   inferred. A confident wrong mechanism is the expensive failure here, same as
   in `support-reply`.

## Who is it for

Decide this from the request before writing.

- **Someone who will review or maintain the code.** File paths, line references,
  names and a few quoted lines help them.
- **Anyone else**, such as support, sales or a customer. No code, file names, line
  numbers or class names. If the request passes on a question people ask, answer it
  in the first lines. Then say what they will see, with one worked example, and what
  they can tell a customer.

## Output shape

Open with the one thing to know, in two or three sentences and before any
heading: what behaves differently after this change, the worst it can cause, and
what the diff does not tell you.

Then use only the sections that help this reader, in this order:

**Background** - the parts of the system the change touches, and how they
behaved before. Nothing else about the system.

**Intuition** - the idea, before any code. One small concrete example, real
values. Show before and after when the contrast is the point.

**Code** - for reviewers only. The changes grouped by what they do, ordered by
execution flow, not by filename. Reference `path/to/file.py:42`. Quote only the
lines that carry the change. Never paste the whole diff.

**Consequences** - edge cases, trade-offs, what a reader will observe at
runtime, what is now easy or hard that was not before.

**Ask before merging** - for reviewers only. The questions the diff cannot answer,
if there are any. Anyone else gets one line on what is not confirmed yet.

## Length

Match the change. A small diff fits in 300 words, a migration takes more. Say a
thing once: if the opening covered it, do not repeat it under a heading. Padding
a section to look complete is worse than a missing one.

## Rules

- **No em dashes.** Comma or full stop.
- For a reviewer, backtick every identifier: file paths, line references,
  function and field names, commands, config keys.
- Plain prose. Explain jargon the first time it appears.
- No ASCII diagrams, no box drawing. If structure matters, use a short list or
  a small table.
- Code in fenced blocks, unchanged, exact.
- Distinguish observed from interpreted. "The retry loop now caps at 3" is
  observed. "This probably fixes the timeout reports" is interpreted, and say so.
