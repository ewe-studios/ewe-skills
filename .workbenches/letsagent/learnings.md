# Lessons

- A turn can end while an assignment remains open. Track each separately.
- Local changes survive a session restart on the same disk. Another machine needs a successful push.
- A state writer can trigger repeated updates. Exclude maintenance actions from checkpoint reminders.
- Empty assignments produced a trailing blank line. Git rejected delivery. Use a default assignment description. See [issue 23](https://github.com/ewe-studios/ewe-skills/issues/23).
- A replacement needs a fresh reservation after takeover. Keep the stable parent and retire old product identifiers. See [issue 24](https://github.com/ewe-studios/ewe-skills/issues/24).
- Codex reviews hook definitions separately from project trust. Discovery alone does not prove execution.
- Installing the plugin makes the skill available. The project needs a separate hook installation before Codex can list its entries.
- The repository contains one runner skill outside the plugin. Include it separately in the [skill index](../../README.md).

## Shared role guides

The plugin includes only its own directory. Separate repository guides let the two versions diverge.
Keep the three role sources together in [letsagent](../../ewe-skills/skills/letsagent/agents/).
Compare installed guides with the source bytes after installation and upgrades.
[Issue 26](https://github.com/ewe-studios/ewe-skills/issues/26) tracks the original duplication.

The repository runner stays outside the plugin. Its guide belongs in the repository index only.
The plugin map uses the name from each skill and resolves paths from the plugin skills directory.
[Issue 27](https://github.com/ewe-studios/ewe-skills/issues/27) tracks outdated references.

## Installing writing prompts

Two handlers share UserPromptSubmit. Moving the checkpoint handler on reinstall changes the order.
Keep the first unconditional handler in place. Preserve compatible settings and unrelated handlers.
[Issue 29](https://github.com/ewe-studios/ewe-skills/issues/29) tracks this correction.
A project can start outside Git. Writing-only mode uses the explicit project directory and leaves parent projects unchanged.

## Five-minute coordination

- A worker can supervise several assignments. Check the whole registry before removing a job.
- Keep timer keys in local Git metadata. A fresh checkout must never reuse another computer's job.
- The product controls native timers. Python supplies the request and records confirmation after the main agent checks the product list.
- A Codex queue receipt proves submission. The main session must acknowledge the key before another message enters the queue.
- A busy session can delay delivery. Keep one pending reminder when direct delivery fails.
- Verify a native timer again after resume. An expired timer can leave its local registration behind.

## Session adoption

An identifier alone does not establish control. The target conversation needs to confirm its project and session before it adopts work.
A worker can finish a turn while its assignment remains open. Use assignment state and evidence before announcing completion.
The worker stop hook cannot guarantee immediate delivery to the main agent. Retain unacknowledged results for the next supported main hook.

## Session adoption and worker reviews

- A session identifier selects a conversation. Only the selected conversation can confirm its identity and take ownership.
- Check existing records before installing hooks. Repeat the ownership check under the registry lock to handle simultaneous requests.
- A worker can finish while the main agent reviews an earlier result. Acknowledge only the last number the main agent reads.
- Worker completion does not prove that the workbench is complete. Keep the timer while the main agent has ready work or unresolved blockers.
- A local scheduler can check a deadline every minute without contacting a model. A queued request proves submission only.

## Worktree selection

A worker can run a command from a different checkout. Its current directory alone cannot identify the main agent’s registry.

The primary checkout defines the base for each recorded path.
For example, the directory `.worktrees/gallery` uses branch `gallery`. The main agent and each shared worker record the same path.
A separate worker can have a stale tool copy. The hook uses local Git metadata to find the active main checkout.
A fresh clone restores the published records. Resume rebuilds the local lookup in the assigned worktree.

## Coordination checks

[Issue 35](https://github.com/ewe-studios/ewe-skills/issues/35) shows how a warning about stale reminders can interrupt active work.
Limit the warning to the reminder. Recheck temporary blockers separately from explicit owner holds.

## Discovery and pointer publication

- The [pointer](stories/01-resume-work/plans/05-master-discovery.md) identifies a remote checkpoint. The assigned checkout owns the active registry.
- A retry can follow a successful push and an interrupted request. Check the remote branch and open request before retrying.
- A Git worktree move preserves its private Git directory. A separate checkout can contain identical records but has another Git directory.
- Verify the Git directory, previous owner and vacant old path before changing the session route after an authorized move.

## Prune finished agents

Finished records accumulate in long sessions. Remove them without closing the workbench.
Preview before removal. Keep records that unreviewed report events reference.
Keep a completed supervisor until its children are removable in the same operation.
Check the exclusive worktree branch, local state and remote commit before removal.
Agent artifacts need one directory per agent so removal cannot touch active work.
