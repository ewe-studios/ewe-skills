# Continue an assignment on another computer

As the owner, I want to change products without explaining the work again.

## Example

I begin the ewe_desktop_ui workbench in Claude Code. I change a requirement during discussion.
The main agent records my decision and assigns two checks. One worker finishes. Another waits for a Linux browser.
The main agent commits the project changes with both sets of records and pushes them.
I resume in Codex from a fresh checkout. The main agent checks the browser dependency.
It leaves the completed assignment closed.

## Activities

1. Begin a session and assign work.
2. Save decisions, evidence and next actions locally.
3. Publish the records with project work.
4. Recover unfinished work and clean up resources.

See the [scenarios](features/01-lifecycle.md) and [plan](plans/01-lifecycle.md).

## Adopt an existing conversation

I start a conversation before I choose a workbench. I want to keep its decisions and assignments when I start using letsagent.
I also want to review worker results immediately and reduce routine reminders while work progresses.

See the [approved examples](features/02-adopt-and-coordinate.md) and [design](plans/03-adopt-and-coordinate.md).

## Locate worker records

I want the main agent and each worker to show their project-relative worktree paths in their records. I want the main agent to keep the records in its own checkout.
See the [approved worktree rules and examples](plans/04-worktree-records.md).

## Prune finished agent records

I want to remove finished agent records during an open session.
See the [approved examples](features/03-agent-record-cleanup.md) and [design](plans/06-agent-record-cleanup.md).
