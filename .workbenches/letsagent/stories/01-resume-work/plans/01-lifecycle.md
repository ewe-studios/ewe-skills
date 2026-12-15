# Manage and resume agent sessions

The owner approves this plan and diagram on 2026-12-15. See the [story](../STORY.md) and [scenarios](../features/01-lifecycle.md).

## Terms

- A hook runs a command when a product reports an event.
- A checkpoint records a change that another agent needs to continue.
- A worktree is a separate checkout of a Git repository.
- The registry stores agent records in JavaScript Object Notation (JSON).

## Design

The main agent publishes local records with the work they describe.

```mermaid
flowchart TD
    A[Begin or resume] --> B[Load workbench and agent records]
    B --> C[Work or discuss]
    C --> D{Does recovery information change?}
    D -->|No| C
    D -->|Yes| E[Agent or writer updates local files]
    E --> F{Project commit or final handover?}
    F -->|No| C
    F -->|Yes| G[Main agent includes both record directories]
    G --> H[Commit and push]
    H --> I{Remote files match?}
    I -->|No| J[Keep local work and report]
    I -->|Yes| K[Continue or clean up]
```

The diagram covers the command interface. This feature has no graphical screens.

## Package and installation

1. Add ewe-skills/skills/letsagent/SKILL.md with begin, resume, stop and destroy commands.
2. Move the original main and worker instructions into ewe-skills/skills/letsagent/agents/. Keep the temporary state writer there.
3. Include Python scripts, templates, tests and usage examples. Verify both plugin packages contain the guides.
4. Use $letsagent resume <workbench> in Codex and /ewe-skills:letsagent resume <workbench> in Claude Code.
5. Install project scripts under .agentbench/tools/ on begin. Initialize the current session directly.
6. Merge managed entries into .codex/hooks.json and .claude/settings.json. Preserve unrelated settings and hooks.
7. Reject invalid settings before writing. Repeat installation without duplicates. Report pending hook trust or reload requirements.

### Role guide distribution

The repository and both products use the same role guides.

```mermaid
flowchart LR
    A[Project rules and templates] --> B[letsagent/agents]
    B --> C[Plugin installation]
    C --> D[.agentbench/tools/agents]
    D --> E[Session and worker hooks]
```

Keep all original responsibilities and add session instructions in the same files.
Remove the separate root definitions. Check the repository links and compare all three installed files byte for byte.
Test a second installation and an upgrade. Preserve local edits.

## Data and ownership

Use .agentbench/<workbench>/ beside .workbenches/<workbench>/. Validate names and keep paths inside the intended repository.
Store agents.json, main-agent.md and workers/<name>.md there.
Each workbench has one main agent. A worker can supervise several workers without taking the main role.
Use parent links to restore supervision and check all descendants before closure.
When a product limits nested creation, the main agent starts workers for the supervisor and preserves the logical parent. Detect an active owner before takeover.
Track stable names, parents, product, session, worker and resume identifiers, branch, relative paths, assignment, state and record path.
Retain previous execution identifiers when a replacement takes over. Allow missing native resume identifiers.
Record decisions, evidence, completed work, blockers, pending questions, next actions and the reason for stopping.
The main record also lists worker counts, assignments, dependencies and owner instructions.
Keep private transcripts, credentials and machine locks outside Git.
Serialize local registry changes with a file lock. Replace files atomically and detect stale revisions.

## Event handling

- SessionStart restores the main role for a known workbench. Repeated startup events preserve existing state.
- Ask for the workbench when the session has no clear association. Leave unrelated sessions alone.
- UserPromptSubmit reminds the agent to capture changes in direction.
- SubagentStart registers the worker and injects its role and record path through additionalContext.
- The main agent supplies assignment details and reconciles new workers with the registry.
- PostToolUse prompts a review after relevant edits, commands, tests and delegation.
- Before answering, each agent checks whether a replacement needs new information.
- Stop and SubagentStop check for pending updates. Request a bounded correction when necessary.
- A worker can wait or pause. Only verified completion removes the need to resume.
- PreCompact and PostCompact preserve and restore context where supported. SessionEnd records termination when available.
- Never depend on a final event after a crash.

## Local updates and Git delivery

Agents update records directly or send complete changes to a temporary writer.
The writer updates local files, reports the result and exits. Exclude writer actions from recursive reminders.
The requesting agent checks the result. A failed writer leaves the update with the requester.
No background process batches or pushes records. No hook commits after an ordinary turn.
Before every project commit, the main agent collects worker changes and reviews both record directories.
Include additions, edits and deletions from .workbenches/ and .agentbench/ with the intended project files.
Never stage or commit .worktrees/ or any nested checkout in the parent repository.
Use Git worktree information to identify alternate locations. Store only path and branch references in the registry.
Commit project files inside their own checkout on its branch. Never add the checkout as a Git link.
If the index includes a worktree, stop before committing and preserve the index.
Preserve unrelated staged changes. Check the staged content for omissions and unexpected files.
Push the commit and verify its files on the assigned remote branch.
Do not rewrite tracked records just to store the hash of their own commit.
At final handover, publish remaining records even when no code changes remain.

## Resume and close

Read local changes before reconciling remote history. Never overwrite unpublished work.
Read the goal, workbench, progress, lessons, active story, feature, plan and agent records. Report missing records.
Use native history when available. Otherwise give a replacement the assignment and next action from Git.
Check active workers before replacing them. Skip completed workers and temporary writers.
For stop, finish outstanding work, check delivery and ask for guidance on blockers.
For destroy, request immediate handover from all descendants. Save incomplete work without claiming verification.
Use product controls for worker communication. Python manages records and checks.
Verify remote copies before deleting anything. Preserve unresponsive workers and unique files.
Remove only owned, unused worktrees, temporary files and private caches. Preserve shared storage and both record directories.

## Verification and delivery

1. Run every linked scenario with isolated repositories and a local Git remote.
2. Exercise both products with real hooks in both recovery directions. Record any unavailable product checks.
3. Check repeated events, simultaneous writes, stale records, failed writers, invalid settings and failed pushes.
4. Verify a clean checkout recovers without local product history. Check that ordinary turns create no commits.
5. Check that cleanup retains shared caches, unrelated worktrees and unpublished files.
6. Verify package contents and the remote change list before reporting delivery.
