---
name: letsbegin-story
description: Run a story inside a workbench. Agree the north star and each term with the owner. Write GOAL.md, then break each want into stories, features, and releases.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Story

The coordinator loads this skill for a story. The workbench is `.workbenches/<name>/`.
All paths in this file are relative to the workbench root. Do not create the workbench here.
Confirm that workbench setup and the initial pull request to `master` are complete before story questions.
The coordinator owns the order and the checks. This skill owns the story discussion and the records.

Help the owner explain what they want to make possible. Start with their words and their experience.

## The chain

The story moves from the vague to the concrete in this order:

1. Goal: the lasting outcome the owner wants.
2. Examples: the concrete stories in the owner's words. They make the goal real.
3. Narratives: the atomic events in each example, in order.
4. Activities: the groups of narratives that serve one purpose.
5. Behaviours: what the system does to make the outcome possible.
6. Features: the state, the laws, and the scenarios for a group of behaviours.
7. Feature review: a fresh adversarial agent attacks the feature while the owner reads it. Resolve Critical and High findings before explicit owner confirmation.
8. Technical discussion: the owner and coordinator agree on the design choices that support the outcomes.
9. Data models: the owner approves the complete technical model file when the feature uses models.
10. Database plans: the owner approves the database plan when the feature uses a database.
11. Feature plans: the owner approves the plans and their design assets. Keep the plans in the story’s `plans/` directory.
12. Executable specification: the scenarios, run as tests.
13. Protocol driver: the adapter that connects the executable specification to the system.

The executable specification has one Cargo target and one host module for each required host.
Use the Hello acceptance suite as the pattern.
Read [spec-by-example](../letsbegin-story-spec-by-example/SKILL.md), section "One target and one host module for each host".
Register the target in the feature plan and map each scenario to each host test.
Run scenario parity and record the evidence for each host.
Every required host runs on the machine that owns it: this Mac for macOS, iOS and Android; Dark Tower for Linux and Windows.
A subset run on one machine is not evidence for another host.
Do not edit a check, a check document, an allowlist, a filter, or continuous integration test selection to make the story pass.
If a check is wrong or incomplete, stop and show the owner the failure, the evidence, and the proposed diff.

Do not start at step 5. The examples and their narratives make the behaviours concrete.
The protocol driver is last. It is not a story, a feature, or a behaviour.

## The specification is frozen

The agreed story, examples, narratives, activities, behaviours, and scenarios
define what done means. Once the owner agrees to them, they are frozen.
Implementation changes the system to meet them. Implementation never changes
them.

Only the owner can revise a story, an example, or a scenario. The owner must
identify the new behaviour or the correction and ask for the revision. Never
revise the specification on your own. If it is wrong, stop and report it to the
coordinator. State that changing the acceptance test would be the only way to
make the implementation pass, and that doing so is a violation.

The [spec-lock check](../../references/skills/letsbegin/templates/checks/spec-lock/check.md) records the agreed
files and proves that they did not change.

## Read the assigned skills

The coordinator gives you the skill paths from `WORKBENCH.md` `## Skills` that this story needs.
Read each named file before you write or review the story.
Do not read every skill. Read only the skills that the task needs.
For Rust code, read the Rust skill. In `ewe_platform` or a related project, follow the platform rules as well.

## Record only settled work

Discuss each idea, goal, story, feature, and research question with the owner before you record it.
Keep unresolved questions and possible future work in the conversation.
For unknowns, ask one open question at a time. Discuss every known question that affects the current scope.
An item is settled when you and the owner agree on its meaning and outcome, with all known questions answered.

## Confirm clear answers

Always write questions in bold. Always write each suggested or default answer in bold.
For a story outcome, you can group two or three related confirmations when the earlier conversation gives clear answers.
During technical discussion, handle one decision per exchange.
The owner can agree with or correct each suggested answer.
Treat every suggested or default answer as provisional until the owner confirms it.
When the owner's intent is unknown, ask one open question and wait.
Let the owner describe the outcome in their own words before you offer choices or defaults.
Wait for explicit owner confirmation of the written feature before you explore technical choices.
Record the agreed item and finish the current scope before you start the next scope.
If new facts change a decision, discuss the change with the owner. Revise affected records when you agree again.

## Find the goal together

Read the owner's own account first, if they have one. Use the confirmation rule for clear earlier answers. Let each answer guide the next question.

