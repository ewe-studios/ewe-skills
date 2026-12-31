# Shape

Shape finds what should be made and how it should work. It returns a confirmed
design brief without code.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/shape.md`.

## When to use

Use `shape` when the user wants a confirmed brief for a surface without
implementation. Use it before any build so the brief, not a guess, drives the
work.

Do not use `shape` when the user asked for code or a visual direction. `shape`
never writes code and never writes a direction contract.

## Phase 1: Discovery interview

Do not write code or choose a visual direction yet.

Cadence:

- Use the structured question tool when one is available. Otherwise ask and
  stop.
- Ask two or three related questions per round, then wait. One round is the
  default. Add a second only when the answers expose a material gap.
- Do not dump a questionnaire. Do not repeat settled facts. Do not turn obvious
  facts into menus. Assert the likely reading and invite correction.
- A sparse prompt needs at least one answer round. A precise prompt may need
  only a compact confirmation.

Round 1, purpose, people, and outcome. Choose the two or three questions that
most change the result:

- What is this surface or feature for, and what problem must it solve?
- Who specifically reaches it, in what situation and state of mind?
- What is the primary thing they must understand or do? What does success look
  like?
- What is uniquely true here that a neighboring product or a generic template
  could not claim?

Round 2, material, behavior, and boundaries. Run it only for material
unresolved decisions:

- What real content, evidence, data, and assets must the experience carry?
  What are realistic minimum, typical, and maximum ranges?
- Which states and transitions matter: first-run, empty, loading, error,
  success, permissions, overflow, or expert use?
- What is the intended fidelity, breadth, and interactivity: exploration,
  production-ready screen, full flow, or broader surface?
- What must remain untouched? What would make the result feel wrong even if it
  looked polished?
- Which platform, framework, performance, accessibility, localization, or
  delivery constraints are binding?

Never ask for CSS values or canned aesthetic lanes. The `new-work` playbook
owns visual-world and concept choices.

## Phase 2: Resolve the design direction

For new surfaces, brand expansion, or replacement, follow `new-work.md`
through visual authority, any world workshop, and concept choice. Reuse the
discovery, then return before its contract, persistence, or implementation.
Inside an established world, use its concept process only when composition or
interaction remains materially open.

## Phase 3: Write the brief

Write the smallest useful brief:

1. **Job and audience.** Who arrives, their context, need, and visitor mode.
2. **Outcome and proof.** Primary task or action, success, real evidence, and
   product-specific truth.
3. **Selected direction.** Visual authority, structural or interaction thesis,
   sequence, focal moment, and implementation consequence.
4. **Scope and boundaries.** Fidelity, breadth, interactivity, named target,
   what remains untouched, and explicit anti-goals.
5. **States and ranges.** Realistic content and data ranges and material
   states.
6. **Interaction and layout.** Hierarchy, topology, responsiveness,
   affordances, feedback, and transitions. Intent, not CSS.
7. **Constraints and open decisions.** Platform, delivery, accessibility,
   localization, reusable components, and choices a builder must not invent.

Use three to five bullets when the task is settled. Use the full structure only
for ambiguous, multi-screen, or standalone planning. Do not restate the
conversation.

## Confirm and stop

Present the brief for explicit confirmation or one correction round. Then stop.
`shape` never writes code or a direction contract.

When no human or structured answer mechanism exists, mark assumptions plainly,
return the brief, and stop.

## Invariants

- One round is the default. Add rounds only for material gaps.
- Never ask for CSS values or canned aesthetic lanes.
- Never write code or a direction contract.

## Evidence

No checks run in `shape`. The evidence is the confirmed answers from the
interview rounds and the brief that follows them. If a fact was assumed, mark
it as assumed in the brief.

## Report shape

The report is the brief itself, with assumed facts marked. End with a request
for confirmation or one correction round.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/shape.md`.
