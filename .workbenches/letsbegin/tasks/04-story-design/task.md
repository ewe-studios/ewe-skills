---
id: task-04
status: completed
depends-on: [task-03]
blocks: []
checks: [layout, links, whitespace]
---

# Organize design records by story

## Outcome

Stories with design work share one design directory across their features.
Each technical plan identifies the page designs it uses and the evidence from verification.
Stories without design work need no design directory.

## Why this is not a story

This task updates writing and verification instructions. It changes no product behaviour.

## Dependencies

[Task 03](../03-feature-models/task.md) defines the feature and plan paths. No existing story depends on this task.

## Steps

1. Show the full story tree in the coordinator guide. Preserve flat features and the three plan directories.
2. Document the five shared design files under `design/core/` in the story design guide.
3. Give each page a unique key under `design/screens/pages/`.
4. Link the applicable design files and page keys from each technical plan before owner approval.
5. After verification, record observations under `design/screens/evidence/` with the same page keys.
6. Link the guide from the skill and overview. Check the paths for stories with and without design work.

## Checks

Run each command from the checkout root.

| Check | Command | Expected |
| --- | --- | --- |
| layout | `cat ewe-skills/skills/letsbegin/{Coordinator.md,SKILL.md,README.md,guides/story-design.md}` | Each guide limits design to applicable stories. The tree lists all five core files. Page keys match. Evidence follows verification. |
| links | `python3 -B ewe-skills/skills/letsbegin/templates/checks/docs/check.py ewe-skills/skills/letsbegin` | All local links resolve and all code fences balance. |
| whitespace | `git diff --check` | The command reports no errors. |

## Done when

A fresh agent verifies each check. The coordinator updates `progress.md` and `learnings.md` and commits the verified task.

## Risks and rollback

A reviewer can mistake a planned screen for verification evidence. Keep designs and observed results in separate directories.
To roll back, revert the task commit. Preserve existing story records and evidence.
