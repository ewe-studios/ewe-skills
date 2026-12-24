# Verify stories and close a verified story

Review these examples with the [plan](../plans/07-verify-and-close.md).

As the owner, I want letsagent to verify workbench stories against their records and checks.
I want to close each verified story and stop the workbench when all stories complete.

## Context

A workbench groups its records under `.workbenches/<workbench>/`.
Each story lives in `stories/<story>/` with `STORY.md`, features, plans and checks.
The matching `.agentbench/<workbench>` directory holds the open session and agent records.
Verification confirms that a story and its features are complete and pass their checks.
A closed story gets completion metadata at the top of its `STORY.md`.
The workbench closes after every story is complete.

## Laws

| Law | Outcome |
| --- | --- |
| 1 | Verify and story close use the target workbench checkout and its main session. |
| 2 | Every check runs in a fresh verification agent. |
| 3 | A story is complete only after its verification checks pass and it closes. |
| 4 | Cleanup removes only verified idle resources. |

## Requirements

- **Invariant I1** — `.workbenches/<workbench>` pairs with `.agentbench/<workbench>` by exact name.
- **Invariant I2** — Story completion metadata stays in `STORY.md`.
- **Invariant I3** — The existing remote commit check uses the name `verify-remote`.
- **Must have** — `letsagent verify [workbench] [story|all] [--auto-close]`.
- **Must have** — `letsagent story verify <workbench>/<story>` and `letsagent story close <workbench>/<story>`.
- **Must have** — One `letsagent cleanup` command for open and closed sessions.
- **Must do** — Ask which story when `verify` receives no story.
- **Must do** — Run format, lint, autofix, type, test, build, document, parity, spec-lock and Git checks.
- **Must do** — Ask to close a verified story unless `--auto-close` is set.
- **Must do** — Ask to run `letsagent stop` when every story is complete.
- **Must do** — Ask whether to keep verification artefacts during workbench cleanup.
- **Must not** — Never mark a story complete before its checks pass.
- **Must not** — Never remove a dirty, unpushed or shared worktree.

## Examples

```gherkin
Feature: Verify stories and close a verified story
  Rule: Verify resolves the workbench, agentbench and story.

    Scenario: Verify the current workbench
      Given I work in the assigned checkout for one workbench
      When I request letsagent verify
      Then the agent uses the current workbench
      And it asks which story to verify

    Scenario: Verify a named workbench
      Given I provide a workbench name
      When I request letsagent verify for that workbench
      Then the agent uses the named workbench and its matching agentbench
      And it asks which story to verify

    Scenario: Verify all incomplete stories
      When I request letsagent verify for the workbench with all
      Then the agent selects every story without completion metadata
      And it reports the stories that are already complete

    Scenario: Verify one story
      When I request letsagent story verify <workbench>/<story>
      Then the agent verifies only that story

    Scenario: Close one story
      When I request letsagent story close <workbench>/<story>
      Then the agent closes only that verified story

    Scenario: Require the target checkout
      Given the current checkout belongs to another workbench
      When I request verification for a named workbench
      Then the command reports the required target checkout
      And it changes no records

  Rule: Verification finds gaps and runs checks with fresh agents.

    Scenario: Prepare the verification scope
      When I verify one story
      Then the result lists the story, feature, plan and check records
      And it lists missing structural records
      And it lists the story and workbench checks to run

    Scenario: Run each check with a fresh agent
      Given a story verification starts
      When each applicable check runs
      Then the main agent registers a fresh verification agent for that story
      And the fresh agent reports pass or fail with evidence
      And a failed check returns gaps to a worker before a new fresh agent reruns it

    Scenario: Repair format, lint and implementation gaps
      Given a feature has a stub, a format failure or a lint warning
      When the verification agents run the checks
      Then the result identifies each gap
      And a worker fixes the gaps before the affected checks rerun
      And the story stays open until every check passes

  Rule: A verified story closes with durable completion metadata.

    Scenario: Close a verified story
      Given every verification check for the story passes
      When I run letsagent story close <workbench>/<story>
      Then the top of its STORY.md gets completion metadata
      And the verification agents and their artefacts are removed
      And the result reports the story as complete

    Scenario: Close automatically after verification
      When I verify a story with --auto-close
      Then the agent closes the story after every check passes without a question

    Scenario: Ask before closing without auto-close
      Given I verify a story without --auto-close
      When every check passes
      Then the agent asks whether to close the story now

    Scenario: Refuse close with open verification work
      Given a verification agent for the story is active or has an unreviewed report
      When I run letsagent story close <workbench>/<story>
      Then the command reports the blocker
      And it keeps the story open and keeps the resources

    Scenario: Protect owned worktrees during close
      Given a verification agent owns a dirty or unpushed worktree
      When I run letsagent story close <workbench>/<story>
      Then the command reports the worktree blocker
      And it keeps the worktree, the agent record and the story metadata

  Rule: Workbench completion leads to stop and cleanup.

    Scenario: Ask to stop after the last story closes
      Given every story in the workbench has completion metadata
      When the last story closes
      Then the agent asks whether to run letsagent stop

    Scenario: Decline stop
      Given the owner declines stop
      When the last story closes
      Then the agent reports that letsagent stop can close the workbench later

    Scenario: Merge cleanup modes in one command
      Given the workbench has an open or closed session
      When the main agent runs letsagent cleanup
      Then an open session previews finished verification agents and owned resources
      And a closed session previews remaining owned worktrees and private folders
      And apply removes only verified resources after --idle

    Scenario: Choose whether to keep verification artefacts
      Given workbench cleanup finds verification artefacts
      When the owner chooses to keep them
      Then cleanup removes the other owned resources
      And it keeps the verification artefacts

    Scenario: Keep the remote commit check
      When the main agent checks the remote branch commit
      Then it runs letsagent verify-remote
      And the verify name belongs only to story verification
```
