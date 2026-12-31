# Start or resume a workbench

A workbench is a project directory for one outcome. It keeps decisions, plans and checks together across sessions.

> Start a workbench called gallery. I want to browse my pictures while I wait for the next one to load.

Give the coordinator your project directory, the outcome and any existing workbench name.
Mention constraints that affect the first decision. For example, your pictures must stay on your computer.

## Adopt an existing conversation

Use `$ewe-skills:lets-begin overtake gallery` in Codex or `/ewe-skills:letsbegin overtake gallery` in Claude Code.
Append a session identifier to select another conversation. For example, use `letsbegin overtake gallery <session-id>` after selecting this skill.
This alias uses [letsagent overtake](../letsagent/README.md#overtake) before ordinary setup.
Only the verified target can create records. Check its first checkpoint and publication result.

## Start

1. Open the project with the [plugin](https://github.com/ewe-studios/ewe-skills#install) available.
2. Enter `$ewe-skills:lets-begin` in Codex or `/ewe-skills:letsbegin` in Claude Code.
3. Describe your goal or name the workbench to resume.
4. For new work, wait for setup to create `.workbenches/<name>/`, `.agentbench/<name>/`, and the pull request to `master`.
5. Name the first story to focus on so later questions have context.
6. Review the proposed order of work and the checks for the first item.
7. Confirm the outcome before discussing how to build it.

The [coordinator](Coordinator.md) applies the Simplified Technical English rules immediately on each start or resume.
On `master`, it [finds the worktree](../letsagent/README.md#discover) before it [checks the writing reminder](SKILL.md#check-the-writing-reminder).
For missing or duplicate commands, it runs the letsagent installer with `--writing-only`.
[Review the writing reminder](../letsagent/README.md#review-the-writing-reminder) for both products. You need no active letsagent session.
For new work, it creates `.workbenches/<name>/` from [templates](templates/README.md) and `.agentbench/<name>/` in the assigned worktree branch.
It pushes the branch and opens a pull request to `master` before asking story questions.
It then asks: **"Whats the first story, to focus on based on the goal here, tell me so we can start?"**
It selects checks for the project language.
A missing prerequisite can become the first task.

## Read the results

Look under `.workbenches/gallery/` for these records.

| Question | Where to look |
| --- | --- |
| What do we want, and when do we deliver it? | `GOAL.md` and `RELEASE.md` |
| Which item comes next? | `WORKBENCH.md` lists the order, required checks and [skills](skills.md). |
| Where does the current item stand? | `progress.md` lists the active work, blockers and next action. |
| What can we reuse later? | `learnings.md` indexes lasting findings. |
| What does a person experience? | Each [story](story/README.md) links to its features, plans and checks. |
| What supports that outcome? | [Tasks](tasks/README.md) cover tools, migrations and other prerequisites. |

## Directory layout

Each workbench uses this layout.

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

The `design/` directories are opt-in. Create them only when the owner requests design work.

## Review a feature

Explore the domain with the coordinator. Describe what happens in both successful and failed examples.
The coordinator documents each feature in your terms.
Open `stories/01-gallery/features/01-select-image.md` to read the behaviour, model details, rules and scenarios.
The feature describes the domain without technical details.
Review the document together while a fresh adversarial agent checks it for gaps and edge cases.
Resolve Critical and High findings and check the revised examples.
The coordinator waits for your explicit confirmation of the revised feature before exploring technical questions.
The coordinator then announces technical exploration and identifies the questions that follow from the feature.
Review the design direction, governing rules, boundaries and data models one decision at a time.
If an outcome changes, review and confirm the revised feature before technical work continues.

Open `stories/01-gallery/plans/` for the design.
If the feature uses models, review the [data models](templates/data_model.md) in `data-models/01-select-image.md`.
If it uses a database, review storage choices and queries in the [database plan](templates/db.md) at `db/01-select-image.md`.
The coordinator omits each inapplicable file. Approve each applicable file before the coordinator writes the main technical plan.
Read the [technical plan](templates/feature-plan.md) in `technicals/01-select-image/core.md` for core concerns, test mappings and verification details.
Add `mobile.md`, `desktop.md` or `web.md` in `technicals/01-select-image/` only when that platform needs its own concerns and tests.

## Review a page design

Create a `design/` directory only when the owner explicitly requests design work.
During story ideation, the coordinator asks explicitly whether the story has a design need.
It creates no `design/` directory or files unless the owner says yes.
Read the [design guide](guides/story-design.md) and the [workbench layout](Coordinator.md#3-workbench-layout).
Use [Lets Design](../letsdesign/SKILL.md) to explore directions with reference images or simple HyperText Markup Language (HTML) demo pages.
The workbench root holds `design.json`, `design.md`, `theme.json`, `tokens.json`, `style.md`, `direction.md`, and `principles.md` in `design/core/`.
Store screenshots and visual assets beside the design Markdown file or in workbench `design/references/`.
Embed them with relative image links inside `design.md`, `style.md`, `direction.md`, `principles.md`, and page documents.
Follow the technical plan to the page design in workbench `design/screens/pages/01-pagename/`.
Page designs separate captures into `desktop/` and `mobile/` subdirectories.
The story `design/` directory holds focused pointers to workbench files, plus story-specific tokens only when needed.
The plan identifies the check and the expected story evidence path using the same page key.
Only after verification, look in story `design/screens/evidence/01-pagename/` for `README.md`, `desktop/`, and `mobile/`.
`README.md` records the checks and compares workbench gold-standard references side by side with captured screenshots.
It includes `design/references/` assets when used and states that workbench `design/` files are the gold standard.

## Resume

To continue, ask “Resume gallery and show me the next check.”
The coordinator checks your confirmation against the current feature revision. Missing or outdated evidence requires another review.
A fresh agent verifies each check. Review and approve each feature plan before implementation.

The [skill instructions](SKILL.md) guide the coordinator. They do not start a background service.
Use [letsagent](../letsagent/README.md) when you also need to restore worker assignments.
