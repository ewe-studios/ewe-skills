---
id: 03-coordination
trigger: after-feature
order: 3
scope: 01-resume-work
severity: high
---

# Check adaptive coordination reminders

## Purpose

The [main agent](../../../../ewe-skills/skills/letsagent/agents/main-agent.md) receives one reminder while workers need coordination.
The last review removes the job when no work remains. See the [plan](../../stories/01-resume-work/plans/03-adopt-and-coordinate.md).

## Prerequisites

Start in the source checkout with Git and Python 3. Use a test account for the operating system check.
Never use an existing project or an owner's conversation for a test job.

## Commands

Run the automated tests first. They use temporary repositories, simulated time and controlled scheduler responses.

```sh
python3 -B -m unittest discover -s ewe-skills/skills/letsagent/tests -v
```

Run the matching system check on each available host.
The [helper](check_scheduler.py) checks registration and removal with a temporary job.

On the Mac, use the current graphical session.

```sh
python3 -B .workbenches/letsagent/checks/03-coordination/check_scheduler.py --backend launchd
```

On Dark Tower with Windows, use the logged-in test account.

```powershell
python -B .workbenches/letsagent/checks/03-coordination/check_scheduler.py --backend windows
```

On Dark Tower with Linux, use a dedicated test account with no existing cron entries.

```sh
python3 -B .workbenches/letsagent/checks/03-coordination/check_scheduler.py --backend cron --isolated-user
```

## Product checks

Start a disposable workbench through [letsagent](../../../../ewe-skills/skills/letsagent/README.md).
Register and start a supervisor and two children. Check that only one job exists.
Repeat the start event. Verify that this duplicate does not reset the deadline.
Check elapsed waits of 5, 10 and 15 minutes during steady progress. The next wait returns to five minutes.
Observe the next scheduled message in the same main session. Record its arrival time and checklist.
Complete one child. Verify the immediate review includes the result and requests work for idle agents.
Check that a five-minute wait starts again. Complete the other child and its supervisor.
Confirm that the outstanding review includes both results. Mark remaining work ready and verify the reminder continues.
Resolve the last task and acknowledge the final review with no work left.
Verify the job disappears. Check the product's job list or the operating system scheduler.
Repeat after a takeover. Check that the old session cannot deliver a new reminder.

## Expected observation

All commands exit with zero. The main session gets the checklist. No temporary job remains.
Keep evidence for registration, delivery and removal separate. A queue receipt proves submission only.

## Failure meaning

Report the affected host, command, job identifier and last successful step.
Preserve unrelated jobs. Verify that any remaining test job belongs to this check before removing it.
