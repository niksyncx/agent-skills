---
name: "support-reply"
description: "Turn a finished Stock-Sync investigation into a reply the customer can act on. Use when drafting any customer-facing answer about a feed, profile, or import/export failure: escalations, \"why didn't this sync\", angry follow-ups, or handing findings to the support team to send. Not for internal notes or commit messages."
hooks:
  Stop:
    - hooks:
        - type: command
          command: python3 "${CLAUDE_PLUGIN_ROOT}/skills/human/check.py" reply
          once: true
---

# Support reply

Write the reply the customer can act on, the way a good support colleague would,
ready to paste. These are the rules that get missed:

- **200 words at most.** One sentence for the cause. They want it fixed, not
  explained.
- **The cause comes first**, or right after a one-line apology when we broke it or
  they had to ask again. No "thanks for your patience", no restating their
  question.
- **Only say what the run, the log or the config showed.** A generic answer that
  sounds right is the expensive mistake here: they act on it while the real cause
  keeps running. Not checked yet? Say so in plain words, "the test import is still
  running", never as a placeholder.
- **Answer every question they asked.** Group the ones that share a cause.
- **Keep apart what we fixed, what they must change and what their supplier must
  change.** Name the exact records and any deadline.
- **One number proves it.** "3 of your 4,812 rows were eligible" ends the
  argument. A second number is padding.
- **No names from our code.** `row_group` is "the setting that groups rows into
  one product". Names they can see in the app are fine, quoted exactly.
- **Never blame them.** "The grouping was pointed at the wrong column", not "you
  misconfigured it".
- No em dashes and no backticks. No keys or tokens, ever.

Use the names the request gives you. Anything only the sender needs to know goes
below the reply, under a `---` line, so the reply itself can be sent as it is.

If the answer depends on a diff or PR we shipped, use `explain-change` first to
understand it. The customer still gets one sentence of cause.
