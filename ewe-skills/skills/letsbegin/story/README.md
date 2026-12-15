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
6. Discuss technical choices one at a time. Ask how each choice affects the agreed example.
7. Review the plan, its evidence and any design assets. Approve the plan before implementation.

For this example, Jo holds the drill and the lender still owns it.
This distinction gives the feature two observable results to check.

## Find the records

The coordinator links the [goal](../templates/GOAL.md) to the story and orders stories in the [release record](../templates/RELEASE.md).
For a story called `01-lend-a-tool`, open `stories/01-lend-a-tool/` inside the workbench.

- `STORY.md` defines the terms, people, examples, activities and checks.
- `features/` contains the rules and scenarios for each feature.
- `research/` holds evidence and decisions after the owner confirms them.
- `plans/` holds the technical plans. Each plan links back to its feature.
- `checks/` contains commands and the observations that show the story works.

To resume, ask “Which decision still blocks the lending plan?”
The coordinator returns to the first open decision. Only the owner can change agreed outcomes.
For work with no direct user outcome, use a [task](../tasks/README.md).
See the [story instructions](SKILL.md) and [coordinator rules](../Coordinator.md) for review and approval details.
