# Start or resume a workbench

A workbench is a project directory for one outcome. It keeps decisions, plans and checks together across sessions.

> Start a workbench called gallery. I want to browse my pictures while I wait for the next one to load.

Give the coordinator your project directory, the outcome and any existing workbench name.
Mention constraints that affect the first decision. For example, your pictures must stay on your computer.

## Adopt an existing conversation

Use `$ewe-skills:lets-begin overtake gallery` in Codex or `/ewe-skills:letsbegin overtake gallery` in Claude Code.
Append a session identifier to select another conversation. For example, use `letsbegin overtake gallery <session-id>` after selecting this skill.
This alias uses [letsagent overtake](../letsagent/README.md#overtake) before ordinary setup.
Only the verified target can create records. Check its first checkpoint and publication result.

## Start

1. Open the project with the [plugin](https://github.com/ewe-studios/ewe-skills#install) available.
2. Enter `$ewe-skills:lets-begin` in Codex or `/ewe-skills:letsbegin` in Claude Code.
3. Describe your goal or name the workbench to resume.
4. Review the proposed order of work and the checks for the first item.
5. Confirm the outcome before discussing how to build it.

The [coordinator](Coordinator.md) applies the Simplified Technical English rules immediately on each start or resume.
On `master`, it [finds the worktree](../letsagent/README.md#discover) before it [checks the writing reminder](SKILL.md#check-the-writing-reminder).
For missing or duplicate commands, it runs the letsagent installer with `--writing-only`.
[Review the writing reminder](../letsagent/README.md#review-the-writing-reminder) for both products. You need no active letsagent session.
For new work, it uses [templates](templates/README.md) and selects checks for the project language.
A missing prerequisite can become the first task.

## Read the results

Look under `.workbenches/gallery/` for these records.

| Question | Where to look |
| --- | --- |
| What do we want, and when do we deliver it? | `GOAL.md` and `RELEASE.md` |
| Which item comes next? | `WORKBENCH.md` lists the order, required checks and [skills](skills.md). |
| Where does the current item stand? | `progress.md` lists the active work, blockers and next action. |
| What can we reuse later? | `learnings.md` indexes lasting findings. |
| What does a person experience? | Each [story](story/README.md) links to its features, plans and checks. |
| What supports that outcome? | [Tasks](tasks/README.md) cover tools, migrations and other prerequisites. |

To continue, ask “Resume gallery and show me the next check.”
The coordinator reads the records and identifies the first item with all prerequisites complete.
A fresh agent verifies each check. Review and approve each feature plan before implementation.

The [skill instructions](SKILL.md) guide the coordinator. They do not start a background service.
Use [letsagent](../letsagent/README.md) when you also need to restore worker assignments.
