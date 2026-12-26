---
name: "internal-note"
description: "Write the internal note on an investigation: what was found, what is proven, what is still a guess, who holds it next. Use for handoffs, escalation notes, what-we-found summaries, shift handovers and Slack updates to the team. Not for anything the customer reads, that is support-reply."
hooks:
  Stop:
    - hooks:
        - type: command
          command: python3 "${CLAUDE_PLUGIN_ROOT}/skills/human/check.py" note
          once: true
---

# Internal note

A teammate who opens this cold should know in thirty seconds what is true, what is
not, and what they have to do.

```
Status: [what was reported, where it stands, what is due and when]

Proven:
- [what you read, and where: run, log line, config, or how much of a file]

Assumed:
- [what you think, and what would confirm it]

Next:
- [who, or No owner yet]: [what], [by when, if somebody set a date]
```

- **A guess never goes under `Proven`.** Someone builds on it and nobody checks
  again. Looked at 50 of 3,000 rows? Say 50. Nothing assumed? Write `Assumed:
  nothing, all of the above was read directly.`
- **Whatever would confirm an assumption is a step under `Next`.** So is any reply
  the customer is waiting for. Never make up an owner or a date.
- **When the note hands the case over, the steps belong to whoever gets it**, by name.
  `No owner yet` is only for what nobody has taken.
- **Use the real names** of fields, runs, profiles, suppliers and colleagues, with
  backticks around what a teammate will search for. Quote errors exactly.
- **Mask the shop:** its name, address and contact. The profile ID is enough to
  find it. Suppliers and colleagues keep their names, someone has to chase them.
- **Never a key or token.** Put `[cut]` in its place and add a step to rotate it and
  stop it being logged.
- One line per fact, each fact once. No story of how you got there, no em dashes.

The customer's version of this is `support-reply`.
