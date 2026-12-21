# Remind the main agent to coordinate

The owner approves this plan and diagram on 2026-12-15. This feature adds a timed reminder to [session management](01-lifecycle.md).
The letsagent Python tool owns the schedule. The letsbegin skill only requests the separate writing reminder.

The [adaptive schedule](03-adopt-and-coordinate.md) supersedes the fixed interval and cancellation rules below.

## Terms

- A harness is the product that runs the agent.
- A scheduler runs a job at a specified interval. Cron is a scheduler that uses a calendar expression.
- A worker includes a supervisor and its descendants. A temporary state writer only updates records.

## Behaviour

Register one reminder for the main session when the first ordinary worker starts.
Use the [adaptive schedule](03-adopt-and-coordinate.md#adaptive-timing). Exclude temporary state writers.
Keep the timer command private. Give the user a progress report at each current review.

1. Check every worker. Report who does what, recent results and remaining blockers.
2. Recheck stopped and paused tasks. Resume approved work when the blocker clears. Respect explicit owner holds.
3. Verify delivery in the upstream repository, a merge or a pull request. Keep completed assignments closed.
4. Give idle workers ready tasks first. Start more workers for independent work.
5. Continue coordinating until all approved work finishes or needs owner input. A reminder never pauses ongoing work.

Discuss architecture with the owner. Delegate unless the owner requests direct work.
Choose the least costly available model that meets each task's requirements.
Ignore only the expired or duplicate reminder. Continue approved pending work without waiting for the owner.

## Design

The Python tool selects one scheduler and checks that the same main session still owns the work.

```mermaid
flowchart TD
    W[Worker or session change] --> R{Work or reviews pending?}
    R -->|No| D[Remove owned job and verify removal]
    R -->|Yes| H{Same-session timer available?}
    H -->|Yes| N[Request native timer and verify its identifier]
    H -->|No| C[Register a local deadline check]
    N --> T[Check current ownership and outstanding work]
    C --> T
    T -->|Current| M[Send or queue one reminder]
    M --> A[Review assignments and report progress]
    T -->|Expired receipt| I[Ignore this reminder and continue work]
```

## Registration and delivery

1. Reconcile registration after worker starts, status changes, handover, resume and session closure.
2. Use the existing registry lock. Keep machine-specific job identifiers outside Git in the checkout's Git metadata.
3. Prefer a harness timer only when it targets the main session and supports cancellation.
4. In Claude Code, ask the main agent to use CronList, CronCreate and CronDelete.
   Use the recurring expression `*/5 * * * *`. Confirm creation and removal with CronList.
   Python supplies the prompt and records the returned identifier. These tools belong to Claude Code.
5. Otherwise use user cron on Linux and macOS when available. Support launchd on macOS and Task Scheduler on Windows.
   Use the current user's account. Preserve unrelated jobs and quote all paths. Keep the timer separate from the delivery method.
6. For a supported Codex terminal, use `codex queue --thread <session> --message <text>`.
   A queue receipt confirms submission only. Never open a second coordinator to deliver a reminder.
7. If live delivery is unavailable, save one pending reminder for the next main-agent hook. Report the delay.
   Report unavailable schedulers explicitly. Do not claim a running timer without verification.
8. Suppress duplicate pending messages. Never deliver an old reminder after a takeover.
9. On destroy or session exit, cancel the owned job. On stop, retain it while workers finish.
   On resume, reconcile stale registrations and restore only outstanding work. Retry failed removal and report it.

## Verification

Use fake clocks and scheduler commands to check registration, repeated events, failure and cancellation.
Test two supervised workers. Finish one and verify that the other still receives coordination.
Finish the last worker and verify removal. Check that a new worker registers a fresh job.
Test two independent workbenches, expired sessions, stale jobs, unusual paths, unavailable tools and failed delivery.
Check actual scheduling and removal with disposable jobs on macOS and on Dark Tower for Linux and Windows.
Verify native delivery separately. Never change unrelated jobs or send test messages into the owner's session.

## References

[Claude Code session jobs](https://code.claude.com/docs/en/scheduled-tasks) and [Codex queue](https://learn.chatgpt.com/docs/developer-commands?surface=cli#codex-queue) describe the product interfaces.
