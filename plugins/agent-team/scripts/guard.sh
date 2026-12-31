#!/bin/bash
# The agent team's guard. Claude Code runs it before a tool call.
#
#   A team role    may push only agent/... branches. It can't merge, approve, deploy,
#                  read secrets, or change its own rules.
#   The Lander     may also run team-land. Its merge always asks the owner.
#   Anyone else    passes straight through, except that team-land merge still asks.
#
# It stops accidents, not a determined agent: a push hidden inside another script
# gets past it. scripts/test.sh has the cases it's meant to catch.

input=$(cat)
deny() { echo "team-guard: $1" >&2; exit 2; }
ask() {
  jq -nc --arg why "$1" \
    '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "ask", permissionDecisionReason: $why}}'
  exit 0
}

if ! fields=$(jq -er '@sh "role=\(.agent_type // "") helper=\(.agent_id // "") cmd=\(.tool_input.command // "") file=\(.tool_input.file_path // .tool_input.notebook_path // "") tool=\(.tool_name // "")"' <<<"$input" 2>/dev/null); then
  [ -z "${AGENT_TEAM:-}" ] || deny "couldn't read this call, so it's blocked."
  exit 0
fi
eval "$fields"

merging='team-land[[:space:]]+merge'
[[ "$cmd" =~ $merging ]] && lands=1 || lands=

# Set AGENT_TEAM when starting a session, and helpers of any other type count too.
if [ -z "${AGENT_TEAM:-}" ] && [[ "$role" != agent-team:* ]]; then
  [ -z "$lands" ] || ask "Merge to the main branch? Your yes covers this one commit."
  exit 0
fi

lander=
[ "$role" = agent-team:lander ] && [ -z "$helper" ] && lander=1

secret='(^|[/[:space:]=])\.(env|dev\.vars)(\.[A-Za-z]+)?([[:space:]]|$)'
case "$tool" in
  Read|Edit|Write|NotebookEdit)
    [[ "$file" =~ $secret && "$file" != *.env.example ]] && deny "that file holds secrets."
    if [ "$tool" != Read ]; then
      [[ "$file" =~ /\.claude/(hooks|agents|plugins|settings|agent-team\.json)|/\.git/ ]] && deny "the team can't change its own rules. Ask the owner."
    fi
    exit 0 ;;
esac

if [[ "$cmd" == *team-land* ]]; then
  [ -n "$lander" ] || deny "only the Lander's own session runs team-land."
  [[ "$cmd" == *--large* ]] && size=" It's over the size limit." || size=
  [ -z "$lands" ] || ask "Merge to the main branch?$size Your yes covers this one commit."
fi

[[ "$cmd" == *core.hooksPath* ]] && deny "the commit checks stay on."

