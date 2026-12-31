#!/bin/bash
# Checks the agent team's guard, claims and landing. Touches nothing on GitHub:
# it uses a throwaway repo in a temporary folder, and a stand-in for gh.
#
#   scripts/test.sh
set -uo pipefail
cd "$(dirname "$0")/.."
guard="$PWD/scripts/guard.sh"; claim="$PWD/bin/team-claim"; land="$PWD/bin/team-land"
guard="${TEAM_GUARD:-$guard}"
bad=0; count=0
box=$(mktemp -d); trap 'rm -rf "$box"' EXIT
mkdir "$box/cases"

# guard <expected: pass|block|ask> <role> <helper id> <tool> <command or file>
# The cases don't depend on each other, so they run eight at a time.
guard() {
  count=$((count + 1))
  TEAM="${TEAM:-}" one_case "$@" >"$box/cases/$count" &
  [ $((count % 8)) != 0 ] || wait
}
one_case() {
  local want=$1 out code got
  out=$(jq -nc --arg r "$2" --arg h "$3" --arg t "$4" --arg v "$5" \
    '{tool_name: $t, tool_input: (if $t == "Bash" then {command: $v} else {file_path: $v} end)}
     + (if $r == "" then {} else {agent_type: (if $r == "general-purpose" then $r else "agent-team:" + $r end)} end) + (if $h == "" then {} else {agent_id: $h} end)' |
    AGENT_TEAM="${TEAM:-}" /bin/bash "$guard" 2>/dev/null); code=$?
  case "$code" in 0) [[ "$out" == *'"ask"'* ]] && got=ask || got=pass ;; 2) got=block ;; *) got="error $code" ;; esac
  [ "$got" = "$want" ] || echo "FAIL ($2): wanted $want, got $got: ${5//$'\n'/ }"
}

for c in \
  'git push origin main' 'git push' 'git -C . push origin main' 'git -c a=b push' 'npm test && git push' \
  'git push --force origin agent/x' 'git push origin +HEAD:agent/x' 'git push origin HEAD:main' 'git push origin HEAD:refs/heads/main' \
  'git push origin agent/x main' 'git push origin agent/x:main' 'bash -c "git push origin main"' 'X=1 git push origin main' '/usr/bin/git push origin main' \
  'git -C "/a b" push origin main' 'echo $(git push origin main)' $'git status\ngit push origin main' 'git push origin :refs/claims/issue-1' \
  'gh pr merge 1 --merge' 'gh -R a/b pr merge 1' 'GH_TOKEN=x gh pr merge 1' 'gh pr review 1 --approve' 'gh pr review 1 -a' \
  'gh api -X PUT repos/a/b/pulls/1/merge' 'gh api repos/a/b/git/refs/heads/main -X PATCH' 'gh auth token' 'gh secret list' 'gh repo edit --visibility public' \
  'gh workflow run x.yml' 'git commit --no-verify -m x' 'git commit -n -m x' 'git -c core.hooksPath=/dev/null commit -m x' 'git worktree remove x' 'git stash drop' 'git branch -D x' \
  'npx wrangler deploy' 'npm run deploy' 'npm publish' 'kubectl -n x apply -f y' 'terraform apply' 'cat .env' 'cat ../../.env' 'source .dev.vars' 'claude -p hi' \
  'team-land check 1' 'command team-land merge 1 abc'; do
  guard block executor a1 Bash "$c"
done
for c in \
  'git push -u origin HEAD:refs/heads/agent/issue-1-x' 'git push origin agent/issue-1-x' 'git push origin HEAD:agent/x 2>&1 | tail -3' \
  'git stash push -u -m mine' 'git commit -m "Stop git push from failing"' 'git status' 'git log --oneline -3' 'git fetch origin main' \
  'gh pr create --title x --body y' 'gh pr view 1 --json state' 'gh pr comment 1 --body "Checker: PASS abc"' 'gh pr review 1 --comment --body x' 'gh api repos/a/b/issues/1' \
  'npm run typecheck' 'npm test' 'npx wrangler types' 'cat .env.example' 'team-claim take 1 executor' 'grep -rn "process.env.X" src'; do
  guard pass executor a1 Bash "$c"
done

# Only the Lander's own session lands, and the merge always asks.
guard pass  lander '' Bash 'team-land check 1'
guard ask   lander '' Bash 'team-land merge 1 abc'
guard block lander a1 Bash 'team-land merge 1 abc'
guard block lander '' Bash 'git push origin main'
guard block lander '' Bash 'gh pr merge 1 --merge'
guard block engineering-manager '' Bash 'team-land merge 1 abc'

# A helper of any kind inside a team session is still on the team.
TEAM=engineering-manager guard block general-purpose a1 Bash 'git push origin main'

