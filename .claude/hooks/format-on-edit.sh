#!/usr/bin/env bash
# PostToolUse hook (Edit|Write|MultiEdit): formats the file Claude just changed.
# Silently skips if the formatter is not installed.
f=$(jq -r '.tool_input.file_path // ""')
[ -z "$f" ] || [ ! -f "$f" ] && exit 0

case "$f" in
  *.ts|*.tsx|*.js|*.jsx|*.json|*.css|*.md)
    command -v npx >/dev/null && npx --no-install prettier --write "$f" >/dev/null 2>&1 ;;
  *.py)
    if command -v ruff >/dev/null; then ruff format "$f" >/dev/null 2>&1
    elif command -v black >/dev/null; then black -q "$f"; fi ;;
esac
exit 0
