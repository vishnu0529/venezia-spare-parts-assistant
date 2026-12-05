#!/usr/bin/env bash
# Parallel work with git worktrees (feature 5).
# Usage: scripts/worktree.sh new <branch>   -> creates ../<repo>-<branch> and opens Claude there
#        scripts/worktree.sh list
#        scripts/worktree.sh rm <branch>
set -euo pipefail
repo=$(basename "$(git rev-parse --show-toplevel)")

case "${1:-}" in
  new)
    b="$2"; dir="../${repo}-${b}"
    git worktree add -b "$b" "$dir"
    cd "$dir" && claude ;;
  list) git worktree list ;;
  rm)   git worktree remove "../${repo}-$2" ;;
  *)    echo "Usage: $0 new <branch> | list | rm <branch>"; exit 1 ;;
esac
