---
name: ship-check
description: Pre-deploy checklist for staging or production.
argument-hint: "staging|production"
disable-model-invocation: true
---

Environment: $ARGUMENTS

1. Tests pass and the build succeeds locally.
2. Every env var used in code (search for `process.env` / `os.environ`) is listed in `.env.example`.
3. Pending DB migrations are listed and reversible.
4. No secrets, `console.log` debug noise or TODOs in the diff.
5. Error tracking (Sentry) is initialised for this environment.

Output: a checklist with ✅/❌ per item and what to fix. Do not deploy.
