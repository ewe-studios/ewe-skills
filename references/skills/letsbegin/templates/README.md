# Templates

Copy these files when the coordinator creates a workbench.

## Workbench root

| Template | Copy to | Purpose |
| --- | --- | --- |
| `WORKBENCH.md` | `.workbenches/<name>/WORKBENCH.md` | Order, gates, current focus. |
| `GOAL.md` | `.workbenches/<name>/GOAL.md` | North star and wants. |
| `RELEASE.md` | `.workbenches/<name>/RELEASE.md` | Release order and deadlines. |
| `progress.md` | `.workbenches/<name>/progress.md` | The active unit only. |
| `learnings.md` | `.workbenches/<name>/learnings.md` | Lifetime record with an index. |
| `task.md` | `.workbenches/<name>/tasks/<xx-task>/task.md` | One task. |
| `check.md` | `.workbenches/<name>/checks/<xx-check>/check.md` | One check. |
| `code-layout.md` | the technical plan | State where production code and test code live. |

The story skill fills `GOAL.md` and `RELEASE.md` with the owner. Create them when the owner agrees the goal and the release order.

## Story features and plans

Use these paths relative to the story directory. Replace `01-feature` with the same numbered feature name throughout.
Create no feature subdirectories. Obtain explicit owner confirmation of the documented feature before technical exploration.

| Template | Destination | When to use it |
| --- | --- | --- |
| [Feature document](../story/spec-by-example/SKILL.md#the-feature-document) | `features/01-feature.md` | Every new feature, including features without models. |
| [Data models](data_model.md) | `plans/data-models/01-feature.md` | Only when the feature uses models. Describe them all in one file. |
| [Database plan](db.md) | `plans/db/01-feature.md` | Only when the feature uses a database. |
| [Feature plan](feature-plan.md) | `plans/technicals/01-feature/core.md` | After the owner confirms the design and explicitly approves applicable model and database plans. |

Keep only domain details and scenarios in `features/01-feature.md`. Put storage decisions and queries in `plans/db/01-feature.md`.
Link approved model and database plans from `plans/technicals/01-feature/core.md` only when applicable.
Keep executable evidence under `## Executable specification` in `plans/technicals/01-feature/core.md`.
Keep core concerns, decisions, rules, verification and tests in `core.md`.
Use `mobile.md`, `desktop.md` and `web.md` inside `plans/technicals/01-feature/` for platform concerns and tests when needed.
Link each plan to the feature. Use an unlocked index for return links. Keep technical references out of `features/01-feature.md`.
Lock `features/01-feature.md`, `plans/technicals/01-feature/core.md`, applicable model, database and platform plans, and acceptance tests together.
Preserve combined evidence only in legacy features. Keep existing locks intact.
Follow the [coordinator's plan rules](../Coordinator.md#place-and-link-feature-plans).
Obtain explicit owner approval of the plan before implementation.

## Story design

Follow the [story design guide](../guides/story-design.md) only when the owner explicitly requests design work.
Create no `design/` directory in the workbench or story otherwise.
Keep `design.json`, `design.md`, `theme.json`, `tokens.json`, `style.md`, `direction.md`, and `principles.md` in workbench `design/core/`.
Store screenshots and visual assets beside the design Markdown file or in workbench `design/references/`.
Embed them with relative image links in `design.md`, `style.md`, `direction.md`, `principles.md`, and page documents.
Map workbench `design/screens/pages/01-pagename/` (with `desktop/` and `mobile/`) to feature scenarios in the technical plan.
Keep focused pointers in story `design/`. Add story-specific tokens only when needed.
Use story `design/screens/evidence/01-pagename/` (with `README.md`, `desktop/`, and `mobile/`) only after verification produces evidence.
`README.md` records the checks and compares workbench gold-standard references side by side with captured screenshots.

## Shared checks

| Template | Copy to | Purpose |
| --- | --- | --- |
| `checks/research-approval/` | `tools/checks/research-approval/` | Quote plus hash approval. |
| `checks/docs/` | `checks/02-docs/` | Local links and code fences. |
| `checks/scenario-parity/` | `checks/03-scenario-parity/` | Every scenario has a test. |
| `checks/git/` | `checks/04-git/` | No artificial-intelligence attribution. |
| `checks/placement/` | `checks/05-placement/` | Test code stays in `tests/`. |
| `checks/spec-lock/` | `checks/06-spec-lock/` | The agreed specification does not change. |
| `checks/mutation/` | `checks/07-mutation/` | Every operation is covered. |
| `checks/determinism/` | `checks/08-determinism/` | Two runs, a parallel run, and no sleeps. |
| `checks/releasability/` | `checks/09-releasability/` | No skipped or hidden tests. |

## Stack checks

Copy only the stacks the repository uses.

| Template | Copy to | Purpose |
| --- | --- | --- |
| `stack-checks/rust/` | `checks/10-stack-rust/` | Format, lint, test, feature sweep. |
| `stack-checks/typescript/` | `checks/10-stack-typescript/` | Typecheck, lint, test, build. |
| `stack-checks/python/` | `checks/10-stack-python/` | Pytest, lint, types. |

## Hook

`hooks/settings.snippet.json` adds the research approval check to `.claude/settings.json`.

Replace `<name>` with the workbench name. Merge the `hooks` object. Do not replace other hooks.
