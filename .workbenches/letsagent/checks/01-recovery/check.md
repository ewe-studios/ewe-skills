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

## Failure meaning

A missing checkpoint can lose an owner decision. An incorrect assignment state can repeat completed work.
Return the failed command, output and affected scenario to the coordinator. Preserve any unpublished work.
