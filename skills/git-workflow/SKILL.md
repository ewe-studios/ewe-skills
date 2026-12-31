---
name: git-workflow
description: "Commit and push a verified unit with no artificial-intelligence attribution."
approved: Yes
created: 2026-02-27
license: "MIT"
metadata:
  author: "Main Agent"
  version: "2.0"
  last_updated: "2026-12-04"
  tags: [git, version-control, workflow, commit, push, safety]
tools: [Bash]
files: []
---

# Git Workflow

## Assign delivery

Only the [main agent](../../references/skills/letsagent/agents/main-agent.md) stages, commits, pushes and verifies remote delivery.
[Workers](../../references/skills/letsagent/agents/worker-agent.md) report changes, checks, evidence and blockers to their supervisor and main agent.
A worker who supervises other workers keeps the same delivery limits.
Local checkpoint reminders never trigger a commit.

## Commit and push

1. Verify the unit with the workbench checks.
2. Stage the unit and pending changes from `.workbenches/` and `.agentbench/`. Review additions, edits and deletions.
   Keep unrelated changes, `.worktrees/` and other nested checkouts out of the parent commit.
3. Commit with a short subject and a short body.
4. Push the branch.
5. Confirm the commit and intended files on the remote branch.

Do not commit on the default branch. Create a branch first.
Commit one unit at a time. Do not mix two units in one commit.

## Commit message

```text
<Short summary, at most 50 characters>

<What changed and why, in one or two sentences.>
```

Example:

```text
Add the tenant ownership transfer

The SuperAdmin can transfer the sole TenantOwner. The transfer replaces
the former owner's policies in one transaction.
```

Omit tool credits, attribution lines and tool links.
Write the commit as a person wrote it.

## Safety

Forbidden:

- `git push --force` or `-f`
- `git reset --hard`
- history rewriting that changes a shared branch
- `git rebase -i`
- `git commit --amend` on a shared branch

Allowed:

- `git add`, `git commit`, `git status`, `git push`
- `git pull`, `git fetch`, `git log`, `git diff`
- `git branch`, `git checkout`, `git stash`, `git merge`

## Correct your own commit

Review any correction and repeat the affected checks. Commit the correction separately.
Push the new commit and verify the remote files. Preserve existing shared history.

## Merge conflict

1. `git pull`.
2. Resolve the conflict.
3. `git add` the resolved files.
4. Commit.
5. Push.

## Push failure

Read the cause. A network error, an expired credential, and a protected branch need different fixes.
Report a failure that you cannot fix. Do not retry without end and do not force.

## Confirm

Compare `git rev-parse HEAD` with the identifier from `git ls-remote origin refs/heads/<branch>`.
Replace `<branch>` with the assigned branch name.
Check the file list with `git show --name-status HEAD`. Report the verified commit and any remaining local changes.
If the remote identifier differs, inspect the branch before reporting success.
Keep local files until you verify delivery.
