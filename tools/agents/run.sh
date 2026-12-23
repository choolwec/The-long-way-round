#!/usr/bin/env bash
# Starts and looks after the agents that make the models. Run it in Git Bash on Windows, or any Linux or Mac terminal.
# The steps are in docs/models/README.md.
#   run.sh install             gets the `ant` program (Windows; elsewhere it prints how)
#   run.sh login | logout      signs in to Claude Console in the browser, or out again
#   run.sh setup               makes the agent and its environment
#   run.sh start JOB [DOLLARS] starts a job, with a spending limit (40 if not given)
#   run.sh status              every job: working or idle, and its cost so far
#   run.sh log JOB             the last things the agent said
#   run.sh fetch JOB|all       brings finished work into the branch models/JOB
#   run.sh say JOB TEXT        tells the agent something
#   run.sh limit JOB DOLLARS   changes the spending limit; a paused job goes on by itself
#   run.sh stop JOB            stops the agent; its saved work can still be fetched
set -e
cd "$(dirname "$0")/../.."
here=tools/agents
state=.agents
mkdir -p "$state/bin"
version=2.24.0
sum=5a09a9a1cab197ef3f171223a1534e0812cae797bd0f039f2f06ecb439616377

# A folder of its own for the sign-in, so that Claude Code never finds it and never bills to it.
config="$HOME/.long-way-round-agents"
mkdir -p "$config"
command -v cygpath >/dev/null && config=$(cygpath -m "$config")
export ANTHROPIC_CONFIG_DIR="$config"
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN ANTHROPIC_PROFILE ANTHROPIC_BASE_URL
[ -z "$TEST_URL" ] || export ANTHROPIC_BASE_URL="$TEST_URL" ANTHROPIC_API_KEY=test
export MSYS_NO_PATHCONV=1

ant=$(command -v ant || true)
[ -x "$state/bin/ant.exe" ] && ant="$state/bin/ant.exe"
die() { echo "$*" >&2; exit 1; }
need() { [ -n "$ant" ] || die "The ant program is missing: run $here/run.sh install"; }
session() { cat "$state/session-$1" 2>/dev/null || die "$1 has not been started"; }
jobs() { ls "$state" | sed -n 's/^session-//p'; }
known() { [ -e "docs/models/jobs/$1.md" ] || die "No such job: $1. There are: $(ls docs/models/jobs | sed 's/\.md$//' | tr '\n' ' ')"; }
budget() {
    case "$1" in ''|*[!0-9]*) die "The limit is a whole number of dollars" ;; esac
    echo "{\"type\":\"limit\",\"max_list_cost\":{\"amount\":\"${1}00\",\"currency\":\"USD\"}}"
}
# Bodies go through a file, because ant does not wait for a pipe.
body="$state/body.json"

case "$1" in
install)
    [ -z "$ant" ] || { "$ant" --version; exit; }
    case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
        curl -fL --retry 3 -o "$state/ant.zip" "https://github.com/anthropics/anthropic-cli/releases/download/v$version/ant_${version}_windows_amd64.zip"
        echo "$sum  $state/ant.zip" | sha256sum -c - || die "The download is not the file that was checked"
        unzip -o -q "$state/ant.zip" ant.exe -d "$state/bin"
        "$state/bin/ant.exe" --version ;;
    *) echo "Run: curl -fsSL https://platform.claude.com/install/ant.sh | sh" ;;
    esac ;;
login) need; shift; "$ant" auth login "$@" ;;
logout) need; "$ant" auth logout ;;
setup)
    need
    [ -e "$state/agent" ] || "$ant" beta:agents create --transform id -r < "$here/agent.yaml" > "$state/agent.new"
    [ -e "$state/agent" ] || mv "$state/agent.new" "$state/agent"
    [ -e "$state/environment" ] || "$ant" beta:environments create --transform id -r < "$here/environment.yaml" > "$state/environment.new"
    [ -e "$state/environment" ] || mv "$state/environment.new" "$state/environment"
    echo "Agent $(cat "$state/agent"), environment $(cat "$state/environment")" ;;
