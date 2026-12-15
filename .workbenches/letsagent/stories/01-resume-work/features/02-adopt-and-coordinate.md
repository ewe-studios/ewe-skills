# Adopt a conversation and coordinate open work

The owner approves these examples with the [technical plan](../plans/03-adopt-and-coordinate.md).

As the owner, I want to make an existing conversation resumable without repeating its decisions.
I want prompt attention when workers finish and fewer routine reminders during steady progress.

```gherkin
Feature: Adopt an existing conversation
  Scenario Outline: Adopt the current conversation
    Given a conversation with decisions and two known workers
    When I enter "<skill> overtake gallery"
    Then that conversation becomes the single main session for gallery
    And the first checkpoint records the decisions, workers and next actions
    And a repeated request preserves the same records without duplicates
    Examples:
      | skill     |
      | letsagent |
      | letsbegin |

  Scenario: Adopt by session identifier
    Given the product can reopen the selected project conversation
    When I request overtake with that session identifier
    Then the selected conversation confirms its identity and adopts the workbench
    And the requesting conversation does not become a second coordinator

  Scenario: Preserve existing ownership
    Given another main session owns gallery
    When I request overtake for gallery
    Then the agent reports the conflict before writing files or installing hooks
    And the existing agent and timer keep control

  Scenario: Cannot verify the requested conversation
    When the product cannot verify the target or its project
    Then the agent explains how to open the intended conversation
    And neither conversation acquires ownership

  Scenario: Recover after adoption
    Given the main agent verifies the published checkpoint
    When I resume from a fresh clone in the other product
    Then I see the original decisions, known assignments and missing information
    And completed assignments stay closed

  # Coordinate with fewer scheduled reminders
  Scenario: Uninterrupted work
    Given work starts at 09:00 with the default intervals
    Then timed reviews occur at 09:05, 09:15, 09:30, 09:35, 09:45 and 10:00

  Scenario: A worker joins or the session resumes
    Given the current wait is fifteen minutes
    When a new worker starts or the main agent resumes
    Then the next timed review is due in five minutes
    And the previous deadline cannot trigger another review

  Scenario: Simultaneous completions
    Given two workers finish before the main agent reads its next notification
    When the main agent reads the completion notice
    Then one review names both workers and links to both results
    And it asks the main agent to verify the results and assign ready work to idle agents
    And any remaining work gets a fresh five-minute deadline

  Scenario: Report a blocker once
    When a worker reports a new blocker
    Then the main agent gets an immediate review request and a reset deadline
    And repeated reports of the same blocker do not restart the clock

  Scenario: Finish a turn without finishing work
    When a worker ends a turn without changing assignment status
    Then no completion notification or interval reset occurs

  Scenario: Pending work without active workers
    When the last worker finishes and an approved task remains ready
    Then the main agent receives the completion reminder and an assignment request
    And the timer remains active until review resolves the remaining work

  Scenario: Finish all work
    When the final review confirms no pending work
    Then the main agent receives the last result once
    And the system removes the owned timer and rejects stale messages

  Scenario: A review overlaps a new completion
    Given the main agent reads events through number 7
    When event 8 arrives before the main agent acknowledges number 7
    Then event 8 stays pending and the next review includes it

  Scenario: A product repeats a start event
    Given the coordinator reserves an assignment
    When the product reports the same worker start twice
    Then the timer resets only once for that execution

  Scenario: Retry a failed publication
    Given the first push fails after adoption
    When the main agent retries publication
    Then the local checkpoint and original assignments remain intact
    And the remote branch contains one adoption checkpoint

  Scenario: Resume signing tests after the Mac load drops
    Given high Mac load interrupts approved signing tests
    When the main agent confirms capacity at the next review
    Then it resumes the tests and reports the worker assignment to the user
    And other work continues

  Scenario: Use available workers first
    Given one worker delivers its change in a pull request
    And two independent approved tasks are ready
    When the main agent verifies delivery
    Then it assigns one task to the available worker
    And it starts another worker for the second task if needed

  Scenario: Ignore an old reminder
    When a reminder expires or arrives twice
    Then the main agent ignores only that reminder
    And ongoing assignments continue without duplicate reports
```
