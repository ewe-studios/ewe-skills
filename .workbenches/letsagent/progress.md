# Progress

The owner approves the plan and diagram on 2026-12-15.
Story 01 implements begin, resume, stop and destroy for one main agent and supervised workers.
The main agent publishes both record directories with project changes. Local reminders never push.

## Verification

The [recovery check](checks/01-recovery/check.md) covers the installed commands and both product event formats.
Both recovery directions pass with synthetic events, local Git remotes and fresh clones on macOS.
The tests restore a supervisor and skip completed work. They also check the final handover.
Claude Code 2.1.346 runs the project hooks with a local test model and requests one correction.
Codex 0.177.4 discovers nine hooks in a trusted test project. Individual hooks still require review.
Both products discover version 2.9.0.

## Next

Verify the full live handover in both directions after the owner trusts the hooks.
Keep the live check open until both products complete the handover.

## User guides

The owner requests a guide beside each skill and instructions for hook approval.
The [session guide](../../ewe-skills/skills/letsagent/README.md) explains installation, hook review and recovery.
The [repository index](../../README.md) covers plugin skills and the separate runner skill.

All 42 skill guides link to their instructions. All 226 local guide links resolve.
On macOS, two installations in a temporary project produce identical files.
Both products retain unrelated hooks and get one handler for each of the nine events.
The check leaves product trust settings unchanged.

## Role consolidation and skill references

Version 2.9.1 combines the original responsibilities and session instructions under letsagent.
The repository entry point, templates and both products use the same three guides.
Installation tests compare the source and installed files. They also verify upgrades and local edit protection.

The current branch includes letsimprove. The repository index now covers 43 skills.
The [skill map](../../ewe-skills/skills/letsbegin/skills.md) covers all 42 plugin skills.
The [reference check](checks/02-references/check.md) verifies local links, role sources and map entries.

All 34 session tests pass on macOS. The reference check verifies 103 packaged file entries.
The checker detects missing links, duplicate role guides and retired paths in negative tests.
The live handover check remains separate from these local checks.

## Writing prompt and scheduling

The [writing task](tasks/01-writing-hook/task.md) uses one installer in letsagent.
Letsbegin checks for the reminder during start and resume. Writing-only installation leaves session hooks unchanged.
All 14 writing tests pass on macOS. The tests execute the exact shell command in temporary projects.
The owner approves the [five-minute reminder](stories/01-resume-work/plans/02-coordination-reminder.md) and diagram.
Work starts on the scheduler and session controls.

## Coordination checks

