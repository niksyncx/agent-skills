---
name: expert
description: "Turns a rough request into the prompt an expert would write: the words they use, how they do the job, then a choice before anything is built. Use for /expert."
argument-hint: "[quick or deep] [rough request]"
disable-model-invocation: true
disallowed-tools: Edit Write NotebookEdit
effort: medium
hooks:
  PreToolUse:
    - matcher: "WebSearch|WebFetch|Agent"
      hooks:
        - type: command
          command: python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_expert.py"
  Stop:
    - hooks:
        - type: command
          command: python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_expert.py"
          once: true
---

# Expert

Rough request: $ARGUMENTS

Write the prompt that someone who does this job every day would have written. Then stop.
I pick a way first, so no code, no draft and no full plan yet, even if the request says build.

**Small job?** When the way to do it is obvious (a rename, a typo, one known setting), or I say
skip, answer only "Small job, no research needed:" with the request made exact, and ask if you
should go ahead.

## Look first

A request that starts with quick or deep only sets the level with that word, it is not part of the
request. These are limits, stop sooner when nothing new turns up. On deep, keep going until then.

| Level | Searches | Pages | Words, ways | Prompt |
|---|---|---|---|---|
| quick | 2 | 3 | 3, 2 | 150 words |
| normal, no word given | 5 | 8 | 3 to 5, 2 to 4 | 250 words |
| deep | 25 | 35 | up to 8, up to 6 | 500 words |

1. Read what I already have: the files, data or drafts this touches.
2. Search with my words, short and broad. Open the best pages: official docs, source code,
   write-ups by people who do this work. Leave out list posts that only want clicks.
3. Search again with the words those pages use, and follow their links. That finds more than
   guessing words yourself.
4. Look for something ready-made before anything that has to be built.
5. When the job uses data about people, or data from a platform, look up whether the terms allow
   it. When a way depends on how a library or an API behaves, open the page or source that says so.

Never put a shop, customer, person, email or key in a search or in the prompt. Write [shop] or [key].

## Answer

These four parts, in plain words and short cells:

**Words experts use.** A table: what I said, the expert word exactly as a page you opened writes it
and linked to that page, what it means, a search phrase that finds better sources. Only words that
change what I would find or ask for.

**How experts do it.** A table: the way, when it is the right choice, what it costs or risks, the
source. The standard way first, then the less known ways experts pick. Only ways that fit this job
and really differ, a ready-made thing too. Then one line: which you would pick here and why.

**Your prompt.** In a code block, in full sentences, for the way you would pick. The goal and who it
is for, what to start from (real files, data, pages), the method in the expert words, the limits,
and one or two checks that can fail, so they prove it worked without your opinion or mine. No "you
are a senior expert", that does not make answers better. [Brackets] for what only I know.
Then read it as the one who has to do the job. Work that follows every line must pass the checks,
and what you did not read on a page is something to check first, not a fact.

**Pick one.** End by asking which way I want. When I answer, do the job with the prompt for that way.
