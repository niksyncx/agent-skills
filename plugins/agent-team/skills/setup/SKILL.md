---
name: setup
description: Gets a repo ready for the agent team by writing .claude/agent-team.json, the list of checks the Lander runs before a merge.
disable-model-invocation: true
---

Get this repo ready for the agent team. The team can't land anything without `.claude/agent-team.json` on the main branch.

1. Find the commands that prove a change here: look at the CI workflows first, then `package.json`, `Gemfile`, `Makefile` or their like, and the project's own rules.
2. Run each one once. Keep only commands that pass on the main branch now, finish by themselves, leave no changed files behind, and fail when something is wrong. A test command that passes when it ran no tests isn't a check.
3. Look at how the last ten pull requests were merged: a merge commit, a squash or a rebase.
4. Show the user the file and what each check took, then write it:

   ```json
   { "install": "npm ci", "checks": ["npm test", "npm run build"], "merge": "squash" }
   ```

   `maxLines` is optional too: how many changed lines a pull request may have before the owner has to agree, 1,500 unless you say otherwise. `install` is optional. It runs before the checks, in the Lander's own worktree.
5. Say whether GitHub protects the main branch. If it doesn't, say plainly that the guard stops accidents, not a determined agent.

Leave the commit to the user.
