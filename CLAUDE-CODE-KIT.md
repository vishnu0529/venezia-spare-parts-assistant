# Claude Code advanced kit (9 features from Tech With Tim's guide)

Copy `.claude/` and `scripts/` into your repo root, then:

```bash
chmod +x .claude/hooks/*.sh scripts/*.sh
```

| # | Feature | What's in this kit | How to use |
|---|---------|--------------------|------------|
| 1 | Custom subagents | `.claude/agents/code-reviewer.md`, `debugger.md` | "Use the debugger agent on this error…" or `/agents` to view |
| 2 | Skills | `.claude/skills/pr-review`, `smoke-test`, `ship-check` | `/pr-review main`, `/smoke-test https://staging-url`, `/ship-check staging`. `smoke-test` and `ship-check` have `disable-model-invocation: true`, so only you can trigger them |
| 3 | Hooks | `.claude/settings.json` + `.claude/hooks/` | Automatic: blocks `rm -rf`, force-push, `DROP TABLE` etc.; formats files after each edit (prettier / ruff / black if installed) |
| 4 | MCP servers | — | `claude mcp add --transport http <name> <url>` then `/mcp` to authenticate. The video uses Granola (sponsor); only add one you actually use (GitHub, Sentry, Neon all have MCP servers) |
| 5 | Git worktrees | `scripts/worktree.sh` | `scripts/worktree.sh new fix-login` → separate folder + Claude session; work two features in parallel without conflicts |
| 6 | Headless mode | `scripts/headless.sh` | `claude -p "…"` for scripts/CI. `--output-format json` + `jq`; `--allowedTools "Read,Grep,Glob"` for read-only |
| 7 | Checkpoints / rewind | built-in | `/rewind` (or Esc twice) to roll back code + conversation to an earlier point |
| 8 | Continue sessions | built-in | `claude --continue` (last session in this folder), `claude --resume` (pick from list or by ID) |
| 9 | Session naming / branching | built-in | `/rename <name>` then `claude --resume <name>`; `/branch` to fork the conversation before a risky change |

## Check it's working
- `/agents` lists code-reviewer and debugger
- `/` menu shows pr-review, smoke-test, ship-check
- `/hooks` shows the two hooks
- Ask Claude to run `git push --force` → it should be blocked

Note: features 7–9 are built into recent Claude Code versions; run `claude update` if a command is missing.
