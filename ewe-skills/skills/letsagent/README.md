# Continue agent work between Codex and Claude Code

Use `letsagent` when you need another session or computer to continue a project.
[letsbegin](../letsbegin/README.md) keeps the goal, stories and checks. [letsagent](SKILL.md) keeps the assignments and handovers.

> Resume gallery. Check which workers still run. Leave completed checks closed and continue the missing browser check.

Suppose Claude Code finishes the Mac check and waits for a Linux browser.
The main agent publishes both records with the project changes.
After you clone that branch, Codex can recover the unfinished assignment without the original chat.
**Another computer can recover only what reaches Git.**

## Start here

Use a local project checkout, Git, Python 3 and a shell that supports the commands below.
For publication, use a named branch and a writable remote called `origin`.
Choose the existing workbench, such as `.workbenches/gallery/`. Use [letsbegin](../letsbegin/README.md) to create missing project records.

| Action | Codex terminal | Claude Code terminal |
| --- | --- | --- |
| Start a new workbench session | `$ewe-skills:letsagent begin gallery` | `/ewe-skills:letsagent begin gallery` |
| Restore the last handover | `$ewe-skills:letsagent resume gallery` | `/ewe-skills:letsagent resume gallery` |
| Finish and close | `$ewe-skills:letsagent stop gallery` | `/ewe-skills:letsagent stop gallery` |
| Save unfinished work and leave | `$ewe-skills:letsagent destroy gallery` | `/ewe-skills:letsagent destroy gallery` |

