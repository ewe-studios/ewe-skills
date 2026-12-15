# Find the current workbench from master

Context: I want to start on `master` and continue the right [assignment](../STORY.md).
A pointer in `.agentbench` identifies the workbench, its main worktree, branch and saved session records.

These examples accompany the [draft plan](../plans/05-master-discovery.md). They await owner review.

## Laws

| Law | Outcome |
| --- | --- |
| 1 | I can merge the pointer separately from unfinished work. |
| 2 | Startup checks the workbench against Git before it resumes work. |

## Requirements

- **Invariant I1** — The main worktree owns the active session records.
- **Invariant I2** — The workbench, main worktree directory and main branch share one name after correction.
- **Must have** — The pointer identifies a checkpoint that another computer can read.
- **Must do** — Check the pointer and registered worktrees on every start from `master`.
- **Must not** — Never overwrite conflicting work or merge on my behalf.

## Examples

```gherkin
Feature: Find the current workbench from master
  Rule: I can merge the pointer separately from unfinished work.

    Scenario: Begin a new workbench
      When I begin a workbench
      Then I receive a pull request against master that changes only the pointer
      And the pointer identifies the published session and workbench

    Scenario: Resume after I merge the first pointer
      Given master contains the previous pointer
      When I resume the session with a new checkpoint
      Then I receive a new pull request for the updated pointer

    Scenario: Resume before I merge
      Given a pointer request remains open for this workbench
      When I resume the session with a new checkpoint
      Then the same request shows the new checkpoint

  Rule: Startup checks the workbench against Git before it resumes work.

    Scenario: Start from master after a merge
      Given the pointer identifies an available worktree
      When I start from master
      Then I continue in the matching worktree
      And the primary checkout stays unchanged

    Scenario: Recover without a pointer
      Given master lacks a pointer
      And one registered worktree matches my workbench and session
      When I start from master
      Then I continue in that worktree
      And I receive a pull request for the missing pointer

    Scenario: Correct an old path
      Given the pointer records an old path
      And Git confirms one matching worktree under the workbench name
      When I resume from master
      Then the session uses the verified path
      And the pull request shows the corrected path

    Scenario: Protect conflicting assignments
      Given two active checkouts claim my workbench
      When I start from master
      Then the agent reports both candidates
      And both checkouts stay unchanged
```
