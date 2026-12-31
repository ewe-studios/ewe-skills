---
name: letsagent
description: Adopt an existing conversation with overtake. Begin, resume, verify stories, or close a workbench agent session in Codex, Claude Code or Antigravity. Restore worker assignments and Git records across products.
argument-hint: "begin|resume|overtake|verify|story|close <workbench> [session-id]"
---

# Manage workbench agents

Use letsbegin for the work. Use letsagent for the agents who own it.
Run only the requested action. A normal turn ending never means close.
Use [the main role](../../references/skills/letsagent/agents/main-agent.md) for a user session. Workers read [their own role](../../references/skills/letsagent/agents/worker-agent.md).
Use [a temporary writer](../../references/skills/letsagent/agents/state-writer.md) only for a delegated record update.

## Verify the main checkout first

Before any session setup, check `git rev-parse --show-toplevel` and `git branch --show-current`.
On every start from the primary checkout on `master`, run [discovery](../../references/skills/letsagent/README.md#discover) before installing hooks or changing records.
Set `SKILL` to the absolute letsagent skill directory. Use this command from the primary checkout or a subdirectory.

```sh
python3 -B "$SKILL/scripts/letsagent.py" discover
```

Append `--workbench "$bench"` for a requested workbench. Add `--begin` only for a named new session.
Discovery checks registered Git worktrees and their matching `.workbenches/<name>` and `.agentbench/<name>` directories.
Each `.workbenches/<name>` directory has a 1-to-1 pairing with `.agentbench/<name>` using the exact same `<name>`.
Never split one body of work across workbenches. Each separate workbench is an independent body of work on its own.
Because each workbench is independent, there is no global pointer file on `master`. Enter the single verified, assigned checkout.
Resolve conflicts with the owner. For missing or mismatched checkouts, follow [recovery](../../references/skills/letsagent/README.md#recover-a-checkout) or [name correction](../../references/skills/letsagent/README.md#correct-a-name).
Obtain explicit approval before creating or renaming a checkout or branch. Repeat discovery after repairs.
Use the workbench name for the [main worktree](../../references/skills/letsagent/README.md#use-the-assigned-worktree) and branch. Keep session writes off `master`.
Each agent must use a linked checkout at `[project]/.worktrees/<name>` on branch `<name>`, even after cloning.
Reject the primary checkout, a detached checkout or a branch that differs from the directory name.
Verify each record's project-relative `Worktree` field. For example, `main-agent.md` shows `.worktrees/gallery` and `workers/browser.md` shows `.worktrees/browser-check`.
If no branch is active, ask the owner which assigned checkout to use.
Never create or switch worktrees without authorization. An explicit `--root` must match the current session checkout.
Keep the active registry, worker notes, project hooks and tools in the main checkout.
On resume, verify the checkout and recheck each worker assignment. Leave earlier copies in other checkouts alone.

## Overtake

Handle `letsagent overtake <workbench> [session-id]` and the letsbegin alias before ordinary setup.
Apply the writing rules immediately. Do not install anything before the identity check.
Run from the target checkout. Set `SKILL` to the absolute letsagent directory. Choose the [timer](#manage-the-coordination-reminder).
Set `bench` to the workbench and `product` to `codex`, `claude` or `antigravity`.

For a selected conversation, pass the owner's identifier as `--session "$target"`.
If the target differs, request the [handoff](../../references/skills/letsagent/README.md#overtake) without a note or worker details.
Stop after submission or recovery guidance. Never impersonate another session or change product identity variables.

Inside the verified conversation, read the [main role](../../references/skills/letsagent/agents/main-agent.md) and available planning records.
Set `summary` to the decisions, explicit approvals, branch, checks, blockers, open questions and next actions.
Flag missing history. Exclude secrets and raw transcripts. Append one [worker argument](../../references/skills/letsagent/README.md#overtake) per confirmed live worker in supervisor order.

```sh
python3 -B "$SKILL/scripts/letsagent.py" overtake --workbench "$bench" --harness "$product" --scheduler "$timer" --note "$summary"
```

Review the assignments and hooks. Keep uncertain work on hold. Replace template examples with verified information before publication.
Save corrections with `checkpoint`. Publish both record directories with reviewed project files. Verify remote paths before claiming recovery.

## Install project hooks

Apply the owner's Simplified Technical English rules immediately.
Run `install` alone to set up all three products without starting a session.
Initial adoption, `begin` and `resume` also install the hooks.
Codex and Claude Code each get ten handlers for nine events. Antigravity gets `letsagent` and `letsagent-writing` entries in `.agent/hooks.json`.
Review `UserPromptSubmit` in Codex and Claude Code, and `PreInvocation` in Antigravity, for the [writing reminder](../../references/skills/letsagent/README.md#review-the-writing-reminder).
For the reminder alone, run `python3 -B "$SKILL/scripts/letsagent.py" --root "$PWD" install --writing-only` from the project directory.
This option also works outside Git.

## Choose a session

1. Parse the action and workbench from the request. Accept a space or slash after letsagent.
2. If discovery cannot identify one workbench, ask which workbench the owner means.
3. Use the project root and the product's actual session identifier. Do not invent one.
4. Check the local changes and remote branch before resuming. Preserve unpublished work.
5. Use Python 3 and Git in a local session. Run session commands from the assigned worktree root.

Set SKILL to the absolute directory containing this file. Use the actual product, workbench and session in place of these examples.
Use `CODEX_THREAD_ID` for Codex, `CLAUDE_CODE_SESSION_ID` for Claude Code or `ANTIGRAVITY_CONVERSATION_ID` for Antigravity when available.
If none exists, run `python3 -B "$SKILL/scripts/letsagent.py" install` before begin or resume.
Review hook trust, reload the product and submit the request again.
The prompt hook reports the session identifier for an explicit letsagent request.
Set session to that value when the environment variable is absent.
Select the [coordination timer](#manage-the-coordination-reminder) for this session. The example uses a Codex terminal.
Use `product=claude` with `session="$CLAUDE_CODE_SESSION_ID"` for Claude Code, or `product=antigravity` with `session="$ANTIGRAVITY_CONVERSATION_ID"` for Antigravity.

```sh
bench=ewe_desktop_ui
product=codex
session="$CODEX_THREAD_ID"
timer=auto
tool=.agentbench/tools/letsagent.py
python3 -B "$SKILL/scripts/letsagent.py" begin --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
```

Begin creates the registry and installs scripts, role guides and project hooks for all three products.
Run begin only for a new session. Run install alone to refresh an existing project.
Review new or changed hooks with `/hooks` in Codex. Reload Claude Code if hooks do not appear. Antigravity loads hooks from `.agent/hooks.json`.
Preserve existing project hooks. Report disabled or untrusted hooks and use manual checkpoints until they run.
After each successful `begin`, [publish the checkpoint](#publish-the-checkpoint).

## Resume

```sh
python3 -B "$SKILL/scripts/letsagent.py" resume --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
```

Read .workbenches/<workbench>/GOAL.md, WORKBENCH.md, progress.md, learnings.md and the current story, feature and plan.
Read .agentbench/<workbench>/agents.json, main-agent.md and the open worker records.
Report missing records. Never assume a previous worker stopped. Check its real session before takeover.
Only add --takeover when the previous owner no longer controls the workbench.
Try native recovery when the original product and history remain available.
Otherwise launch replacements only for approved unfinished work that is ready. Keep stable names and parent links.
Recheck paused assignments before resuming them. Honor owner stops and holds.
Skip completed assignments and temporary writers. Report the next action before continuing.

After each successful `resume`, [publish the checkpoint](#publish-the-checkpoint).

## Publish the checkpoint

1. Check the workbench records and main registry. Preserve unpublished work and review the changed paths.
2. Confirm that `.agentbench/<name>` and `.workbenches/<name>` use the exact same `<name>`.
3. Save a checkpoint. Use [delivery](#delivery) to commit and verify both record directories on the work branch.
4. Check the remote commit for `WORKBENCH.md`, `agents.json` and `main-agent.md` under the matching workbench name.

Report conflicts and failed steps. Keep the checkpoint and recheck remote state before retrying. Never force a push.

## Manage the coordination reminder

Always select a scheduler before `begin`, `resume` or `overtake`.
Use `timer=native` for a cancellable single run at the requested deadline in this main session.
Otherwise use `timer=auto` for the Codex terminal, Claude Code or Antigravity, or `timer=system` when a product lacks session timers.
Never open a second coordinator. Workers and temporary writers must never manage the timer.

The first verified ordinary worker starts registration. A reservation alone starts no job. Check the `reminder` result and follow the [timer instructions](../../references/skills/letsagent/README.md#manage-the-coordination-reminder).
Only the main agent handles native requests and verifies job creation or removal.
Check the timer after worker handovers, before closing the session and after any failure.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" status
```

Use the [adaptive schedule](../../references/skills/letsagent/README.md#adaptive-timing). Check each deadline and verify replacement of native jobs after resets.
Review completed assignments and new blockers immediately. Read all numbered events through the last result you check.
Acknowledge only those events with a [main checkpoint](../../references/skills/letsagent/README.md#review-worker-results). Record ready, blocked or no remaining work.
Follow the [review checklist](../../references/skills/letsagent/README.md#coordinate-and-report) for every current result. Give the owner a brief update on assignments, blockers and actions.
Discard stale reminders without interrupting approved work. Continue approved pending work without waiting for the owner.
Verify removal after the final review confirms no work remains. Report delayed delivery or a failed timer.

## Assign and update

Use the main session identifier in every command. Register one worker immediately before each launch.
Launch workers in sequence until each one has its product identifier. Check each binding before launching another worker.
The hook can bind the sole pending registration to a general worker. Never schedule an unrelated launch during that interval.
For ambiguous launches, use explicit identifiers and verify the assignment before work starts.
Repeat register with --agent-id and the actual identifier when necessary.
Use --parent for a supervisor. Include --worktree and --branch for an existing assigned checkout.
Use `--worktree .` for a shared checkout. For a sibling, use `--worktree .worktrees/browser-check --branch browser-check`.
Check `Worktree` in the worker's existing file. Keep `Unassigned` until the checkout is known.
Give sibling workers the relative tool path from their checkout root, such as `../gallery/.agentbench/tools/letsagent.py`.
Workers run [checkpoint](../../references/skills/letsagent/README.md#save-a-checkpoint-from-a-linked-worktree) from their assigned checkout without a root override.
If routing fails, verify ownership and registration before retrying. Never create a second registry.
Use --own-worktree only for an exclusive session worktree that the owner permits you to remove.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name gallery --assignment "Verify the gallery"
python3 -B "$tool" register --workbench "$bench" --session "$session" --name browser --parent gallery --assignment "Check the browser"
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --name browser --status waiting --note "Wait for the Linux browser. Check availability next."
```

Use [the note guide](../../references/skills/letsagent/templates/checkpoint.md) before replying and after important changes. Omit --name for the main agent.
For an unchanged record, use --current instead of --note. This clears a reminder without adding a note.
Use --status completed with --evidence only after verification. A worker must finish its descendants first.
To delegate, register a worker with --role state-writer and the requester as --parent.
Use a dedicated state-writer type or launch one general worker with only the writer reservation pending.
If you cannot isolate the launch, start a waiting worker first. Register its actual --agent-id and role before writing.
Give it the note and current record revision.
The writer runs checkpoint with --name for the requester, --writer for itself and --revision for the expected revision.
Check the result. If the writer fails, reread the record and update it yourself. Never start a writer from a writer.

## Delivery

Verify the main checkout and assigned branch before publication or cleanup. Never remove the main checkout.
The main agent reviews changed files and commits the project work with both record directories.
Hooks and writers only maintain local state. Another machine can recover only what reaches Git.
Include the project hook settings at installation. List other intended files explicitly.
Review sensitive settings before staging. Do not include nested checkouts, .worktrees/ or shared caches.

```sh
python3 -B "$tool" commit --workbench "$bench" --session "$session" -m "Install agent management" .codex/hooks.json .claude/settings.json .agent/hooks.json
python3 -B "$tool" verify-remote --workbench "$bench" --session "$session"
```

## Verify and close stories

Handle `letsagent verify [workbench] [story|all] [--auto-close]` and `letsagent story verify <workbench>/<story>`.
Handle `letsagent story close <workbench>/<story>` for a verified story.
Run these actions in the target workbench checkout with its main session.
Never act on another workbench checkout. Report the required checkout and stop.
Set the target and story from the request or the conversation. Ask when either is unknown.
The story identifier is the directory name under .workbenches/<workbench>/stories/.

1. For verify without a story, ask the owner which story to verify.
2. Use `--all` or "all" to verify every story without completion metadata.
3. Run `verify` to list records, checks and structural gaps. A result of `choose-story` asks the owner.
4. Load the letsbegin check contract, fresh agent rule and code verification checks.
5. Register a fresh verification worker for each check with `--story`. Give it the check path and needed skills.
6. Require pass or fail with the command, exit code and evidence. Fix failures with a worker, then use a new fresh agent.
7. Run format, lint, types, tests, build, stack, telemetry, document, parity, spec-lock, mutation, determinism, releasability and Git checks.
   Confirm that changed Rust crates use `tracing` macros and `#[tracing::instrument]` with telemetry hooks enabled.
   For `ewe_platform` user interface (UI) stories with visual or motion references, run `cargo test --test visuals` against `tests/visuals/`.
   Verify that static Portable Network Graphics (PNG) stills and frame-by-frame motion sequences match committed `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/references/`.
   Confirm that captured outputs write only to gitignored `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/.scans/` and never enter Git.
8. Apply format and lint autofixes with a worker. Repeat the affected checks.
9. Record evidence in progress.md. Commit the verified changes and check the remote commit with verify-remote.
10. For --auto-close, close the story after all checks pass. Otherwise, ask the owner first.
11. Run `story close --verified` in the main session. Without --verified, the command previews only.
12. Keep the story open on any failing check, unreviewed report or close blocker.
13. When every story is complete, ask the owner whether to run letsagent close.

```sh
python3 -B "$tool" verify --workbench "$bench" --story "$story" --session "$session"
python3 -B "$tool" story verify --workbench "$bench" --story "$story" --session "$session"
python3 -B "$tool" register --workbench "$bench" --session "$session" --name check-lint --story "$story" --assignment "Run the lint check. Report evidence."
python3 -B "$tool" story close --workbench "$bench" --story "$story" --session "$session" --verified
```

Story close writes `status: completed` and the UTC completion date in STORY.md front matter.
It keeps existing front matter keys and the story body.
It removes completed, reviewed verification agents for that story and their owned resources.
A dirty, unpushed or shared worktree blocks the close. Report the blocker and keep the story open.
After the last story, follow the close question. Decline means the owner can run letsagent close later.
Verification artefacts are verification agent records, owned worktrees and private outputs.

## Close

Use the product's worker controls to contact every descendant. Python records the requests and checks handovers.
Use `close` to finish work. Resolve all remaining tasks and checks before supplying `--verified`.
A verified `close` updates `.workbenches/<workbench>/WORKBENCH.md` front matter `status:` to `completed`.
Report unresolved work to the owner and ask for direction. Use `close --force` only on an explicit forced-close request.
For `close --force`, interrupt task work and collect paused checkpoints immediately. Preserve incomplete changes without claiming success.
A forced `close --force` updates `.workbenches/<workbench>/WORKBENCH.md` front matter `status:` to `closed`.

```sh
python3 -B "$tool" close --workbench "$bench" --session "$session" --reason "Owner requests closure" --verified
```

```sh
python3 -B "$tool" close --workbench "$bench" --session "$session" --reason "Owner requests immediate handover" --force
```

Repeat the command after collecting outstanding handovers. Publish remaining records and files with commit and verify-remote.
Keep unresponsive workers' files and all unpublished work. Review the cleanup preview before removing anything.

```sh
python3 -B "$tool" cleanup --workbench "$bench" --session "$session"
```

Use cleanup for open and closed sessions. Preview first. Apply only after you review every path and blocker.
In an open session, cleanup removes completed, reviewed agents, worker records, orphan records, owned worktrees and artifact directories.
In a closed session, cleanup removes remaining owned worktrees and private folders.
Check active users, private caches and unique files. Only then repeat cleanup with --apply --idle.
Cleanup considers only direct children of .worktrees/ that match --branch and carry --own-worktree.
Keep private outputs under .agentbench-local/<workbench>/artifacts and .agentbench-local/<workbench>/cache.
Each private directory needs a .owner file containing the main session identifier.
Exclude private outputs and .worktrees/ from Git.
Preserve shared resources, unrelated worktrees and both record directories.
After close, publish and verify-remote, then preview cleanup. Ask whether to keep verification artefacts.
Use --keep-verification when the owner keeps them.
Keep worker outputs in .agentbench-local/<workbench>/artifacts/<agent-name>/ so cleanup removes them.

```sh
python3 -B "$tool" cleanup --workbench "$bench" --session "$session" --apply --idle
```

Apply the reviewed preview with --apply --idle. Commit the removed records with the project changes.