These examples use the plugin. Select the skill with `$` in Codex if your installation shows a different name.
The skill also understands requests like `letsagent/resume gallery` after selection.
That spelling does not register a new command in either product.
See [Codex skill selection](https://learn.chatgpt.com/docs/build-skills) and [Claude Code skill names](https://code.claude.com/docs/en/skills).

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

A hook runs a command when the product reports an event.
The [Python entry point](scripts/letsagent.py) calls the [installer](scripts/hooks.py) on `begin` and `resume`.
You can also install the hooks before the first session.

From the **target project root**, run this command. Replace `/path/to/ewe-skills` with your source checkout.

```sh
python3 -B /path/to/ewe-skills/ewe-skills/skills/letsagent/scripts/letsagent.py install
```

The installer copies six Python scripts, three role guides and a checkpoint template to `.agentbench/tools/`.
It records file fingerprints in `.agentbench/tools/.letsagent.json` to detect local changes.
Each product gets ten handlers for nine events. A handler runs one command.
Nine handlers call the Python script. A separate command supplies the writing reminder on `UserPromptSubmit`.

| Product | Project file | Python handler argument |
| --- | --- | --- |
| Codex | `.codex/hooks.json` | `--harness codex` |
| Claude Code | `.claude/settings.json` | `--harness claude` |

The installer reads both files before writing. It preserves unrelated settings and removes duplicate copies of its own handlers.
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
python3 -B "$(git rev-parse --show-toplevel)/.agentbench/tools/letsagent.py" hook --harness codex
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

## Start with a real session identifier

Ask the agent to run `begin gallery` through the skill. Check the resulting session identifier, workbench name and missing records.
Use the following direct commands for diagnosis or manual recovery.
Run them in the project root with the main agent's session identifier.

```sh
bench=gallery
tool=.agentbench/tools/letsagent.py
product=codex
session="$CODEX_THREAD_ID"
timer=auto
```

Use `timer=native` if the current main session can create, list and cancel a five-minute timer.
Otherwise keep `timer=auto` for the Codex terminal. Use `timer=system` for Claude Code without session timers.
For Claude Code, set `product=claude` and `session="$CLAUDE_CODE_SESSION_ID"` instead.
If the variable is empty, install and activate the hooks first.
Submit `letsagent begin gallery` in the product. The prompt hook supplies the actual session identifier to the agent.
Use that value for `session`. Never invent a value or use a worker identifier.

```sh
python3 -B "$tool" begin --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
python3 -B "$tool" status --workbench "$bench" --session "$session"
```

The [registry](scripts/registry.py) keeps one main agent per workbench. Each active workbench needs a distinct session.
The report lists the files to read, missing records, local record changes and workers that need resumption.

| Location | Contents |
| --- | --- |
| `.workbenches/gallery/` | Goal, work order, stories, tasks, checks and lessons |
| `.agentbench/gallery/agents.json` | Session and worker identifiers, parent links, assignments, status and revision numbers |
| `.agentbench/gallery/main-agent.md` | Main agent's decisions, coordination notes and handover |
| `.agentbench/gallery/workers/<name>.md` | Each worker's assignment and checkpoints |

## Manage the coordination reminder

The [reminder tool](scripts/reminders.py) tracks the complete worker tree.
The first ordinary assignment starts a five-minute timer. Temporary writers do not count.
The main agent reviews progress, architecture, delegation and model choices privately.
It checks every agent and immediately gives available approved work to idle workers.
If no approved work remains, it collects each finished worker's handover and releases that worker.
Blocked work stays visible until the owner resolves it.
Local job identifiers stay in the checkout’s Git metadata. Another computer registers its own job on resume.

The skill always selects a timer on `begin` and `resume`. Direct commands without `--scheduler` do not enable new schedules.
Use this command to check the current job and retry a failed operation.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" status
```

### Use a timer in the main session

1. Select `--scheduler native` when the product can run a recurring job in the same main session.
2. Check the returned `reminder` after registration. A `requested` status means the timer still needs setup.
3. In Claude Code, use `CronList` to check for the exact key. Reuse a matching job.
4. Otherwise use `CronCreate` with the returned private prompt and recurring schedule `*/5 * * * *`.
5. Verify the job in `CronList`. Set `job` to its actual identifier. Confirm it with this command.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" confirm --job-id "$job"
```

Use equivalent tools in other products only when they target the same main session.
[Claude Code timers](https://code.claude.com/docs/en/scheduled-tasks) can run between turns and expire. Check the list again on resume.
If the timer is unavailable, switch to local scheduling.

```sh
python3 -B "$tool" reminder --workbench "$bench" --session "$session" enable --scheduler system
```

### Use a local timer

The [local scheduler](scripts/scheduler.py) uses the current account.
It selects cron on Linux and macOS when available, launchd on macOS or Task Scheduler on Windows.
A supported [Codex terminal](https://learn.chatgpt.com/docs/developer-commands?surface=cli#codex-queue) can queue a request in the original thread.
A receipt only confirms submission. The request checks ownership again before it returns the checklist.
If live delivery fails, the next supported main-agent hook supplies one pending reminder.
A busy or inactive session can delay delivery. If scheduling fails, review the reported error and retry with `status`.

### Verify cancellation

The last completed assignment cancels the job. New work starts a new job.
`stop` retains the timer while workers finish. `destroy` and session exit request cancellation immediately.
For a native job, check the cancellation request. In Claude Code, use `CronDelete` only for that job.
Verify its absence with `CronList`. Confirm removal with the original job identifier.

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

## How the nine events work

The product passes an event to the script as JavaScript Object Notation (JSON) on standard input.
The script matches the product and session to an open registry.
When the event supports instructions, the script returns `hookSpecificOutput.additionalContext`.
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

A stop hook can return `decision: block` with a reason. It skips another correction when `stop_hook_active` is true.
A crash can skip the final event. Save decisions while the work proceeds.
The hooks never push changes. See the [Codex events](https://learn.chatgpt.com/docs/hooks) and [Claude Code events](https://code.claude.com/docs/en/hooks).

## Delegate and save progress

The [main agent](agents/main-agent.md) launches workers through the product. The script records assignments.
A [worker](agents/worker-agent.md) can supervise other workers. The main agent retains delivery and closure.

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

A checkpoint records information that a replacement needs. Follow the [note guide](templates/checkpoint.md).

```sh
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --name browser --status blocked --note "Browser missing. Check availability next."
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --note "Lead supervises browser. The Mac check passes."
```

Use `--current` instead of `--note` when nothing changes. A worker needs `--evidence` for `--status completed`.
Finish child assignments first. Use `waiting` for an open question or `paused` for an unfinished handover.

### Delegate one update

Register a [temporary writer](agents/state-writer.md) under the requester and launch it alone.
Give it the full note and the requester's current revision from `status`.
In this example the requester is `lead` and its revision is zero.

```sh
python3 -B "$tool" register --workbench "$bench" --session "$session" --name scribe --role state-writer --parent lead
python3 -B "$tool" checkpoint --workbench "$bench" --session "$session" --name lead --writer scribe --revision 0 --note "Browser check waits for installation."
```

The writer runs the second command. A successful update closes its assignment.
A stale revision stops the update. Reread the record and resolve the difference.
The requester checks the result and handles failures. A writer never starts another writer.

## Publish and recover

Only the main agent publishes changes. Review all pending records and project files before each commit.
Exclude private conversations, credentials and local caches.
The [delivery command](scripts/delivery.py) includes changes from both record directories across the project.
List other files explicitly. For example, publish the initial hook settings after review.

```sh
python3 -B "$tool" commit --workbench "$bench" --session "$session" -m "Install gallery agent hooks" .codex/hooks.json .claude/settings.json
python3 -B "$tool" verify --workbench "$bench" --session "$session"
```

The command pushes the current branch to `origin` and compares commit identifiers. It rejects nested checkouts and `.worktrees/` paths.
On push failure, preserve local work. Resolve the remote problem and repeat the command.
With no new changes, it retries the existing push.
Ordinary Git commands bypass these checks. The project has no background publisher.

**Native recovery** uses surviving conversation history in the original product.
See [Codex resume](https://learn.chatgpt.com/docs/developer-commands?surface=cli) and [Claude Code worker resumption](https://code.claude.com/docs/en/sub-agents#resume-subagents).

**Git recovery** uses the committed branch. On a new computer, clone it and activate the project hooks.
Set the variables above for the new product and session. Inspect local changes before updating an existing checkout.

```sh
python3 -B "$tool" resume --workbench "$bench" --session "$session" --harness "$product" --scheduler "$timer"
```

If another session owns an open workbench, check whether its main agent and workers still run.
Add `--takeover` only after you confirm the previous owner no longer controls it.
The script preserves previous identifiers and flags unfinished work. It cannot detect a running agent on another computer.
Resolve missing records and review blockers before launching replacements. Keep stable names and parent links.
Skip completed workers and temporary writers. The saved decisions let a different product continue without the original chat.

## Finish or leave early

Choose one command. Use product controls to contact every worker, including the workers below supervisors.

| Request | Main agent action | Required worker states |
| --- | --- | --- |
| `stop` | Finish assignments, verify the workbench and ask for guidance on blockers. | Completed |
| `destroy` | Stop task work now. Collect each unfinished summary and save incomplete changes. | Completed or paused |

```sh
python3 -B "$tool" stop --workbench "$bench" --session "$session" --reason "Gallery checks pass" --verified
```

Use `--verified` only after the checks pass. The flag records your confirmation. Python does not run the project checks.

```sh
python3 -B "$tool" destroy --workbench "$bench" --session "$session" --reason "Owner requests immediate handover"
```

A response with `remaining` workers requires more handovers. Resolve pending reviews and repeat the chosen command.
Keep unresponsive workers' files. Neither command kills product processes.
Commit and verify the final records and remaining project changes before cleanup.

### Preview cleanup

```sh
python3 -B "$tool" cleanup --workbench "$bench" --session "$session"
```

Review every listed path. Check for active users and unique files. Repeat with `--apply --idle` only when removal is safe.
The script accepts registered, clean, exclusive worktrees directly under `.worktrees/` with matching branches and remote commits.
Private storage belongs under `.agentbench-local/gallery/artifacts/` or `.agentbench-local/gallery/cache/`.
Each directory needs its own `.owner` file with the main session identifier.
Keep shared caches outside these directories. Cleanup preserves the workbench and agent records.

## Check the evidence

From the source repository root, run the [recovery check](https://github.com/ewe-studios/ewe-skills/blob/master/.workbenches/letsagent/checks/01-recovery/check.md).

```sh
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -v
```

The [hook tests](tests/test_hooks.py) send example product events to the installed commands.
The [recovery tests](tests/test_recovery.py) use real Git pushes and fresh clones in both directions.
The [registry tests](tests/test_registry.py) check assignments. The [delivery tests](tests/test_delivery.py) check publication and cleanup.
These tests use simulated product events.

The [verification record](https://github.com/ewe-studios/ewe-skills/blob/master/.workbenches/letsagent/progress.md) separates product checks from these tests.
Claude Code 2.1.346 runs the project hooks with a local test model and requests one correction.
The earlier test with Codex 0.177.4 covers nine Python handlers. It leaves individual hook trust unchanged.
That test excludes the new writing command.
A complete live handover between both products still needs verification in both directions.
