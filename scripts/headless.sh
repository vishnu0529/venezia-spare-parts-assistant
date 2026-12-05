#!/usr/bin/env bash
# Headless Claude Code examples (feature 6). Run from your repo root.
# Usage: scripts/headless.sh explain-build | review-json | readonly-audit
set -euo pipefail

case "${1:-}" in
  explain-build)
    # Pipe a build log into Claude and get a plain-text diagnosis
    npm run build 2>&1 | tail -n 200 | claude -p "Explain why this build failed and give the exact fix."
    ;;
  review-json)
    # JSON output, parsed with jq (good for CI or n8n)
    git diff main...HEAD | claude -p "List bugs in this diff as JSON array of {file, line, issue}." \
      --output-format json | jq -r '.result'
    ;;
  readonly-audit)
    # Restrict tools to read-only so nothing can be changed
    claude -p "Audit this repo for hard-coded secrets and missing env vars. Report only." \
      --allowedTools "Read,Grep,Glob"
    ;;
  *)
    echo "Usage: $0 explain-build | review-json | readonly-audit"; exit 1 ;;
esac