# Each simple command on a line of its own, with quotes taken out. Commands handed
# to another shell are also split at their quotes, so what's inside is seen.
split() { printf '%s' "$1" | tr ';&|()`{}' '\n\n\n\n\n\n\n\n'; }
flat=${cmd//$'\\\n'/ }
flat=$(printf '%s' "$flat" | sed -E 's/[0-9]*>&[0-9]+//g; s/&>[[:space:]]*[^[:space:]]+//g')
lines=$(split "$(printf '%s' "$flat" | tr -d "\"'")")
nested='(^|[^[:alnum:]_])((ba|z|da)?sh[[:space:]]+-[a-z]*c|eval)([[:space:]]|$)'
[[ "$flat" =~ $nested ]] && lines+=$'\n'$(split "$(printf '%s' "$flat" | tr "\"'" '\n\n')")

lead='^((env|time|command|exec|nohup|sudo|xargs|eval|builtin|then|do|else|if|while|!)|[A-Za-z_][A-Za-z0-9_]*=[^[:space:]]*)[[:space:]]+'
git_call='^([^[:space:]]*/)?git(([[:space:]]+(-C|-c|--git-dir|--work-tree)[[:space:]]+[^[:space:]]+)|([[:space:]]+-[^[:space:]]+))*[[:space:]]+([a-z][a-z-]*)(.*)$'
gh_call='^([^[:space:]]*/)?gh([[:space:]]+(-R|--repo)[[:space:]]+[^[:space:]]+)*[[:space:]]+([a-z][a-z-]*)(.*)$'
branch='(refs/heads/)?agent/[A-Za-z0-9._/-]+'
push_ok="^[[:space:]]+((-u|--set-upstream)[[:space:]]+)?origin[[:space:]]+((HEAD|$branch):)?$branch[[:space:]]*\$"

check_push() {
  [[ "$1" =~ $push_ok ]] || deny "push only this way: git push -u origin HEAD:refs/heads/agent/issue-N-name (no quotes, no force)."
}

while IFS= read -r line; do
  line=${line#"${line%%[![:space:]]*}"}
  while [[ "$line" =~ $lead ]]; do line=${line:${#BASH_REMATCH[0]}}; done
  [ -n "$line" ] || continue

  if [[ "$line" =~ $git_call ]]; then
    sub=${BASH_REMATCH[6]} rest=${BASH_REMATCH[7]}
    case "$sub" in
      push) check_push "$rest" ;;
      commit) [[ "$rest " =~ [[:space:]](--no-verify|-n)[[:space:]] ]] && deny "the commit checks stay on." ;;
      worktree) [[ "$rest" =~ (remove|prune) ]] && deny "worktrees can hold unsaved work. Ask the owner before removing one." ;;
      stash) [[ "$rest" =~ (drop|clear|pop) ]] && deny "every worktree shares one stash. Leave it alone." ;;
      branch) [[ "$rest " =~ [[:space:]](-d|-D|--delete)[[:space:]] ]] && deny "ask the owner before deleting a branch." ;;
      update-ref|filter-branch) deny "ask the owner before rewriting history." ;;
      log|show|grep|tag|notes|merge|diff) ;;
      # A folder with a space in its name can hide the real command from the pattern above.
      *) [[ "$rest" =~ [[:space:]]push([[:space:]].*)?$ ]] && check_push "${BASH_REMATCH[1]}" ;;
    esac
  elif [[ "$line" =~ $gh_call ]]; then
    sub=${BASH_REMATCH[4]} rest=${BASH_REMATCH[5]}
    case "$sub" in
      pr)
        [[ "$rest" =~ ^[[:space:]]+merge ]] && deny "only the Lander merges, with team-land."
        [[ "$rest " =~ ^[[:space:]]+review.*[[:space:]](--approve|-a)[[:space:]] ]] && deny "only the owner approves." ;;
      api) [[ "$rest" =~ (/merge|/git/refs|/contents/|/rulesets|/protection|/collaborators|/dispatches|mergePullRequest|PullRequestAutoMerge|updateRef|createCommitOnBranch) ]] && deny "that call can change main or the repo's settings." ;;
      auth|secret|variable|ruleset|release|ssh-key|extension) deny "accounts and secrets are the owner's." ;;
      repo) [[ "$rest" =~ ^[[:space:]]+(edit|delete|rename|archive|sync|deploy-key) ]] && deny "the repo's settings are the owner's." ;;
      workflow) [[ "$rest" =~ ^[[:space:]]+(run|enable|disable) ]] && deny "ask the owner before starting a workflow." ;;
    esac
  fi

  [[ "$line" =~ (^|[[:space:]/])(wrangler|cf|vercel|netlify|fly|flyctl|heroku|shopify|sanity|cap|kubectl|terraform)[[:space:]](.*[[:space:]])?(deploy|publish|release|rollback|apply|delete|destroy|secret)([[:space:]]|$) ]] && deny "the team doesn't deploy."
  [[ "$line" =~ (npm|pnpm|yarn|gem|cargo)[[:space:]]+((run[[:space:]]+)?deploy|publish|push) ]] && deny "the team doesn't publish."
  [[ "$line" =~ ^([^[:space:]]*/)?claude[[:space:]] ]] && deny "only the owner starts sessions."
  [[ "$line" =~ $secret && "$line" != *.env.example* ]] && deny "that file holds secrets."
done <<<"$lines"
exit 0
