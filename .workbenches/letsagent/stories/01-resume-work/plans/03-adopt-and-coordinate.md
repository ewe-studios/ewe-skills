# Adopt a session and adapt coordination reminders

**Draft for owner approval.** Review the [examples](../features/02-adopt-and-coordinate.md) and both diagrams before implementation.
This proposal extends [session management](01-lifecycle.md) and replaces the fixed cadence in the [timer plan](02-coordination-reminder.md) after approval.

## Terms

- Adoption adds letsagent management to a conversation that already exists.
- A checkpoint records the verified information another agent needs to continue.
- A timer generation identifies the current schedule. A reset invalidates earlier generations.
- A review groups outstanding worker events for the main agent.

## Adopt a conversation

Both entry points delegate to the same letsagent Python implementation.

```text
letsagent overtake <workbench> [session-id]
letsbegin overtake <workbench> [session-id]
```

In Codex, select the installed skill with its plugin name. In Claude Code, use the plugin slash command.
The alias runs before ordinary letsbegin setup. It must not create a workbench before identity checks.

The target conversation must establish its own identity before it changes the project.

```mermaid
flowchart TD
    A[Request adoption] --> B{Current conversation?}
    B -->|Yes| C[Verify session and project]
    B -->|No| D[Open the selected conversation through its product]
    D --> C
    C --> E{Identity and ownership valid?}
    E -->|No| F[Report conflict without writes]
    E -->|Yes| G[Read or create workbench and install hooks]
    G --> H[Record decisions and reconcile workers]
    H --> I[Publish checkpoint and verify remote files]
    I --> J[Continue under one main agent]
```

1. Inspect the actual product, session identifier, repository, checkout and workbench before installation.
2. With no identifier, use the current conversation. With an identifier, use the product's supported session controls.
3. Prefer a handoff to the running conversation. Reopen an inactive conversation only when the product supports it.
4. Run adoption inside the verified target. Never assign an identifier to the wrong conversation.
5. If access fails, report the reason and exact recovery command. Never substitute the current session.
6. Reject a conflicting open owner or a session that already controls another workbench. Preserve existing files, hooks and timers.
7. Keep `resume --takeover` for a verified transfer of a managed session. Use ordinary resume for a closed registry.
8. Recheck ownership under the registry lock. Repeating adoption for the same active owner returns its state.
9. Reuse letsbegin templates for a missing workbench. Preserve existing work, settings, local edits and approval requirements.
10. Load the main role. Record visible owner decisions, explicit approvals, unresolved questions, branches, checks, blockers and next actions.
11. Register verified workers with their real identifiers, supervisors, assignments and worktrees. Flag missing context and uncertain worker status.
12. Never invent history or approval. Exclude secrets and raw transcripts. Keep unverified assignments on hold.
13. Have the main agent commit both record directories with intended project changes. Verify the remote paths before reporting portable recovery.
14. On publication failure, keep the local checkpoint and retry safely. Do not reassign workers or duplicate hooks on retry.

## Adaptive timing

Store the proposed settings in the workbench registry at `.agentbench/<workbench>/agents.json`.
Existing workbenches use defaults when this section is absent. Validate a nonempty list of positive whole minutes.

```json
{
  "coordination": {
    "schedule": {
      "strategy": "repeating_backoff",
      "intervals_minutes": [5, 10, 15],
      "reset_on_worker_start": true,
      "reset_on_resume": true,
      "cancel_when_complete": true
    }
  }
}
```

The main agent reviews events immediately. Routine reminders use the next interval only while work remains.

```mermaid
flowchart TD
    A[Start or resume with work] --> B[Schedule first interval]
    B --> C{What happens next?}
    C -->|Timer due| D[Review and advance cyclically]
    D --> C
    C -->|New worker| B
    C -->|Completion or new blocker| E[Queue one immediate review]
    E --> F[Verify results and assign approved work]
    F --> G{Any pending work?}
    G -->|Yes| B
    G -->|No| H[Cancel and verify removal]
    C -->|Destroy or exit| H
```

