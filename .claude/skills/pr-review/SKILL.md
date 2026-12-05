---
name: pr-review
description: Review the current branch against main before opening a PR.
argument-hint: "[base-branch]"
---

Base branch: $ARGUMENTS (default `main` if empty).

1. Run `git diff <base>...HEAD --stat` to see scope.
2. Delegate the detailed review to the `code-reviewer` subagent.
3. Run the project's tests and linter.
4. Write a PR description: what changed, why, how it was tested, risks.
