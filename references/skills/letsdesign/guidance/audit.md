> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Audit

Run systematic technical quality checks and produce a comprehensive report. Do
not fix the issues. Document them for other playbooks to address.

This is a code-level audit, not a design critique. Check what is measurable and
verifiable in the implementation.

## When to use

Use this for a web surface. Native platforms route to
[audit.native.md](audit.native.md).

Do not use it to judge the design's concept or voice. That is
[critique.md](critique.md). Do not fix the issues here.

## Diagnostic scan

Run the checks across 5 dimensions. Score each dimension from 0 to 4 using the
criteria below.

### 1. Accessibility

**Check for:**

- **Contrast issues.** Text below 4.5 to 1, or below 3 to 1 for large text.
- **Motion sensitivity.** A `prefers-reduced-motion` alternative must keep the
  state change and hierarchy. Flag a global near-zero kill, flashing above
  threshold, and motion that blocks focus, reading, or task completion.
- **Missing Accessible Rich Internet Applications (ARIA).** Interactive
  elements without roles, labels, or states.
- **Keyboard navigation.** Missing focus indicators, illogical tab order,
  keyboard traps.
- **Semantic HyperText Markup Language (HTML).** Improper heading hierarchy,
  missing landmarks, a `div` used as a button.
- **Alt text.** Missing or poor image descriptions.
- **Form issues.** Inputs without labels, poor error messages, missing required
  indicators.

**Score 0 to 4.** 0 means inaccessible: it fails Web Content Accessibility
Guidelines (WCAG) level A. 1 means major gaps. 2 means partial effort with
significant gaps. 3 means level AA mostly met. 4 means level AA fully met and
approaching level AAA.

### 2. Performance

Use the [interaction and performance report](interaction-and-performance.md) for measured user impact.
Use [Lets Improve](../../letsimprove/SKILL.md) to profile and verify an improvement.

**Check for:**

- **Layout thrashing.** Reading and writing layout properties in loops.
- **Expensive animations.** Casual layout-property animation, unbounded blur,
  filter, or shadow effects, or effects that drop frames.
- **Missing optimization.** Images without lazy loading, unoptimized assets.
- **`will-change` overuse.** Applied broadly or left on at rest. It is a
  targeted hint, not a baseline.
- **Bundle size.** Unnecessary imports, unused dependencies.
- **Render performance.** Unnecessary re-renders, missing memoization.

**Score 0 to 4.** 0 means severe issues. 1 means major problems. 2 means
partial optimization with gaps. 3 means mostly optimized. 4 means fast, lean,
and well optimized.

### 3. Theming

**Check for:**

- **Hard-coded colors.** Colors that do not use design tokens.
- **Broken dark mode.** Missing dark variants, poor contrast in dark.
- **Inconsistent tokens.** Wrong tokens or mixed token types.
- **Theme switching issues.** Values that do not update on theme change.

**Score 0 to 4.** 0 means no theming. 1 means minimal tokens. 2 means tokens
exist but are used inconsistently. 3 means tokens used with minor hard-coded
values. 4 means a full token system with working dark mode.

### 4. Responsive design

**Check for:**

- **Fixed widths.** Hard-coded widths that break on mobile.
- **Touch targets.** Interactive elements below 44 by 44 pixels (px). WCAG
  success criterion 2.5.8 requires at least 24 by 24 Cascading Style Sheets
  (CSS) pixels unless an exception applies,
  and spacing passes when a 24 px circle centered on the target overlaps no
  other target.
- **Broken touch interaction.** Custom sliders, drag surfaces, and scrollable
  control strips whose primary gesture fails under touch, that swallow page
  scroll, or that stay stuck after an interrupted gesture. Code tells: a
  mouse-only handler, no `touch-action` on a pointer-event drag surface, or drag
  state nothing clears on cancel, lost capture, or blur. Exercise the gesture
  when a browser tool can synthesize touch. A rendered viewport proves layout,
  never a gesture.
- **Horizontal scroll.** Content overflow on narrow viewports.
- **Text scaling.** Layouts that break when text size increases.
- **Missing breakpoints.** No mobile or tablet variants.

On pages that declare right-to-left (RTL), a physical directional property is
a signal to verify the rendered result, not a defect by itself. Flag only where
the rendering is wrong. A direction-scoped override is correct only when it
also clears the conflicting base property. The `left:50%;
transform:translateX(-50%)` centering pattern is direction-agnostic; replacing
`left` with `inset-inline-start` there breaks it. Verify the rendered icon
rather than assuming a missing `transform: scaleX(-1)` is a defect. Flag
physical directional properties only on pages that declare `dir="rtl"` on the
`<html>` or `<body>` element. A `lang` attribute alone does not set direction.
Treat an RTL-script `lang` without an explicit `dir` as a signal worth noting.

**Score 0 to 4.** 0 means desktop-only. 1 means major issues. 2 means it works
on mobile with rough edges. 3 means responsive with minor issues. 4 means
fluid, with proper touch targets and working gestures. On RTL-declared pages,
reduce by 1 for pervasive rendered RTL failures.

### 5. Implementation integrity (critical)

Run the detector and verify each finding in context. Look for repeated
implementation shortcuts, design-system drift, misleading or decorative
content, and structure that could belong to an unrelated product. Keep
deterministic findings separate from visual judgment. Call out false positives.

For a desktop app such as Electron, launch it with a local DevTools port kept
on 127.0.0.1 and never exposed. Seed the state to audit. Keep the window on
screen, because a hidden window skips the pixel contrast reads. Then run:

