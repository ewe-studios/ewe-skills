# Prune finished agent records in an open session

The owner approves this plan and diagram on 2026-12-20.
The `cleanup` command removes resources only after a session closes.
Long sessions accumulate completed worker records in `.agentbench/<workbench>/`.
The new `prune` command removes those records while the session stays open.

## Terms

- A finished agent is a completed worker or temporary state writer.
- An exclusive worktree is a registered worker checkout that one worker owns.
- An agent artifact directory is `.agentbench-local/<workbench>/artifacts/<agent-name>/`.
- An orphan record is a direct `workers/*.md` file without an agent entry.

## Command

Use the new subcommand with the main session identifier:

```sh
python3 -B "$tool" prune --workbench "$bench" --session "$session"
python3 -B "$tool" prune --workbench "$bench" --session "$session" --apply --idle
```

The first command previews the changes. The second command applies a reviewed preview.
`--apply` without `--idle` fails. `--idle` records that the caller checks for active users.
The command accepts `active` and `stopping` workbenches. It refuses closed workbenches.

## Eligibility

1. Keep the main agent always.
2. Keep workers with `active`, `waiting`, `blocked`, `paused` or `verifying` status.
3. Keep a completed agent when a pending report event references its name or record path.
4. Keep a completed supervisor when a child remains in the registry.
5. Remove a completed supervisor with its completed children when all are eligible.
6. Include completed temporary state writers when they have no children.
7. Keep an agent when an owned worktree or artifact directory fails a safety check.
8. Keep a worktree that another agent, another workbench or the main agent uses.

## Removals

For each eligible agent, the command does these actions:

- Remove the agent entry from `.agentbench/<workbench>/agents.json`.
- Delete the worker Markdown record at `.agentbench/<workbench>/workers/<name>.md`.
- Remove an exclusive worktree after verifying its branch, local state and remote commit.
- Remove `.agentbench-local/<workbench>/artifacts/<name>/` when it exists.
- Remove orphan worker files that no pending report event references.
- Keep the shared cache, top-level artifact files and other workbench files.
- Increment the registry revision when `agents.json` changes.

The command uses the registry lock and checks main-session ownership before any write.
It uses the same worktree checks as `cleanup`. It rejects links, mounts and nested repositories.
It validates every candidate and path before it removes anything.
If a candidate fails validation, the command blocks that candidate and keeps its resources.
The command reports each blocked name or path with a reason.

## Result

The result uses JSON. It contains these fields:

- `applied`: false for a preview and true after removal.
- `revision`: the registry revision after the command.
- `agents`: the names of removable agents.
- `records`: the worker record paths to delete.
- `orphans`: the orphan record paths to delete.
- `paths`: the worktrees and artifact directories to remove.
- `blocked`: objects with a name or path and a reason.

On apply, the listed `agents`, `records`, `orphans` and `paths` contain only verified removals.

## Design

The main agent checks ownership and the workbench status first.
The tool computes safe candidates and blocked agents under one lock.
The tool validates every path before it mutates the registry or the filesystem.

```mermaid
flowchart TD
    S[prune with main session] --> O{Owner and open workbench?}
    O -->|No| E[Refuse with an error]
    O -->|Yes| C[Find completed reviewed agents]
    C --> T{Completed children only?}
    T -->|No| B[Report blocked agent]
    T -->|Yes| R{Owned resources valid?}
    R -->|No| B
    R -->|Yes| P[Preview safe agents and orphans]
    P -->|No apply| Q[Report result without changes]
    P -->|Apply and idle| A[Remove paths, entries and records]
    A --> V[Save registry and report result]
```

## Hygiene rules

- The main agent reviews report events before it prunes the reporting workers.
- The main agent verifies pushed evidence before it prunes a worker with an exclusive worktree.
- The main agent commits the record deletions with the project changes.
- Workers keep temporary outputs in `.agentbench-local/<workbench>/artifacts/<agent-name>/`.
- The `.owner` file in `.agentbench-local/<workbench>/artifacts/` keeps the main session identifier.

## Verification

Add focused tests for preview, apply, revision changes and every eligibility rule.
Test shared and exclusive worktrees, dirty checkouts, unpushed commits and unsafe paths.
Test orphan files, pending report links, state writers and supervisor subtrees.
Test session mismatch, closed workbenches and missing `--idle` confirmation.
Run the full letsagent test suite on macOS.

## References

The existing [command guide](../../../../../ewe-skills/skills/letsagent/README.md#cleanup) describes closed-session cleanup.
The [registry script](../../../../../ewe-skills/skills/letsagent/scripts/registry.py) stores the agent entries.
The [delivery script](../../../../../ewe-skills/skills/letsagent/scripts/delivery.py) verifies worktrees before removal.
