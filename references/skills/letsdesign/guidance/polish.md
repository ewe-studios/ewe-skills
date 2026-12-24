> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Polish

Polish is refinement, never concealed redesign. Preserve the incumbent visual
world, the content, the behavior, and everything outside the scope. If the
concept itself is wrong, say so and recommend a redesign or `bolder`. Do not
smuggle in a replacement.

> **Context needed.** The quality bar and the shipping constraints.

A detector result is defect evidence, not proof of quality. Inspect the
rendered experience and the real interaction path.

## When to use

Use this to bring an existing surface up to its quality bar: flow, hierarchy,
states, layout, type, color, imagery, interaction, content, and code cleanup.

Do not use it to change the visual world or the product concept. That is a
redesign, handled by [new-work.md](new-work.md).

## Procedure

### 1. Establish the system

Read `DESIGN.md` and the representative tokens, shared components, patterns,
and neighboring flows. The design system record lives in `../tokens/`: read
`../tokens/design-md.md` for the format and `../tokens/validation.md` before a
token change. If no formal system exists, use coherent project conventions.

Classify each drift before fixing it:

- **Missing token.** The system needs a reusable value.
- **One-off implementation.** A shared component or pattern should replace it.
- **Conceptual mismatch.** The flow, information architecture, or hierarchy
  differs from comparable product areas.
- **Local defect.** The implementation is incomplete or inconsistent.

Fix the cause at the narrowest correct level. Ask when a binding system
principle cannot be inferred.

### 2. Gather the evidence

Use the feature at its representative sizes: desktop and mobile on the web.
Determine:

- whether the path is functionally complete;
- the intended quality bar and the time available;
- known constraints or deliberately unfinished work;
- the states, content lengths, roles, and input methods users will meet.

If a prior critique exists, use it as one input. If your checks runner
implements a `critique-storage` verb:

```bash
"$LETS_DESIGN_RUNNER" critique-storage latest "<resolved target>" --json
```

Exit 0 returns JavaScript Object Notation (JSON) with the latest snapshot's
`body` and an exact `snapshot_file`. Retain `snapshot_file` until the end of
the pass. When the snapshot is current, incorporate its priority 0 and priority
1 findings and name the snapshot read. When the target changed or none exists,
perform an independent pass either way. If the runner has no `critique-storage`
verb, read the latest snapshot under `.impeccable/critique/` directly, and say
when none exists.

### 3. Triage

Separate functional defects from cosmetic ones and fix in this order:

1. Broken or blocked tasks, data loss, misleading state, inaccessible paths.
2. Missing loading, empty, error, success, disabled, and permission states.
3. Flow, hierarchy, responsive, and design-system drift.
4. Visual and motion inconsistencies.
5. Code and asset cleanup.

Do not perfect one corner while the rest stays below the same quality bar.

### 4. Polish the whole path

**Flow and hierarchy.** Match neighboring mental models, terminology,
disclosure, routing, save behavior, and optimistic or pessimistic patterns.
Make the primary task and current state obvious. Connect arrival, transition,
empty, and recovery paths instead of leaving isolated screens.

**Layout and type.** Align to the grid and spacing scale. Fix optical as well
as mathematical alignment. Group related content tightly and separate distinct
groups. Keep same-role typography consistent. Test measure, wrapping,
localization expansion, zoom, and font loading. Verify every supported
viewport.

**Color, imagery, and icons.** Use semantic tokens and stable color meanings
across themes. Verify text, control, and focus contrast in every state. Keep
icon families, stroke and weight, sizing, and optical alignment coherent.
Prevent image layout shift with correct aspect ratios, responsive sources, and
useful alt text.

**Interaction and state.** Give every control its default, hover, focus,
active, disabled, loading, error, and success behavior. Preserve visible
keyboard focus, a logical tab order, labels, and platform-appropriate touch
targets. Keep motion coherent, interruptible, and performant. Do not add
animation only to make the polish visible. Validate long, missing, localized,
offline, slow, and permission-limited content.

**Content and code.** Keep terminology, capitalization, punctuation, and
factual copy consistent. Ask before changing claims. Remove debug output, dead
code, unused imports, obsolete styles, and polish-created duplication. Replace
custom implementations with shared components. Promote genuinely reusable
values to tokens. Do not create a system abstraction for one local exception.

### 5. Verify and finish

Walk the complete path again with mouse, keyboard, and touch where they apply.
Check:

- mobile, intermediate, and wide layouts on the web;
- loading, empty, error, success, disabled, long-content, and missing-content
  states;
- zoom, contrast, focus, semantics, and screen-reader names;
- console errors, layout shift, interaction latency, and image loading;
- agreement with `DESIGN.md`, neighboring features, and the user's scope.

Read the quality floor in [craft-floor.md](craft-floor.md) before the edit and
apply it as you build. Run the checks the runner supplies. Do not add a second
detector pass when the first ran. Fix real defects and document only narrow
intentional exceptions. A clean scan does not replace visual judgment.

Finish with a source diff. Remove accidental churn, orphaned code, redundant
values, and temporary artifacts. Ship only when the feature is complete and
consistent across the path.

When this pass clears every priority issue it took from a snapshot, close that
snapshot:

```bash
"$LETS_DESIGN_RUNNER" critique-storage close "<resolved target>" "<snapshot_file>"
```

Close only the snapshot this pass actually processed. Do not close when no
snapshot was read, when `snapshot_file` was not retained, or when priority
issues remain. If the runner has no `critique-storage` verb, say the snapshot
is cleared in chat and leave the file for a later runner to close.

## Invariants

- Polish preserves. A redesign replaces.
- A detector result is evidence, not a verdict. Judge it in context.
- Fix the cause at the narrowest correct level.
- Do not perfect one corner while the rest is unfinished.
- Do not add animation only to make the polish visible.
- Do not create a system abstraction for one local exception.

## Evidence

Run the checks runner over the target:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

If there is no runner, the matching check files in `../checks/` are:

- Design-system drift: `check-design-system-color.md`,
  `check-design-system-font.md`, `check-design-system-radius.md`,
  `check-design-system-font-size.md`.
- Contrast: `check-low-contrast.md`, `check-gray-on-color.md`.
- Spacing and rhythm: `check-cramped-padding.md`,
  `check-monotonous-spacing.md`, `check-heading-rhythm.md`.
- Type and overflow: `check-line-length.md`, `check-text-overflow.md`,
  `check-tight-leading.md`, `check-tiny-text.md`.

Rendered-state checks need a live browser surface. Read the surface limits in
`../checks/README.md` and the browser probe route in
`../tools/inbrowser_extraction.md`. If a check cannot run, say so. An unrun
check is not a pass.

## Report shape

Return:

1. The system read and the drifts classified.
2. The snapshot read, if any, and its priority issues.
3. The fixes, in triage order, each with the state or flow it touched.
4. The check results, each finding judged in context.
5. The source diff summary and any narrow intentional exceptions.
6. The snapshot close, or the reason none closed.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/polish.md`.
