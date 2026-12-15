# Start from master and publish the current workbench

This draft and diagram await owner approval. See the [proposed examples](../features/05-master-discovery.md).
This proposal extends the [worktree rules](04-worktree-records.md). Discovery precedes the request for an assigned checkout.

## What the owner merges

A separate pull request against `master` changes only `.agentbench/current.json`.
The work branch keeps the workbench, live registry, agent records and project changes.
The owner can merge the pointer as soon as the remote checkpoint passes verification.

| Field | Example for gallery |
| --- | --- |
| `workbench` | `gallery` |
| `branch` | `gallery` |
| `worktree` | `.worktrees/gallery` |
| `workbench_path` | `.workbenches/gallery` |
| `session_path` | `.agentbench/gallery` |
| `checkpoint` | Full Git commit identifier on the verified remote branch |

Resolve the worktree from the primary project directory. Resolve the other paths from the main worktree root.
Read worker assignments from `agents.json` in the session directory. Workers can keep distinct branch and directory names.
Keep private settings, absolute paths, timer keys and conversation content out of the pointer.

```mermaid
flowchart TD
    A[Start on master] --> B[Read pointer and inspect registered worktrees]
    B --> C{One verified match?}
    C -->|Conflict| D[Report candidates and preserve files]
    C -->|Missing checkout| E[Request approval for creation or recovery]
    C -->|Yes| F[Enter the assigned checkout and verify ownership]
    E -->|Approved| F
    F --> G[Begin or resume and verify the remote checkpoint]
    G --> H{Does master need an update?}
    H -->|No| I[Report the current pointer]
    H -->|Yes| J[Create or update the pointer pull request]
    J --> K[Verify the diff and give the owner the link]
```

## Discover before setup

1. Run discovery from the installed skill before letsbegin installs hooks or letsagent changes session state.
2. On `master`, read the pointer and list registered Git worktrees, even from a subdirectory.
3. Prefer the requested workbench name. Otherwise use the pointer or a single verified session when the pointer is absent.
4. Check the repository, path, branch, workbench records, registry and active owner. Reject unsafe paths and symbolic links.
5. If the pointer is stale, search registered worktrees for matching records. Never select a checkout by age alone.
6. Report conflicting claims before writing. Preserve unpublished changes and active assignments.
7. For a fresh clone, verify the remote branch contains the checkpoint and both record directories.
8. Request approval before creating a missing checkout. Recover from the verified branch without resetting existing work.
9. For a new workbench, verify the assigned checkout before creating records. Never replace a missing session during resume.
10. Enter the authorized checkout and repeat ownership checks under the registry lock. Keep `master` free of setup writes.

## Correct names and paths

Repair stale records automatically when Git confirms one canonical checkout. Preserve path history and completed assignments.
For example, replace an obsolete `.worktrees/gallery-old` reference with `.worktrees/gallery` on branch `gallery`.
If the actual directory or branch needs a rename, verify ownership and obtain explicit owner authorization first.
Require a clean, idle checkout and unused destinations. Check local and remote branch names.
Use Git to rename the branch or move the worktree. Recheck both names and rebuild local routing before resume.
Preserve the previous remote branch and stop on conflicts. Never rename independent worker checkouts to match the main workbench.

## Publish after begin and resume

1. Use the existing delivery checks to publish reviewed records on the work branch. Verify the remote commit and record contents.
2. Build the pointer from that verified checkpoint. Exclude `.agentbench/current.json` from routine work branch updates.
3. Compare with current `origin/master`. Skip unchanged retries and return any matching open request.
4. For a new request, build a separate branch from `origin/master` with an isolated Git index inside the assigned checkout.
5. Reuse an open request for this workbench. Verify its branch and previous contents before adding a new pointer commit.
6. Open a new request after a merge when the checkpoint changes. Never force a push or create another checkout.
7. Verify the remote head, base and single file diff. Return the request link and leave the merge to the owner.
8. On failure, report the failed step and retain the checkpoint. Recheck remote state before retrying to avoid duplicate requests.

Update the letsagent command guide, skill and main agent guide together. Align letsbegin startup instructions with discovery.

## Evidence

Run the [recovery suite](../../../checks/01-recovery/check.md) and [reference check](../../../checks/02-references/check.md).
Use disposable Git repositories and a simulated pull request service for the examples.
Check fresh clones, legacy names, active owners, unsafe paths, dirty checkouts, failed pushes, concurrent retries and unchanged pointers.
Compare the primary checkout and index before and after discovery. Inspect the remote diff and verify every pointer target.
Report live product and hosting checks separately from simulations.