Start with the outcome. Who wants it? What can that person do when they achieve it?
Ask what each term central to the story means to the owner, even when the word seems familiar.
If two people use the same word differently, agree on its meaning before using it in a story.

Describe the lasting outcome and why it matters in the owner's words. This is the north star.
Ask whether the goal still fits if the tools change tomorrow.

## Write and review GOAL.md

Keep `GOAL.md` at the root of the workbench. For a workbench, use its root directory.
Describe the outcome, who wants it, and why it matters. Use their words for the people and things involved.
List the wants that you and the owner agree belong to the goal.

For example, neighbours who lend tools might agree on this `GOAL.md`.

```markdown
# Share tools with neighbours

## North star

We want to borrow tools from each other so we can do occasional jobs without each buying the same tool.

## What we want

- As a borrower, I want to know which tools my neighbours are willing to lend.
- As an owner, I want to know who has my tool until I get it back.
- When we agree on a loan, we both want to know when the tool is due back.
- As an owner, I want to confirm when I have my tool back.
```

Review the proposed wording with the owner in conversation. Ask whether it captures what they want.
Write `GOAL.md` after you agree on the goal. Then start the first story discussion.
If the owner has not yet chosen a focus story, ask: **"Whats the first story, to focus on based on the goal here, tell me so we can start?"**
Wait for the owner to name the focus story before asking story questions.

## Give each want an example

A story is a vague goal or wish. It needs an example to make it concrete.
Start with the focus story that the owner named. Use it to prime each question.
During story ideation, ask explicitly: **Does this story need a design?**
Create no `design/` directory or files unless the owner says yes.
Discuss one want with the owner. Ask for a concrete example: who wanted what, what happened, and in what order.
Write the example story in the owner's words first. Do not split it into parts yet.

Then extract from that example:

A narrative is one event in the example. It is specific, atomic, and in order.
For example: wake up, brush the teeth, take a bath, go downstairs, cook breakfast.

An activity groups the narratives that serve one higher-level purpose.
For example: get up, get clean, prepare for the day, get to work, deliver a package.
An activity is not a narrative.

Show the example story first. Under it, show the narratives in order, grouped by their activities.

[Example story]
[Activity 1]
[[Narrative] [Narrative] [Narrative]]
[Activity 2]
[[Narrative] [Narrative] [Narrative]]

The narratives and the activities give the words for the story.
Use story mapping to show which stories use an activity and its narratives.
One story can use more than one activity. The story then shows how several parts work together.

A story is the slice of work that makes the want possible.
It uses the activities and the narratives to reach the outcome.
The story breaks into features.
Each feature is a part of the story that a reader can follow from start to end.
Keep related work together in one feature. Do not make a feature for each small step.

This lets you and the owner agree on what the story covers.
It also lets you set the priority of the story.
Then you can group stories into releases and decide what to ship first.

Link each want in `GOAL.md` to its story after you write that story.
Finish the current story scope, including its features and research, before you start the next scope.

## Arrange stories into releases

Put `RELEASE.md` beside `GOAL.md`.
Write one section for each release. Give each section a number in ship order.
The release number is not a story number.
List the stories in the release. Add the estimate and the deadline.
For example:

```markdown
# Releases

## 01 - Foundations

This release delivers the foundations. It delivers these stories.

- [Story title]
- [Story title]
- [Story title]
- [Story title]

### Estimation

The work we estimate for these stories.

### Deadline

The date we want this release.

```

Move a story to another release when its priority changes.
Add a release when a story becomes more important.
A release shows the product state when it ships. It also shows the product capability.

## Resolve a missing story first

When a question reveals a missing prerequisite, tell the owner what the current story assumes.
Pause that story. Ask one open question at a time until the owner confirms the missing outcome.
Treat the prerequisite as part of resolving the current scope. Record the prerequisite story once it is settled.
Return to the original story and check its starting conditions with the owner.

## Follow the story and feature process

Load [spec-by-example/SKILL.md](../letsbegin-story-spec-by-example/SKILL.md) when you write the story and its features.
Keep `STORY.md` at the story root. Keep each feature document directly under `features/`.

## Write the story before its features

