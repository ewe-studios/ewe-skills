# Plan for <feature>

Finish feature exploration and document the complete feature. Obtain explicit owner confirmation before any technical exploration.
Wait for this confirmation before inspecting code, researching technology, designing models or choosing an implementation.
Resolve each open technical question with the owner before writing this plan.
Obtain explicit owner approval of each applicable model and database plan first.
After the owner confirms the design, copy this template to `plans/technicals/01-feature/core.md`.
Replace `01-feature` with the numbered feature name throughout. Link the feature at `../../../features/01-feature.md`.
Use an unlocked index for return links. Keep technical references out of `features/01-feature.md`.

Keep feature files directly under `features/`. Create no feature subdirectories.
Keep core concerns, decisions, choices, goals, rules, tests and verification in `plans/technicals/01-feature/core.md`.
Add `mobile.md`, `desktop.md` or `web.md` inside `plans/technicals/01-feature/` only for platform concerns and their tests.
Only legacy features keep combined executable evidence.

## Scope

Name the story, feature, affected systems, hosts and dependencies. State what stays outside this change.

## Outcomes

Record the confirmed feature revision, date and evidence of explicit owner confirmation.
List the agreed outcomes. Map each one to a feature law, scenario and observable result.
For example, a member cancels twice. The reservation stays cancelled and the system releases only one place.

## Models and database

Link each applicable file and its approval evidence. Omit links for files that do not apply.

- For models, link `../../data-models/01-feature.md`. Identify the model rules the design must preserve.
- For databases, link `../../db/01-feature.md`. Reference its storage decisions, migrations, serialization rules and executable queries.

Explain why the feature needs no database when applicable. Describe the lifetime, cleanup and recovery of temporary data.
If the feature uses no models, say so.

## Approved research

Link the approved research for each decision. State the decision, supporting evidence and reason.
Return unresolved questions to the owner before continuing.

## Agreed technical direction and governing rules

Describe the approach the owner confirms. State the rules every implementation must follow.
For each decision, identify the outcome, responsible component, dependencies and boundary it must respect.
Name prohibited choices and explain their consequences. Link the rationale to approved evidence and the owner's decision.

| Outcome | Decision and governing rule | Responsibility and dependency | Prohibited choice and reason | Evidence |
| --- | --- | --- | --- | --- |
| Repeat cancellation releases one place | Release only when a held reservation changes to cancelled | The booking service owns the transition and depends on the reservation store | Clients cannot release places directly. Retries could release extra places. | <approved research and confirmation> |

If a question reopens, stop planning. Name the affected outcome, missing evidence and decision the owner must make.
Resume after the owner resolves the question. Repeat feature confirmation first if the outcome changes.

## Design

Describe responsibilities, interfaces, data flow, defaults, failure handling and recovery.
Show how each decision supports an outcome. Link current screenshots and design assets for interface changes.
Include a diagram when it clarifies the sequence. Replace this example with the agreed flow.

```mermaid
flowchart LR
    Request[Cancel reservation] --> Check{Member owns reservation?}
    Check -->|No| Deny[Reject without changes]
    Check -->|Yes| State{Already cancelled?}
    State -->|Yes| Done[Return cancelled status]
    State -->|No| Save[Cancel and release once]
    Save --> Done
```

### Interface pages

Create no `design/` directory unless the owner explicitly requests design work.
For interface changes, link the applicable files in workbench `../../../../../design/core/` and identify the approved revision.
Map each scenario to every affected page state under `desktop/` or `mobile/`. Use one page key across features that share a page.
Replace the example with the agreed checks. Keep evidence destinations as text until verification produces actual results.

| Scenario | Page key and state | Design assets | Host and expected result | Planned evidence location |
| --- | --- | --- | --- | --- |
| Repeat cancellation | `01-reservations`, cancelled | `../../../../../design/screens/pages/01-reservations/desktop/` | Browser shows one released place after two requests | `../../../design/screens/evidence/01-reservations/README.md` and `desktop/` |

