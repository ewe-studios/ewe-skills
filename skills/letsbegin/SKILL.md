---
name: letsbegin
description: Start or resume a workbench. Use overtake to adopt an existing conversation through letsagent. Ask what we are working on today, create .workbenches/<name>/, and run the coordinator that orders tasks, stories, and checks.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Let's begin

This skill starts a workbench. A workbench holds the work for one outcome: its stories, tasks, tools, and checks.
The main model is the coordinator. The coordinator decides the order and guards every step.

## Load this skill when

- The owner starts new work and no workbench exists.
- The owner resumes work and `.workbenches/` exists.
- The owner asks for a story, a task, or a check.

## Route overtake before setup

For `letsbegin overtake <workbench> [session-id]`, follow [letsagent overtake](../letsagent/SKILL.md#overtake) immediately.
Use the sibling letsagent directory as `SKILL`. Keep the same workbench and optional target.
Do not install the writing hook, create files or change assignments before identity and ownership checks.
Return the adoption result. Do not continue with ordinary setup.

## Find the checkout before setup

On every start from `master`, follow [letsagent discovery](../../references/skills/letsagent/README.md#discover) before installing hooks or writing records.
Use the sibling letsagent directory for the discovery command. Enter the verified, assigned worktree first.
Resolve conflicting claims with the owner. Obtain explicit approval before creating or renaming a checkout or branch.
Never replace missing session records during recovery. Outside Git, use the existing project directory.

## Check the writing reminder

Apply the owner's Simplified Technical English rules immediately on every start and resume.
Check both project files for the [writing reminder](../../references/skills/letsagent/README.md#review-the-writing-reminder).
If either file lacks the command or has duplicates, run the shared installer.
Set `SKILL` to the absolute directory that contains this file.
Set `PROJECT` to the absolute path of the existing project directory. Use a path without symbolic links.

```sh
python3 -B "$SKILL/../letsagent/scripts/letsagent.py" --root "$PROJECT" install --writing-only
```

Report errors. Ask the owner to review new or changed hooks.
This option leaves session hooks alone. It requires no active letsagent session.

## First contact

Ask the owner: **What are we working on today?**

If the owner already named the work, use their words. Do not ask again.

Then:

1. Read [Coordinator.md](../../references/skills/letsbegin/Coordinator.md). Follow it.
2. Read [skills.md](../../references/skills/letsbegin/skills.md). It lists every skill, its path, and when to use it.
3. Find the workbench in `.workbenches/`.
4. For new work, create `.workbenches/<name>/` from `templates/` and `.agentbench/<name>/` in the assigned worktree branch.
5. Push that branch. Create a pull request to merge those initial records into `master` first.
6. Read `WORKBENCH.md`, `progress.md`, and `learnings.md`.
7. Do not ask story questions before setup is complete.
8. For new work, ask: **"Whats the first story, to focus on based on the goal here, tell me so we can start?"**
9. Use the chosen story to prime all later questions.
10. For an active workbench, tell the owner the next unit and its checks. Follow the [resume steps](../../references/skills/letsbegin/Coordinator.md#resume-a-story).

## The three units

| Unit | What it is | Skill |
| --- | --- | --- |
| Story | A user outcome with narratives, activities, features, laws, and scenarios. | [story/SKILL.md](../letsbegin-story/SKILL.md) |
| Task | Work outside a story outcome: continuous integration (CI), tooling, dependencies, migrations, hooks. | [tasks/SKILL.md](../letsbegin-tasks/SKILL.md) |
| Check | A falsifiable observation with a `check.md` and a runnable command. | [Coordinator.md](../../references/skills/letsbegin/Coordinator.md) |

The coordinator decides the order. It runs a task before the stories that depend on it.
It runs a check after each feature and after each story. A fresh agent runs every check.

## Layout

Each workbench uses this layout. Create `design/` only when the owner requests design work.

```text
.workbenches/<workbench>/
├── WORKBENCH.md
├── GOAL.md
├── RELEASE.md
├── progress.md
├── learnings.md
├── spec-lock.json
├── design/  (only when the owner requests design work)
│   ├── core/
│   │   ├── design.json
│   │   ├── design.md
│   │   ├── theme.json
│   │   ├── tokens.json
│   │   ├── style.md
│   │   ├── direction.md
│   │   └── principles.md
│   ├── references/  (visual references and screenshots)
│   └── screens/
│       └── pages/
│           └── 01-pagename/
│               ├── desktop/
│               └── mobile/
├── stories/
│   └── <xx-story>/
│       ├── STORY.md
│       ├── features/
│       │   └── 01-feature.md
│       ├── research/
│       │   └── 01-research.md
│       ├── plans/
│       │   ├── data-models/
│       │   │   └── 01-feature.md  (only for features with models)
│       │   ├── db/
│       │   │   └── 01-feature.md  (only for features that use a database)
│       │   └── technicals/
│       │       └── 01-feature/
│       │           ├── core.md
│       │           ├── mobile.md  (only when mobile concerns apply)
│       │           ├── desktop.md  (only when desktop concerns apply)
│       │           └── web.md  (only when web concerns apply)
│       ├── design/  (only when the owner requests design work; focused pointers to workbench design/)
│       │   └── screens/
│       │       └── evidence/  (only after verification)
│       │           └── 01-pagename/
│       │               ├── README.md
│       │               ├── desktop/
│       │               └── mobile/
│       └── checks/
│           └── <xx-check>/{check.md, scripts/, tools/}
├── tasks/
│   └── <xx-task>/{task.md, scripts/, tools/}
├── checks/
│   └── <xx-check>/{check.md, scripts/, tools/}
└── tools/
    ├── checks/
    └── <shared scripts>
```

## Guides

These guides go deeper on one topic. Read the guide when the unit touches that topic and you need help, or guidance to think properly, else do not read it, identify if its really useful for what you are about to do or your thinking.

| Guide | Use when |
| --- | --- |
| [acceptance-test-infrastructure.md](../../references/skills/letsbegin/guides/acceptance-test-infrastructure.md) | Write acceptance tests, protocol drivers, or stubs. |
| [Story design](../../references/skills/letsbegin/guides/story-design.md) | Organize workbench core and page designs, story pointers, and verification evidence when the owner requests design work. |
| [Interface acceptance plan](../../references/skills/letsbegin/guides/interface-acceptance-plan.md) | Agree the tests, performance budgets, and evidence for an interface feature. |
| [oracles-and-generative-testing.md](../../references/skills/letsbegin/guides/oracles-and-generative-testing.md) | Compare test styles, or add property, model, differential, or fuzz tests. |

## Story decisions and plan approval

Explore the domain with the owner. Agree on examples, laws and observable outcomes.
Write each new feature in `features/<xx-feature>.md`. Keep its domain model details there.
Exclude technical details from the feature. Use existing story directories without feature subdirectories.
Review the written feature with the owner.
Run a mandatory fresh adversarial review on that feature during owner review.
Spawn a fresh read-only agent with zero prior context.
Give the agent `GOAL.md`, `STORY.md`, and the written feature document.
The review agent does not edit files.
Require it to attack the specification for blindspots, missing logic, loopholes, and race conditions.
Require it to check for missing state transitions, contradictions, and uncovered laws.
Require it to group all findings by severity: Critical, High, Medium, and Low.
Resolve all Critical and High findings and owner gaps with the owner.
Present the revised feature to the owner.
Wait for explicit owner confirmation of the revised feature before technical exploration.
Record the adversarial review summary and confirmation evidence for that revision. On [resume](../../references/skills/letsbegin/Coordinator.md#resume-a-story), verify both records before continuing.
Announce the start of [technical exploration](../letsbegin-story/SKILL.md#discuss-the-technical-design). Identify the technical questions that follow from the confirmed feature.
Explore the design direction, governing rules, boundaries and data models one decision at a time.
Record confirmed choices and reasons in approved research.
If outcomes change, reopen domain review. Obtain explicit confirmation of the revised feature before continuing.
When the feature uses models, describe them in `plans/data-models/<xx-feature>.md` with the [model template](../../references/skills/letsbegin/templates/data_model.md).
When it uses a database, use the [database template](../../references/skills/letsbegin/templates/db.md) for `plans/db/<xx-feature>.md`.
Record the engine, physical connections, storage definitions, queries and schema changes in that database plan.
Omit each inapplicable file. Obtain explicit owner approval of each applicable plan before writing or revising the main technical plan.
Resolve all required design decisions. Use the [feature plan template](../../references/skills/letsbegin/templates/feature-plan.md) for `plans/technicals/<xx-feature>/core.md`.
Add `mobile.md`, `desktop.md` or `web.md` inside `plans/technicals/<xx-feature>/` only for platform concerns and their tests.
Use the [plan placement and link rules](../../references/skills/letsbegin/Coordinator.md#place-and-link-feature-plans).
Keep verification details in that plan. Use `## Executable specification` for acceptance metadata, code and test mappings.
The section ends at the next second-level heading or the end of the file.
Record acceptance and performance test commitments with the [interface acceptance plan](../../references/skills/letsbegin/guides/interface-acceptance-plan.md).
Get explicit owner approval before implementation.

## Story design

When you ideate a story, ask the owner explicitly whether the story has a design need.
Create no `design/` directory or files in the workbench or story unless the owner says yes.
Follow the [workbench layout](../../references/skills/letsbegin/Coordinator.md#3-workbench-layout) and the [story design guide](../../references/skills/letsbegin/guides/story-design.md).
Read and follow [Lets Design](../letsdesign/SKILL.md) to establish workbench `design/core/` first when the owner is ready.
Explore direction with reference images or simple HyperText Markup Language (HTML) demo pages and prototypes.
Wait for owner approval before finalizing workbench `design/core/` and `design/screens/pages/01-pagename/`.
Keep `design.json`, `design.md`, `theme.json`, `tokens.json`, `style.md`, `direction.md`, and `principles.md` in workbench `design/core/`.
Store screenshots and visual assets beside the design Markdown file or in workbench `design/references/`.
Embed them with relative image links inside `design.md`, `style.md`, `direction.md`, `principles.md`, and page documents under `01-pagename/`.
Update those core files as stories evolve.
Store intended page designs under workbench `design/screens/pages/01-pagename/` with `desktop/` and `mobile/` subdirectories.
Keep focused pointers in story `design/`. Add story-specific tokens only when needed.
Link applicable workbench designs from each technical plan. Map the page key to its check and story evidence path.
Only after verification, create story `design/screens/evidence/01-pagename/` with `README.md`, `desktop/`, and `mobile/`.
In `README.md`, record the checks and compare workbench gold-standard references side by side with the captured screenshots.
State that workbench `design/` pages, directions, and core files are the gold standard.
When requested, turn agreed design rules, guidelines, and visual standards into runnable checks under workbench or story `checks/<xx-check>/`.
Use the [Lets Design check contract](../../references/skills/letsdesign/checks/README.md) and [check index](../../references/skills/letsdesign/checks/index.md). Related `ewe_platform` projects also build dedicated control and inspection tooling.
For stories and features with design references or motion specifications, place visual acceptance suites under `tests/visuals/<story-or-component>/<platform>/` beside `tests/acceptance/`.
Use per-platform folders (`android`, `ios`, `web`, `desktop-gpui`) and commit reference stills and animation frame sequences in `<platform>/references/`.

## Story acceptance boundaries

Before you design a story acceptance test, read [spec-by-example](../letsbegin-story-spec-by-example/SKILL.md) and the [acceptance test infrastructure guide](../../references/skills/letsbegin/guides/acceptance-test-infrastructure.md).

The scenario calls the domain-specific language (DSL) only. The DSL owns aliases, defaults, action order, and expectations. The protocol driver runs typed host operations and returns evidence. The fixture owns the driver and lifecycle.
A Rust scenario can bind a local DSL before its first step. It borrows an existing specification field without application operations.
During Rust technical discussion, follow [runtime selection](../../references/skills/letsbegin/Coordinator.md#choose-the-asynchronous-runtime).
Recommend Valtron and use `#[valtron::test]` for its asynchronous tests. Use Tokio or smol only after explicit owner selection.
Record the confirmed runtime in the workbench and story. Reuse it on resume.
Do not select a test runtime from project dependencies. See the [Rust examples](../../references/skills/letsbegin/story/spec-by-example/examples/rust.md).

Every test suite uses `tests/units/`, `tests/integration/`, `tests/acceptance/` and `tests/infra/{helpers,utils,fixtures}/`, in every stack. The order is mandatory: write the acceptance test first, make it pass, then write the unit tests, then the integration tests where a boundary exists. Unit tests reach 100 percent coverage of the code behind the acceptance test. The [spec-by-example skill](../letsbegin-story-spec-by-example/SKILL.md) holds the full rule.
User interface (UI) stories with design references or motion specifications also add `tests/visuals/` beside `tests/acceptance/`.
Run visual acceptance separately with `cargo test --test visuals`. Reuse the same `tests/infra/` platform drivers.
Commit per-platform references in `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/references/` and write captures to gitignored `.scans/` beside them.

## Isolate test values and fixtures

A fixture prepares the data and resources for one test case.
Give each independent fixture its own values for each role, including parallel cases and repeated runs.
The scenario names the role. The domain-specific language resolves the value once and reuses it for input and assertions.
Use the fixture context (`Ctx`) to obtain a `ContextualAlias` in Rust.
Use `ewe_specs::Alias` when the test has no context.
Keep fixed values only when the behaviour requires them, such as an empty input or exact message.
Check that separate cases get distinct values and each case keeps its own value.
Follow the [alias rules and examples](../../references/skills/letsbegin/story/spec-by-example/capabilities/alias.md).

## Telemetry verification check

Before closing any Rust feature, task, or story, run an explicit telemetry verification check in a fresh agent.
Confirm that changed crates use `tracing::{info!, error!, debug!, warn!, instrument}` and `#[tracing::instrument]`.
Confirm that no ad-hoc `println!`, `eprintln!`, or `dbg!` logging exists outside intentional command-line interface (CLI) output.
This instrumentation lets operators collect logs, traces, and metrics whenever telemetry is enabled.

## Rules

- Record only what the owner discussed and approved.
- Never record research without the approval metadata and the quote check.
- Include a compact `## Questions and answers (Q&A)` section in each research note. Preserve material questions, answers, corrections, and reasons for decisions. Consolidate repetition. Mark proposals as proposals. Record settled owner decisions only after confirmation. Do not invent or reconstruct a transcript.
- Never mark a check passed without a fresh agent's evidence.
- Keep `progress.md` for the active unit only. Clear it when the unit closes.
- Append each lasting finding to `learnings.md`. Keep its index current.
- Commit each verified unit. Use no artificial-intelligence (AI) attribution.

## Future

A later crate in `ewe_platform` will execute this process through the agentic capabilities of `foundation_ai`.
This skill records the process. It does not automate it yet.
