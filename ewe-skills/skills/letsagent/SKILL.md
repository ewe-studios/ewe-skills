---
name: letsagent
description: Begin, resume, stop or destroy a workbench agent session in Codex or Claude Code. Restore worker assignments and Git records across products.
argument-hint: "begin|resume|stop|destroy <workbench>"
---

# Manage workbench agents

Use letsbegin for the work. Use letsagent for the agents who own it.
Run only the requested action. A normal turn ending never means stop or destroy.
Use [the main role](agents/main-agent.md) for a user session. Workers read [their own role](agents/worker-agent.md).
Use [a temporary writer](agents/state-writer.md) only for a delegated record update.

## Install project hooks

Apply the owner's Simplified Technical English rules immediately.
Run `install` alone to set up both products without starting a session.
Both `begin` and `resume` also install the hooks.
Each product gets ten handlers for nine events.
Review both `UserPromptSubmit` commands separately. One checks progress. The other supplies the [writing reminder](README.md#review-the-writing-reminder).
For the reminder alone, run `python3 -B "$SKILL/scripts/letsagent.py" --root "$PWD" install --writing-only` from the project directory.
This option also works outside Git.

## Choose a session

1. Parse the action and workbench from the request. Accept a space or slash after letsagent.
2. If the workbench is unclear, ask which workbench the owner means.
3. Use the project root and the product's actual session identifier. Do not invent one.
4. Check the local changes and remote branch before resuming. Preserve unpublished work.
5. Use Python 3 and Git in a local session. Run the following commands from the project root.

Set SKILL to the absolute directory containing this file. Use the actual product, workbench and session in place of these examples.
Use CODEX_THREAD_ID for Codex or CLAUDE_CODE_SESSION_ID for Claude Code when available.
If neither exists, run `python3 -B "$SKILL/scripts/letsagent.py" install` before begin or resume.
Review hook trust, reload the product and submit the request again.
The prompt hook reports the session identifier for an explicit letsagent request.
Set session to that value when the environment variable is absent.
Select the [coordination timer](#manage-the-coordination-reminder) for this session. The example uses a Codex terminal.
Use `product=claude` and `session="$CLAUDE_CODE_SESSION_ID"` for Claude Code when available.

```sh
bench=ewe_desktop_ui
product=codex
session="$CODEX_THREAD_ID"
timer=auto
tool=.agentbench/tools/letsagent.py
python3 -B "$SKILL/scripts/letsagent.py" begin --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
```

Begin creates the registry and installs scripts, role guides and project hooks for both products.
Run begin only for a new session. Run install alone to refresh an existing project.
Review new or changed hooks with /hooks in Codex. Reload Claude Code if hooks do not appear.
Preserve existing project hooks. Report disabled or untrusted hooks and use manual checkpoints until they run.

## Resume

```sh
python3 -B "$SKILL/scripts/letsagent.py" resume --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
```

Read .workbenches/<workbench>/GOAL.md, WORKBENCH.md, progress.md, learnings.md and the current story, feature and plan.
Read .agentbench/<workbench>/agents.json, main-agent.md and the open worker records.
Report missing records. Never assume a previous worker stopped. Check its real session before takeover.
Only add --takeover when the previous owner no longer controls the workbench.
Try native recovery when the original product and history remain available.
Otherwise launch replacements from their saved records. Keep stable names and parent links.
Skip completed assignments and temporary writers. Report the next action before continuing.

## Manage the coordination reminder

Always select a scheduler before `begin` or `resume`. Use `timer=native` for a cancellable five-minute timer in this main session.
Otherwise use `timer=auto` for the Codex terminal or `timer=system` when Claude Code lacks session timers.
Never open a second coordinator. Workers and temporary writers must never manage the timer.

The first ordinary worker starts the registration process. Check the `reminder` result and follow the [timer instructions](README.md#manage-the-coordination-reminder).
Only the main agent handles native requests and verifies job creation or removal.
Check the timer after worker handovers, before closing the session and after any failure.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" status
```

Every five minutes, review coordination privately. Discuss architecture with the owner. Delegate independent work in parallel.
Check every agent, including supervisors and their workers. Resolve blockers. Give idle workers available approved work immediately.
If no approved work remains, collect each finished worker's handover and release that worker.
Wait for required owner input before restarting blocked work.
Choose the least costly available model that meets the assignment's skill and reasoning needs.
Verify removal after the last ordinary worker finishes. Report delayed delivery or a failed timer.

## Assign and update

Use the main session identifier in every command. Register one worker immediately before each launch.
Launch workers in sequence until each one has its product identifier. Check each binding before launching another worker.
The hook can bind the sole pending registration to a general worker. Never schedule an unrelated launch during that interval.
For ambiguous launches, use explicit identifiers and verify the assignment before work starts.
Repeat register with --agent-id and the actual identifier when necessary.
Use --parent for a supervisor. Include --worktree and --branch for an existing assigned checkout.
Use --own-worktree only for an exclusive session worktree that the owner permits you to remove.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name gallery --assignment "Verify the gallery"
python3 -B "$tool" register --workbench "$bench" --session "$session" --name browser --parent gallery --assignment "Check the browser"
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --name browser --status waiting --note "Wait for the Linux browser. Check availability next."
```

Use [the note guide](templates/checkpoint.md) before replying and after important changes. Omit --name for the main agent.
For an unchanged record, use --current instead of --note. This clears a reminder without adding a note.
Use --status completed with --evidence only after verification. A worker must finish its descendants first.
To delegate, register a worker with --role state-writer and the requester as --parent.
Use a dedicated state-writer type or launch one general worker with only the writer reservation pending.
If you cannot isolate the launch, start a waiting worker first. Register its actual --agent-id and role before writing.
Give it the note and current record revision.
The writer runs checkpoint with --name for the requester, --writer for itself and --revision for the expected revision.
Check the result. If the writer fails, reread the record and update it yourself. Never start a writer from a writer.

## Delivery

The main agent reviews changed files and commits the project work with both record directories.
Hooks and writers only maintain local state. Another machine can recover only what reaches Git.
Include the project hook settings at installation. List other intended files explicitly.
Review sensitive settings before staging. Do not include nested checkouts, .worktrees/ or shared caches.

```sh
python3 -B "$tool" commit --workbench "$bench" --session "$session" -m "Install agent management" .codex/hooks.json .claude/settings.json
python3 -B "$tool" verify --workbench "$bench" --session "$session"
```

## Stop or destroy

Use the product's worker controls to contact every descendant. Python records the requests and checks handovers.
Use stop to finish work. Resolve all remaining tasks and checks before supplying --verified.
Report unresolved work to the owner and ask for direction. Use destroy only on an explicit destroy request.
For destroy, interrupt task work and collect paused checkpoints immediately. Preserve incomplete changes without claiming success.

```sh
python3 -B "$tool" stop --workbench "$bench" --session "$session" --reason "Owner requests closure" --verified
```

```sh
python3 -B "$tool" destroy --workbench "$bench" --session "$session" --reason "Owner requests immediate handover"
```

Repeat the selected command after collecting outstanding handovers. Publish remaining records and files with commit and verify.
Keep unresponsive workers' files and all unpublished work. Review the cleanup preview before removing anything.

```sh
python3 -B "$tool" cleanup --workbench "$bench" --session "$session"
```

Check active users, private caches and unique files. Only then repeat cleanup with --apply --idle.
Cleanup considers only direct children of .worktrees/ that match --branch and carry --own-worktree.
Keep private outputs under .agentbench-local/<workbench>/artifacts and .agentbench-local/<workbench>/cache.
Each private directory needs a .owner file containing the main session identifier.
Exclude private outputs and .worktrees/ from Git.
Preserve shared resources, unrelated worktrees and both record directories.
