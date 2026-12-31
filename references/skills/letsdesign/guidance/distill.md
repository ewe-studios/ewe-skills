> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Distill

Distill strips a design to its essence. It removes anything that does not earn
its place: redundant elements, repeated information, decorative noise, and
cosmetic complexity.

## Use it when

- A surface feels complex, cluttered, or overloaded.
- The goal is fewer elements, one clear path, and less noise.

## Do not use it when

- The surface needs more presence, not fewer elements. That is
  [bolder.md](bolder.md).
- The surface is too loud in color or motion, not too complex. That is
  [quieter.md](quieter.md).

Simplicity is not about removing features. It is about removing obstacles
between users and their goals. Every element must justify its existence.

## Procedure

### 1. Assess the current state

Find what makes the design feel complex or cluttered:

- too many elements: competing buttons, redundant information, visual clutter;
- excessive variation: too many colors, fonts, sizes, and styles without
  purpose;
- information overload: everything visible at once, no progressive disclosure;
- visual noise: unnecessary borders, shadows, backgrounds, decorations;
- confusing hierarchy: unclear what matters most;
- feature creep: too many options, actions, or paths forward.

Then find the essence:

- the primary user goal (there should be one);
- what is necessary versus what is nice to have;
- what can be removed, hidden, or combined;
- the 20 percent that delivers 80 percent of the value.

If any of these is unclear, do not guess. Ask the user.

### 2. Plan the simplification

Build a strict editing strategy:

- **Core purpose:** the one thing this should accomplish.
- **Essential elements:** what is truly necessary to reach that purpose.
- **Progressive disclosure:** what can hide until it is needed.
- **Consolidation:** what can combine or merge.

Expect to say no to good ideas to make room for great execution.

### 3. Simplify the design

Remove complexity on these axes.

**Information architecture:**

- Reduce scope. Remove secondary actions and redundant information.
- Use progressive disclosure. Hide complexity behind clear entry points such
  as accordions, modals, and step-through flows.
- Combine related actions. Merge similar buttons, consolidate forms, and group
  related content.
- Keep one primary action, a few secondary actions, and the rest tertiary or
  hidden.
- Remove redundancy. If it is said elsewhere, do not repeat it here.

**Visual:**

- Reduce the color palette. Keep one or two decorative or brand colors plus
  neutrals, not five to seven. Keep semantic colors (success, warning, error)
  and pair each with a non-color cue.
- Limit typography. Use one font family, three to four sizes at most, and two
  to three weights.
- Remove decorations. Cut borders, shadows, and backgrounds that serve no
  hierarchy or function.
- Flatten structure. Reduce nesting and remove unnecessary containers. Never
  nest cards inside cards.
- Remove unnecessary cards. Cards are not needed for basic layout. Use spacing
  and alignment instead.
- Use one spacing scale. Remove arbitrary gaps.

**Layout:**

- Prefer a simple vertical flow over complex grids where possible.
- Remove sidebars. Move secondary content inline or hide it.
- Use the available space generously instead of complex multi-column layouts.
- Pick left or center alignment and stick with it.
- Let content breathe. Do not pack everything tight.

**Interaction:**

- Reduce choices. Fewer buttons, fewer options, and one clearer path forward.
- Use smart defaults. Make common choices automatic. Ask only when necessary.
- Replace modal flows with inline editing where possible.
- Remove a step when the flow can lose one.
- Keep one obvious next action, not five competing ones.

**Content:**

- Cut filler, not meaning.
- Use active voice. Write "Save changes", not "Changes will be saved".
- Remove jargon. Plain language always wins.
- Use short paragraphs, bullet points, and clear headings.
- Keep only essential information. Remove marketing fluff and hedging.
- Say it once. No header that restates an intro, no repeated explanation.

**Code:**

- Remove unused code: dead Cascading Style Sheets (CSS), unused components, and
  orphaned files.
- Flatten component trees. Reduce nesting depth.
- Consolidate styles. Merge similar styles and use utilities consistently.
- Reduce variants. Three variants often cover 90 percent of cases.

### 4. Verify the simplification

Check that simplification improved the design:

- users can finish the task faster;
- the cognitive load is lower;
- all necessary features are still reachable;
- the hierarchy is clearer;
- the simpler design loads faster.

### 5. Record what you removed

If you removed features or options:

- document why they were removed;
- note any need for an alternative access point;
- note user feedback to watch.

When the cuts feel right, hand off to [polish.md](polish.md) for the final
pass. As Antoine de Saint-Exupery wrote: "Perfection is achieved not when there
is nothing more to add, but when there is nothing left to take away."

## Invariants and bans

Do not:

- remove necessary functionality (simplicity is not feature-less);
- trade accessibility for simplicity (clear labels and Accessible Rich
  Internet Applications (ARIA) are still required);
- make things so simple they become unclear (mystery is not minimalism);
- remove information users need to make a decision;
- remove hierarchy entirely (some things should stand out);
- oversimplify a complex domain (match complexity to the real task).

## Evidence to collect

- The list of complexity sources, each tied to an element or a flow.
- The one primary goal you kept.
- The list of elements you removed, combined, or hid, with a reason each.
- A before screenshot and an after screenshot.

## Report

Return, in order:

1. the one primary goal;
2. what you removed, combined, or hid, with a reason each;
3. the one primary action that remains;
4. the record of removed features and any alternative access points;
5. the verification answers;
6. the before and after screenshots.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/distill.md`.