Record the agreed story in `stories/<number>-<scope>/STORY.md`.
For Rust, add `## Rust runtime` after `## Context`. Record the confirmed choice or no asynchronous runtime.
Use Unconfirmed until the owner selects an option. See [runtime selection](../../references/skills/letsbegin/Coordinator.md#choose-the-asynchronous-runtime).
Copy the confirmed runtime between the workbench and story records if only one has a choice.
Use `00` for the overall journey. Use the other numbers to show the reading order.
Name the story after an outcome that a person wants. Put standards that explain that outcome in the story's research.
Link to the part of `GOAL.md` that explains the want. Name the person, their situation, and their desired outcome.
Ask what changes for that person and what must stay true. Use their answers to define the focus.

For example, “As a tool owner, I want to know who has my drill until I get it back.”
The borrower changes when the owner lends the drill. The drill still belongs to the same owner.

Write each new feature in `stories/<number>-<scope>/features/<number>-<feature>.md`.
Describe all model details there in domain terms. Group plans by purpose under the story’s `plans/` directory.
Use the same name for the feature file and its technical directory. For example, pair `features/01-feature.md` with `plans/technicals/01-feature/core.md`.
Use `plans/data-models/01-feature.md` only when models apply. Use `plans/db/01-feature.md` only when a database applies.
Use `mobile.md`, `desktop.md` and `web.md` inside `plans/technicals/01-feature/` for platform concerns and their tests when needed.
Keep existing locks in place unless the owner requests a revision.
Follow the [plan placement and link rules](../../references/skills/letsbegin/Coordinator.md#place-and-link-feature-plans).
Keep their supporting evidence in `research/`.
Keep the story's checks in `stories/<number>-<scope>/checks/`.
The `## Checks` section of `STORY.md` lists each story check in numeric order. It states the trigger: `during-writing`, `after-feature`, or `after-story`. Workbench checks live in the workbench `checks/` directory.
Create each check directory with the check contract in `../Coordinator.md` section 7.

## Define the terms together

Start each `STORY.md` with `## Context` after its title. Define the terms the reader needs to understand this story.
For each term, explain who or what it names and how it relates to the other people or things.
The owner supplies the meaning. Ask one open question and wait for the owner's words.
Avoid suggested definitions, choices, and examples that imply an answer.
If the owner needs help, ask them to describe a familiar case in their own words.
Reflect their answer using their terms. Ask them to clarify anything you still do not understand.
Keep two terms separate until the owner explains their relationship.

If the story says “platform owner,” first ask, “What is a platform in this story?”
Discuss the term before you continue with any scenario that depends on it.
Include the shared definition when you record the story.

Start each feature description with `## Context` directly below the feature title.
Use plain sentences before any background, rule, or scenario. Include the agreed meanings the reader needs for that feature.
When you agree that a definition changes, update the story and every feature that uses it.

## Clarify one law at a time

Ask what is true at the start, who acts, and what happens next.
Ask what the person can observe afterwards. Which things change? Which things must stay the same?
Explore a second case when it helps define a limit. Review the law with the owner.

Write the feature after you agree on its laws and scenarios.
Write one Gherkin `Rule` for each law in the feature document. Keep the related scenarios in that document.
Use the law statement in the `Rule` line. Do not repeat the law ID; the `Laws` table holds it.
Use `Given` for the context before the trigger, `When` for the trigger, and `Then` for the observable result.
Use `And` for another condition or result. Describe the experience in language the person would use.

Do not fix a value in the scenario when the value is not the behaviour.
Name the role of the value: "the configured owner address", "the correct secret", "an incorrect secret".
The test or the scenario DSL chooses the concrete value.
Use a literal only when the literal is the behaviour: a boundary, a format rule, or the exact case the scenario is about.
Do not name the interface. Say "enters the email address", not "types into the email field".
Use "I" for one actor. Name the actors when two people interact.

`Given` and `When` are not "state versus action". They are context versus trigger.
A step can change state in either block. Choose by the scenario's purpose, not by whether the step changes state.
Put the action under test in `When`. Do not hide it in `Given`.
If a step is only a precondition, prefer `Given`. If it is part of the event under test, `When` is fine.
Keep one trigger block. The `Then` observes the result of that block.
The `Then` never repeats the action. It asserts on the state that the `When` produced.
Every claim has at least one assertion. Never write an empty step.
If a step only sets context, assert that context. If it has nothing to assert, remove it.

For example, an owner says, “I want to lend my tools and still know which ones belong to me.”
Ask, “When Lee lends Jo a drill, what changes for each person?”

```gherkin
Feature: Lend a tool

  Background:
    Given Lee owns a drill

  Rule: Lending a tool preserves ownership

    Scenario: Jo borrows Lee's drill
      When Lee lends the drill to Jo
      Then Jo has the drill
      And Lee still owns it
```

## Confirm the written feature

1. Finish exploring the feature with the owner. Resolve open questions about the outcome, limits and failure cases.
2. Write the complete feature document in domain terms. Include the agreed actions, models, rules and scenarios.
3. Give the owner the file to read. Ask **Does this document describe the complete feature as you intend it?**
4. Run a mandatory fresh adversarial review while the owner reviews the feature.
   Spawn a fresh read-only agent with zero prior context.
   Give the agent `GOAL.md`, `STORY.md`, and the written feature document.
   The review agent does not edit files.
   Require it to attack the specification for blindspots, missing logic, loopholes, and race conditions.
   Require it to check for missing state transitions, contradictions, and uncovered laws.
   Require it to group all findings by severity: Critical, High, Medium, and Low.
5. Resolve all Critical and High findings and owner corrections with the owner. Present the revised feature again.
6. Wait for explicit owner confirmation of the revised feature. Earlier agreement on examples alone does not confirm the document.
   Stop here until the owner confirms the revised feature.

Before confirmation, use examples and observable evidence to clarify the outcome.
Defer code inspection, technical research, design proposals and technical questions until confirmation.

## Discuss the technical design

Start only after the owner reads and explicitly confirms the documented feature.
Explore one technical question at a time. Compare possible directions and their trade-offs.
For requested design work, read and follow [Lets Design](../letsdesign/SKILL.md) to explore ideas and options.
Establish workbench `design/core/` first, even when ideation starts during a story.
Use reference images or simple HyperText Markup Language (HTML) demo pages and prototypes to validate direction.
Store screenshots and visual assets beside the design Markdown file or in workbench `design/references/`.
Embed them with relative image links in `design/core/` Markdown files and page documents.
Update core themes, `design.json`, `design.md`, and related files as stories evolve.
Define each boundary and who can change each fact.
For each boundary, agree on what must happen, what must never happen and why.
Apply these rules to technical models, storage and failure handling.
Keep confirmed decisions and reasons in approved research. Apply them in the existing plan files.

For Rust, follow the [runtime selection rules](../../references/skills/letsbegin/Coordinator.md#choose-the-asynchronous-runtime) during this discussion.
Recommend Valtron. Ask only when the choice is open, the records conflict, or the owner requests a change.
Complete the discussion before you write or revise an implementation plan.
The coordinator presents the evidence and guides the discussion. The owner makes the decision.
This step connects each design choice to an agreed outcome. It gives the owner time to understand its effects before they approve a plan.
Use ASD-STE-100 Simplified Technical English. Use short sections and plain words.
Use at most 20 words in a step sentence and 25 words in a description sentence.
A decision can take several exchanges. Stay with that decision until the owner confirms it. Give only the detail the current question needs.

For each decision:

1. State the decision and why it matters. Use one concrete example from an agreed scenario.
2. Show relevant evidence. Give the source and explain what it establishes for the example.
3. Explain the viable approaches and their trade-offs. State your recommendation and give its reason.
4. Ask one open question in bold. Pause for the owner's answer.
5. Discuss one doubt or correction at a time. Ask the next question only after the owner answers the current one.
6. Confirm the decision and its reason with the owner. Pause on unresolved decisions that the plan requires.
7. Summarize the agreed decision in the story's research. Follow the [research approval rule](../../references/skills/letsbegin/Coordinator.md#10-research-approval).

For example, the owner reads and confirms the lending feature above.
Only then ask **Which part of the system can change possession when Jo borrows the drill?**
A loan must change possession and must never transfer ownership. Lee still owns the drill.
Compare one writer with separate updates to the loan and tool records. Explain how a partial failure affects each option.
Resolve this boundary before choosing the storage design.

In another example, the agreed outcome says, “When I select a thumbnail, the gallery shows that image.”
The code review finds that both panels can use the same image identifier.
A shared selection gives both panels one value. Separate selections need extra updates to keep the panels in agreement.
Recommend shared selection because one update can reach both panels.
Ask **Where should the gallery keep the current selection so both panels stay in agreement?** Wait for the answer.
If the owner confirms that a shared view service owns selection, record that choice and its reason in the research note.
Keep the story and scenario in the language of the person's experience.

On resume, verify adversarial review resolution and explicit confirmation of the current feature first. If evidence is missing, repeat feature review.
Read the agreed outcomes and approved research. Continue with the first unresolved decision that affects the plan.
If evidence changes a design choice, return to this discussion. Update its research after the owner confirms the change.
If the choice changes an outcome, return to the story and scenario discussion first. Follow the owner-only revision and lock rules. Obtain fresh confirmation of the revised feature before resuming technical work.

## Review data models before planning

1. Identify every model the feature owns or uses from its scope, actions, laws and scenarios.
2. Keep the agreed model details in the feature document. If no model applies, omit the model file and its link.
3. Otherwise, use the [data model template](../../references/skills/letsbegin/templates/data_model.md) for `plans/data-models/<number>-<feature>.md`.
4. Expand every model in that file. Link to its feature. Describe serialization, compatibility and model evolution.
5. Compare fields, relationships and transitions with the agreed success and failure cases.
6. Resolve differences with the owner. Obtain explicit owner approval of the complete model file before writing or revising the plan.

For example, a loan connects one borrower to one tool. A tool has at most one active loan.
A second loan request fails while Jo holds the drill. The original loan and the tool owner stay the same.
Check that both documents preserve these rules.

## Agree on storage

Discuss storage with the owner during technical design, one decision at a time.
When a database applies, use the [database template](../../references/skills/letsbegin/templates/db.md) for `plans/db/<number>-<feature>.md`.
Otherwise, explain the storage decision in approved research. Omit the database plan and its link.

1. Identify which existing features supply, read or change each model. Check their code, schemas and agreed rules.
2. Identify future features that depend on the same data. Link their agreed outcomes and access needs.
3. Separate confirmed dependencies from proposals. Never treat a possible future use as a requirement.
4. Agree on what must survive a restart. For temporary models, explain why persistence is unnecessary and when data expires.
5. For each database, compare storage families. Confirm the family, engine, version and applicable query dialect before writing queries.
6. Record the choice and its reason in approved research. Resolve conflicts with existing features before plan approval.
7. In the database plan, show the schema and read and write queries for the agreed engine and version.
8. For stores without a query language, show the native data layout and equivalent operations.
9. Link each operation to a scenario. Show inputs, expected results and the effect of failure.

For example, a loan request reads the active loan for a drill. Two neighbours can request the same drill together.
Show how the write permits only one active loan. Check that the next read returns the successful borrower.
Describe database migration and rollback in the database plan. Keep only the observable result in the feature document.
Obtain explicit owner approval of the database plan before writing or revising the main plan.

## Write the feature plan

Use the [feature plan template](../../references/skills/letsbegin/templates/feature-plan.md) for `plans/technicals/<number>-<feature>/core.md` under the story.
Add `mobile.md`, `desktop.md` or `web.md` in the same directory only when that platform needs its own concerns and tests.
Start only after the owner explicitly approves each applicable model and database plan. Use the approved research.
Describe the code layout in the plan. Put acceptance metadata and test mappings under `## Executable specification` in the main plan.
Link to the feature and each applicable model and database plan. Keep technical references out of the feature document.
For requested interface changes, follow the [story design guide](../../references/skills/letsbegin/guides/story-design.md).
Use [Lets Design](../letsdesign/SKILL.md) to explore design ideas and options before owner approval.
Create no `design/` directory unless the owner explicitly requests design work.
Keep shared files in workbench `design/core/`. Map scenarios to workbench `design/screens/pages/01-pagename/` with `desktop/` and `mobile/` folders.
Embed visual assets stored beside design Markdown or in workbench `design/references/` inside `design/core/` and page documents.
Keep focused pointers in story `design/`. Add story-specific tokens only when needed.
When requested, turn agreed design rules, guidelines, and visual standards into runnable checks under workbench or story `checks/<xx-check>/`.
Use the [Lets Design check contract](../../references/skills/letsdesign/checks/README.md) and [check index](../../references/skills/letsdesign/checks/index.md). Related `ewe_platform` projects also build dedicated control and inspection tooling.
For features with design references or motion specifications, map visual acceptance tests to `tests/visuals/<story-or-component>/{android,ios,web,desktop-gpui}/` beside `tests/acceptance/`.
Reuse `tests/infra/` platform drivers, commit reference stills and animation frames in each platform's `references/`, and write captures to gitignored `.scans/`.
Enforce the golden-first, red-before-fix, fresh-reviewer five-step workflow for every user interface (UI) component across Desktop, Web, Android, and iPhone Operating System (iOS):
1. Audit every sliced golden reference Portable Network Graphics (PNG) for Android Material Design 3, iOS Apple Human Interface Guidelines (HIG), and Desktop Graphical Processing Unit Interface (GPUI) with an independent reviewer, then copy verified files to `tests/visuals/<component>/<platform>/references/`.
2. Wire `desktop`, `web`, `android`, and `ios` drivers into the shared `foundation_ui` acceptance specification (`spec.rs`, `dsl.rs`, `protocol.rs`) without duplicating specs, and wire `tests/visuals/<component>/` into `tests/visuals/mod.rs`.
3. Run acceptance and visual tests against unfixed code on every platform to prove RED failure and record failing assertions, Structural Similarity Index Measure (SSIM), and differing pixels percentage (`DiffPct`) mismatches.
4. Fix to GREEN across all platforms until shared acceptance and per-section visual tests pass in both `OnDevice` and `ServerRendered` modes and all platform themes (`Light` and `Dark`, Android `Material` and `GPUIKit`, and iOS `iOS` and `GPUIKit`).
   Drive real interactions on Desktop, Web, Android (`AndroidExplorerDriver`), and iOS (`IosExplorerDriver`). Crop by live element bounds (`bounds(id)` or element selector capture), never hardcoded screen coordinates (`VisualCrop::new(...)`). Capture every composed sub-element and interactive state, never only closed cards or golden-versus-itself checks.
5. Spawn a fresh independent reviewer agent to inspect changes, re-run tests, compare rendered screenshots against golden references, and issue a strict PASS verdict before committing.
Reserve story `design/screens/evidence/01-pagename/` with `README.md`, `desktop/`, and `mobile/` for actual verification results.
In `README.md`, document checks and compare workbench gold-standard references side by side with captured screenshots.
State that workbench `design/` pages, directions, and core files are the gold standard.
Get explicit owner approval of the plan and design assets before implementation.
After scenario parity passes, lock the feature, main plan, applicable model and database plans and executable specification together.
For an owner request that changes a model or database decision, apply the revision rules.
Repeat each affected approval before revising the main plan. Obtain approval of the revised plan before implementation.

## Place research with the story

Start code inspection and technical research only after [feature confirmation](#confirm-the-written-feature). Use evidence for the current question.
Share the findings in conversation. Use a concrete example from the story to explain what the evidence shows and why it matters.
Discuss each doubt or correction with the owner. Wait for confirmation of the understanding and the decision.
Get approval for the research note under the [quote and hash check](../../references/skills/letsbegin/Coordinator.md#10-research-approval).
Claim owner acceptance only when the owner reviews and confirms the finding.
Write the note in Simplified Technical English. Start with the specific question the owner needs to answer.
Review the note against all five requirements before you record it.

Include a compact `## Questions and answers (Q&A)` section in the note. Summarize
the material questions and answers from the research discussion. Keep owner
corrections and the reasons behind decisions. Combine repeated points. Label
proposals as unconfirmed, and record settled owner decisions only after the
owner confirms them. Do not invent missing questions or answers. Do not present
the section as a transcript. Keep asking one open question at a time during the
discussion. The compact section does not change that rule.

For example:

```markdown
## Questions and answers (Q&A)

- **Question:** Does lending the drill change ownership?
- **Answer:** No. The borrower holds the drill, and the lender still owns it.
- **Decision:** Track possession separately from ownership. The owner confirms this after correcting the first draft, which treats the borrower as the new owner.
```

1. Clarify the question in the owner's terms. Explain why its answer matters here.
2. Ground the explanation in evidence. Show how the relevant part of the subject works in this case.
3. Resolve doubts that affect the answer. Use a concrete example to distinguish plausible interpretations.
4. Close the knowledge gap. State what the evidence establishes and where that result applies.
5. Explain the agreed decision. Show how the evidence supports it.

Use these requirements to judge the content. Choose headings that suit the question.
Use factual prose for research. Reserve personal accounts for stories and Gherkin for feature files.
Record findings under `stories/<number>-<scope>/research/`. Group findings that support the same law or related scenarios.
Link each finding to its source and the feature it supports. Record relevant code locations and observed results here.
Explain which unusual case the evidence supports. Verify results that affect the decision before you record them.
Keep the story and its features focused on people, actions, and observable results.
When earlier research exists, identify its related stories first. Move those notes when the owner asks.
Record what you researched and what the owner confirmed after you shared it.
Use technical choices in the research note. Keep agreed user outcomes in the story and feature scenarios.
