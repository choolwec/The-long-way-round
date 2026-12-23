#!/usr/bin/env bash
# Run by an agent in its sandbox: commits, and puts all its work in one file that can be collected.
#   tools/agents/save.sh <job> "<message>"
set -e
cd "$(dirname "$0")/../.."
job=${1:?job}
out=${OUT:-/mnt/session/outputs}
[ "$(git branch --show-current)" = "models/$job" ] || git switch -q "models/$job" 2>/dev/null || git switch -q -c "models/$job"
git config user.name >/dev/null || git config user.name "Model maker"
git config user.email >/dev/null || git config user.email "models@example.invalid"
# Where the job started: the newest commit that is not the agent's own.
start=.git/start-$job
[ -e "$start" ] || git rev-parse HEAD > "$start"
git add -A
git diff --cached --quiet || git commit -q -m "$job: ${2:-work so far}"
[ "$(git rev-parse HEAD)" != "$(cat "$start")" ] || { echo "Nothing to save yet"; exit 0; }
mkdir -p "$out"
git bundle create -q "$out/.$job.tmp" "$(cat "$start")..models/$job"
mv "$out/.$job.tmp" "$out/$job.bundle"
echo "Saved: $(git rev-list --count "$(cat "$start")..HEAD") commits, $(du -k "$out/$job.bundle" | cut -f1) kB"
