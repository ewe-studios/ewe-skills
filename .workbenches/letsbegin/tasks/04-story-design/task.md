---
id: task-04
status: completed
depends-on: [task-03]
blocks: []
checks: [layout, links, whitespace]
---

# Organize workbench and story design records

## Outcome

Design directories are opt-in. Create none unless the owner explicitly requests design work.
Shared core files and page designs live at the workbench root `design/` directory.
Story `design/` holds focused pointers, optional story-specific tokens, and post-verification evidence.
Each technical plan identifies the workbench page designs it uses and the story evidence path from verification.

## Why this is not a story

This task updates writing and verification instructions. It changes no product behaviour.

## Dependencies

[Task 03](../03-feature-models/task.md) defines the feature and plan paths. No existing story depends on this task.

## Steps

1. Show both workbench and story `design/` trees in the coordinator guide. Preserve flat features and the three plan directories.
2. Document the seven shared design files under workbench `design/core/` in the story design guide.
3. Give each page a unique key under workbench `design/screens/pages/` with `desktop/` and `mobile/` subdirectories.
4. Link applicable workbench design files and page keys from each technical plan before owner approval.
5. After verification, record observations under story `design/screens/evidence/` with matching page keys and `desktop/` or `mobile/` folders.
6. Link the guide from the skill and overview. Verify opt-in rules for workbenches and stories without design work.

## Checks

Run each command from the checkout root.

| Check | Command | Expected |
| --- | --- | --- |
| layout | `cat ewe-skills/skills/letsbegin/{Coordinator.md,SKILL.md,README.md,guides/story-design.md}` | Each guide makes `design/` opt-in. The workbench tree lists all seven core files. Page keys match across `pages/` and `evidence/` with `desktop/` and `mobile/`. Evidence follows verification. |
| links | `python3 -B ewe-skills/skills/letsbegin/templates/checks/docs/check.py ewe-skills/skills/letsbegin` | All local links resolve and all code fences balance. |
| whitespace | `git diff --check` | The command reports no errors. |

## Done when

A fresh agent verifies each check. The coordinator updates `progress.md` and `learnings.md` and commits the verified task.

## Risks and rollback

A reviewer can mistake a planned screen for verification evidence. Keep designs and observed results in separate directories.
To roll back, revert the task commit. Preserve existing story records and evidence.
