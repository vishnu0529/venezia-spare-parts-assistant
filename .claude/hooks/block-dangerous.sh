#!/usr/bin/env bash
# PreToolUse hook (Bash): blocks destructive commands. Exit 2 = block, stderr goes back to Claude.
cmd=$(jq -r '.tool_input.command // ""')

patterns=(
  'rm -rf /'
  'rm -rf ~'
  'rm -rf \*'
  'git push .*--force'
  'git push .*-f( |$)'
  'git reset --hard'
  'DROP (TABLE|DATABASE)'
  'TRUNCATE '
  'railway (down|delete)'
  'mkfs'
  ':\(\)\{'
)

for p in "${patterns[@]}"; do
  if echo "$cmd" | grep -Eiq "$p"; then
    echo "Blocked by hook: command matches dangerous pattern '$p'. Ask the user to run it manually if intended." >&2
    exit 2
  fi
done
exit 0