The [coordination check](checks/03-coordination/check.md) covers one five-minute reminder per main session with outstanding workers.
A temporary macOS launchd job runs the test command with the expected arguments. Removal leaves no job.
The installed tool also registers one service for a supervisor and child. Completing the last assignment removes it.
An isolated Codex 0.177.4 thread accepts a queued test message. This check does not prove a model response.
Simulated scheduler tests cover cron and Windows Task Scheduler.
The test environment has no configured Dark Tower connection. [Live Linux and Windows checks](https://github.com/ewe-studios/ewe-skills/issues/33) remain open.
Native product timer creation and delivery still require a live session check.

The main agent checks every worker and assigns ready, approved work to each idle worker.
When no approved work remains, the main agent collects handovers and releases finished workers.

All 69 tests pass on macOS with the final idle-worker reminder.
The tests check the wording for native, queued and delayed delivery.

## Command guide and session adoption in 2.10.0

The owner approves the [plan and diagrams](stories/01-resume-work/plans/03-adopt-and-coordinate.md) on 2026-12-15.
The [command guide](../../ewe-skills/skills/letsagent/README.md) covers all 15 commands and the five reminder actions.
Both skills route adoption to letsagent. The target conversation checks ownership before installation.
The first checkpoint records known assignments and decisions. A repeat request preserves that checkpoint.

Routine reviews wait 5, 10 and 15 minutes in sequence. A verified completion or new blocker requests an immediate review.
The main agent checks the reported evidence and acknowledges the last number it reads.
Later reports stay open. Ready work and blocked work prevent final closure.

### Verification

All 88 tests pass on macOS. They cover concurrent adoption, publication retry, recovery from a fresh clone and simultaneous reports.
All 36 command examples parse. A disposable Git project exercises all 15 commands with simulated product identities and native timers.
Simulated clocks check deadlines, duplicate reports and cancellation. The tests simulate cron and Windows Task Scheduler.
A disposable macOS launchd job runs the expected command. Removal leaves no job.
Both products discover and enable version 2.10.0 in isolated local installations.
The Claude Code plugin and marketplace checks pass.

### Open checks

Dark Tower lacks the client certificate file `ca.pem` in this environment. [Live Linux and Windows checks](https://github.com/ewe-studios/ewe-skills/issues/33) remain open.
Verify live handoffs, native timer delivery and hook approval in disposable product sessions.
The owner controls the merge.

## Worktree records

The [worktree plan](stories/01-resume-work/plans/04-worktree-records.md) and diagram have owner approval.

Version 2.11.0 keeps the registry in the main agent's assigned worktree.
Every assigned agent records the project-relative path in Markdown and the registry.
The branch must match the worktree directory name. Agents can share one worktree.
Setup rejects the primary checkout, `master`, a missing branch and a branch mismatch.
A local lookup in shared Git metadata routes worker updates to the main checkout.
The main agent checks the branch before publication. Cleanup protects the main checkout and shared workers.

### Worktree checks

The macOS tests use disposable Git repositories with linked worktrees.
Two workers share the main agent's path and branch. A sibling worker updates the main registry through the installed hook command.
Fresh-clone recovery preserves completed records. The main agent and a reassigned worker record their new path.
The tests simulate product events. [Issue 33](https://github.com/ewe-studios/ewe-skills/issues/33) tracks remaining live checks.
All 101 tests across 11 modules pass on macOS. All eight delivery checks pass with real temporary linked checkouts.

## Coordination reminder correction

[Issue 35](https://github.com/ewe-studios/ewe-skills/issues/35) covers the ambiguous stop instruction in queued reminders.
The main agent uses one [checklist](../../ewe-skills/skills/letsagent/README.md#coordinate-and-report) for timed reviews and worker results.
It reports assignments, progress and blockers to the user. It resumes approved work when temporary blockers clear.
It checks delivery before assigning new tasks. Stale messages affect only the reminder.
The schedule stays unchanged.
All 102 macOS tests pass, including 23 reminder checks with simulated product events. Live delivery remains unverified.

## Prune finished agents

The owner approves the [prune plan](stories/01-resume-work/plans/06-agent-record-cleanup.md) and examples on 2026-12-20.
The `prune` command removes finished agent records during an open session.
Its default preview lists safe agents, worker records, orphan records and owned paths.
It also lists blocked items with a reason.
The command applies only with `--apply --idle`, under the registry lock and main-session ownership.
It keeps the main agent, unfinished workers, shared worktrees and agents with unreviewed reports.
It removes exclusive worktrees only after branch, local-state and remote-commit checks.
It removes `.agentbench-local/<workbench>/artifacts/<agent-name>/` and keeps the shared cache.
It preserves links, mounts and nested repositories and reports them as blocked.

### Prune checks

The 12 new prune tests use disposable linked worktrees and a local Git remote.
They cover preview, apply, revision changes, state writers, supervisors and orphan files.
They cover dirty and unpushed worktrees, shared worktrees, unsafe artifacts and closed sessions.
The skill reference check passes after the documentation changes.
The merged suite passes 139 tests across 15 modules on macOS.

## Discovery from master

The owner approves the [plan and diagram](stories/01-resume-work/plans/05-master-discovery.md) and [examples](stories/01-resume-work/features/05-master-discovery.md).
Discovery checks registered Git worktrees and their matching `.workbenches/<name>` and `.agentbench/<name>` directories before setup on `master`.
Each `.workbenches/<name>` directory has a 1-to-1 pairing with `.agentbench/<name>` using the exact same `<name>`.
Never split one body of work across workbenches. Each separate workbench is an independent body of work on its own.
Because each workbench is independent, there is no global pointer file on `master`.
The main agent verifies the work branch checkpoint after each begin or resume.

### Recovery evidence

All 127 tests across 13 modules pass in 179.588 seconds with six parallel processes. The suite skips no tests.
The suite includes 17 discovery tests, six pointer tests and nine routing tests.
The tests use local Git repositories and simulate the GitHub command-line tool.
The installed tool publishes a verified checkpoint and pointer. After a local merge, discovery selects the same session from `master`.
An authorized Git move preserves the handover and previous path. A copied active checkout fails the ownership check.
[Issue 38](https://github.com/ewe-studios/ewe-skills/issues/38) tracks live GitHub publication.
The project records identify no authorized disposable GitHub repository. The live check needs an approved target and an owner-controlled merge.
Live product handovers need separate evidence.

## Verify stories and close them

The owner approves the [verify plan](stories/01-resume-work/plans/07-verify-and-close.md) and examples on 2026-12-24.
The `verify` command returns story records, checks and structural gaps.
It reports the current or named workbench and asks for a story when none is selected.
`--all` selects every story without completion metadata. It reports complete stories.
Verification runs each check with a fresh verification agent and `--story`.
Workers fix gaps. New fresh agents rerun failed checks.
The `story verify` command verifies one story.
The `story close` command writes completion metadata at the top of `STORY.md`.
It removes completed, reviewed verification agents and their owned resources.
Dirty, unpushed, shared or unsafe resources block the close.
The command reports `workbench_complete` after the last story. Then the agent asks about `letsagent stop`.
The remote commit check is now `verify-remote`.
The unified `cleanup` command handles open and closed sessions.
Open sessions remove finished agents and their resources.
Closed sessions remove remaining owned worktrees and private folders.
`--keep-verification` keeps verification artifact directories.

### Verify and close checks

The 14 new verification tests use disposable linked worktrees and a local Git remote.
They cover scope, story selection, gaps, target checkout refusal and session ownership.
They cover metadata parsing, key and body retention, preview, close, blockers and completion fields.
The old prune tests now cover cleanup in an open session.
The delivery tests cover closed-session cleanup and `--keep-verification`.
Tests use `verify-remote` for the remote commit check.
The full suite passes 152 tests in 14 modules on macOS in 459.422s.
The skill reference check passes with all links and packaged files.