- Default waits repeat every 5, 10 and 15 minutes. One steady hour has six scheduled reviews.
- Count from the start or reset time. Skip missed deadlines after sleep. Never send a burst to catch up.
- A worker start or resume resets the interval. A verified completion or new blocker resets it and requests immediate review.
- Ignore state writers, repeated hook events, ordinary turn endings and unchanged blockers.
- Use explicit assignment state and evidence. A SubagentStop event alone cannot prove completion.
- Check all descendants and pending work. The main agent records whether ready, blocked or no work remains after review.
- Keep a review pending when the last worker finishes. Deliver its final result even if the timer stops.
- A blocked task needs attention without repeated reassignment. Start only approved work with satisfied dependencies.
- Preserve the four [coordination questions](02-coordination-reminder.md#behaviour), including model cost, delegation and architecture.

## Completion notification

> Gallery verification finishes. Review the evidence in the worker record. Check every worker and the pending task list.
> Assign ready work to each idle agent now. Resolve blockers or ask the owner for direction.
> If no approved work remains, collect handovers and release finished workers.

Attach this reminder to the worker report when possible. Include all affected names, outcomes and record paths.
Keep one outstanding review per main session. Accumulate concurrent results until the main agent acknowledges them.
Preserve any result that arrives during acknowledgement. Suppress a coincident timer reminder.
Use the supported parent notification channel first. Otherwise queue the review or inject it at the next supported main hook.
Show a delayed state when the product cannot wake the session. A queue receipt does not confirm review.

## Implementation and verification

- Update both skill entry points, guides and role instructions. Keep all lifecycle logic in letsagent.
- In `letsagent.py` and `registry.py`, separate read-only checks from installation. Reject stale product and session combinations under lock.
- In `hooks.py`, recognize both overtake forms. Route worker reports to the main agent and leave unrelated sessions alone.
- In `reminders.py`, track the interval index, deadline, generation, pending events and acknowledgement locally.
- In `scheduler.py`, prefer a cancellable native one-shot reminder. Reconcile the next deadline after review.
- Otherwise let the operating system wake Python to check the deadline. Only a due review may contact a model.
- Keep machine job identifiers outside Git. Remove only verified jobs. Handle existing five-minute jobs during upgrades.
- Test both entry points, both products, invalid identifiers, missing history, inaccessible sessions, concurrent adoption and publication retries.
- Use simulated time for the examples, custom intervals, resets, duplicates, stale messages, delayed delivery and cancellation.
- Run the session suite and reference audit. Record actual product and scheduler checks separately from simulations.
- Verify macOS on the Mac and Linux and Windows on Dark Tower. Leave the pull request for the owner to merge.

## Command guide acceptance

The [command guide](../../../../../ewe-skills/skills/letsagent/README.md) is the first deliverable.
Give every command a separate section. Start with a task index.
Show when to use each command, its inputs, an example, its result and how to recover from common errors.
Separate product skill commands from Python maintenance commands.
Show both adoption forms and the letsbegin alias. Mark proposed behaviour until it ships.
Check each command against the parser. Run representative examples in a temporary project.

## Proposed implementation details

### Check identity before setup

Read the running product's session information from the current environment or an authenticated product connection.
Compare the target identifier, product and actual project path with the current session.
Do not accept a command argument as identity evidence. An agent cannot claim another thread by copying its identifier.
When identity is unavailable, stop before writing and explain how to reopen the target with the supported product controls.
For example, use `codex resume <session-id>` or `claude --resume <session-id>` in the target project.
Check identity again after reopening. Keep the requester separate from the target.

### Save a review without losing concurrent events

Store the next event number, unresolved events and the last acknowledged number in the workbench registry.
Use a stable assignment name and execution identity to identify a new worker.
Count the first verified start once. Reserving an assignment does not count as a start.
Deduplicate repeated reports by execution, status transition and evidence. Exclude temporary writers.

Propose two optional arguments for the main agent's existing checkpoint command.
Use `--review-through <number>` with `--remaining-work ready|blocked|none` and a handover note.
Show the outstanding events and their numbers in status and resume output.
Acquire the registry lock. Verify the main session and reject numbers beyond the last event.
Acknowledge only the events through the supplied number. Preserve later events and make repeated acknowledgements harmless.
An unknown remaining workload requires review. Never cancel while an unreviewed event or open assignment remains.
Record these fields with the ordinary Git checkpoint. A clone restores events through the last published commit.
Keep the machine clock, timer generation and delivery receipts outside Git.

### Respect deadlines

Use elapsed time within a running process. Persist absolute deadlines locally for comparisons between processes.
Where a native timer cannot represent a deadline, use the local scheduler.
Wake Python each minute on a scheduler with minute precision. Check the deadline before requesting a model turn.
An event at 09:02 sets the default deadline to 09:07. A late callback delivers once and schedules from actual delivery.
A timer callback never sends a review early. A busy product can delay the next response.
Use the previous job definition to remove an older five-minute job before registering its replacement.
