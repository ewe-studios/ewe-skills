# Coordinator

The [main agent](../letsagent/agents/main-agent.md) coordinates the work. The coordinator owns the workbench, the order, and the gates.
It does not write every unit itself. It loads the story or task skill and delegates the work.
It always runs the checks through a fresh agent.

## 1. Start the session

Apply the owner's Simplified Technical English rules immediately on every start or resume.
On `master`, [find the checkout](SKILL.md#find-the-checkout-before-setup) before any setup writes.
Then [check the writing reminder](SKILL.md#check-the-writing-reminder) in the selected project directory.
Use the letsagent writing-only installer for missing or duplicate commands.
The optional [research approval hook](#10-research-approval) remains separate.

Ask the owner: **What are we working on today?**

If the owner already named the work, use their words. Do not ask again.

Then load this file and follow it.
Do not write a story, a task, or a feature before you finish section 2.
Do not ask story questions before section 2 completes.

## 2. Find or create the workbench

A workbench lives at `.workbenches/<workbench-name>/` in the repository root.
Use a short lowercase name with hyphens. Example: `.workbenches/foundation-auth/`.

For an existing workbench, read these files in order.

1. `WORKBENCH.md`
2. `progress.md`
3. `learnings.md`

On resume, recover missing records from the verified work branch. Never create replacement templates.
For a new workbench, use the assigned checkout and follow these steps.

1. Create the directories:
   ```bash
   mkdir -p ".workbenches/<name>"/{stories,tasks,tools,checks}
   ```
2. Copy the templates from `templates/` in this skill:
   - `WORKBENCH.md`
   - `GOAL.md`
   - `RELEASE.md`
   - `progress.md`
   - `learnings.md`
3. Detect the stack. Read `Cargo.toml`, `package.json`, `pyproject.toml`, and any existing test commands.
4. Copy the matching stack checks into `.workbenches/<name>/checks/`:
   - `templates/stack-checks/rust/` to `checks/10-stack-rust/`
   - `templates/stack-checks/typescript/` to `checks/10-stack-typescript/`
   - `templates/stack-checks/python/` to `checks/10-stack-python/`
5. Copy the shared checks:
   - `templates/checks/research-approval/` to `tools/checks/research-approval/`
   - `templates/checks/docs/` to `checks/02-docs/`
   - `templates/checks/scenario-parity/` to `checks/03-scenario-parity/`
   - `templates/checks/git/` to `checks/04-git/`
   - `templates/checks/placement/` to `checks/05-placement/`
   - `templates/checks/spec-lock/` to `checks/06-spec-lock/`
   - `templates/checks/mutation/` to `checks/07-mutation/`
   - `templates/checks/determinism/` to `checks/08-determinism/`
   - `templates/checks/releasability/` to `checks/09-releasability/`
6. Create the first task from `templates/task.md`:
   - `tasks/01-map-the-feature-matrix/task.md`, for a Rust repository.
   - `tasks/01-map-the-checks/task.md`, for another stack.
7. Fill `WORKBENCH.md` with the purpose, the order, the gates, and the skills from `skills.md`.
8. Fill `progress.md` with the first unit.
9. Add the research approval hook if the owner agrees. See [Research approval](#10-research-approval).

On every new workbench and resume, install the maintained acceptance checks from the selected checkout.

```bash
python3 -B "$SKILL/templates/install_scenario_parity.py" "$PROJECT" "<name>"
```

Use the absolute skill path for `SKILL` and the selected repository root for `PROJECT`.
The installer refreshes scenario parity and preserves the existing specification lock.
It adds a Git pre-commit hook and a GitHub Actions workflow with full Git history.
The commit hook checks the staged snapshot and retains the existing hook.
Run `python3 -B .workbenches/scenario_gate.py` to check installed workbenches manually.
Commit the installed checks, marker, gate and workflow with the workbench records.
Report any custom-file conflict before you proceed.

For letsagent sessions, follow [begin](../letsagent/README.md#begin) or [resume](../letsagent/README.md#resume) in the assigned checkout.
After either action, commit and [verify-remote](../letsagent/README.md#verify-remote) the remote records on the work branch.
Each `.workbenches/<name>` directory has a 1-to-1 pairing with `.agentbench/<name>` using the exact same `<name>`.
Never split one body of work across workbenches. Each separate workbench is an independent body of work on its own.
Because each workbench is independent, there is no global pointer file on `master`.

For a new workbench, complete these startup steps before you ask story questions:

1. Create `.workbenches/<name>/` and `.agentbench/<name>/` in the assigned worktree branch.
2. Commit those initial `.agentbench/` and `.workbenches/` updates, checks, marker, gate, and workflow.
3. Push the assigned worktree branch to the remote repository.
4. Create a pull request to merge those initial updates into `master` as the first items.
5. Do not ask story questions without context before this setup is complete.
6. After setup completes, ask: **"Whats the first story, to focus on based on the goal here, tell me so we can start?"**
7. Wait for the owner's answer. Use the chosen story to prime all later questions.

## 3. Workbench layout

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

- `WORKBENCH.md` is the map. It states the order and the gates.
- `GOAL.md` and `RELEASE.md` hold the north star and the release order. The story skill writes them.
- `progress.md` holds the active unit only. Clear it when the unit closes.
- `learnings.md` holds the lifetime record. Its index is at the top.
- Follow the [design guide](guides/story-design.md) and [Lets Design](../letsdesign/SKILL.md) only when the owner requests design work.
- Do not create a workbench or story `design/` directory unless the owner explicitly requests design work.
- Keep shared core files, visual references, and page designs in workbench `design/`. Keep focused pointers and verification evidence in story `design/`.
- Embed visual assets with relative image links in design Markdown files and page documents.
- A story check lives in the story's `checks/` directory.
- A workbench check lives in the root `checks/` directory.
- Shared scripts live in `tools/`.

## 4. Choose the next unit

Read `WORKBENCH.md`. Choose the first unit whose prerequisites are complete.

A unit is one task or one story. Start a story with the owner’s discussion of the outcome.
Follow the [story sequence](#6-run-a-story) before you give a feature to an implementation worker.

Order rules:

1. A blocking task runs before any story that depends on it.
2. A story runs in the release order that `RELEASE.md` gives.
3. Run a fresh adversarial review on each documented feature during owner review.
   Resolve all Critical and High findings, then obtain explicit owner confirmation before technical exploration for that feature.
   Resolve technical decisions and obtain applicable model and database approvals before writing `plans/technicals/<xx-feature>/core.md`. Get explicit plan approval before implementation.
4. A feature does not close until its checks pass.
5. A story does not close until its checks pass.
6. A new task can enter the order when the owner agrees. Record it in `WORKBENCH.md`.

For the chosen unit, read `skills.md` and select the skills that the unit needs.
Write them to `WORKBENCH.md` under `## Skills` if they are not there.
Give the worker and each check agent only the skills that their task needs.

## 5. Run a task

Load [tasks/SKILL.md](tasks/SKILL.md). Follow it.

1. Read `tasks/<xx-task>/task.md`.
2. Give the task to a worker with the scope, the files, the steps, the checks, the done-when, and the skill paths from `WORKBENCH.md` that apply.
3. Review the worker's report against the done-when.
4. Run the task checks through a fresh agent.
   For Rust changes, confirm `tracing::{info!, error!, debug!, warn!, instrument}` and `#[tracing::instrument]` instrumentation across changed crates.
5. Record the result in `progress.md`.
6. Append each lasting finding to `learnings.md`.
7. Commit the verified task.

## Choose the asynchronous runtime

During Rust technical discussion, ask one question if no runtime choice is confirmed.

> Which asynchronous runtime should this project use: Valtron (recommended), Tokio, smol, another runtime, or no asynchronous runtime?

Record the owner's answer in `WORKBENCH.md` and the applicable `STORY.md`, under `## Rust runtime`.
Use the recorded choice on resume. If only one record has a confirmed choice, copy it to the other.
Ask again only if the records conflict or the owner requests a change.
Discuss the conflict with the owner and update both records after agreement.
Never select a runtime from dependencies. Recommend Valtron. Use Tokio only after explicit selection.
If the choice is no asynchronous runtime, use synchronous scenarios without a runtime test attribute.
Continue runtime-independent work while the choice is open.
Before generating asynchronous tests, verify that the installed test framework supports the confirmed runtime.
For an explicitly selected smol runtime, use `#[smol_potat::test]` with [`ewe_specs` 0.5.0](https://crates.io/crates/ewe_specs/0.5.0).
Add the test attribute with `cargo add --dev smol-potat@1.1.2`.
The `smol::test` attribute is unsupported.
Discuss a compatible test runner with the owner if the selected runtime needs one. Never silently substitute a runtime.

### Example records

Each row shows the recorded values in the two files and the action to take.

| Workbench choice | Story choice | Action |
| --- | --- | --- |
| Unconfirmed | Unconfirmed | Ask once. If the owner selects Valtron, record Valtron in both files. |
| Valtron | Valtron | Resume with Valtron. |
| Valtron | Unconfirmed | Copy Valtron to the story. |
| Unconfirmed | smol | Copy smol to the workbench. Verify the compatible macro version and runner before generating tests. |
| Valtron | Tokio | Discuss the conflict. Record the owner's confirmed choice in both files. |
| No asynchronous runtime | No asynchronous runtime | Write synchronous tests. Do not add a runtime attribute. |

## 6. Run a story

Load [story/SKILL.md](story/SKILL.md). Follow it. Load [story/spec-by-example/SKILL.md](story/spec-by-example/SKILL.md) when you write the story and its features.

1. Agree the goal and write `GOAL.md`.
2. Agree the release order and write `RELEASE.md`.
3. Explore the domain with the owner. Agree on the story, examples, features, laws and scenarios.
   - Use the focus story from section 2 to prime all later questions.
   - Ask one open question at a time. Use the answers to define observable outcomes.
   - During story ideation, ask explicitly whether the story has a design need.
   - Create no `design/` directory or files unless the owner says yes.
   - Limit evidence gathering to domain questions. Defer technical exploration until the owner confirms the written feature.
   - Give a writer the agreed material. Record the story and feature outcomes.
   - Write each new feature in `features/<xx-feature>.md`. Keep domain model details with the scenarios and laws.
   - Review the complete document with the owner. Run a mandatory fresh adversarial review at the same time.
   - Spawn a fresh read-only agent with zero prior context. Give it `GOAL.md`, `STORY.md`, and the written feature document.
   - The review agent does not edit files.
   - Require it to attack the specification for blindspots, missing logic, loopholes, and race conditions.
   - Require it to check for missing state transitions, contradictions, and uncovered laws.
   - Require it to group all findings by severity: Critical, High, Medium, and Low.
   - Resolve all Critical and High findings and owner gaps against concrete examples. Present the revised document again.
   - Stop until the owner explicitly confirms that the revised feature captures the intended behaviour.
   - Record the adversarial review summary, confirmation evidence, and exact feature revision in the story’s approved research. Link the evidence from `progress.md`.
4. Announce the start of [technical exploration](story/SKILL.md#discuss-the-technical-design) for the confirmed feature.
   - Identify the technical questions that follow from the confirmed scenarios and laws.
   - Explore the design direction, governing rules, system boundaries and data models with the owner.
   - For requested design work, read [Lets Design](../letsdesign/SKILL.md). Establish workbench `design/core/` first, even during a story.
   - Explore direction with reference images or simple HyperText Markup Language (HTML) demo pages and prototypes.
   - Store screenshots and visual assets beside the design Markdown file or in workbench `design/references/`.
   - Embed them with relative image links inside `design/core/` Markdown files and page documents.
   - Update core themes, `design.json`, `design.md`, and related files as stories evolve.
   - When the owner requests design work, turn agreed design rules, guidelines, and visual standards into checks under `checks/<xx-check>/`.
   - Use the [Lets Design check contract](../letsdesign/checks/README.md) and [check index](../letsdesign/checks/index.md). Related `ewe_platform` projects also build dedicated control and inspection tooling.
   - Discuss one decision at a time. Confirm the decision and reason before moving to the next question.
   - For Rust, follow [Choose the asynchronous runtime](#choose-the-asynchronous-runtime).
   - If an outcome changes, pause technical exploration. Reopen domain review and obtain explicit confirmation of the revised feature before continuing.
   - Resolve the decisions the plan needs. Record confirmed decisions and their reasons in the story’s research.
   - Follow [Model approval](#model-approval) for each feature.
   - Close this step before you write or revise the implementation plan.
5. Write or update each `plans/technicals/<xx-feature>/core.md`. See [Place and link feature plans](#place-and-link-feature-plans).
   - For stories with design work, link workbench core files and page designs from each technical plan.
   - Identify each page by its directory name. Map that key to the scenario, check, and story evidence path.
   - Record future evidence paths as text. Create no `design/` directory until requested, and no evidence directory before verification.
   - Use the [feature plan template](templates/feature-plan.md). Link the agreed outcomes, approved research and applicable model and database plans.
   - Check each planned change against these records. Follow [Technical details in the main plan](#technical-details-in-the-main-plan).
   - Record the interface test commitments, budgets, hosts, and evidence in the [acceptance plan](guides/interface-acceptance-plan.md).
   - Get explicit owner approval of the plan before implementation.
   - The owner can explicitly approve implementation when they request the plan update.
6. For each feature:
   - Write its executable specification from the agreed feature outcomes. Verify the test mappings in the main plan.
   - Obtain renewed plan approval if the executable specification requires changes to the plan.
   - Give the worker the [protocol boundary contract](story/spec-by-example/SKILL.md#separate-action-observation-and-expectation).
   - Require the worker to [trace each reviewed scenario](story/spec-by-example/SKILL.md#trace-the-boundary-during-review) from the named step through the driver to the observation and assertion.
   - Use a fresh review agent. Give it the agreed examples, laws, scenarios, applicable plans, research, executable specification, worker trace, and verification skills.
   - Require the reviewer to inspect the concrete driver and the helpers in the trace.
   - Reject host operations in steps and business assertions in drivers. Check that the expected values come from the agreed requirements.
   - Fix the reported mismatches.
   - Run [scenario parity](templates/checks/scenario-parity/check.md) on the feature before the spec lock.
   - Require each scenario to use its agreed named steps in order. Keep driver construction and fixture setup outside the scenario.
   - Permit a Rust local DSL binding before its first step. It borrows a shared DSL or driver field and performs no application operation.
   - Use the confirmed Rust runtime and its supported test attribute. Recommend Valtron. Use Tokio only after explicit owner selection.
   - Follow the [Rust examples](story/spec-by-example/examples/rust.md) for the scenario receiver, fixture lifecycle and local step definitions.
   - Require step definitions, protocol driver declarations, and observation assertions. Fix unresolved evidence before proceeding.
   - Compare the feature, each applicable plan and the executable specification. Resolve any differences with the owner.
   - Get the owner’s agreement on the feature, all applicable plans and the executable specification.
   - Commit the agreed files.
   - Lock the files together from the repository root. Omit inapplicable model, database and platform paths. Add each applicable platform file.
     ```bash
     python3 .workbenches/<name>/checks/06-spec-lock/check.py lock <repo> .workbenches/<name>/spec-lock.json \
       --session-id <session-id> \
       --approval-quote "<the owner's words that approve the specification>" \
       .workbenches/<name>/stories/<xx-story>/features/<xx-feature>.md \
       .workbenches/<name>/stories/<xx-story>/plans/data-models/<xx-feature>.md \
       .workbenches/<name>/stories/<xx-story>/plans/db/<xx-feature>.md \
       .workbenches/<name>/stories/<xx-story>/plans/technicals/<xx-feature>/core.md \
       <executable specification files>
     ```
   - Commit the lock file with the agreed feature.
   - The specification is now frozen. Implementation changes the system only.
   - Create the feature checks in the story's `checks/` directory.
   - Assign [Lets Improve](../letsimprove/SKILL.md) to design and run the planned performance measurements.
   - Require the acceptance and performance receipts that the feature plan names before closing the feature.
   - Give the worker the language implementation and test skills.
   - Require `tracing::{info!, error!, debug!, warn!, instrument}` and `#[tracing::instrument]` instrumentation across changed Rust crates.
   - Include the protocol boundary contract and require the action and observation trace for new or changed implementations.
   - Run the feature checks through a fresh agent. Run the spec-lock check and stack telemetry verification too.
   - Use a fresh reviewer to check changed driver behavior against the protocol and the locked expectations.
   - Only after page verification, store observed evidence in story `design/screens/evidence/01-pagename/`.
   - Use the same page key as workbench `design/screens/pages/01-pagename/`. Separate captures into `desktop/` and `mobile/`.
   - Write `evidence/01-pagename/README.md` with the checks performed. Compare workbench gold-standard references side by side with `desktop/` and `mobile/` captures.
   - Include `design/references/` assets when used. State that workbench `design/` pages, directions, and core files are the gold standard.
   - Identify the technical plan and check in the evidence.
   - Keep the locked plan unchanged.
   - Fix every failure in the system. Never change a locked file to make the implementation pass.
   - If a locked specification cannot pass, stop. Report to the owner that changing the acceptance test would be the only way to make the implementation pass. The owner decides.
   - Rerun the check in a new fresh agent.
   - Run the mutation check through a fresh agent. It lists every production operation, changes one at a time, and proves that the locked specification kills each change. A surviving change is a failure. Report it to the owner. Never change the locked specification.
   - Run the determinism check through a fresh agent. The specification passes twice and in parallel. No test sleeps.
7. After the last feature:
   - Run the releasability check through a fresh agent. It fails on skipped tests, test filters, and `continue-on-error`.
   - Run the story checks in numeric order, including scenario parity and stack `tracing` telemetry verification.
   - Record the result in `progress.md`.
   - Append each lasting finding to `learnings.md`.
   - Commit the verified story.

The `## Checks` table in `STORY.md` lists the story checks. The coordinator also reads the story's `checks/` directory and the workbench `checks/` directory. It runs every check whose trigger applies. A check in a directory does not need a row in the table.

### Model approval

Keep the domain details in `features/<xx-feature>.md`. Exclude all technical details.

1. Identify every model the feature owns or uses from its examples, actions, scope and laws.
2. If the feature uses models, describe them all in `plans/data-models/<xx-feature>.md` with the [model template](templates/data_model.md).
   Review fields, types, ownership, relationships, cardinality, lifecycle diagrams and serialization against the scenarios.
3. If the feature uses a database, use the [database template](templates/db.md) for `plans/db/<xx-feature>.md`.
   Confirm the storage choice, engine, version and query language with the owner before writing queries.
   Explain physical connections to earlier features and known future features. Link their records and separate proposals from confirmed requirements.
   Review concrete definitions, reads and writes. Use native operations when the engine has no statement language.
   Describe schema evolution, compatibility, migration and recovery.
4. Omit each inapplicable file and its link. Explain any decision to omit persistent storage in the approved research.
5. Obtain explicit owner approval of each applicable model and database plan before writing or revising the main technical plan.
6. Record each approval and the exact revision it covers in the story’s research. Follow [research approval](#10-research-approval).

Only legacy features can retain executable metadata alongside domain content. Preserve their paths and locks on resume.
Accept legacy mappings only when `plans/technicals/<xx-feature>/` and its `core.md` are absent.
An older flat plan in `plans/` or `plans/technicals/<xx-feature>.md` does not affect this decision.
If the feature directory or `core.md` exists, require the executable section in `core.md`. Never split executable evidence across both documents.
Agree on any revision with the owner first. Follow the [revision rules](#the-specification-is-frozen) for locked records.

### Technical details in the main plan

Use `plans/technicals/<xx-feature>/core.md` after technical discussion and applicable model and database approvals.
Link the applicable model and database plans.
Keep core concerns, decisions, choices, goals, rules, tests and verification in `plans/technicals/<xx-feature>/core.md`.
Add the exact heading `## Executable specification` there. Put acceptance metadata, code and scenario mappings in that section.
End the section at the next second-level heading or the end of the file.
Follow the [scenario parity format](templates/checks/scenario-parity/check.md). Keep the agreed Gherkin scenarios in `features/<xx-feature>.md`.

### Place and link feature plans

Keep each feature's technical plans in `stories/<xx-story>/plans/technicals/<xx-feature>/`.
Never put a plan directly in the story root or as a flat file under `plans/technicals/`.
Use the same feature name for the feature file and its technical directory.
Pair `features/<xx-feature>.md` with `plans/technicals/<xx-feature>/core.md`.
Add `mobile.md`, `desktop.md` or `web.md` inside `plans/technicals/<xx-feature>/` only when that platform needs its own concerns and tests.

Link each plan to its feature. Keep technical references out of `features/<xx-feature>.md`.
For return links, list the feature and its plans together in an unlocked index.
Use an existing story or workbench index, or create an index in `plans/` as needed.
Use the same location rules when you revise plans. Obtain explicit owner approval before implementation.

### The specification is frozen

The agreed domain records and executable specification define completion. Lock all applicable plans with them to protect the agreed design and test mappings. The lock records the commit, the git
blob, and the SHA-256 of each file.

- Implementation changes the system until the specification passes.
- Implementation never changes the specification.
- Only the owner can revise a story, an example, or a scenario.
- If a technical choice changes an outcome, return to the story and feature discussion. Show the effect to the owner.
- The owner must identify the new behaviour or correction and request the revision. Agree the affected examples and scenarios again.
- Obtain explicit confirmation of the revised feature. Repeat the affected technical discussion. Obtain fresh approval of each affected model or database plan before revising the main plan.
- Obtain approval of the revised plan. Commit the approved specification and update its lock.
- Never relock a change that the owner did not request.
- A specification that appears wrong goes back to the owner. Report that
  changing the acceptance test would be the only way to make the implementation
  pass. Do not change it.
- A surviving mutation means the specification does not prove an operation.
  Report it to the owner. Do not change the locked specification.

Run `.workbenches/<name>/checks/06-spec-lock/check.py check <repo> .workbenches/<name>/spec-lock.json`
at every gate and before every commit that changes the system.

### Resume a story

Read the agreed story and features, the research notes, and the active step in `progress.md`.
Check the adversarial review resolution and the owner’s confirmation evidence against the current feature revision before resuming technical exploration.
If evidence is missing or outdated, reopen domain review and repeat the adversarial review. Record fresh confirmation evidence before continuing.
Read each applicable model and database plan. Check its approval evidence and consistency with the confirmed feature.
Read the main plan for technical details and executable mappings. Verify separate approval of the current plan before implementation.
Resume at the first incomplete step. Use the recorded approvals for completed steps that still apply.
If new evidence affects a decision, return to that discussion. If it affects an outcome, return to the owner’s story and scenario discussion.

## 7. The check contract

A check is a falsifiable observation. It is not a promise and not a summary.
Each check has its own directory with a `check.md` and the scripts or tools it needs.

`check.md` states:

- the check number and the trigger: `workbench`, `during-writing`, `after-feature`, or `after-story`
- the purpose and the law or claim it falsifies
- the prerequisites
- the exact commands to run
- the expected observation and exit code
- the meaning of a failure
- the evidence that the fresh agent must return

The coordinator runs the checks in numeric order.
Run scenario parity on the complete workbench before release.
Run the same check for the affected boundary before commits and in continuous integration.
Keep the spec lock and all existing checks in force.
A check without a runnable command is not a check. Change it or remove it.

## 8. Fresh agent rule

Every check runs in a fresh agent with no conversation history.
The coordinator gives the agent only:

- the path to `check.md`
- the workbench path and the unit identifier
- the files or commit under test
- the skill paths from `WORKBENCH.md` that the check needs
- the evidence format

The agent runs the commands. It reports `pass` or `fail`, the exact output, and the exit code.
The agent does not edit the workbench. It does not decide that a failure is acceptable.
The coordinator records the report. The coordinator cannot mark a check passed without the report.

If a check fails, the owning worker fixes the cause. Then a new fresh agent reruns the check.
Do not reuse the earlier agent and do not waive the check.

## 9. Skills map

`skills.md` lists every skill, its path, and when to use it.
The coordinator uses the map in four places:

1. When it creates the workbench, it selects the skills for the stack and writes them to `WORKBENCH.md` under `## Skills`.
2. When it chooses a unit, it selects the skills that the unit needs.
3. When it spawns a worker, it gives the worker only the skill paths that the task needs. It states why.
4. When it spawns a check agent, it gives the skill paths only when the check needs them.

Do not give an agent every skill. A short list of the right skills is better than a long list.
The agent reads each named file before it starts.
Use the [skills map](skills.md) to resolve paths from the plugin or the project submodule.
Give each [worker](../letsagent/agents/worker-agent.md) its assignment and the required skill paths.

## 10. Research approval

Every research note needs evidence that the owner approved it and understood it.
Use the quote and hash check after the owner confirms the decision and approves the note.

Each research note has a compact `## Questions and answers (Q&A)` section.
Keep the questions and answers that shaped the decision. Preserve owner corrections and reasons. Combine repeated points.
If the note includes an alternative that the owner considered, label it as a proposal. Record a decision as settled only
after the owner confirms it. Summarize the discussion. Do not invent or present
the section as a transcript. The Q&A section does not replace owner approval.

For example, a note about lending tools might say:

```markdown
## Questions and answers (Q&A)

- **Question:** Does the loan change who owns the drill?
- **Answer:** No. The borrower has the drill, and the lender remains its owner.
- **Decision:** Keep ownership and possession as separate facts. The owner confirms this distinction.
```

The note starts with this front matter:

```yaml
---
approved: true
approved-by: user
approval-quote: "Yes, I approve this research note."
session-id: <session identifier>
content-sha256: <hash>
---
```

The script `tools/checks/research-approval/check.py` checks the note:

1. The required keys exist. `approved` is `true`. `approved-by` is `user`.
2. The SHA-256 of the note body matches `content-sha256`.
3. The session transcript contains `approval-quote` in a user message.
4. The quote contains an approval term, such as "approve", "approved", "I agree", or "I understand".

The script accepts a user message only when all these are true:

- `type` is `user`
- `isMeta` is not `true`
- `userType` is `external`
- the text is not a command wrapper, such as `<command-name>` or `<local-command-caveat>`

To add the hook, merge this into `.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "$CLAUDE_PROJECT_DIR/.workbenches/<name>/tools/checks/research-approval/check.py --hook"
          }
        ]
      }
    ]
  }
}
```

The hook reads the tool input from standard input. It blocks a write to a note under a `research/` directory when the approval check fails.

## 11. progress.md

`progress.md` holds the active unit only. It states:

- the active unit
- what is done
- the current story step and the next action
- the feature revision, adversarial review status, and a link to explicit owner confirmation
- links to applicable model and database approvals, approved research and approved plans
- the blockers
- the last check report

When the unit closes, remove its entry. Record the lasting result in `WORKBENCH.md` and `learnings.md`.
Do not grow `progress.md` into a history. The history is in the commits and `learnings.md`.

## 12. learnings.md

`learnings.md` holds the lifetime record. Put an index at the top:

```markdown
## Index

| ID | Topic | Unit | Date |
| --- | --- | --- | --- |
| L1 | <one line> | <unit> | <date> |
```

Put the detail under a matching `## L1` section.
Write one idea in each learning. State the cause and the effect. An agent can scan the index and read only the rows it needs.
Write only a non-obvious finding. Keep it to one or two lines. Use an arrow for cause → effect.
Show a short example only when it makes the finding clearer. Link the source, the check, or the commit.
Do not write a diary. A learning that does not help a later agent is noise.

## 13. Commit and push

Commit each verified unit. Keep the commit atomic.
Use the owner's project rules for the branch, the message, and the push.
Never add artificial-intelligence (AI) attribution.

Before a commit that changes the system, run the spec-lock check:
`python3 checks/06-spec-lock/check.py check <repo> .workbenches/<name>/spec-lock.json`.
A commit that changes a locked file fails the check. Do not bypass it.

If a commit fails a hook or a check, fix the cause. Do not bypass the check.

## 14. Failure handling

- A failed check goes back to the worker that owns the unit.
- A missing prerequisite becomes its own task. Do not hide it in a story.
- A decision that changes a settled record goes back to the owner. Update every affected record after agreement.
- A spec-lock failure means an agent changed an agreed specification. The agent reports the change to the owner at once. It states that changing the acceptance test to make the implementation pass is a violation. Never edit a locked specification to make a check pass.
- A bug found outside the unit becomes a GitHub issue with a severity. Do not expand the unit silently.

## 15. Future

A later workbench will make this process deterministic.
A new crate in `ewe_platform` will execute the steps through the agentic capabilities of `foundation_ai`.
That crate will own the order, the gates, and the check runs.
This file records the process now. It does not implement the crate.