Link each exact workbench design asset, including `../../../../../design/references/` when applicable, for owner review before implementation.
Keep focused pointers in story `../../../design/` only when requested.
When requested, turn agreed design rules, guidelines, and visual standards into runnable checks under workbench `../../../../../checks/<xx-check>/` or story `../../../checks/<xx-check>/`.
After verification, write `README.md` in the evidence directory with the checks, approved design revision, tested revision, host, and actual result.
Compare the workbench gold-standard references side by side with the captured screenshots and state that workbench `design/` files are the gold standard.
Link each result back to this plan and its check. Link evidence from the check record.
Keep this plan unchanged after locking.

## Trait shapes and public signatures

Include this section in `plans/technicals/01-feature/core.md` for every technical plan.
Keep `features/*.md` in domain language only, with no code, types, or trait signatures.
Show compact pseudo-code for key traits, structs, enums, method signatures, and wiring shape.
Make boundaries and contracts clear without writing full method bodies or complete implementation code.

```rust
pub trait ReservationStore {
    fn cancel_held(&mut self, id: ReservationId) -> Result<CancelOutcome, StoreError>;
}

pub enum CancelOutcome {
    Cancelled,
    AlreadyCancelled,
}

pub struct BookingService<S: ReservationStore> {
    store: S,
}

impl<S: ReservationStore> BookingService<S> {
    pub fn cancel(&mut self, id: ReservationId) -> Result<CancelOutcome, BookingError>;
}
```

## Code layout

Use the code layout template. Give the exact file for each production component, test, protocol driver, fixture and stub.
Keep production code in `src/`. Keep test data, named steps and protocol drivers under `tests/`.

## Implementation steps

List steps in dependency order. Name the file, action and observable result for each step.

1. Write the acceptance test for each agreed scenario. Confirm the expected failure.
2. Check scenario parity. Lock `features/01-feature.md`, `plans/technicals/01-feature/core.md`, applicable model, database and platform plans, and acceptance tests together.
3. Describe the code changes that make each acceptance test pass.
4. Add unit tests and integration tests for affected boundaries.

## Executable specification

Keep all metadata, executable code and host mappings inside this section before the next second-level heading.
Choose one source. For an external Rust target, replace this example with the actual repository path, package and target.

```text
acceptance-source: tests/acceptance/reservations.rs
acceptance-package: booking
acceptance-target: reservations
```

For inline tests, remove the external metadata. Put the complete executable code in a language fence here.
Include named step definitions and protocol drivers. Never mix inline code and an external source.
Replace the example mappings with the applicable stack and hosts.
Repeat the exact scenario title for every required host. Give the full test name.

| Scenario | Rust test |
| --- | --- |
| Repeat cancellation | `desktop::repeat_cancellation` |
| Repeat cancellation | `web::repeat_cancellation` |
| Repeat cancellation | `ios::repeat_cancellation` |
| Repeat cancellation | `android::repeat_cancellation` |

## Tests and evidence

Run scenario parity for every mapped host. Record the machine, command, exit code and observation for each host.
Reject filtered runs and missing hosts.

Give each check a runnable command, host, expected result and evidence location.
Cover success, failure, defaults, repeated requests and applicable migration paths.
Specify performance limits and acceptance checks for each affected interface.

| Scenario or risk | Host and command | Expected result | Evidence |
| --- | --- | --- | --- |
| Repeat cancellation | <host and command> | Exactly one place becomes available | <report path> |

## Risks and rollback

Name each risk, its warning signs and mitigation. State when to stop rollout.
List the steps to restore code and data. Explain how to verify recovery without changing locked expectations.

## Owner approval

Record the plan revision, linked assets, decision, date and approval evidence.
Keep approval pending until the owner explicitly approves this plan. Start implementation only after approval.
Review affected model and database plans again before revising the plan. Obtain fresh approval for the revision.
