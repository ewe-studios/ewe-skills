# Session lifecycle

Review these examples with the [plan](../plans/01-lifecycle.md).

```gherkin
Feature: Continue work from Git
  Scenario: Install twice
    Given both products have unrelated settings and hooks
    When I begin the same workbench twice
    Then each managed hook occurs once and unrelated settings remain intact

  Scenario: Save a decision without a file edit
    When I change a requirement in conversation
    Then the main agent records the decision locally before ending its turn
    And the reminder creates no commit or push

  Scenario: Delegate a checkpoint
    Given two workers change their assignments concurrently
    When one writes directly and one delegates the update
    Then both records change locally and the writer starts no other writer

  Scenario: Commit project work
    Given both record directories contain pending changes
    When the main agent commits a project change
    Then the same commit includes changes from both directories
    And the main agent verifies all three sets of changes on the remote branch

  Scenario: Exclude worktrees
    Given a checkout under .worktrees/ and another checkout at a different path
    When the main agent commits the parent project
    Then neither checkout appears as files or a Git link in the parent commit
    And both record directories can reference the checkout paths

  Scenario: Delegate supervision
    Given the main agent assigns a worker to supervise two other workers
    When I resume the workbench
    Then the same hierarchy has one main agent and three workers
    And only the main agent controls delivery and closure

  Scenario: Wait for guidance
    When a worker ends a turn with an unresolved question
    Then its record preserves the question and the assignment remains open

  Scenario: Recover after a crash
    Given a verified remote commit and no local conversation history
    When I resume in the other product from a fresh checkout
    Then the main agent restores the saved decisions and unfinished assignments
    And it leaves completed assignments closed

  Scenario: Stop with unfinished work
    When I request stop and a worker cannot finish
    Then the main agent reports the blocker and asks for direction before cleanup

  Scenario: Stop after delivery
    Given all assignments pass their checks and remote verification
    When I request stop
    Then the main agent removes only unused session resources and retains the records

  Scenario: Destroy with unfinished work
    When I request destroy
    Then workers stop task work and save summaries and unfinished changes
    And the main agent verifies remote delivery before cleanup

  Scenario: Preserve local work
    Given a failed push or an unresponsive worker
    When cleanup starts
    Then the main agent retains affected resources and reports the recovery steps
```
