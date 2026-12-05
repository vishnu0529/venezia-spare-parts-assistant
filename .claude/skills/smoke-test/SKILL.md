---
name: smoke-test
description: Hit the key endpoints of an environment and report pass/fail.
argument-hint: "<base-url>"
disable-model-invocation: true
---

Target: $ARGUMENTS

For each check, run `curl -s -o /dev/null -w "%{http_code} %{time_total}s"` and record the result:
- GET /health (expect 200)
- GET / (expect 200)
- Any other public endpoints listed in README.md or the API routes folder

Output a table: endpoint | status | time | pass/fail. Flag anything non-2xx or slower than 2s.
Do not change any code.
