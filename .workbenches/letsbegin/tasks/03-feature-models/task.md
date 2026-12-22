---
id: task-03
status: completed
depends-on: []
blocks: []
checks: [templates, storage, discovery, spec-lock, whitespace]
---

# Separate feature outcomes from technical plans

## Outcome

The [approved plan](../../plans/feature-models.md) keeps flat feature files and groups plans by purpose.
The owner explicitly confirms the complete documented feature before any technical exploration.
The owner approves applicable model and database plans before technical planning and approves the plan before implementation.

## Why this is not a story

This task changes the process for writing and checking specifications. It changes no product behaviour.

## Dependencies

No other task blocks this work. This task blocks no existing story.

## Steps

1. Update the coordinator and story guides under `ewe-skills/skills/letsbegin/`. Keep the embedded feature template.
2. Add the model, database and technical plan templates. Describe their destinations in `templates/README.md`.
3. Test separate plans with and without models or databases alongside legacy features with combined evidence.
4. Update discovery to count each feature once. Exclude model and database files from scenario discovery.
5. Check that the specification lock protects the feature, technical plan, applicable model and database plans and acceptance tests.
6. Require complete feature exploration, documentation in `features/01-feature.md` and explicit owner confirmation before technical exploration.
7. Put metadata, executable examples and host mappings under `## Executable specification` in `plans/technicals/01-feature/core.md`.
   Keep core concerns, verification and code layout in `core.md`. Use `mobile.md`, `desktop.md` and `web.md` in `plans/technicals/01-feature/` for platform concerns and their tests.
8. Require owner confirmation of each storage model, engine, version and dialect before writing queries.
9. Put model definitions and diagrams in `plans/data-models/01-feature.md`.
   Include serialization, schema, migrations, reads and writes in `plans/db/01-feature.md`. Map storage dependencies and isolate future proposals.
10. Obtain applicable model and database approvals before writing the technical plan. Link only applicable files.
11. Test the example in an isolated database.
12. Record technical direction, governing rules and decision evidence in the plan. Resolve blocking questions before planning.

## Checks

Run these commands from the checkout root.

| Check | Command | Expected |
| --- | --- | --- |
| templates | `cat ewe-skills/skills/letsbegin/templates/{README,data_model,db,feature-plan}.md` | All three templates show their destinations and approval steps. |
| storage | `python3 -B -c 'import sqlite3; print(sqlite3.sqlite_version)'` | Match the example engine version. Run its blocks in order with the example bindings and verify the stated results. |
| discovery | `python3 -B -m unittest discover -s ewe-skills/skills/letsbegin/tests` | Checks detect missing scenarios and distinguish separate plans from legacy combined evidence. |
| spec-lock | `python3 -B -m unittest discover -s ewe-skills/skills/letsbegin/tests -v` | Tests confirm that the lock detects changes to protected files. |
| whitespace | `git diff --check` | The command exits with zero and reports no errors. |

## Done when

A fresh agent verifies every check. Existing features and locks remain intact.
The coordinator updates `progress.md` and `learnings.md` and commits the verified task.

## Risks and rollback

A broad file search can select a platform plan. Test exact directory and filename matching with model, database, flat and platform files present.
If discovery misses features, stop rollout and revert the task commit. Preserve owner records and locks.
