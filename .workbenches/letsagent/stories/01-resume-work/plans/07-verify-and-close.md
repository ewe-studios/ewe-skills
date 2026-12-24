# Verify stories, close stories and merge cleanup

The owner approves this plan and diagram on 2026-12-24. Review the [examples](../features/06-verify-and-close.md) with this plan.

This plan adds verification for workbench stories.
It adds `letsagent verify`, `letsagent story verify` and `letsagent story close`.
It renames the remote commit check to `letsagent verify-remote`.
It merges `prune` and `cleanup` into one `letsagent cleanup` command.

## Owner decisions

- The new `verify` name belongs to story verification.
- The existing remote commit check becomes `verify-remote`.
- Verify and story close run only in the target workbench checkout with its main session.
- Story completion metadata lives at the top of the story `STORY.md`.
- `letsagent story close <workbench>/<story>` closes a verified story.
- `prune` and `cleanup` merge into one `cleanup` command.

## Terms

- Target workbench is `.workbenches/<name>` with the matching `.agentbench/<name>`.
- Story identifier is the directory name under `.workbenches/<name>/stories/`.
- Verification agent is a fresh worker registered for one story check.
- Verification artefacts are verification agent records, owned worktrees and private outputs.

## Commands

Keep Python flags consistent with the other letsagent commands.
The skill accepts the shown conversation forms and converts them to flags.

```sh
python3 -B "$tool" verify --workbench "$bench" [--story "$story" | --all] --session "$session"
python3 -B "$tool" story verify --workbench "$bench" --story "$story" --session "$session"
python3 -B "$tool" story close --workbench "$bench" --story "$story" --session "$session" [--verified]
python3 -B "$tool" cleanup --workbench "$bench" --session "$session" [--apply --idle] [--keep-verification]
python3 -B "$tool" verify-remote --workbench "$bench" --session "$session"
```

`verify --workbench` and `verify --story` are optional.
Without `--workbench`, use the active session route or the current checkout name.
Without `--story` or `--all`, return `action: "choose-story"` with the story list.
The skill asks the owner which story to verify, then repeats the command.
`letsagent verify {workbench} all` sets `--all`.
`--auto-close` is a skill option. The skill runs `story close` after checks pass.
The skill accepts `letsagent story verify <workbench>/<story>` and `letsagent story close <workbench>/<story>`.
Without a target, the skill uses the current story or asks the owner.
`story close` without `--verified` only previews the change and removal plan.

## Target workbench and story

1. Require an open registry for the target workbench.
2. Require the matching `.workbenches/<name>` and `.agentbench/<name>` directories.
3. Require the assigned checkout `.worktrees/<name>` with branch `<name>` and its main session.
4. For another checkout, report the required checkout and change no files.
5. Resolve a story from its exact directory name under `stories/`.
6. Reject an unknown story. Reject a story without `STORY.md`.
7. Treat `--all` as every story without completion metadata.
8. Report complete stories and leave them out of `--all`.

## Verification scope

The verify result is read-only. It returns JSON with these fields:

- `workbench`, `workbench_path`, `agentbench`
- `action`: `verify`, `choose-story` or `workbench-complete`
- `stories`: each story identifier, path and completion status
- `selected`: selected story identifiers
- `records`: story, feature, plan, research and check paths
- `checks`: story check paths and workbench check paths
- `missing`: absent or empty structural records
- `workbench_complete`: true only when every story is complete

The scope lists these structural gaps:

- A story without `STORY.md`.
- A story without feature files.
- A check directory without `check.md`.
- A missing workbench `WORKBENCH.md` or `GOAL.md`.

The fresh verification agents find content gaps and incomplete code.

## Verification workflow

