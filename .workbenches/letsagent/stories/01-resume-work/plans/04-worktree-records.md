# Keep session records in the main agent's worktree

The owner approves this plan and diagram on 2026-12-15.

This plan extends the [session lifecycle](01-lifecycle.md) and [adoption](03-adopt-and-coordinate.md).
A Git worktree is a directory that holds a checkout. The owner requires the branch name to match the worktree directory name exactly.

## Example

The main agent works in `.worktrees/gallery` on branch `gallery`.
Workers that share this checkout record the same path and branch.
The worker named `browser` uses the sibling directory `.worktrees/browser-check` on branch `browser-check`.
The main agent stores the worker record at `.worktrees/gallery/.agentbench/gallery/workers/browser.md`.
Keep the file name stable. Show the worktree near the top of the file.

```markdown
# browser

Worktree: .worktrees/browser-check
```

The owner also requires the main agent to show its own worktree name.
For example, `.worktrees/gallery/.agentbench/gallery/main-agent.md` contains the following field.

```markdown
# main-agent

Worktree: .worktrees/gallery
```

Refresh this field on begin, adoption and resume. Preserve the previous name when the session moves.
The owner requires project-relative paths in both records. The primary Git checkout defines the project root.
Use registered worktrees under `.worktrees/`. Keep the full relative path, including `.worktrees/`, in each current field and path history.
Never use a project name, absolute path or branch name as the worktree path.
Check the branch against the last path component for the main agent and every worker. Reject `master` before setup and check the branch again before publication.
Never create a new worktree without owner approval.

The main worktree owns the only active registry and worker records for this session.

```mermaid
flowchart TD
    M[Main agent in gallery] --> V[Verify session and main checkout]
    W[Worker in browser-check] --> V
    V -->|Match| B[gallery/.agentbench/gallery]
    V -->|Missing or conflicting owner| S[Stop before writing]
    B --> R[agents.json]
    B --> F[workers/browser.md]
    B --> A[main-agent.md]
```

## Rules

1. Resolve the main agent's Git checkout from its current directory on begin, overtake and resume.
2. Verify any explicit project root against that checkout. A subdirectory belongs to its own Git worktree.
3. Verify the assigned worktree under `.worktrees/` before setup. Reject the primary checkout. If the main agent starts on `master`, request the intended worktree before creating session files.
4. Keep tools, settings, records and timers with the main checkout. Never fall back to the primary checkout.
5. Use a local session lookup under shared Git metadata for linked worktrees. Keep absolute paths out of published records.
6. Verify the product, session, workbench, repository and checkout before routing worker updates or hook events.
7. Route worker checkpoints to the main checkout. Use its registry lock. Reject stale or ambiguous destinations before writing.
8. Verify the main checkout and branch before publication or cleanup. Never remove the main checkout.
9. Commit both record directories with the project work on the assigned branch. Exclude nested checkouts and Git links.
10. On a fresh clone, enter the assigned linked worktree under `.worktrees/` before resuming. Rebuild local routing after ownership checks.
11. Preserve earlier records in other checkouts. Never move, overwrite or delete unrelated work.

## Worker records

- Store the project-relative worktree path separately from the branch and assignment in the registry.
- Verify linked worktrees against Git. Accept registered siblings without allowing arbitrary paths outside the project.
- Show the main worktree path when a worker shares it. Use `Unassigned` for a reservation without a confirmed checkout.
- Update the same field when the assignment changes. Preserve handovers, completion evidence and previous worktree paths in history.
- Keep the last confirmed path after cleanup. Verify the checkout again before reuse.
- Upgrade older records from verified paths. Mark unknown names explicitly. Never infer a name from a branch.
- Apply these rules to registration, adoption, hook discovery, supervised workers and delegated updates.
- Update the skill, role guides and [command guide](../../../../../ewe-skills/skills/letsagent/README.md) with the example and recovery steps.

## Acceptance checks

Use a disposable Git repository for test fixtures. Leave the owner's worktrees unchanged.

```gherkin
Feature: Locate session records
  Scenario: Start in a linked checkout
    Given the main agent works in a subdirectory of gallery
    When the agent begins or adopts a session
    Then gallery contains the session tools and registry
    And main-agent.md shows Worktree: .worktrees/gallery
    And the master checkout remains unchanged

  Scenario: Record a worker in a sibling checkout
    Given browser uses browser-check on branch browser-check
    When browser saves a checkpoint from that checkout
    Then gallery contains one browser.md with Worktree: .worktrees/browser-check
    And the worker checkout receives no duplicate session records

  Scenario: Share the main checkout
    Given two workers use the main checkout on branch gallery
    Then both worker files and main-agent.md show Worktree: .worktrees/gallery
    And cleanup preserves the shared checkout

  Scenario: Reject a different branch
    Given .worktrees/browser-check uses branch test/browser
    When an agent requests that checkout for a session or worker
    Then setup stops before changing any records

  Scenario: Change a worker checkout
    Given a worker shares gallery and later moves to browser-check
    When the main agent confirms the change twice
    Then one current field shows .worktrees/browser-check and the old handover remains

  Scenario: Protect other checkouts
    Given an explicit root conflicts with the main checkout or a worker belongs to another repository
    When the tool receives a write request
    Then the tool reports the conflict before changing files

  Scenario: Recover from Git
    Given the main agent publishes both record directories with its work
    When another product resumes in .worktrees/gallery-next on a fresh clone
    Then the new checkout owns subsequent updates
    And main-agent.md shows the new project-relative worktree path
    And completed records retain their last confirmed worktree paths
```

Check hook delivery, timers, concurrent writes, stale copies, old records, cleanup and remote contents.
Run the full session suite and the skill reference audit. Record live product checks separately.
