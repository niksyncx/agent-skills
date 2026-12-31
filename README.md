# Syncx agent skills

Five Claude Code skills: one finds out what is true, three write it up, one helps you
ask Claude better. They draft, you send.
A small script cleans up any other text, [without Claude](#clean-a-text-without-claude).

| command | what it does |
|---|---|
| `/investigate` | Finds out what is true about a case before anyone acts: proven, likely, unknown, next. Before it leaves your desk, a second agent names the check that would settle it. |
| `/support-reply` | Turns a finished investigation into a customer reply. 200 words at most, cause first, split by who fixes it. |
| `/internal-note` | Writes the same investigation up for the team: status, proven, assumed, next. |
| `/explain-change` | Explains a diff, branch or PR as plain text, for a reviewer or for somebody who does not read code. |
| `/expert` | Turns a rough request into the prompt an expert would write, then stops so you can [pick the way](#ask-better-with-expert). |

## How the rules are kept

Each skill is a page of rules for Claude. Whatever a script can check, a script
checks: when Claude finishes its answer, `scripts/check.py` reads it on your own
computer. No model is involved, so an answer with nothing wrong costs nothing.

| it looks for | in |
|---|---|
| long dashes, keys and tokens, https links that appear nowhere in the conversation | `/investigate` and the three writing skills |
| numbers of three digits or more that appear nowhere in the conversation | investigations, replies, notes |
| blanks such as `[name]` | replies |
| more than 200 words (list markers do not count), backticks, names from our code such as `row_group` | replies of 40 words or more |
| an email or shop address | notes |
| a missing section, a next step without an owner | notes with a Status, Proven, Assumed or Next label |
| a word without a source, a link that was never opened, no question at the end | `/expert`, with `scripts/check_expert.py` |

If it finds something, Claude gets the list and fixes the answer once. Whatever is
still open after that is shown to you, and it stops there. A reply of 201 to 220 words is
not sent back for its length alone, you only see a note.

It checks the first answer Claude finishes after a skill starts, not the rest of
your session, and not text that Claude puts straight into a command. It cannot read
pictures and cannot tell whether a statement is true. Read before you send.

## Ask better with /expert

Type `/expert` and your request in your own words. You get the words experts use,
each linked to a page Claude opened, the ways to do it, and a prompt to paste. It only
runs when you type it.

| type | searches | pages |
|---|---|---|
| `/expert quick ...` | 2 | 3 |
| `/expert ...` | 5 | 8 |
| `/expert deep ...` | 25 | 35 |

A search with a key, an email or a shop address in it is stopped before it goes out.
The script does not know a shop or a person by name, so leave those out yourself.

## Install

In a `claude` terminal:

```
/plugin marketplace add niksyncx/agent-skills
/plugin install syncx@syncx-agent-skills
```

In the Claude desktop app: Customize, Plugins, Add marketplace, paste
`niksyncx/agent-skills`, then Sync.

The scripts need `python3`. Claude Code is the only host these are tested on.

## Agent team, a separate plugin

A small team of agents that takes an issue to a checked pull request, and merges it
after your yes. It is not part of `syncx`, so you only get it if you install it:

```
/plugin install agent-team@syncx-agent-skills
```

[How it works](plugins/agent-team/README.md).

## Update

Every commit on `master` is a release. The terminal and the desktop app keep
separate copies, so if you use both, update both.

In a `claude` terminal, to get new ones without thinking about it, run `/plugin`,
open the Marketplaces tab, pick `syncx-agent-skills` and turn on auto-update. To
update by hand:

```bash
claude plugin marketplace update syncx-agent-skills
claude plugin update syncx@syncx-agent-skills
```

Then restart Claude Code.

In the Claude desktop app: Customize, Plugins, then Check for updates on the
`agent-skills` marketplace, or turn on Sync automatically there. Start a new chat
after an update, because an open one keeps the skills it started with.

The plugin has no version number on purpose. With one, a commit that forgets to
raise it never reaches anybody, and the updater still says you are up to date.

## Clean a text without Claude

`humanize.py` uses no model, no network and no packages. Clone this repository,
copy your text, and run this in your own terminal on a Mac:

```bash
pbpaste | python3 scripts/humanize.py | pbcopy
```

Then paste. It turns long dashes into commas, straightens quotes and takes out
invisible characters. It prints how much it changed and lists, with line numbers, the
phrases to reword and the dashes that became commas. It never swaps a word for you.

For a commit message, copy it, go to the repository you are working in, and give the
full path to this clone:

```bash
pbpaste | python3 ~/path/to/agent-skills/scripts/humanize.py | git commit -F -
```

It leaves code in backticks or fences, links, email addresses, indentation and line
breaks alone, apart from taking invisible characters out of them. Wrap anything else that must stay
exactly as written in `@@`, one line per pair:

```
in:   They wrote @@it's not just slow — it's broken@@ on Friday.
out:  They wrote it's not just slow — it's broken on Friday.
```

It applies our house style. It does not measure whether a person or a model wrote
something, and nothing it prints can promise how an AI detector will judge a text.
The invisible characters it takes out are stray zero-width spaces and the like,
which break search and copy-paste. They are not a watermark. Claude's text
watermark sits in the choice of words
([Anthropic, August 2026](https://www.anthropic.com/news/claude-text-watermark)),
and this script neither looks for it nor removes it.

## Customer data

Claude Code keeps every conversation, command and output as plain text under
`~/.claude/projects`. Terminal sessions are deleted after 30 days. Sessions from the
desktop app stay until you set `desktopSessionCleanupPeriodDays`
([docs](https://code.claude.com/docs/en/claude-directory#cleaned-up-automatically)).

Use placeholders for store, merchant and contact names, and never paste a key or
token. The check notices a key in a finished answer, but by then it is already in
that folder, so replace the key as well.

## Changing a skill

1. Edit `skills/<name>/SKILL.md`, `scripts/check.py` for what gets checked, or
   `scripts/slop.json` for the phrase list.
2. Run the two tests and the validator. They also run on every pull request:

   ```bash
   python3 scripts/test_humanize.py
   python3 scripts/test_check.py
   claude plugin validate .
   ```
3. If you changed what a skill tells Claude to do, compare it with and without the
   plugin. This uses your own Claude plan:

   ```bash
   claude plugin eval . --no-publish --scaffold
   ```

   `--scaffold` lets a case write its own made-up files first. To run the cases of one
   skill, add for example `--tag investigate`.

   The cases are in `evals/`. Everything in them is made up. Keep it that way,
   this repository is public.

## Licence

Nik Syarul Zaffi owns this. Only people who work at Syncx may use it, everybody else may look.
See [LICENSE](LICENSE).