The main agent follows the letsbegin [check contract](../../../../../ewe-skills/skills/letsbegin/Coordinator.md#7-the-check-contract)
and the letsbegin [fresh agent rule](../../../../../ewe-skills/skills/letsbegin/Coordinator.md#8-fresh-agent-rule).
The main agent also loads the [code verification](../../../../../ewe-skills/skills/systemic-verification/code-verification/SKILL.md) checks.

1. Identify the workbench from the request or the conversation.
2. Check the target checkout, branch and main session.
3. Run `verify`. Ask the owner for a story when the action is `choose-story`.
4. Read `WORKBENCH.md`, `STORY.md`, features, plans and checks with the owner skills.
5. Delegate gap fixes to normal workers. Keep the story open.
6. Register one fresh verification worker for each applicable check with `--story`.
7. Give the worker the check path and only the skills that the check needs.
8. The worker returns pass or fail, the exact command, exit code and evidence.
9. On fail, a worker fixes the cause. A new fresh agent reruns the check.
10. Run format, lint with zero warnings, types, tests, build and stack checks.
11. Run document, scenario parity, spec-lock, mutation, determinism, releasability and Git checks.
12. Run security checks when the change touches dependencies, input or secrets.
13. Apply worker autofixes for format and lint, then rerun the affected checks.
14. Record the evidence in `progress.md` and commit the verified changes.
15. Check the remote commit with `verify-remote`.
16. Close the story for `--auto-close`. Otherwise, ask the owner first.

A story stays open when any check fails or any agent report stays unreviewed.

## Story completion metadata

`story close` writes YAML front matter at the top of `STORY.md`.

```yaml
---
status: completed
completed: 2026-12-24
---
```

The parser accepts a story without front matter as incomplete.
The writer preserves existing front matter keys and the story body.
The writer sets `status: completed` and the completion date in UTC.
`verify`, `verify --all` and `story close` use this metadata for completion.
The main agent commits the changed `STORY.md` with the other records.

## Verification agents and artefacts

Add an optional `--story` flag to `register`.
The registry stores `story` on the agent entry when present.
The worker record shows `Story: <story>` after the `Workbench` line.
Verification agents keep normal worker status, review and evidence rules.
Verification outputs stay in `.agentbench-local/<workbench>/artifacts/<agent-name>/`.

## Story close

`story close` runs in the main session under the registry lock.
It uses the shared cleanup checks for every verification agent of the story.

1. Require `--verified` for a real close. Without it, return a preview.
2. Select agents with `story` equal to the closed story.
3. Require every selected agent to be completed and reviewed.
4. Reject children, active agents and unreviewed report events.
5. Validate every owned worktree, record and artefact path first.
6. Refuse the whole close when any path fails a safety check.
7. Remove owned worktrees, artifact folders, worker records and agent entries.
8. Write the completion metadata to `STORY.md`.
9. Save the registry and increment its revision when the agents change.
10. Return `workbench_complete` and the remaining stories.
11. When every story is complete, set `next` to ask about `letsagent stop`.

## Merge cleanup

Replace the `prune` and `cleanup` commands with one `cleanup` command.
Move the shared removal checks into one module and delete the old `prune` command.
The result includes both preview fields and closed-session verification fields.

### Open session

Use the open-session rules for `active` and `stopping` registries.
The command removes completed, reviewed workers and their resources.
It keeps the main agent, open workers, unreviewed reports and shared resources.
It removes owned exclusive worktrees only after the branch, local state and remote checks.
It removes `.agentbench-local/<workbench>/artifacts/<agent-name>/` for removed agents.
It removes orphan worker records without pending report events.
It keeps the shared cache and top-level artifact files.
It applies changes only with `--apply --idle`.

### Closed session

Use the closed-session rules for `stopped` and `destroyed` registries.
The command requires completed worker handovers. A destroyed session also accepts paused workers.
It verifies the remote branch head before removal.
It removes every verified owned worktree and the private `artifacts` and `cache` folders.
It keeps both record directories.
It refuses `destroying` registries until handovers finish.

### Verification artefacts

`--keep-verification` preserves verification artifacts during closed-session cleanup.
A verification agent has a `story` field in the registry.
Cleanup removes other private files and folders as usual.
Cleanup keeps the verified artifact directories of verification agents.
The `.owner` marker and its session check still apply.

### Cleanup flow

```mermaid
flowchart TD
    A[cleanup with main session] --> B{Registry status?}
    B -->|active or stopping| C[Find completed reviewed agents]
    B -->|stopped or destroyed| D{All handovers closed?}
    B -->|destroying| E[Refuse until handovers finish]
    C --> F[Validate owned worktrees, records and artifacts]
    D -->|No| E
    D -->|Yes| G[Verify remote head and private storage owner]
    F --> H[Preview safe removals and blockers]
    G --> H
    H -->|apply and idle| I[Remove verified resources]
    H -->|no apply| J[Report preview only]
    I --> K[Save registry on changes and report result]
```

## Verify and close flow

```mermaid
flowchart TD
    A[verify request] --> B[Resolve workbench, agentbench and story]
    B --> C{Story named or all?}
    C -->|No| D[Ask the owner which story]
    D --> B
    C -->|Yes| E[Return scope and structural gaps]
    E --> F[Run checks with fresh verification agents]
    F --> G{All checks pass?}
    G -->|No| H[Worker fixes gaps and new agent reruns]
    H --> F
    G -->|Yes| I[Record evidence and commit]
    I --> J{Auto-close or owner agrees?}
    J -->|No| K[Keep story open]
    J -->|Yes| L[story close removes verification resources and writes metadata]
    L --> M{Every story complete?}
    M -->|No| N[Report remaining stories]
    M -->|Yes| O[Ask whether to run letsagent stop]
    O -->|Yes| P[Stop, publish, then cleanup with keep or delete choice]
    O -->|No| Q[Report the stop command for later]
```

## Stop and cleanup

`stop` keeps its current non-destructive contract. It closes the session only.
After `stop`, the main agent publishes and verifies the final records with `verify-remote`.
Then it previews `cleanup`.
It asks whether to delete verification artefacts before the apply step.
The owner can choose to keep them with `--keep-verification`.
The owner can run `letsagent stop` later when they decline the stop question.

## Tests

- Add focused tests for workbench inference, explicit workbench and story selection.
- Test choose-story, all-story selection, complete stories and workbench completion.
- Test target checkout refusal and session ownership.
- Test metadata parsing, writing, key preservation and body preservation.
- Test story close preview, apply, blockers, active agents and unreviewed reports.
- Test dirty, unpushed, shared and unsafe resources during story close.
- Adapt prune tests to `cleanup` in open-session mode.
- Keep closed-session cleanup tests and add `--keep-verification` tests.
- Update tests and examples from `verify` to `verify-remote`.
- Run the full letsagent test suite and both workbench checks on macOS.

## Documentation

- Update the letsagent skill and command guide with verify, story verify, story close and cleanup.
- Rename the remote commit check to `verify-remote` in all guides and examples.
- Merge the prune section into the cleanup section.
- Update the main agent guide, letsbegin coordinator links, changelog and plugin version.
- Add this feature and plan to `WORKBENCH.md` and record evidence in `progress.md`.
