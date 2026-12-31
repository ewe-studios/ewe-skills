# Continue agent work across Codex, Claude Code and Antigravity

Use `letsagent` when you need another session or computer to continue a project.
[letsbegin](../letsbegin/README.md) keeps the goal, stories and checks. [letsagent](SKILL.md) keeps the assignments and handovers.

> Resume gallery. Check which workers still run. Leave completed checks closed and continue the missing browser check.

Suppose Claude Code finishes the Mac check and waits for a Linux browser.
The main agent publishes both records with the project changes.
After you clone that branch, Codex can recover the unfinished assignment without the original chat.
**Another computer can recover only what reaches Git.**

## Start here

A workbench groups one goal, its stories and its checks. A registry lists the agents responsible for that work.
A checkpoint saves decisions, results and the next action for another session.
Use a local project checkout, Git, Python 3 and a shell that supports the commands below.
For publication, use a named branch and a writable remote called `origin`.
On `master`, [discover the worktree](#discover) first. For new work, use [letsbegin](../letsbegin/README.md) there to create the workbench.

| What do you need? | Start here | Direct commands and guides |
| --- | --- | --- |
| Find a workbench from `master` | [discover](#discover) | [Recover a checkout](#recover-a-checkout) |
| Prepare the project | [Choose the main worktree](#use-the-assigned-worktree), [install the plugin](#install-the-plugin) | [install](#install), [activate hooks](#activate-and-check-the-hooks) |
| Start managing a workbench | [begin](#begin) | [Set the shell variables](#start-with-a-real-session-identifier), [status](#status) |
| Continue in any product | [resume](#resume) | [Native or Git recovery](#publish-and-recover) |
| Assign work and save decisions | [Delegate and save progress](#delegate-and-save-progress) | [register](#register), [checkpoint](#checkpoint) |
| Publish a verified unit | [Publish and recover](#publish-and-recover) | [commit](#commit), [verify-remote](#verify-remote) |
| Verify and close stories | [Verify stories and close them](#verify-stories-and-close-them) | [verify](#verify), [story verify](#story-verify), [story close](#story-close) |
| Close after verification | [close](#close) | [cleanup](#cleanup) |
| Leave unfinished work safely | [close --force](#close) | [cleanup](#cleanup) |
| Remove finished agents during a session | [cleanup](#cleanup) | [cleanup](#cleanup) |
| Check reminders | [Manage the coordination reminder](#manage-the-coordination-reminder) | [reminder](#reminder), [reminder-tick](#reminder-tick) |
| Diagnose an event | [How the nine events work](#how-the-nine-events-work) | [hook](#hook) |
| Adopt an existing conversation | [overtake](#overtake) | [Review worker results](#review-worker-results), [adaptive timing](#adaptive-timing) |

The conversation examples use the plugin. Select the skill with `$` in Codex if your installation shows a different name.
The skill also understands requests like `letsagent/resume gallery` after selection.
That spelling does not register a new command in either product.
See [Codex skill selection](https://learn.chatgpt.com/docs/build-skills) and [Claude Code skill names](https://code.claude.com/docs/en/skills).

Use the conversation examples for normal work. The agent runs the Python commands.
For adoption, [check identity first](#overtake). For manual recovery, [find the checkout](#discover) before you [install the tools](#install) and [set the variables](#start-with-a-real-session-identifier).
Run only the command you need. The examples show different choices for the same workbench.

## Discover

Start here on every visit to the primary checkout on `master`, including its subdirectories.
Use the installed skill before installing hooks or creating records. Set `SKILL` to the absolute letsagent skill directory.
Choose one command. The first finds the current session. The second requests a specific session. The third checks a new assignment.

```sh
python3 -B "$SKILL/scripts/letsagent.py" discover
python3 -B "$SKILL/scripts/letsagent.py" discover --workbench gallery
python3 -B "$SKILL/scripts/letsagent.py" discover --workbench gallery --begin
```

Discovery checks registered Git worktrees and their matching `.workbenches/<name>` and `.agentbench/<name>` directories. It leaves the primary checkout and index unchanged.
Each `.workbenches/<name>` directory has a 1-to-1 pairing with `.agentbench/<name>` using the exact same `<name>`.
Never split one body of work across workbenches. Each separate workbench is an independent body of work on its own.
Because each workbench is independent, there is no global pointer file on `master`.
Pass `--workbench <name>` when multiple independent workbenches exist. Without a name, require one verified session.
Check the repository, branch, workbench, registry and active owner. Never choose by age.
Report conflicting candidates, unsafe paths or symbolic links before any writes. Preserve unpublished changes and active assignments.

| Returned `action` | Next step |
| --- | --- |
| `resume` | Enter the assigned worktree. Verify ownership and [resume](#resume). |
| `begin` | Enter the assigned worktree. Prepare the new workbench and [begin](#begin). |
| `create` | Obtain owner approval for the new branch and linked checkout. Repeat discovery after creation. |
| `recover` | [Recover the checkout](#recover-a-checkout) from the verified remote branch with owner approval. |
| `rename` | Compare `actual_worktree` and `actual_branch` with the [required names](#correct-a-name). Obtain approval before changing Git. |

Resolve `worktree` from the primary project directory. Resolve `workbench_path` and `session_path` inside that linked checkout.
Both `workbench_path` and `session_path` always use the exact same workbench `<name>`.
Never use `--begin` to bypass a missing registry on resume.

### Correct a name

For stale records, let resume update verified paths and retain history. Leave completed worker assignments intact.
For a real Git rename, first confirm ownership and get explicit authorization for each change.
Require a clean, idle worktree. Check both local and remote branches and require unused destinations.
Keep the previous remote branch. Never rename independent worker checkouts to match the main workbench.

For example, suppose both names are `gallery-old` for workbench `gallery`.
Rename the checked-out branch inside the old worktree. Then move the worktree from the primary project root.
Run only the commands for the names that need correction.

```sh
git -C .worktrees/gallery-old branch -m gallery
git worktree move .worktrees/gallery-old .worktrees/gallery
```

Repeat discovery. Check both names and enter the corrected worktree.
For a moved registered session, confirm with the owner that the previous session has released control.
Then run [`resume` with `--takeover`](#resume).
Check the renewed local routing and worker assignments. Stop on conflicts and report any partial change.

## Use the assigned worktree

A Git worktree is a directory with its own checkout. Linked worktrees share a Git repository.
The primary checkout is the original project directory. The main agent must use a linked checkout under its `.worktrees/` directory.
Every assigned worktree must be a direct child of `[project]/.worktrees/`. The branch name must match the directory name exactly.
This rule also applies after a fresh clone. A branch with a slash cannot match one directory name.

1. Open the assigned worktree before setup. Check the directory, branch and registered worktrees.

```sh
git rev-parse --show-toplevel
git branch --show-current
git worktree list
```

2. Use the workbench name for the main directory and branch. Keep session writes off `master`.
   If the directory or branch fails these checks, ask the owner which assigned checkout to use.
   Letsagent does not create a worktree automatically.
3. Run `begin`, `overtake` or `resume` there. A subdirectory uses its own enclosing Git checkout.
4. Check `status`. Keep one active registry, all worker records, tools, project settings and timers in that main checkout.

For example, the main agent works in `.worktrees/gallery` on branch `gallery`.
The worker `browser` works in `.worktrees/browser-check` on branch `browser-check`.
The main agent's record is `.worktrees/gallery/.agentbench/gallery/main-agent.md`. Its header shows its own directory.

```markdown
# main-agent

Worktree: .worktrees/gallery

Workbench: gallery
```

The worker record is `.worktrees/gallery/.agentbench/gallery/workers/browser.md`.
Its header shows the worker directory separately from the branch.

```markdown
# browser

Worktree: .worktrees/browser-check

Workbench: gallery
```

A reservation without a confirmed checkout shows `Unassigned`.
A worker sharing the main checkout shows `.worktrees/gallery` and uses branch `gallery`.
The registry stores the project-relative path in `worktree_path` and `worktree`.
It keeps the directory name in `worktree_name`, earlier paths in `worktree_history` and the branch in `branch`.
A new checkout updates the same worker file. Existing handovers and evidence remain.
Completed workers retain their last confirmed worktree path after cleanup.

### Recover a checkout

If a command reports a stale or conflicting checkout, stop before editing records.
Check the active branch, product, main session identifier, workbench and worker assignment with the main agent.
Leave previous copies in other checkouts alone. Never copy local settings or timers into the primary checkout to bypass a conflict.
After cloning, leave the primary checkout unchanged. Open the assigned linked checkout on the published feature branch.
For example, open `[project]/.worktrees/gallery` on branch `gallery` and [resume](#resume) there.
If the checkout is missing, run [discovery](#discover) with `--workbench <name>`. Fetch missing remote objects with `git fetch origin` and retry.
Verify that `origin/gallery` contains both matching record directories, `.workbenches/gallery` and `.agentbench/gallery`.
Obtain explicit approval before creating the linked checkout. Preserve any existing local branch and its changes.
Compare `git rev-parse origin/gallery` with the verified `remote_head`. Fetch and repeat discovery if they differ.
If the local branch and directory are absent, run this example from the primary project root.

```sh
git worktree add -b gallery .worktrees/gallery origin/gallery
```

Repeat discovery before setup. Resolve any divergence with the owner. Never reset an existing checkout.
The tool rebuilds the local session lookup in shared Git metadata after ownership checks.
It upgrades older records from verified paths. Check any unknown worktree with Git before [registering](#register) it again.
Keep absolute checkout paths out of published records.

## Begin

Use `begin` when `gallery` has no agent registry. The current conversation becomes its main session.

| Product | Enter in the agent conversation |
| --- | --- |
| Codex | `$ewe-skills:letsagent begin gallery` |
| Claude Code | `/ewe-skills:letsagent begin gallery` |
| Antigravity | `letsagent begin gallery` |

1. Check the goal, active story, owner decisions and workbench checks.
2. Review new project hooks in all three products. [Activate them](#activate-and-check-the-hooks) before relying on automatic reminders.
3. Inspect the [status report](#status). Resolve missing records before assigning work.
4. After `begin`, save a [checkpoint](#checkpoint) and [publish](#commit) the initial records and reviewed settings.
5. [Verify the remote checkpoint](#verify-remote) on the work branch.

```sh
python3 -B "$tool" begin --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
```

The command installs the project tools and creates `.agentbench/gallery/agents.json` and `main-agent.md`.
It leaves project planning to letsbegin. The first ordinary worker triggers timer registration.
Repeating `begin` for the same active owner preserves the registry.
If another session owns this workbench, check that session before using [resume](#resume).
Both `begin` and `resume` check ownership before updating project hooks.

## Resume

Use `resume` when a saved registry exists. You can change computers, products or both.

| Product | Enter in the agent conversation |
| --- | --- |
| Codex | `$ewe-skills:letsagent resume gallery` |
| Claude Code | `/ewe-skills:letsagent resume gallery` |
| Antigravity | `letsagent resume gallery` |

1. Check the branch and unpublished files. Read the [recovery guidance](#publish-and-recover).
2. Check whether the previous main agent and workers still run. Keep their files until you know.
3. Read the goal, work order, progress, lessons, active story, features and approved plan.
4. Compare the saved assignments with the product's worker list. Report missing evidence and the next action.

```sh
python3 -B "$tool" resume --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
```

If the registry is missing, recover the published records. Never substitute a new session.
Use ordinary `resume` for a closed workbench.
A different session or product needs `--takeover` for an open workbench.
**Use this example only after confirming the previous owner no longer controls the workbench.**

```sh
python3 -B "$tool" resume --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer" --takeover
```

The script cannot detect an agent on another computer.
Resuming with the same product and main session preserves worker identifiers and assignment states.
Only a change of ownership pauses active and verifying assignments and clears worker bindings for unfinished work.
The registry keeps previous identifiers in the assignment history.
Check interrupted writer updates with their requesters. Preserve assignment names and parent links when replacing workers.
[Review all assignments](#coordinate-and-report) before resuming unfinished work. Keep completed assignments closed.
Verify the [timer](#reminder-status) in the new session.
After each resume, [commit](#commit) the refreshed checkpoint and [verify-remote](#verify-remote) the remote records on the work branch.

## Close

Use `close` to finish the work, verify the outcome and close the workbench session.
Use `close --force` only when the owner asks for an immediate handover of unfinished work.

| Product | Enter in the agent conversation |
| --- | --- |
| Codex | `$ewe-skills:letsagent close gallery` or `$ewe-skills:letsagent close gallery --force` |
| Claude Code | `/ewe-skills:letsagent close gallery` or `/ewe-skills:letsagent close gallery --force` |
| Antigravity | `letsagent close gallery` or `letsagent close gallery --force` |

### Graceful close

1. Ask supervisors for results from every descendant. Resolve outstanding reviews.
2. Compare the results with the approved checks. Ask the owner for direction on unresolved work.
3. Use `--verified` only after all checks pass. Python accepts this confirmation without running project checks.

```sh
python3 -B "$tool" close --workbench "$bench" --session "$session" --reason "Gallery checks pass" --verified
```

Without `--verified`, or with unfinished workers, the result is `stopping`. Check `remaining` and `action`.
Workers can still save checkpoints. [Review outstanding results](#review-worker-results) and resolve remaining work before closing.
Repeat `close --verified` after verification. Expect `stopped`, a final main-agent handover and `status: completed` in `.workbenches/<workbench>/WORKBENCH.md`.
[Publish](#commit) and [verify-remote](#verify-remote) the final changes before [cleanup](#cleanup).

### Forced close

1. Use product controls to interrupt task work. Contact every worker, including workers under supervisors.
2. Collect each unfinished assignment, changed files, checks, blockers and next action.
3. Save a `paused` checkpoint for each unfinished worker. Preserve completed assignments.

```sh
python3 -B "$tool" close --workbench "$bench" --session "$session" --reason "Owner requests immediate handover" --force
```

The first request starts timer cancellation. The result stays `destroying` until each worker is completed or paused and reviews are clear.
Check `remaining`. Keep unresponsive workers' files. Repeat `close --force` after collecting their handovers.
The final result is `destroyed` and `status: closed` in `.workbenches/<workbench>/WORKBENCH.md`. Incomplete work never becomes `completed`.
The registry and handovers remain available to [resume](#resume).
[Publish](#commit) and [verify-remote](#verify-remote) unfinished changes before [cleanup](#cleanup).
Neither closure mode kills product processes, pushes commits or deletes files.

## Overtake

Use `overtake` to put an existing conversation under letsagent management.
Use [resume](#resume) to transfer or reopen a managed workbench. Adoption never replaces a conflicting owner.

| Target | letsagent request | letsbegin alias |
| --- | --- | --- |
| Current conversation | `letsagent overtake gallery` | `letsbegin overtake gallery` |
| Selected conversation | `letsagent overtake gallery <session-id>` | `letsbegin overtake gallery <session-id>` |

Select `$ewe-skills:letsagent` in Codex, `/ewe-skills:letsagent` in Claude Code or `letsagent` in Antigravity.
The [letsbegin alias](../letsbegin/README.md#adopt-an-existing-conversation) uses the same [adoption checks](scripts/adoption.py).

1. Open the intended checkout in the product. Use the current conversation or supply the target identifier.
2. Let the target verify its identity and ownership. Never copy another conversation's identifier into an environment variable.
3. Check the handover. Include decisions, explicit approvals, branch, checks, blockers, missing history and next actions.
4. Review worker assignments and supervisors. Keep uncertain assignments on hold. Omit secrets and raw transcripts.
5. [Review the hooks](#activate-and-check-the-hooks). Complete new workbench templates with confirmed facts before publishing. Mark unknowns explicitly.
6. [Commit](#commit) both record directories with reviewed project files. Check the remote paths and [verify-remote](#verify-remote) the branch.

### Run inside the current conversation

Use the packaged script before project installation. Set `SKILL` to the absolute letsagent skill directory.
Use the [product and timer variables](#start-with-a-real-session-identifier). Skip the installation fallback if the product cannot verify identity.
The tool uses `CODEX_THREAD_ID`, `CLAUDE_CODE_SESSION_ID` or `ANTIGRAVITY_CONVERSATION_ID` for the chosen product. It checks the current Git checkout.
Supply the confirmed summary with `--note`. This example assumes the owner selected local storage.

```sh
python3 -B "$SKILL/scripts/letsagent.py" overtake --workbench gallery --harness "$product" --scheduler "$timer" --note "Owner selects local storage. Approval pending. Check offline access next."
```

For verified live workers, append one `--worker` argument per assignment to this initial command.
Supply a JavaScript Object Notation (JSON) object for each worker. Replace the identifiers with actual product values.

```text
--worker '{"name":"lead","agent_id":"actual-lead-id","assignment":"Review storage"}'
--worker '{"name":"browser","agent_id":"actual-child-id","assignment":"Check offline access","parent":"lead"}'
```

List supervisors first. Optional fields include `resume_id`, `branch` and `worktree`.
Use the same [checkout rules](#register) for adoption and registration.
The initial result lists the registry, assignments and missing records. The installer preserves existing workbench files.
A repeated request by the same active owner returns the saved report. Use [register](#register) or [checkpoint](#checkpoint) for later changes.
If publication fails, keep the local checkpoint and retry [commit](#commit).

### Request another conversation

Set `target` to the selected identifier. Run this example only when the target differs from the current conversation.

```sh
python3 -B "$SKILL/scripts/letsagent.py" overtake --workbench gallery --harness "$product" --session "$target"
```

For a local Codex thread, the tool checks [thread metadata](https://learn.chatgpt.com/docs/app-server) against the checkout before requesting a handoff.
It sends only the workbench request and target identifier. A `submitted` result confirms queue acceptance. Wait for the target's checkpoint.
If delivery fails, open the intended checkout. Run `codex resume <session-id>`, run `claude --resume <session-id>` or reopen the conversation in Antigravity.
Repeat the request in that conversation with its own summary. If the session remains inaccessible, report the missing history.
Resolve conflicting ownership or orphaned records before retrying. Never adopt the requesting conversation as a substitute.

## Install the plugin

Choose your product. The plugin makes the skill available to the agent.

**Codex**

```sh
codex plugin marketplace add ewe-studios/ewe-skills
codex plugin add ewe-skills@ewe-studios
```

**Claude Code**

```sh
claude plugin marketplace add ewe-studios/ewe-skills
claude plugin install ewe-skills@ewe-studios --scope project
```

For a local source checkout, replace `ewe-studios/ewe-skills` with its absolute path in the marketplace command.
Check the [repository installation guide](https://github.com/ewe-studios/ewe-skills/blob/master/README.md) if the skill does not appear.

## Install project hooks

### install

A hook runs a command when the product reports an event.
The [Python entry point](scripts/letsagent.py) calls the [installer](scripts/hooks.py) on `begin`, `resume` and initial `overtake`.
You can also install the hooks before the first session.

From the **assigned main worktree root**, run this command. Replace `/path/to/ewe-skills` with your source checkout.

```sh
python3 -B /path/to/ewe-skills/ewe-skills/skills/letsagent/scripts/letsagent.py install
```

The installer copies thirteen Python scripts, three role guides, five workbench templates and a checkpoint template to `.agentbench/tools/`.
It also copies `dispatcher.py` to `letsagent-hook.py` in the shared Git metadata.
This helper selects the verified main checkout for hook events. Without the helper, the command returns an empty response.
Run the full installer in the assigned main worktree after cloning or upgrading. Review changed hooks again.
The installer records file fingerprints in `.agentbench/tools/.letsagent.json` to detect local changes.
Codex and Claude Code each get ten handlers for nine events. A handler runs one command.
Nine handlers call the Python script. A separate command supplies the writing reminder on `UserPromptSubmit`.
Antigravity gets `letsagent` and `letsagent-writing` entries in `.agent/hooks.json`.

| Product | Project file | Python handler argument |
| --- | --- | --- |
| Codex | `.codex/hooks.json` | `--harness codex` |
| Claude Code | `.claude/settings.json` | `--harness claude` |
| Antigravity | `.agent/hooks.json` | `--harness antigravity` |

The installer reads all three files before writing. It preserves unrelated settings and removes duplicate copies of its own handlers.
Review the changes with `git status --short`. Inspect new files directly because a normal Git diff omits untracked files.
Resolve invalid settings or local script edits before retrying. Installation alone creates no workbench session.

## Review the writing reminder

The owner supplies this exact command for Simplified Technical English.
Compare the command in each product's hook browser with this text. The settings files escape quotes and backslashes.

```sh
printf '%s\n' '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"Write every response in ASD-STE100 Simplified Technical English (STE). Rules: at most 20 words in a step sentence and 25 words in a description sentence; active voice; simple present tense; one idea in each sentence; common words, each word with one meaning; no idioms; spell out each abbreviation at its first use in each document. This applies to all text for the user: explanations, plans, reports, specification documents, code comments, commit messages and pull request text."}}'
```

The command supplies instructions for future prompts. It cannot change the prompt that installs it.
To install only this reminder, run the following command from the target project root.
Use an existing directory without symbolic links. With an explicit root, this option works without Git.

```sh
python3 -B /path/to/ewe-skills/ewe-skills/skills/letsagent/scripts/letsagent.py --root "$PWD" install --writing-only
```

[letsbegin](../letsbegin/README.md) uses this option for missing or duplicate reminders.
It keeps one writing command per product and leaves session hooks alone.
For this option, review only the writing command under `UserPromptSubmit` in the steps below.

## Activate and check the hooks

### Codex

1. Start or restart interactive `codex` in the target project root.
2. Review the project and its scripts before you trust the project.
3. Enter `/hooks`. Select an event from the table below and press Enter to review its handlers.
4. Select the entry from this project's `.codex/hooks.json`. Compare each Python command with this text.

```sh
hook="$(git rev-parse --git-common-dir)/letsagent-hook.py"; [ -f "$hook" ] || { printf '{}\n'; exit 0; }; python3 -B "$hook" hook --harness codex
```

5. For a new or changed entry, press `t` inside the handler view only after review.
6. Confirm that the handler shows `Trusted` and `[x]`. Use Space to enable a trusted but disabled handler.
7. Review and trust the [writing command](#review-the-writing-reminder) separately under `UserPromptSubmit`.
8. Press Escape to return. For a full installation, verify all ten handlers across the nine events.
9. Restart the session to exercise `SessionStart` if it missed the first launch.

In Codex 0.177.4, `t` on the event list trusts all pending entries.
Use the individual handler view to avoid changing unrelated hooks.
Check the official [event list](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/tui/src/bottom_pane/snapshots/codex_tui__bottom_pane__hooks_browser_view__tests__hooks_browser_events_with_review_column.snap), [new handler](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/tui/src/bottom_pane/snapshots/codex_tui__bottom_pane__hooks_browser_view__tests__hooks_browser_review_needed_handler.snap) and [trusted handler](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/tui/src/bottom_pane/snapshots/codex_tui__bottom_pane__hooks_browser_view__tests__hooks_browser_handlers.snap) examples.
Other versions can use different keys. Follow the visible controls for that version.

Codex checks project trust and hook trust separately. It skips a new or changed hook definition until you trust it.
Review changes to the Python files too. The command text can stay the same when a script changes.
See [Codex hook review](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks).

### Claude Code

1. Start or restart `claude` in the project and review its workspace trust request.
2. Enter `/hooks`. Inspect the project entries from `.claude/settings.json`.
3. Check the [writing command](#review-the-writing-reminder) under `UserPromptSubmit`.
   For a full installation, also verify nine Python handlers with `--harness claude`.
4. Reload the session if the entries do not appear.

Claude Code provides a [read-only hook browser](https://code.claude.com/docs/en/hooks#the-hooks-menu).
Project policy can restrict hooks. Keep manual checkpoints if a product cannot run them.

### Antigravity

1. Open the project in Antigravity.
2. Inspect `.agent/hooks.json`. Check the `letsagent-writing` entry under `PreInvocation`.
3. For a full installation, also check the `letsagent` entry for `SessionStart`, `PreInvocation`, `PreToolUse`, `PostToolUse` and `Stop`.
4. Confirm each `letsagent` command passes `--harness antigravity`.

Antigravity loads project hooks from `.agent/hooks.json`. This path avoids modifying a `.agents/` submodule.

## Start with a real session identifier

The examples below use a shell. Set these variables once for the current project and product.
Run session commands in the assigned checkout. If supplied, `--root` must match that checkout.
Place `--root` before the command name. Use the main checkout root for the relative paths below.
For a linked worker, follow [the checkpoint example](#save-a-checkpoint-from-a-linked-worktree).
Use the main agent's actual session identifier.

```sh
bench=gallery
tool=.agentbench/tools/letsagent.py
product=codex
session="$CODEX_THREAD_ID"
timer=auto
```

Use `timer=native` if the current main session can create, list and cancel a single run at the requested deadline.
Otherwise keep `timer=auto` for the Codex terminal, Claude Code or Antigravity. Use `timer=system` when a product lacks session timers.
For Claude Code, set `product=claude` and `session="$CLAUDE_CODE_SESSION_ID"`. For Antigravity, set `product=antigravity` and `session="$ANTIGRAVITY_CONVERSATION_ID"`.

**For overtake**, the selected product must supply its own environment variable.
The tool treats `--session` only as the target. Neither a command argument nor a prompt hook proves identity.
If the variable is missing, keep the project unchanged. Reopen the intended conversation from its checkout.
Run `codex resume <session-id>`, run `claude --resume <session-id>` or reopen the conversation in Antigravity. Retry only when the product supplies its own identifier.

**For begin or resume**, install and activate the hooks first if the variable is empty.
Submit the intended request, such as `letsagent resume gallery`, in the product. The prompt hook supplies the actual session identifier to the agent.
Use that value for `session`. Never invent a value or use a worker identifier.

Session commands other than `overtake` can read `CODEX_THREAD_ID`, `CLAUDE_CODE_SESSION_ID` or `ANTIGRAVITY_CONVERSATION_ID`. The first value takes precedence.
Pass `--session` explicitly when more than one exists. Publication, remote verification, story verification, cleanup and reminder management require that flag.
Choose `--harness codex`, `--harness claude` or `--harness antigravity` for `begin`, `resume` and `overtake`. See the [scheduler options](#reminder-enable).

### status

Use `status` to inspect the handover without changing it. Correct a session mismatch before continuing.

```sh
python3 -B "$tool" status --workbench "$bench" --session "$session"
```

The [registry](scripts/registry.py) keeps one main agent per workbench. Each active workbench needs a distinct session.
The report lists the files to read, missing records, local record changes and workers that need resumption.
Check actual worker activity in the product. The report shows saved state only.

| Location | Contents |
| --- | --- |
| `.workbenches/gallery/` | Goal, work order, stories, tasks, checks and lessons |
| `.agentbench/gallery/agents.json` | Session and worker identifiers, parent links, assignments, status and revision numbers |
| `.agentbench/gallery/main-agent.md` | Main agent's decisions, coordination notes and handover |
| `.agentbench/gallery/workers/<name>.md` | Each worker's assignment and checkpoints |

## Delegate and save progress

The [main agent](agents/main-agent.md) launches workers through the product. The script records assignments.
A [worker](agents/worker-agent.md) can supervise other workers. The main agent retains delivery and closure.

### register

Use `--name` for the permanent assignment name. The default `--role worker` reports to `main-agent`.
A successful registration returns the assignment and creates its worker record on first use.
Reserve one name, launch that worker, and verify its product identifier with `status` before reserving another.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name lead --assignment "Check gallery support"
```

After the product starts `lead`, assign the browser check to its child.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name browser --parent lead --assignment "Check Linux browser"
```

If the product limits nesting, the main agent launches the child and preserves `--parent lead`.
A general worker can claim the only open reservation. Avoid unrelated launches during that interval.
Use `--agent-id` to register an actual identifier when necessary. Supply `--resume-id` only when the product provides one.
Include `--worktree` and `--branch` for an existing checkout. Only use `--own-worktree` for an exclusive checkout you can remove.

For example, set `worker` to the actual product identifier for `browser`. Repeat the parent when you bind its identifier.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name browser --parent lead --agent-id "$worker"
```

To assign a linked sibling, confirm that `git worktree list` includes its directory and branch.
Run this example in the main worktree after confirming the browser assignment.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name browser --parent lead --agent-id "$worker" --worktree .worktrees/browser-check --branch browser-check
```

Use `--worktree .` when the worker shares the main checkout.
For a linked sibling, use the path relative to the primary project directory, such as `.worktrees/browser-check`.
The tool checks the registration against Git. A supplied branch must match the checkout.
When the assignment changes, repeat registration with the confirmed worktree. Verify the existing worker record.
Check ownership if the identifier conflicts. Pause an active worker before replacing it.
Completed assignments stay closed. Choose a new name for new work.

### checkpoint

A checkpoint records information that a replacement needs. Follow the [note guide](templates/checkpoint.md).

```sh
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --name browser --status blocked --note "Browser missing. Check availability next."
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --note "Lead supervises browser. The Mac check passes."
```

Omit `--name` to update the main agent. A note advances that agent's revision.
Use `--current` instead of `--note` when nothing changes. It confirms that the record is current. Only the main agent can acknowledge numbered worker results.
Do not combine `--current` with `--status`, `--evidence` or `--writer`.

```sh
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --current
```

Choose `active`, `waiting`, `blocked`, `paused`, `verifying` or `completed` for `--status`.
Only a worker can mark an assignment `completed`. Supply real evidence after verification.
For example, if the Linux browser check passes, the worker can record this result.

```sh
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --name browser --status completed --note "Linux browser check passes." --evidence "Gallery opens and all six images load."
```

Finish child assignments first. Use `waiting` for an open question or `paused` for an unfinished handover.

### Save a checkpoint from a linked worktree

Stay in the assigned worker checkout. Use the main agent's session identifier and the worker's stable name.
The main record shows `.worktrees/gallery`. From the sibling checkout root, the path to that directory is `../gallery`.
Run the installed tool from the worker's `browser-check` checkout. Omit `--root`.

```sh
python3 -B ../gallery/.agentbench/tools/letsagent.py checkpoint --workbench gallery --session "$session" --name browser --note "Browser opens the gallery. Check offline access next."
```

Check the update in the main checkout's `.agentbench/gallery/workers/browser.md`.
The [local lookup](scripts/routing.py) checks the session and checkout before the tool updates that record under the main registry lock.
A worker checkout might lack active project hooks. In that case, use the explicit checkpoint above.
If the tool rejects the destination, [check the worktrees](#recover-a-checkout) with the main agent. Never install a second session.

### Review worker results

A verified completion or a new blocker requests an immediate review. A worker ending a turn does not prove completion.
Read `coordination.events` in [status](#status). Check each outcome and the evidence at its record path.
[Coordinate and report](#coordinate-and-report) now. Combine simultaneous results into one short update.
Set `number` to the last event number the main agent reviewed.
Use `ready` for approved work with satisfied dependencies, `blocked` for unresolved work or `none` after the final check.

```sh
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --review-through "$number" --remaining-work ready --note "Storage tests pass. Assign the offline check."
```

Supply both flags with a main-agent note. Never delegate this review to a writer.
Later results stay pending. If a number exceeds the latest event, read the registry again.
Check for pending results again before closure.

### Delegate one update

Register a [temporary writer](agents/state-writer.md) under the requester and launch it alone.
Give it the full note and the requester's current revision from `status`.
This example assumes `lead` still awaits the browser check and its revision is zero.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name scribe --role state-writer --parent lead
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --name lead --writer scribe --revision 0 --note "Browser check waits for installation."
```

The writer runs the second command. A successful update closes its assignment.
A stale revision stops the update. Reread the record and resolve the difference.
The requester checks the result and handles failures. A writer never starts another writer.

## Publish and recover

### commit

Only the main agent publishes changes. Verify the main worktree and branch before publication.
Review all pending records and project files before each commit.
Exclude private conversations, credentials and local caches.
The [delivery command](scripts/delivery.py) includes changes from both record directories across the project.
Use `-m` or `--message` for the commit message. List individual project files explicitly. For example, publish the initial hook settings after review.

```sh
python3 -B "$tool" commit --workbench "$bench" --session "$session" -m "Install gallery agent hooks" .codex/hooks.json .claude/settings.json .agent/hooks.json
```

The command pushes the current branch to `origin` and compares commit identifiers. It rejects nested checkouts and `.worktrees/` paths.
On push failure, preserve local work. Resolve the remote problem and repeat the command.
With no new changes, it retries the existing push.
Ordinary Git commands bypass these checks. The project has no background publisher.

The result lists the branch, commit and included files. Inspect every path before claiming delivery.
Resolve ignored records or staged Git links before retrying. Preserve unrelated staged changes.

### verify-remote

Check that the current branch and the same branch on `origin` point to the same commit.

```sh
python3 -B "$tool" verify-remote --workbench "$bench" --session "$session"
```

The command requires a committed registry and clean record directories. Expect `verified` to be true.
If verification fails, keep the local files. Publish pending records or resolve the remote difference first.
Check project files separately. A matching commit cannot prove that you included every intended change.

### Choose a recovery source

**Native recovery** uses surviving conversation history in the original product.
See [Codex resume](https://learn.chatgpt.com/docs/developer-commands?surface=cli) and [Claude Code worker resumption](https://code.claude.com/docs/en/sub-agents#resume-subagents).

**Git recovery** uses the committed branch. On a new computer, clone the project.
[Open the assigned linked worktree](#recover-a-checkout) before you restore the session and activate the hooks.
[Set the variables](#start-with-a-real-session-identifier) for the new product and session. Inspect local changes before updating an existing checkout.
Use [resume](#resume) for the saved registry. A fresh clone cannot restore unpublished edits or local product history.

## Verify stories and close them

Use verification to check that a workbench story and its features are complete.
Run verification in the target workbench checkout with its main session.
The target checkout is `.worktrees/<workbench>` on branch `<workbench>`.
The matching `.workbenches/<workbench>` and `.agentbench/<workbench>` directories must exist.
A story identifier is the directory name under `.workbenches/<workbench>/stories/`.
A different target workbench requires its own checkout.
From another checkout, the command reports the required target checkout.
The command changes no records in the wrong checkout.

| Product | Enter in the agent conversation |
| --- | --- |
| Codex | `$ewe-skills:letsagent verify gallery`, `$ewe-skills:letsagent story verify gallery/01-resume-work`, `$ewe-skills:letsagent story close gallery/01-resume-work` |
| Claude Code | `/ewe-skills:letsagent verify gallery`, `/ewe-skills:letsagent story verify gallery/01-resume-work`, `/ewe-skills:letsagent story close gallery/01-resume-work` |
| Antigravity | `letsagent verify gallery`, `letsagent story verify gallery/01-resume-work`, `letsagent story close gallery/01-resume-work` |

| Request | Behavior |
| --- | --- |
| `letsagent verify` | Uses the current workbench and asks which story to verify. |
| `letsagent verify gallery` | Uses the named workbench and asks which story to verify. |
| `letsagent verify gallery all` | Verifies every story without completion metadata. |
| `letsagent story verify gallery/01-resume-work` | Verifies one story only. |
| `letsagent story close gallery/01-resume-work` | Closes that verified story. |
| Append `--auto-close` | Closes each verified story without a close question. |

### verify

Read the verification scope for one workbench and story selection.
The command is read-only. It lists records, checks and structural gaps.

```sh
python3 -B "$tool" verify --workbench "$bench" --session "$session"
python3 -B "$tool" verify --workbench "$bench" --story "$story" --session "$session"
python3 -B "$tool" verify --workbench "$bench" --all --session "$session"
```

`--workbench` is optional. Without it, the command uses the active session route or checkout name.
Without `--story` or `--all`, the result has `action: "choose-story"`.
Ask the owner which story to verify. Then repeat the command with `--story`.
An explicit story must have its `STORY.md`. An unknown or bare story fails with an error.
`--all` selects every story without completion metadata. It reports complete stories.
When all stories are complete, the action is `workbench-complete`.
The result lists `workbench`, `workbench_path`, `agentbench`, `action`, `stories`, `selected`, `records`, `checks`, `missing` and `workbench_complete`.
Structural gaps are missing `WORKBENCH.md`, `GOAL.md`, story `STORY.md`, feature files and `check.md` files.

Follow the letsbegin [check contract](../letsbegin/Coordinator.md#7-the-check-contract) and [fresh agent rule](../letsbegin/Coordinator.md#8-fresh-agent-rule).
Load the [code verification](../systemic-verification/code-verification/SKILL.md) checks.
Register a fresh verification worker for each applicable check with `--story`.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name check-lint --story "$story" --assignment "Run the lint check. Report evidence."
```

The registry stores the story on the agent entry. The worker record shows `Story: <story>`.
Each worker returns pass or fail, the exact command, exit code and evidence.
A failed check returns to a worker for a fix. A new fresh agent reruns the check.
Run format, lint with zero warnings, types, tests, build and stack checks.
Run document, scenario parity, spec-lock, mutation, determinism, releasability and Git checks.
Run security checks when the change touches dependencies, input or secrets.
Apply worker autofixes for format and lint. Then rerun the affected checks.
Record the evidence in `progress.md` and commit the verified changes.
Check the remote commit with [verify-remote](#verify-remote).
A story stays open when a check fails or a report stays unreviewed.
After all checks pass, close the story for `--auto-close`. Otherwise, ask the owner first.
Keep worker outputs in `.agentbench-local/<workbench>/artifacts/<agent-name>/`.

### story verify

Verify only one story in the target checkout.

```sh
python3 -B "$tool" story verify --workbench "$bench" --story "$story" --session "$session"
```

The result has the same fields as `verify` with `--story`.
The command rejects an unknown story and a story without `STORY.md`.

### story close

Close one verified story and remove its verification resources.
Verification artefacts are verification agent records, owned worktrees and private outputs.
The command runs in the main session of the target checkout.
It removes completed verification agents, their records, artifact directories and owned worktrees.
It uses the same safety checks as [cleanup](#cleanup).
A dirty, unpushed or shared worktree blocks the close.
The command refuses the whole close when any agent or path has a blocker.
The result lists `blocked` items and keeps the story open.

```sh
python3 -B "$tool" story close --workbench "$bench" --story "$story" --session "$session" --verified
```

Without `--verified`, the command returns a preview only.
A verification agent must be completed and reviewed. It must have no children.
The command writes completion metadata at the top of `STORY.md`.

```yaml
---
status: completed
completed: 2026-12-24
---
```

The writer keeps existing front matter keys and the story body.
The command sets the completion date in UTC.
`verify`, `verify --all` and `story close` read this metadata.
The result includes `workbench_complete`, `remaining_stories` and `next`.
When all stories are complete, ask the owner whether to run `letsagent close`.
When the owner declines, report that `letsagent close` can close the workbench later.
After `close`, publish and [verify-remote](#verify-remote) the final records.
Then preview [cleanup](#cleanup) and ask whether to delete verification artefacts.
Use `--keep-verification` with cleanup when the owner keeps them.
Without a target, the skill uses the current story or asks the owner.

## Finish or leave early

Choose one command. Use product controls to contact every worker, including the workers below supervisors.

| Request | Main agent action | Required worker states | WORKBENCH.md status |
| --- | --- | --- | --- |
| `close` | Finish assignments, verify the workbench and ask for guidance on blockers. | Completed | `completed` |
| `close --force` | Stop task work now. Collect each unfinished summary and save incomplete changes. | Completed or paused | `closed` |

See [close](#close) for each mode and the required handover.
Verify the remote copy before removing any local files.

### cleanup

Use cleanup for open and closed sessions. Preview before removal.
Never remove the main checkout. The command reports candidate paths and whether it applied changes.

```sh
python3 -B "$tool" cleanup --workbench "$bench" --session "$session"
```

In an open session (`active` or `stopping`), cleanup removes completed, reviewed agents.
It accepts workers and temporary state writers only.
It keeps the main agent, unfinished workers, unreviewed reports and shared resources.
It keeps a supervisor while a child remains.
It removes an exclusive worktree only after its branch, local state and remote commit match.
It removes `.agentbench-local/<workbench>/artifacts/<agent-name>/` for each removed agent.
It removes orphan worker records without pending report events.
It keeps the shared cache and top-level artifact files.
The result lists safe `agents`, `records`, `orphans`, `paths` and `blocked` items.
Workers keep private outputs in `.agentbench-local/<workbench>/artifacts/<agent-name>/`.

In a closed session (`stopped` or `destroyed`), cleanup removes remaining owned resources.
It requires completed worker handovers. A destroyed session also accepts paused workers.
It verifies the remote branch head before removal.
It removes every verified owned worktree and the private `artifacts` and `cache` folders.
It keeps both record directories.
Private storage needs its `.owner` file and main session identifier.
It refuses a `destroying` registry until handovers finish.
The `--keep-verification` flag keeps artifact directories of verification agents.
A verification agent has a `story` field in the registry.
Other private files and folders still go.
The result includes both preview fields and remote verification fields.
It also lists the `kept` verification artifact directories.

Review every listed path. Check for active users and unique files.
Only after confirming every path is safe, apply the reviewed removal.

```sh
python3 -B "$tool" cleanup --workbench "$bench" --session "$session" --apply --idle
python3 -B "$tool" cleanup --workbench "$bench" --session "$session" --apply --idle --keep-verification
```

The `--idle` flag records that you check for active users. Check active users yourself.
If the tool rejects a directory, preserve it and investigate ownership, unique files or remote differences.
Repeat the preview after resolving the problem.
Commit the removed records with the project changes.

## Manage the coordination reminder

The [reminder tool](scripts/reminders.py) tracks the complete worker tree.
The first verified ordinary worker starts the timer. Reservations alone start no timer. Temporary writers do not count.
Keep timer commands and keys private. Local job identifiers stay in Git metadata. Another computer registers its own job on resume.

### Coordinate and report

Use this checklist for every current review, including immediate reports, native timers, queued messages and delayed hooks.
Discard only stale, duplicate or expired reminders. Continue approved pending work without waiting for the owner. Never pause ongoing work because of a reminder.

Discuss architecture with the owner. Delegate unless the owner asks otherwise. Choose the least costly capable model within budget.

1. Check every supervisor and worker. Recheck paused, stopped or blocked tasks.
2. Resume approved unfinished work immediately when blockers clear. Respect owner stops, holds and approval requirements.
3. Verify the evidence and delivery upstream. Distinguish a pushed branch, an open pull request and a merged change. Keep completed assignments closed.
4. Give idle workers new approved assignments first. Start more workers for independent tasks. When nothing is ready, collect handovers and release finished workers.
5. Tell the owner who is doing what, what changed, what remains blocked and what action you took.

Continue coordinating until all approved work finishes or needs owner input.

For example, a worker pauses signing tests because the build machine is overloaded.
Check the load and confirm that no earlier test run is active.
Resume the approved tests when capacity returns. If the owner imposed a hold, wait for its release.

> Sam resumed the signing tests after the load dropped. Lee's installer fix is in an open pull request.
> I assigned Lee the approved upgrade checks. The release still needs your approval.

### Adaptive timing

The default waits repeat every 5, 10 and 15 minutes during steady progress.
Starting at 09:00 gives reviews at 09:05, 09:15, 09:30, 09:35, 09:45 and 10:00.
A verified worker start or a resume with open work restarts the first wait.
A verified completion or new blocker requests [immediate review](#review-worker-results) and restarts the wait.
Simultaneous reports share a review. Repeating an unchanged blocker or ending a turn leaves the deadline intact.
After a delay, the next wait starts from delivery. The tool skips missed checks.

The registry stores `coordination.schedule`. Older workbenches use the defaults.
To change the waits, set `intervals_minutes` to a nonempty list of positive whole minutes.
For example, use `[3, 6, 9]` with the `repeating_backoff` strategy.
Keep `reset_on_worker_start`, `reset_on_resume` and `cancel_when_complete` true for the default behavior.
Run [reminder status](#reminder-status) to check the local deadline. Commit reviewed schedule changes with the registry.

### reminder

Only the main agent manages the timer. Use [status](#reminder-status), [enable](#reminder-enable), [confirm](#reminder-confirm), [disable](#reminder-disable) or [removed](#reminder-removed).
Each action takes `--workbench` and `--session`. Match the job identifier to this workbench before changing an existing timer.

#### reminder status

The skill always selects a timer on `begin`, `resume` and initial `overtake`. Direct commands without `--scheduler` do not enable new schedules.
Use this command to check the current job and retry a failed operation.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" status
```

Unlike [workbench status](#status), this command can start or remove a job to match the current assignments.
Expect `idle` with no work, `requested` for a new native timer or `registered` for an active registration.
For `unavailable`, check the reported scheduler problem. For `cancelling`, [verify removal](#verify-cancellation).

#### Use a timer in the main session

A native timer runs in the current main session. The product must let that session list and cancel the timer.

#### reminder confirm

1. Select `--scheduler native` when the main session can schedule one run at the requested deadline.
2. Check the returned `reminder` after registration. A `requested` status means the timer still needs setup.
3. In Claude Code, use `CronList` to check for the exact key. In Antigravity, use `manage_task` with `list`. Reuse a matching job.
4. Otherwise create a one-shot timer. In Claude Code, use `CronCreate` with the returned prompt, local deadline and `recurring=false`. In Antigravity, use `schedule` with `DurationSeconds` and the returned prompt.
5. Verify the identifier in `CronList` or `manage_task` (`list`). Set `job` to its actual identifier. Confirm it with this command.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" confirm --job-id "$job"
```

Use equivalent tools in other products only when they target the same main session.
[Claude Code timers](https://code.claude.com/docs/en/scheduled-tasks) can run between turns and expire. Check the list again on resume.
After a reset, [confirm removal](#reminder-removed) of the old timer before creating the replacement.
A matching identifier changes `requested` to `registered`. Check the job list again if confirmation fails.

#### reminder enable

Select a scheduler with `--scheduler`. A scheduler runs the reminder at the specified times.

| Value | What it selects |
| --- | --- |
| `auto` | The default for `enable`. Claude Code and Antigravity request a native job. Codex selects a local scheduler. |
| `native` | A cancellable job in the current session. Follow the [confirmation steps](#reminder-confirm). |
| `system` | The local scheduler for the current operating system. |
| `cron`, `launchd` or `windows` | A specific scheduler. Use a supported choice for this computer. |

If session timers are unavailable, switch to local scheduling.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" enable --scheduler system
```

#### Use a local timer

The [local scheduler](scripts/scheduler.py) uses the current account. It wakes Python each minute to check the deadline.
It selects cron on Linux and macOS when available, launchd on macOS or Task Scheduler on Windows.
A supported [Codex terminal](https://learn.chatgpt.com/docs/developer-commands?surface=cli#codex-queue) can queue a request in the original thread.
A receipt only confirms submission. The request checks ownership again before it returns the checklist.
If live delivery fails, the next supported main-agent hook supplies one pending reminder.
A busy or inactive session can delay delivery. If scheduling fails, review the reported error and retry with `status`.

#### reminder disable

To suspend reminders, request cancellation for this workbench. Use [enable](#reminder-enable) to restore them later.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" disable
```

Expect `idle` after successful removal. Complete a pending native cancellation before changing timers.

#### Verify cancellation

The timer stays active through the last review. Record `none` only when all assignments and pending work are complete.
Verify cancellation after that review. New work starts a new job.
`close` retains the timer while workers finish. `close --force` and session exit request cancellation immediately.
Check the local scheduler after removal. Retry failed removals with [reminder status](#reminder-status).

#### reminder removed

For a native job, check the cancellation request. In Claude Code, use `CronDelete` only for that job. In Antigravity, use `manage_task` with `kill` only for that task.
Verify its absence with `CronList` or `manage_task` (`list`). Confirm removal with the original job identifier.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" removed --job-id "$job"
```

If a native timer expires while work remains, set `job` to the expired identifier.
Verify its absence in the original session. Clear its registration before requesting another timer.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" disable
python3 -B "$tool" reminder --workbench "$bench" --session "$session" removed --job-id "$job"
python3 -B "$tool" reminder --workbench "$bench" --session "$session" enable --scheduler native
```

Follow the new registration request. Verify and confirm the new job identifier.
Use `status` after a handover. Resolve a pending cancellation before you assume the replacement timer runs.
Never cancel another workbench's job.

### reminder-tick

The scheduler or a queued request runs this internal command. It can send a message to the main session.
Use the exact 32-character lowercase hexadecimal key from the registration. Never replay a tick as a health check.

```sh
python3 -B "$tool" reminder-tick --key "$key"
```

A due native tick returns the checklist and a new registration request. An early tick returns `early` without a review. A local job reports `submitted` for a queue receipt or `pending` for delayed delivery.
The next supported main-session event can deliver a pending reminder through `SessionStart`, `UserPromptSubmit` or `PostToolUse`.
Only the receiving session runs the following acknowledgement. Set `receipt` to the single-use key from the queued message.

```sh
python3 -B "$tool" reminder-tick --key "$receipt" --ack
```

A valid acknowledgement returns `current` and the checklist. It does not acknowledge worker evidence. The tool suppresses further submissions while one awaits acknowledgement.
For a current checklist, [coordinate and report](#coordinate-and-report) immediately.
Discard stale, duplicate or expired receipts. Continue approved pending work without waiting for the owner.
Check [reminder status](#reminder-status) if the expected job no longer exists.

## How the nine events work

### hook

This internal command processes one product event. The product supplies `--harness codex`, `--harness claude` or `--harness antigravity`.
The following example prints help without processing a live event.

```sh
python3 -B "$tool" hook --help
```

The product passes a JSON event to the script on standard input.
For example, the Codex handler runs `python3 -B "$tool" hook --harness codex` and reads the event from standard input.
The event needs `hook_event_name` and `session_id` for Codex and Claude Code, or `hookEventName` and `conversationId` for Antigravity. Check the product's event data if either field is missing.
Avoid replaying recorded events. They can change agent records and timers.
The script matches the product and session to an open registry.
When the event supports instructions, the script returns `hookSpecificOutput.additionalContext` for Codex and Claude Code, or `injectSteps` for Antigravity.
The product adds this text to the agent's context. The agent decides what belongs in the handover.

| Event | What the installed script does |
| --- | --- |
| `SessionStart` | Supplies the role and record paths. For an unknown session, suggests begin or resume without claiming a workbench. |
| `UserPromptSubmit` | The writing command supplies the writing rules. The script requests a review of new decisions. An explicit letsagent request can supply an unbound session identifier. |
| `SubagentStart` | Links a worker to its assignment or creates a new record. Supplies the worker or writer instructions. |
| `PostToolUse` | Requests a checkpoint review. Skips recognized maintenance commands, selected read operations and temporary writers. |
| `SubagentStop` | Requests a correction for a pending review. The event alone never proves completion. |
| `Stop` | Checks for a pending review before the main turn ends. The workbench stays open. |
| `PreCompact` | Records that the product starts shortening the conversation. |
| `PostCompact` | Records that shortening ends. The product can provide startup context again on a later startup event. |
| `SessionEnd` | Records the session end. Pauses the main agent when no worker has active or verifying status. |

A stop hook can return `decision: block` for Codex and Claude Code, or `decision: continue` for Antigravity, with a reason. It skips another correction when `stop_hook_active` or `continuationActive` is true.
A crash can skip the final event. Save decisions while the work proceeds.
The hooks never push changes. See the [Codex events](https://learn.chatgpt.com/docs/hooks) and [Claude Code events](https://code.claude.com/docs/en/hooks).

## Check the evidence

From the source repository root, run the [recovery check](https://github.com/ewe-studios/ewe-skills/blob/master/.workbenches/letsagent/checks/01-recovery/check.md).

```sh
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -v
```

The [hook tests](tests/test_hooks.py) send example product events to the installed commands.
The [recovery tests](tests/test_recovery.py) use real Git pushes and fresh clones in both directions.
The [registry tests](tests/test_registry.py) check assignments. The [delivery tests](tests/test_delivery.py) check publication and closed-session cleanup. The [cleanup tests](tests/test_cleanup.py) check open-session record removal. The [verification tests](tests/test_verification.py) check scope, story close and metadata.
The [writing tests](tests/test_writing_hook.py) verify the prompt command. The [timer tests](tests/test_reminders.py) check ownership and delayed delivery.
The [command tests](tests/test_reminder_flow.py) exercise the reminder commands with simulated product events.

The [verification record](https://github.com/ewe-studios/ewe-skills/blob/master/.workbenches/letsagent/progress.md) separates product checks from these tests.
Claude Code 2.1.346 runs the project hooks with a local test model and requests one correction.
The earlier test with Codex 0.177.4 covers nine Python handlers. It leaves individual hook trust unchanged.
That test excludes the new writing command.
A complete live handover between both products still needs verification in both directions.
