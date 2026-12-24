---
workbench: letsagent
created: 2026-12-15
status: verification
stack: [python]
---

# Manage agent sessions

## Purpose

[Continue a workbench from Git](GOAL.md).

## Order

1. Review the [story](stories/01-resume-work/STORY.md), [scenarios](stories/01-resume-work/features/01-lifecycle.md) and [plan](stories/01-resume-work/plans/01-lifecycle.md).
2. Obtain explicit plan approval before implementation.
3. Verify all scenarios in both products and check the remote commit.
4. Deliver the [writing hook task](tasks/01-writing-hook/task.md) for workbench setup and recovery.

## Skills

Use letsbegin for coordination and letsbegin/story for the story.
Use python/python-clean-code and its testing guide for implementation and verification.

## Current focus

See [progress](progress.md) and [lessons](learnings.md).

## Verification

Run the [recovery check](checks/01-recovery/check.md). Record live product results separately from local simulations.

Run the [skill reference check](checks/02-references/check.md) after changing role paths, skill names or guide links.

## Coordination reminders

The [coordination reminder plan](stories/01-resume-work/plans/02-coordination-reminder.md) has owner approval.

Use the [coordination check](checks/03-coordination/check.md) for scheduling and cancellation.

## Command guide and session adoption

Start with the [command guide](../../ewe-skills/skills/letsagent/README.md).
Review the [new examples](stories/01-resume-work/features/02-adopt-and-coordinate.md) and [adoption plan](stories/01-resume-work/plans/03-adopt-and-coordinate.md).
The owner approves the changes and both diagrams on 2026-12-15.

## Main and worker worktrees

The owner approves the [worktree plan](stories/01-resume-work/plans/04-worktree-records.md).
The [recovery check](checks/01-recovery/check.md#main-and-worker-worktrees) covers session placement and project-relative worktree paths.

## Start from master

Review the [examples](stories/01-resume-work/features/05-master-discovery.md) and [plan with diagram](stories/01-resume-work/plans/05-master-discovery.md).
The owner approves the plan and diagram on 2026-12-15.

## Verify and close stories

Review the [examples](stories/01-resume-work/features/06-verify-and-close.md) and [plan with diagram](stories/01-resume-work/plans/07-verify-and-close.md).
The owner approves the plan and diagram on 2026-12-24.
The recovery check includes the verification, story close and merged cleanup commands.