```bash
"$LETS_DESIGN_RUNNER" detect --cdp 9222 --target <part of the page URL or title> --json
```

It returns the same JavaScript Object Notation (JSON) as a Uniform Resource
Locator (URL) scan and leaves the window as found. A WebView on macOS and
WebKitGTK on Linux expose no Chrome DevTools Protocol (CDP): scan the source
and say the rendered check did not run.

**Score 0 to 4.** 0 means systemic drift. 1 means major repeated failures. 2
means several verified issues. 3 means minor isolated issues. 4 means coherent
and intentional.

## Generate the report

```mermaid
flowchart TD
    A[Read DESIGN.md and the target] --> B[Run the 5 dimensions]
    B --> C[Score each dimension 0 to 4]
    C --> D[Health score table and rating band]
    D --> E[Implementation integrity verdict]
    E --> F[Findings by severity]
    F --> G[Recommended playbooks]
    G --> H[Save the report]
```

### Audit health score

| # | Dimension | Score | Key finding |
|---|-----------|-------|-------------|
| 1 | Accessibility | ? | The most critical issue, or "--". |
| 2 | Performance | ? | |
| 3 | Theming | ? | |
| 4 | Responsive design | ? | |
| 5 | Implementation integrity | ? | |
| **Total** | | **??/20** | **[Rating band]** |

**Rating bands.** 18 to 20 means Excellent, minor polish. 14 to 17 means Good,
address the weak dimensions. 10 to 13 means Acceptable, significant work
needed. 6 to 9 means Poor, a major overhaul. 0 to 5 means Critical, fundamental
issues.

### Implementation integrity verdict

**Start here.** Pass or fail: does the implementation express a coherent,
product-specific system? Cite verified evidence and detector findings.

### Executive summary

- Audit health score: **??/20** with the rating band.
- Total issues found, counted by severity.
- The top 3 to 5 critical issues.
- Recommended next steps.

### Detailed findings by severity

Tag every issue with a severity from priority 0 (P0) to priority 3 (P3):

- **P0 Blocking.** Prevents task completion. Fix immediately.
- **P1 Major.** Significant difficulty or a WCAG level AA violation. Fix before
  release.
- **P2 Minor.** An annoyance, a workaround exists. Fix in the next pass.
- **P3 Polish.** Nice-to-fix, no real user impact. Fix if time permits.

For each issue, document:

- **[P?] Issue name**
- **Location.** Component, file, line.
- **Category.** Accessibility, Performance, Theming, Responsive, or
  Implementation integrity.
- **Impact.** How it affects users.
- **Standard.** The WCAG or other standard it violates, if one applies.
- **Recommendation.** How to fix it.
- **Suggested playbook.** Which playbook to use, from the command set in
  [README.md](README.md).

### Patterns and systemic issues

Name recurring problems that indicate a systemic gap rather than a one-off
mistake. Example: "Hard-coded colors appear in 15 or more components."

### Positive findings

Note what works well. These are good practices to keep.

## Recommended actions

List the recommended playbooks in priority order: P0 first, then P1, then P2.

1. **[P?] `playbook-name`:** Brief description with the specific context.
2. **[P?] `playbook-name`:** Brief description with the specific context.

**Rules.** Only recommend playbooks from the command set in
[README.md](README.md). Map each finding to the most appropriate playbook. End
with [polish.md](polish.md) as the final step if any fixes were recommended.

After the summary, tell the user:

> You can ask me to run these one at a time, all at once, or in any order you
> prefer.
>
> Re-run this audit after the fixes to see your score improve.

Keep the P3 findings few. A long tail of minor issues buries the ones that
matter.

## Invariants

- Audit documents. It does not fix.
- Keep deterministic findings separate from visual judgment.
- Verify each finding in context. Report false positives only after checking.
- Do not report an issue without explaining the impact.
- Do not skip positive findings.
- Do not forget to prioritize. Everything cannot be P0.

## Evidence

The deterministic evidence comes from the detect verb:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files, dirs, or a URL]
```

A runner may also implement an `audit` verb that returns the technical
evidence directly. If there is no runner, use the matching check files in
`../checks/`. The design-system drift is `check-design-system-color.md`,
`check-design-system-font.md`, `check-design-system-radius.md`, and
`check-design-system-font-size.md`. The contrast is `check-low-contrast.md` and
`check-gray-on-color.md`. The type floor is `check-tiny-text.md`,
`check-undersized-ui-text.md`, `check-text-overflow.md`, and
`check-line-length.md`.

Rendered-state and pixel checks need a live browser surface. Read the surface
limits in `../checks/README.md` and the browser probe route in
`../tools/inbrowser_extraction.md`. If a check cannot run, say so. An unrun
check is not a pass.

## Save the report

After the report is delivered, save a copy so the findings outlive this
conversation. Write the report, from the score table through the Recommended
Actions, to a temp file. If your checks runner implements an `audit-storage`
verb, run:

```bash
"$LETS_DESIGN_RUNNER" audit-storage write "<resolved target, or . for the whole project>" <temp-file>
```

Then delete the temp file. The verb prints the path it wrote, which you mention
in one line. `REPORTS OFF:` means the project opted out, and you mention
nothing. If the runner has no `audit-storage` verb, deliver the report in chat
and say that no storage ran. Saving never replaces delivering. The user reads
the report in chat first.

## Report shape

Return:

1. The audit health score table and the rating band.
2. The implementation integrity verdict, first.
3. The executive summary.
4. The detailed findings by severity.
5. The patterns, the positive findings, and the recommended playbooks.
6. One line on the saved report, or the note that no storage ran.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/audit.md`.