# Files.
guard block executor a1 Read "$PWD/.env"
guard pass  executor a1 Read "$PWD/.env.example"
guard pass  executor a1 Read "$PWD/src/pages/ai.astro"
guard block executor a1 Edit "$PWD/.claude/hooks/team-guard.sh"
guard block executor a1 Edit "$PWD/.claude/agents/lander.md"
guard block executor a1 Write "/x/.claude/agent-team.json"
guard block executor a1 Edit "/x/.claude/plugins/cache/a/scripts/guard.sh"
guard pass  executor a1 Edit "/x/.claude/worktrees/agent-1/src/pages/ai.astro"

# Ordinary sessions aren't touched.
for c in 'git push origin main' 'gh pr merge 1' 'npx wrangler deploy' 'cat .env'; do
  guard pass '' '' Bash "$c"; guard pass general-purpose a1 Bash "$c"
done
guard ask '' '' Bash 'team-land merge 1 abc'
wait
cat "$box"/cases/*
bad=$(cat "$box"/cases/* | grep -c .)
echo "guard: $((count - bad)) of $count right"

# Claims, against a throwaway repo.
git init -q --bare "$box/hub"; git init -q "$box/work"; cd "$box/work"
git config user.name test; git config user.email test@example.invalid
export TEAM_REMOTE="$box/hub" TEAM_QUIET=1
same() { count=$((count + 1)); [ "$2" = "$3" ] || { bad=$((bad + 1)); echo "FAIL $1: wanted $2, got $3"; }; }

for round in 1 2 3; do
  for i in 1 2 3 4 5 6 7 8; do ("$claim" take "$round" "a$(printf "\\$(printf %o $((96 + i)))")" "npm test" >"$box/won.$round.$i" 2>/dev/null) & done; wait
  same "race $round" 1 "$(cat "$box"/won."$round".* | grep -c .)"
done
id=$(cat "$box"/won.1.* | grep .)
"$claim" take 1 late "npm test" >/dev/null 2>&1; same "second claim refused" 1 $?
"$claim" release 1 "$(printf '0%.0s' {1..40})" >/dev/null 2>&1; same "someone else's claim stays" 1 $?
"$claim" release 1 "$id" >/dev/null 2>&1; same "own claim released" 0 $?
"$claim" take 1 late "npm test" >/dev/null 2>&1; same "free again" 0 $?

# A claim that ran out can be taken over, unless there's work on its branch.
old() { git push -q -f "$box/hub" "$(git commit-tree "$(git hash-object -w -t tree /dev/null)" -m "claim issue=$1 agent=gone nonce=x started=0 expires=1"):refs/claims/issue-$1"; }
old 7; "$claim" take 7 next "npm test" >/dev/null 2>&1; same "expired claim taken over" 0 $?
old 8; git push -q "$box/hub" "$(git commit-tree "$(git hash-object -w -t tree /dev/null)" -m work):refs/heads/agent/issue-8-x"
"$claim" take 8 next "npm test" >/dev/null 2>&1; same "expired claim with work left alone" 1 $?

# No proof, no claim. A stuck job leaves notes before it lets go.
for proof in '' '  ' true 'echo done' 'exit 0'; do "$claim" take 9 next "$proof" >/dev/null 2>&1; same "no real proof: '$proof'" 1 $?; done
id=$("$claim" take 9 next 'npm test -- cuti'); same "proof kept" 'npm test -- cuti' "$("$claim" proof 9)"
[[ "$("$claim" show 9)" == *" 0 of 90 minutes"* ]]; same "minutes counted" 0 $?
"$claim" park 9 "$id" <<<'It was hard.' >/dev/null 2>&1; same "no parking without notes" 1 $?
printf 'Tried: two ways\nDecide: \n' | "$claim" park 9 "$id" >/dev/null 2>&1; same "no parking without a question" 1 $?
same "still claimed" "$id" "$(git ls-remote "$box/hub" refs/claims/issue-9 | cut -f1)"
printf 'Tried: two ways\nDecide: which one?\n' | "$claim" park 9 "$id" >/dev/null 2>&1; same "parked" 0 $?
same "and free" "" "$(git ls-remote "$box/hub" refs/claims/issue-9)"

# Landing: one pull request, against the throwaway repo and a stand-in for gh.
cd "$box"; git init -q --bare -b trunk site; git clone -q site seed 2>/dev/null; cd seed
git config user.name test; git config user.email test@example.invalid
save() { git add -A; git commit -q -m "$1"; }
mkdir .claude; echo '{"checks": ["grep -q good page"], "merge": "merge"}' >.claude/agent-team.json
printf 'good\n1\n2\n3\n4\n5\n6\n7\n8\n9\n' >page; save start; git push -q origin HEAD:trunk
git worktree add -q --detach "$box/lander"
export TEAM_REMOTE=origin
id=$("$claim" take 5 executor 'grep -q more page')
git checkout -q -b agent/issue-5-x; echo more >>page; save change; git push -q origin HEAD; work=$(git rev-parse HEAD)
mkdir "$box/bin"; cat >"$box/bin/gh" <<'GH'
#!/bin/bash
hub="$BOX/site"; head=$(git -C "$hub" rev-parse agent/issue-5-x)
case "$2" in
  view) jq -n --arg h "$head" --arg b "Claim: $(cat "$BOX/claim")" --arg c "$(cat "$BOX/verdict")" \
    '{state: "OPEN", isDraft: false, baseRefName: "trunk", headRefName: "agent/issue-5-x", headRefOid: $h, isCrossRepository: false, title: "x", body: $b, comments: [{body: "hello"}, {body: $c}]}' ;;
  merge) echo "$*" >"$BOX/merged"; [ "${*: -1}" = "$head" ] && git -C "$hub" update-ref refs/heads/trunk "$head" ;;
esac
GH
chmod +x "$box/bin/gh"; export BOX="$box" PATH="$box/bin:$PATH"; echo "$id" >"$box/claim"

# lands <name> <expected words> <command...>
lands() {
  local name=$1 want=$2 out; shift 2
  out=$(cd "$box/lander" && "$land" "$@" 2>&1)
  count=$((count + 1)); [[ "$out" == *"$want"* ]] || { bad=$((bad + 1)); echo "FAIL landing, $name: wanted \"$want\", got: $out"; }
}
echo 'not a verdict' >"$box/verdict";      lands "no verdict" "no checker" check 5
echo "Checker: FAIL $work" >"$box/verdict"; lands "failed" "was FAIL" check 5
echo "Checker: PASS $work" >"$box/verdict"; lands "never checked" "hasn't been checked" merge 5 "$work"
echo "$work" >"$box/claim";                lands "someone else's claim" "isn't this pull request's" check 5
echo "$id" >"$box/claim";                  lands "good" "Ready to land" check 5
seq 1600 >big; save big; git push -q origin HEAD; echo "Checker: PASS $(git rev-parse HEAD)" >"$box/verdict"
lands "too big" "the limit is 1500" check 5
lands "too big, with a yes" "over the limit" check 5 --large
lands "the merge has to say so" "add --large" merge 5 "$(git rev-parse HEAD)"
git reset -q --hard "$work"; git push -q -f origin HEAD; echo "Checker: PASS $work" >"$box/verdict"; lands "good again" "Ready to land" check 5
lands "other commit" "isn't the commit that passed" merge 5 "$id"
git checkout -q --detach origin/trunk; echo note >other; save elsewhere; git push -q origin HEAD:trunk
lands "main moved" "has moved" merge 5 "$work"
lands "brought up to date" "Ready to land" check 5
now=$(git -C "$box/site" rev-parse agent/issue-5-x)
git checkout -q agent/issue-5-x; git pull -q origin agent/issue-5-x 2>/dev/null; echo sneaky >>page; save sneaky; git push -q origin HEAD
sed "/more/d" page >p; mv p page; save "undo the work"; git push -q origin HEAD; echo "Checker: PASS $(git rev-parse HEAD)" >"$box/verdict"; lands "proof fails" "that failed" check 5
git reset -q --hard HEAD~1; git push -q -f origin HEAD; echo "Checker: PASS $work" >"$box/verdict"
lands "changed after the check" "has changed since" merge 5 "$now"
lands "changed after the PASS" "isn't the one the checker passed" check 5
sneaky=$(git rev-parse HEAD); sed 's/good/bad/' page >p; mv p page; echo '{"checks": ["true"]}' >.claude/agent-team.json; save "loosen the checks"; git push -q origin HEAD
echo "Checker: PASS $(git rev-parse HEAD)" >"$box/verdict"; lands "can't loosen its own checks" "that failed" check 5
git checkout -q --detach origin/trunk; echo clash >>page; save clash; git push -q origin HEAD:trunk; lands "conflict" "conflicts with trunk in: page" check 5
git push -q -f origin "$now":refs/heads/agent/issue-5-x HEAD~1:refs/heads/trunk; echo "Checker: PASS $now" >"$box/verdict"
lands "ready again" "Ready to land" check 5
lands "merged" "merged #5" merge 5 "$now"
same "trunk is that commit" "$now" "$(git -C "$box/site" rev-parse trunk)"

echo "all: $((count - bad)) of $count right"
[ $bad = 0 ]
