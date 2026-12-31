---
name: "investigate"
description: "Find out what is true about a Stock-Sync or Shopify case before anyone acts on it or replies. Use when asked what is going on, why something happened, whether a plan, charge, feed or product is really in some state, what an API result or error means, \"can I tell the customer\", \"is this confirmed\", or for a message that asks Shopify, a supplier or a colleague to cancel, refund, change or confirm something. Not for writing the customer reply (support-reply), the team note (internal-note) or fixing code."
hooks:
  Stop:
    - hooks:
        - type: command
          command: python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check.py" investigate
          once: true
---

# Investigate

The expensive mistake is a guess that turned into a fact two steps ago. Everybody
after that builds on it. So say what is known, what is not, and what would settle it.

A plain lookup with one possible answer needs none of this. Answer it and stop.

## 1. Before looking

- **Name the question and the decision that hangs on it.** "Is the plan active?" is
  a question. "Cancel the plan" is an action that already assumes the answer. Three
  questions on one card? Take them one by one, each gets its own status.
- **Keep the question as it was asked**, with its date, amount and record. An answer to
  an easier question beside it does not count.
- **Write at least two answers that could both be true**, and for each the result
  that would prove it wrong. The dull one counts: the check itself failed.

## 2. Look

- **Run the cheapest read-only check that tells the answers apart.** One that fits
  all of them is not evidence, however good it looks.
- **What you were told is already old.** Numbers and examples on a card are from the
  day it was written. Look up that same example in the newest run or record first.
  It may have been fixed, or changed into something else.
- **"Can the app do X?"** Run the real function on the values from the case, on your own
  computer, never on production. Reading the code comes second, the help text last.
- **Empty is not "no".** `null`, `[]`, 0 rows, "not found" and "none active" can also
  mean the call failed, the wrong place was asked, or this kind of record never
  shows up there. Read what the docs say an empty result means. Read the code that
  prints the message. Then run the same check on a record you know is there, **of
  the same kind**: a yearly plan against a yearly plan, a closed store against a
  closed store. Cannot run it yourself? Then name that comparison under `Next`, with
  another check beside it if you have a more direct one.
- **Two sources disagree? That is the finding.** Say so. Do not pick the one that
  fits. Whoever owns the system settles it.
- **A clue is not a status.** An email, a label on a screen, a missing log line or the
  name of a function you did not open points somewhere. It does not show the state of
  the record.
- Never change anything to find something out, unless the user said yes to that.

For Shopify, use two different kinds of source, and give the date or API version:

| Source | Worth |
|---|---|
| A read-only check on the real record | Best, once you know what it covers |
| shopify.dev docs for the version in use, and its changelog | What should happen |
| help.shopify.com | What merchants are told, often without the exceptions |
| community.shopify.dev, a post by staff | Good for gaps in the docs. Check its date |
| community.shopify.dev, anybody else | A lead. Try it yourself |
| Shopify Support | Settles one store's billing. Ask whether they looked at the record or quote the policy |

Open single forum threads, do not crawl. No shop names, emails or keys in a search.

## 3. Ask what is true before asking for a change

A message to Shopify, a supplier or a colleague starts with the open question: "Is
plan 123 still active, and will it be charged on 14 October?" Only then "if so,
please cancel it". Give them both sources that disagree. Asking for the change first
gets you a process, not an answer.

This holds when the user asks for the message and only mentions the change. Put the
question first anyway, and tell them in one line, outside the message, what nobody
has checked yet.

## 4. Have it checked

Do this when the answer goes to a customer, a supplier or a manager, or when somebody
will spend money, cancel or delete on the strength of it.

Start one fresh agent with the Agent tool. Give it the question and the raw evidence,
word for word. **Leave out your answer and your reasoning.** Mask names and keys.
Ask it:

> Which answers fit this evidence, and what in it speaks against each? What is
> assumed but not shown? Name the one read-only check that would settle it, and what
> each result would mean. If the evidence already settles it, say so.

**It points, the check decides.** It is a model too and shares your blind spots.

- It names a read-only check you can run? Run it. The result sets the status.
- You cannot run it? That check goes first under `Next`, and the status stays what the
  evidence you have supports.
- It doubts something a real check already showed? The check stands. Its doubt alone
  never turns Proven into Unknown, and its agreement never turns Likely into Proven.

No Agent tool? Say that nobody checked it.

## 5. Answer

Start with the answer in one or two sentences, and what the user can safely do or say
now. Then only the lines that matter:

```
Proven: [fact, and the check or record that shows it]
Likely: [what you think, and what could still make it wrong]
Unknown: [what nobody has checked]
Next: [the one check or question that settles it, ready to run or send]
```

- "I don't know yet" is a good answer. A confident wrong one costs a day. But when a
  real check settled it, say so plainly and do not hedge.
- **New evidence against something said earlier?** First line: what was said, that it
  was wrong, and who has to be told.
- Policy and record are two facts. "Should not be charged" is not "will not be charged".
- Never a key or token, no em dashes. Mask the shop, its ID is enough.

When it is settled, `support-reply` writes to the customer and `internal-note` to the team.
