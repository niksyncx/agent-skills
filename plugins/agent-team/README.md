# Agent team

A small team of Claude Code agents that takes one issue to a checked pull request, and
merges it after your yes. Each role can only do its own part, so the agent that writes
the code never judges it, and the one that judges it never merges it.

Use it for work worth half an hour or more. A small fix is quicker and cheaper in one
ordinary session.

| role | does | can't |
|---|---|---|
| Engineering Manager | claims the issue, briefs the Executor, calls the Checker | push, merge |
| Executor | writes the code in its own worktree, opens the pull request | merge, judge its own work |
| Checker | runs the change, answers PASS or FAIL with proof | fix anything |
| Lander | tests the exact commit, asks you, merges it | fix code, merge without a yes |

Five more are there for later: Researcher, Backlog, Formalizer, Scout and Perf Demon.
Start with the four above. Add one when the team has landed five pull requests without
a rescue.

## Install

```
/plugin marketplace add niksyncx/agent-skills
/plugin install agent-team@syncx-agent-skills
```

It is separate from the `syncx` plugin. Installing one does not install the other.
It needs `git`, `jq` and the GitHub command line tool `gh`, signed in.

## Use it

1. Once per repo, run `/agent-team:setup` and commit the file it writes. It lists the
   checks the Lander runs before a merge.
2. Open the Engineering Manager and tell it which issue, and the one
   command that proves it is done:

   ```bash
   AGENT_TEAM=1 claude --worktree team-manager --agent agent-team:engineering-manager
   ```
3. When it says a pull request is ready, open the Lander and tell it the number:

   ```bash
   AGENT_TEAM=1 claude --worktree team-lander --agent agent-team:lander
   ```
4. Claude Code stops before the merge and asks you. That yes covers one commit.

## Limits on a job

| limit | what happens |
|---|---|
| one command that proves it is done | Without it there is no claim, so the job cannot start. `team-land` runs it again on the exact commit |
| 1,500 changed lines, or `maxLines` in the project's file | `team-land` stops. If you say it is fine, the merge question says it is over the limit |
| 90 minutes, and three tries at the proof | The Executor stops. This one is only a rule |

A job that stops is parked: the issue gets a comment with what was tried and the one
thing you have to decide, and it is free again.

## What is locked, and what is only a rule

| | how firm |
|---|---|
| A merge with `team-land` asks you | Claude Code asks, in auto mode too |
| A role cannot push to the main branch, merge, approve, deploy or read `.env` | A guard refuses. It stops accidents, not a determined agent: a push hidden in another script gets past it |
| One claim per issue | Git refuses the second |
| The commit that was tested is the one that merges | `team-land` and GitHub both check |
| A pull request cannot loosen its own checks | They are read from the main branch |

Protect the main branch on GitHub as well, if your plan allows it. The guard leaves
your ordinary sessions alone, but it does run before most commands, for about 13 ms.

## What it costs

Several agents work on one job, so it uses more of your plan than one session does.
Nobody polls or loops: an agent that checks for work every hour can cost more than the
work. A claim lasts six hours, so a pause for the five-hour limit does not lose it.

## Where it comes from

The idea is Lauren Tan's org chart of agents,
[posted in December 2026](https://x.com/poteto/status/2138126085673914706). The prompts
behind that chart are not public. The roles, claims and landing here are our own.

## Changing it

Run the test. It takes under a minute and touches nothing on GitHub:

```bash
plugins/agent-team/scripts/test.sh
```
