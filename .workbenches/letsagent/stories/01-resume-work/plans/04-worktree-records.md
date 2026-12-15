# Keep session records in the main agent's worktree

Status — Awaiting owner approval.

This plan extends the [session lifecycle](01-lifecycle.md) and [adoption](03-adopt-and-coordinate.md).
A Git worktree is a directory that holds a checkout. Its directory name can differ from its branch name.

## Example

The main agent works in `.worktrees/gallery`. The worker named `browser` uses the sibling directory `.worktrees/browser-check`.
The main agent stores the worker record at `.worktrees/gallery/.agentbench/gallery/workers/browser.md`.
Keep the file name stable. Show the worktree near the top of the file.

```markdown
# browser

Worktree: browser-check
```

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
3. Use the assigned worktree before setup. If the main agent starts on `master`, request the intended worktree before creating session files.
4. Keep tools, settings, records and timers with the main checkout. Never fall back to the primary checkout.
5. Use a local session lookup under shared Git metadata for linked worktrees. Keep absolute paths out of published records.
6. Verify the product, session, workbench, repository and checkout before routing worker updates or hook events.
7. Route worker checkpoints to the main checkout. Use its registry lock. Reject stale or ambiguous destinations before writing.
8. Verify the main checkout and branch before publication or cleanup. Never remove the main checkout.
9. Commit both record directories with the project work on the assigned branch. Exclude nested checkouts and Git links.
10. On a fresh clone, resume from the published records. Rebuild local routing after ownership checks.
11. Preserve earlier records in other checkouts. Never move, overwrite or delete unrelated work.

## Worker records

- Store the worktree directory name separately from the branch and assignment in the registry.
- Verify linked worktrees against Git. Accept registered siblings without allowing arbitrary paths outside the project.
- Show the main worktree name when a worker shares it. Use `Unassigned` for a reservation without a confirmed checkout.
- Update the same field when the assignment changes. Preserve handovers, completion evidence and previous worktree names in history.
- Keep the last confirmed name after cleanup. Verify the checkout again before reuse.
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
    And the master checkout remains unchanged

  Scenario: Record a worker in a sibling checkout
    Given browser uses browser-check on branch test/browser
    When browser saves a checkpoint from that checkout
    Then gallery contains one browser.md with worktree name browser-check
    And the worker checkout receives no duplicate session records

  Scenario: Change a worker checkout
    Given a worker shares gallery and later moves to browser-check
    When the main agent confirms the change twice
    Then one current field shows browser-check and the old handover remains

  Scenario: Protect other checkouts
    Given an explicit root conflicts with the main checkout or a worker belongs to another repository
    When the tool receives a write request
    Then the tool reports the conflict before changing files

  Scenario: Recover from Git
    Given the main agent publishes both record directories with its work
    When another product resumes on a fresh feature checkout
    Then the new checkout owns subsequent updates
    And completed records retain their last confirmed worktree names
```

Check hook delivery, timers, concurrent writes, stale copies, old records, cleanup and remote contents.
Run the full session suite and the skill reference audit. Record live product checks separately.
