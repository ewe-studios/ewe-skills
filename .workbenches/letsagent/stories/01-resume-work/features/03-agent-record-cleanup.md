# Prune finished agent records from an open session

The owner approves these examples with the [technical plan](../plans/06-agent-record-cleanup.md).

As the owner, I want to remove finished agent records during a live session.
I do not want old records to clutter the workbench.

```gherkin
Feature: Prune finished agent records
  Scenario: Preview finished agents during a live session
    Given an active workbench with two finished workers and one active worker
    When the main agent runs letsagent prune for that workbench
    Then the result lists the two finished workers and their records
    And it lists each exclusive worktree and private artifact directory to remove
    And it keeps the active worker, the main agent and unfinished work

  Scenario: Apply a reviewed preview
    Given a preview lists only safe finished agents and orphan worker files
    When the main agent runs prune with --apply --idle
    Then the command removes each listed agent entry and Markdown record
    And it removes each verified exclusive worktree and private artifact directory
    And it increments the registry revision

  Scenario: Keep agents with an unreviewed report
    Given a finished worker has an unreviewed report event
    When the main agent runs prune
    Then the preview lists that worker as blocked
    And the apply action keeps its entry, record and resources

  Scenario: Remove a completed supervisor and its completed children
    Given a completed supervisor has only completed children
    When no report event is unreviewed
    Then the command removes the supervisor and its children together

  Scenario: Keep a supervisor with an unfinished child
    Given a completed supervisor has a child that remains in the registry
    When the main agent runs prune
    Then the preview lists that supervisor as blocked
    And the command keeps its entry and record

  Scenario: Keep shared resources
    Given a finished worker shares its worktree with another agent
    When the main agent runs prune
    Then the command keeps that worktree
    And it removes the worker record when all other checks pass

  Scenario: Remove an exclusive worktree only after verification
    Given a finished worker has an exclusive worktree
    When the worktree has local changes or an unpushed commit
    Then the command keeps the worktree and reports the blocker
    And it keeps the agent entry and record

  Scenario: Preserve an unsafe path
    Given a listed path is a link, a mount or a nested Git repository
    When the main agent runs prune with --apply --idle
    Then the command rejects that path
    And it keeps the path and its related agent entry

  Scenario: Remove orphan worker records
    Given the workers directory has a Markdown file with no agent entry
    When no unreviewed report event references that file
    Then the preview lists the file as an orphan
    And the apply action removes the file

  Scenario: Refuse a closed session
    Given the workbench is stopped or destroyed
    When the main agent runs prune
    Then the command reports to use cleanup for the closed session
```
