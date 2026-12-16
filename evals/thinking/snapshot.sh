#!/bin/sh
# Run an evaluation series on a frozen copy of the code (a git worktree at a commit), results in this repository.
#   evals/thinking/snapshot.sh [COMMIT]   -> prints the worktree path; then, for example:
#   DT_EVAL_RAW="$PWD/evals/results/thinking-raw" python3 <worktree>/evals/thinking/run.py SCENARIO ARM --tag=T
# Editing the live tree during a series once crashed 18 runs at import (07/12).
set -e
repo=$(cd "$(dirname "$0")/../.." && pwd)
commit=${1:-HEAD}
sha=$(git -C "$repo" rev-parse --short "$commit")
dest="${TMPDIR:-/tmp}/deepthinkai-bench-$sha"
[ -d "$dest" ] || git -C "$repo" worktree add --detach "$dest" "$sha" >/dev/null
echo "$dest"
