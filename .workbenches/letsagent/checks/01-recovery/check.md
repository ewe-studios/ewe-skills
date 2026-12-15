---
id: 01-recovery
trigger: after-feature
order: 1
scope: 01-resume-work
severity: high
---

# Recover a session from Git

## Purpose

Check the [session scenarios](../../stories/01-resume-work/features/01-lifecycle.md) with isolated repositories.

## Prerequisites

Use Python 3 and Git. Start in the repository root.
Use disposable fixtures inside the checkout. Keep product settings and credentials outside the fixtures.

## Commands

Run the test suite.

```sh
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -v
```

## Expected observation

The command exits with zero. No test leaves a fixture or changes the parent repository.
Verify both product event formats, local updates and recovery from a fresh clone.
Check that the remote commit includes both record directories and excludes nested checkouts.
Inspect the active owner and supervisor links after recovery.
Record any scenario without a passing test.

## Live checks

Run the [skill](../../../../ewe-skills/skills/letsagent/SKILL.md) in a disposable project with trusted hooks.
Begin in Claude Code. Delegate two checks to one supervisor. Complete one and pause the other.
Commit the work and both record directories. Resume in Codex from a fresh clone.
Check that only the unfinished assignment resumes. Repeat with the products in reverse order.
Record the product versions and evidence separately from simulated events.

## Adoption

Exercise both [adoption forms](../../stories/01-resume-work/features/02-adopt-and-coordinate.md) in isolated projects.
Start with decisions and an active worker. Confirm the checkpoint retains the worker and its supervisor.
Verify that the selected target adopts itself. Compare files before and after a rejected ownership conflict.
Repeat the request. Confirm that the registry contains one assignment and one initial checkpoint.
Fail the first publication, then retry. Clone the remote in a fresh directory and review the saved state.

## Failure meaning

A missing checkpoint can lose an owner decision. An incorrect assignment state can repeat completed work.
Return the failed command, output and affected scenario to the coordinator. Preserve any unpublished work.

## Main and worker worktrees

Check the [worktree scenarios](../../stories/01-resume-work/plans/04-worktree-records.md) in an isolated Git fixture.

1. Save a file list and content checksums for the primary checkout on `master`.
2. Start a main session inside the linked `gallery` checkout. Check for `Worktree: .worktrees/gallery` in `main-agent.md`.
3. Assign `browser` to the sibling directory `browser-check` on branch `browser-check`.
4. Save a worker update from the sibling checkout. Inspect `gallery/.agentbench/gallery/workers/browser.md`.
5. Check for one current `Worktree: .worktrees/browser-check` field. Check that the branch matches the directory name.
6. Repeat with a shared checkout, a changed assignment and a missing checkout after recovery.
7. Try a foreign checkout and a conflicting root. Confirm that neither request changes any session files.
8. Check hooks and timers from both products. Record simulated events separately from live product runs.
9. Publish from the main checkout. Verify both record directories on the feature branch. Exclude worker checkout contents.
10. Compare the primary checkout with the original file list and checksums. Exclude internal Git metadata from this comparison.

## Start from master

Run the [approved examples](../../stories/01-resume-work/features/05-master-discovery.md) against the [discovery plan](../../stories/01-resume-work/plans/05-master-discovery.md).
The full suite includes the following focused checks. Run these commands from the assigned checkout root.

```sh
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -p 'test_discovery.py' -v
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -p 'test_pointer.py' -v
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -p 'test_routing.py' -v
```

1. Run discovery on `master` from a subdirectory. Compare the primary files and index before and after discovery.
2. Check missing and stale pointers, explicit names, conflicting owners and unsafe paths. Preserve unpublished changes.
   Check that a newer local descendant marks the pointer stale. Require review for missing or divergent history.
3. From a fresh clone, verify the checkpoint and remote records before creating a recovery checkout.
4. In a fixture, rename the branch and move the idle worktree with Git. Confirm the private Git directory stays unchanged.
5. Check that ordinary resume and a takeover with an occupied old path fail without changing the route.
6. After owner confirmation, use `resume --takeover`. Verify the new route, old path history and handover.
7. Reject a separate checkout with copies of active records.
8. After begin and resume, publish and verify the work branch records. Run `publish-pointer` with the simulated GitHub command.
9. Check the remote checkpoint, request base and head. Only `.agentbench/current.json` may change against `master`.
10. Retry interrupted publication. Confirm that a changed checkpoint updates the open request and unchanged retries create no duplicates.
11. Merge the pointer in the fixture. Run discovery from `master` and confirm the installed tool selects the same session.
12. Publish a changed checkpoint after the merge. Confirm that a new request targets `master`.

Record live hosting and product results separately from local Git checks and simulated requests.