start)
    need; known "$2"
    [ -e "$state/agent" ] && [ -e "$state/environment" ] || die "Run $here/run.sh setup first"
    [ ! -e "$state/session-$2" ] || die "$2 is already running. To begin again, remove $state/session-$2"
    limit=$(budget "${3:-40}")
    branch=${BRANCH:-main}
    cat > "$body" <<EOF
{"agent":"$(cat "$state/agent")","environment_id":"$(cat "$state/environment")","title":"$2","budget":$limit,
"resources":[{"type":"github_repository","url":"https://github.com/choolwec/The-long-way-round","mount_path":"/workspace/game","checkout":{"type":"branch","name":"$branch"}}],
"initial_events":[{"type":"user.message","content":[{"type":"text","text":"Your job is $2. Read CLAUDE.md, docs/models/STANDARD.md and docs/models/jobs/$2.md in /workspace/game, then do that job to the end. Save with tools/agents/save.sh $2 after every finished model."}]}]}
EOF
    "$ant" beta:sessions create --transform id -r < "$body" > "$state/new"
    mv "$state/new" "$state/session-$2"
    echo "$2 started: $(cat "$state/session-$2"), limit USD ${3:-40}" ;;
status)
    need
    for j in $(jobs); do
        id=$(session "$j")
        printf '%-12s ' "$j"
        "$ant" beta:sessions retrieve --session-id "$id" --format json --transform '{status,cents:usage.list_cost.amount,limit:budget.max_list_cost.amount}' | tr -d ' \n{}"'
        "$ant" beta:sessions:events list --session-id "$id" --type session.status_idle --order desc --max-items 1 --format jsonl --transform 'stop_reason.type' -r | sed 's/^/  last stop: /'
        echo
    done ;;
log)
    need
    "$ant" beta:sessions:events list --session-id "$(session "$2")" --type agent.message --order desc --max-items "${3:-5}" --format jsonl --transform 'content.#.text' ;;
fetch)
    need
    [ "$2" != all ] || { for j in $(jobs); do bash "$0" fetch "$j" || true; done; exit; }
    known "$2"
    file=$("$ant" beta:files list --scope-id "$(session "$2")" --beta managed-agents-2026-04-01 --max-items -1 --format jsonl --transform '[created_at,id,filename]' | tr -d '[]" ' | grep ",$2\.bundle$" | sort | tail -1 | cut -d, -f2)
    [ -n "$file" ] || die "$2: nothing saved yet"
    "$ant" beta:files download --file-id "$file" -o "$state/$2.bundle" >/dev/null
    git fetch -q "$state/$2.bundle" "+models/$2:models/$2"
    echo "$2: $(git log --oneline "$(git merge-base "models/$2" "${BRANCH:-HEAD}")..models/$2" | wc -l | tr -d ' ') commits in models/$2, the last: $(git log -1 --format=%s "models/$2")" ;;
say)
    need
    text=$(printf '%s' "$3" | tr '\n"\\' " ' ")
    printf '{"events":[{"type":"user.message","content":[{"type":"text","text":"%s"}]}]}' "$text" > "$body"
    "$ant" beta:sessions:events send --session-id "$(session "$2")" --format json < "$body" >/dev/null
    echo "Sent" ;;
limit)
    need
    # Worked out first: an empty limit would take the limit away.
    limit=$(budget "$3")
    printf '{"budget":%s}' "$limit" > "$body"
    "$ant" beta:sessions update --session-id "$(session "$2")" --format json --transform status < "$body" ;;
stop)
    need
    printf '{"events":[{"type":"user.interrupt"}]}' > "$body"
    "$ant" beta:sessions:events send --session-id "$(session "$2")" --format json < "$body" >/dev/null
    echo "Stopped $2" ;;
*) sed -n '2,/^set -e/p' "$0" | sed '$d;s/^# \{0,1\}//' ;;
esac
