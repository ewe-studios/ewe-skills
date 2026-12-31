# Describe an outcome with a story

Use this skill when someone gains a capability. Start with a [workbench](../README.md) and a real example.

> I lend my drill to Jo. I want to know who has it until I get it back.

Give the coordinator the workbench name, the people involved and what you expect each person to see.
Include a case where the action fails. For example, another neighbour asks for the same drill while Jo has it.

## Work through the example

1. Agree on the goal and the meaning of each important word.
2. Describe what happens in order. Each event is a narrative.
3. Group events with a common purpose into an activity, such as handing over the drill.
4. Identify the outcome of each action and what must stay true.
5. Agree on examples of success and failure. Review the [feature scenarios](spec-by-example/README.md).
6. Read the complete feature document while a fresh adversarial agent checks it. Resolve Critical and High findings and confirm the revised feature explicitly before technical exploration.
7. Discuss technical choices one at a time. Ask how each choice affects the agreed example.
8. If models apply, approve the complete [technical model file](../templates/data_model.md) before writing the plan.
9. Approve the [database plan](../templates/db.md) when the feature uses a database.
10. Review the [plan](../templates/feature-plan.md), its evidence and any design assets. Approve the plan before implementation.

For this example, Jo holds the drill and the lender still owns it.
This distinction gives the feature two observable results to check.

## Find the records

The coordinator links the [goal](../templates/GOAL.md) to the story and orders stories in the [release record](../templates/RELEASE.md).

```text
.workbenches/<workbench>/stories/<xx-story>/
├── STORY.md
├── features/
│   └── 01-feature.md
├── research/
│   └── 01-research.md
├── plans/
│   ├── data-models/
│   │   └── 01-feature.md  (only for features with models)
│   ├── db/
│   │   └── 01-feature.md  (only for features that use a database)
│   └── technicals/
│       └── 01-feature/
│           ├── core.md
│           ├── mobile.md  (only when mobile concerns apply)
│           ├── desktop.md  (only when desktop concerns apply)
│           └── web.md  (only when web concerns apply)
├── design/  (only when the owner requests design work; focused pointers to workbench design/)
│   └── screens/
│       └── evidence/  (only after verification)
│           └── 01-pagename/
│               ├── README.md
│               ├── desktop/
│               └── mobile/
└── checks/
    └── <xx-check>/{check.md, scripts/, tools/}
```

The story `design/` directory is optional. Create it only when the owner requests design work.
Keep shared core files, `design/references/`, and page designs in workbench `design/`. Embed visual assets inside design Markdown files.
Keep focused pointers and post-verification evidence in story `design/`. Write `evidence/01-pagename/README.md` to compare captures side by side with workbench references.

For a story called `01-lend-a-tool`, open `stories/01-lend-a-tool/` inside the workbench.

- `STORY.md` defines the terms, people, examples, activities and checks.
- `features/01-lend.md` describes the tool, loan, rules and scenarios.
- `plans/data-models/01-lend.md` expands both models. Omit this file for a feature without models.
- `research/` holds evidence and decisions after the owner confirms them.
- `plans/db/01-lend.md` describes the database and queries when applicable.
- `plans/technicals/01-lend/core.md` links to the feature and each applicable plan. It holds core decisions and maps each scenario to its tests.
- `plans/technicals/01-lend/{mobile,desktop,web}.md` hold platform concerns and platform tests when needed.
- `design/` is optional. It holds focused pointers to workbench `design/` and post-verification evidence in `screens/evidence/01-pagename/` (`README.md`, `desktop/`, and `mobile/`).
- `checks/` contains commands and the observations that show the story works.

To resume, ask “Which decision still blocks the lending plan?”
The coordinator returns to the first open decision. Only the owner can change agreed outcomes.
For work with no direct user outcome, use a [task](../tasks/README.md).
See the [story instructions](SKILL.md) and [coordinator rules](../Coordinator.md) for review and approval details.
