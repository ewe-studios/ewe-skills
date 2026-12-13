# Native audit

Run systematic technical quality checks on a native app and generate a
comprehensive report. Do not fix the issues. Document them for other playbooks
to address.

## When to use

Use this playbook for a native target: `ios`, `android`, or `adaptive`. This
is a code-level audit, not a design critique. Audit from source: SwiftUI,
UIKit, Jetpack Compose, React Native, or Flutter.

Do not use it for a web surface. Use [audit.md](audit.md) for web.

## No native detector

There is no native detector. No `detect` verb applies to native source. The
agent reads the source and the platform declarations. A source read cannot
prove rendered pixels or real tap targets. For what each surface can and
cannot prove, read [mobile-extraction.md](mobile-extraction.md).

## Score against

Score against the platform references: [ios.md](ios.md) and [android.md](android.md),
both for `adaptive`. Read them before you score, if the context step has not
already loaded them. The report skeleton mirrors [audit.md](audit.md). Keep the
two in sync when you change it.

## Diagnostic scan

Run the checks across 5 dimensions. Score each dimension from 0 to 4 using the
criteria below.

### 1. Accessibility (VoiceOver and TalkBack)

**Check for**:

- **Missing labels.** Interactive elements without accessibility labels,
  traits, roles, or state announcements.
- **Reading and focus order.** Illogical traversal, unreachable controls, focus
  lost on navigation.
- **Text scaling.** Fixed point sizes defeating Dynamic Type (iOS), or pixel
  (px) sizes instead of scale-independent pixels (sp) on Android. Layouts that
  clip or overlap at large sizes.
- **Touch targets.** Below 44 points (pt) on iOS or 48 density-independent
  pixels (dp) on Android, or crammed without spacing.
- **Reduce Motion ignored.** Parallax and large slides with no crossfade
  alternative.
- **Contrast.** Text failing contrast in either appearance, light or dark.

**Score 0 to 4.** 0 means a screen reader cannot use it. 1 means major gaps,
such as unlabeled controls or no scaling. 2 means partial, where labels exist
but order or scaling breaks. 3 means good, with minor gaps. 4 means excellent,
where it is labeled, ordered, scales cleanly, and honors Reduce Motion.

### 2. Performance

Use the [interaction and performance report](interaction-and-performance.md) for measured user impact.
Use [Lets Improve](../../letsimprove/SKILL.md) to profile and verify an improvement.

**Check for**:

- **Slow startup.** Heavy work on launch before the first frame.
- **Unvirtualized lists.** Long content without FlatList, LazyColumn, or list
  recycling.
- **Main-thread jank.** Synchronous work in scroll or gesture paths, dropped
  frames on 60 or 120 hertz (Hz).
- **Wasted rendering.** Unnecessary re-renders in React Native or recompositions
  in Compose. Missing memoization or keys.
- **Image handling.** Full-size images decoded for thumbnails, no caching.
- **App weight.** A bloated JavaScript bundle or binary, unused dependencies.

**Score 0 to 4.** 0 means janky everywhere. 1 means major problems, such as
unvirtualized lists or a slow launch. 2 means partial. 3 means good, with minor
improvements possible. 4 means excellent, with a fast launch, smooth scroll,
and a lean app.

### 3. Appearance and theming

**Check for**:

- **Hard-coded colors.** Raw hexadecimal (hex) values instead of semantic system
  colors on iOS, Material color roles on Android, or design tokens.
- **Broken dark appearance.** Missing dark variants, poor contrast in dark,
  quick inverts.
- **Dynamic Color (Android 12 and later).** No static fallback scheme, or
  ignored where it fits.
- **Off-platform materials.** Hand-rolled visual materials where system
  materials or tonal elevation are expected.

**Score 0 to 4.** 0 means hard-coded everything. 1 means minimal tokens. 2
means partial, where tokens exist but are used inconsistently. 3 means good,
with minor hard-coded values. 4 means excellent, semantic throughout, with
both appearances first-class.

### 4. Platform conformance (critical)

Score against the loaded platform references, including their slop tests.
**Check for**:

- **Broken system gestures.** Edge-swipe back disabled on iOS, predictive Back
  hijacked on Android.
- **Inset violations.** Content under the notch, the Dynamic Island, the home
  indicator, the status bar, or the keyboard.
- **Off-platform navigation.** Custom global navigation, overloaded tab bars,
  iOS patterns on Android or the reverse.
- **Web-shaped controls.** HyperText Markup Language (HTML) style buttons,
  custom toggles, hover-dependent affordances.
- **Icon drift.** Mixed icon sets instead of San Francisco (SF) Symbols or
  Material Symbols.
- **System drift.** Repeated shortcuts or decorative patterns that conflict
  with the product, the platform, or the established design system.

**Score 0 to 4.** 0 means a web port with nothing native. 1 means heavy
violations of three or four kinds. 2 means some, with one or two noticeable. 3
means mostly conformant, with subtle issues. 4 means fully native, where a
fluent user trusts every screen.

### 5. Adaptivity

**Check for**:

- **Stretched phone layouts.** A tablet or iPad rendering a scaled-up phone
  user interface instead of using size classes or window size classes.
- **Orientation breakage.** Landscape clipping, ignored, or locked without
  reason.
- **Keyboard handling.** Inputs hidden behind the keyboard, no inset
  adjustment.
- **Multitasking.** iPad Split View or Android multi-window breaking the
  layout.
- **Foldables.** Hinge-unaware layouts on posture change (Android).

**Score 0 to 4.** 0 means one screen size only. 1 means major breakage, where
landscape or tablet is broken. 2 means partial. 3 means good, with minor edge
cases. 4 means excellent, adapting across sizes, orientations, and windowing.

## Generate report

```mermaid
flowchart TD
    A[Read ios.md or android.md] --> B[Read native source]
    B --> C[Score 5 dimensions 0 to 4]
    C --> D[Score table and rating band]
    D --> E[Platform conformance verdict]
    E --> F[Findings by severity]
    F --> G[Recommended playbooks]
    G --> H[Save the report]
```

### Audit health score

| # | Dimension | Score | Key finding |
|---|-----------|-------|-------------|
| 1 | Accessibility | ? | Most critical issue or "--". |
| 2 | Performance | ? | |
| 3 | Appearance and theming | ? | |
| 4 | Platform conformance | ? | |
| 5 | Adaptivity | ? | |
| **Total** | | **??/20** | **[Rating band]** |

**Rating bands.** 18 to 20 means Excellent, minor polish. 14 to 17 means Good,
address the weak dimensions. 10 to 13 means Acceptable, significant work
needed. 6 to 9 means Poor, a major overhaul. 0 to 5 means Critical, fundamental
issues.

### Platform conformance verdict

**Start here.** Pass or fail: does this read as a native app or a ported
website? List the specific violations. Be brutally honest.

### Executive summary

- Audit health score: **??/20** with the rating band.
- Total issues found, counted by severity.
- The top 3 to 5 critical issues.
- Recommended next steps.

### Detailed findings by severity

Tag every issue with a severity from priority 0 (P0) to priority 3 (P3):

- **P0 Blocking.** Prevents task completion. Fix immediately.
- **P1 Major.** Significant difficulty or a platform-guideline violation. Fix
  before release.
- **P2 Minor.** An annoyance, a workaround exists. Fix in the next pass.
- **P3 Polish.** Nice-to-fix, no real user impact. Fix if time permits.

For each issue, document:

- **[P?] Issue name**
- **Location.** Screen, file, line.
- **Category.** Accessibility, Performance, Theming, Conformance, or
  Adaptivity.
- **Impact.** How it affects users.
- **Guideline.** The Human Interface Guidelines (HIG) or Material rule it
  violates, if one applies.
- **Recommendation.** How to fix it.
- **Suggested playbook.** Which playbook to use. Prefer one from the command
  set in [README.md](README.md).

### Patterns and systemic issues

Identify recurring problems that indicate systemic gaps rather than one-off
mistakes. Examples:

- "Hard-coded colors appear in 15 or more screens. They should use semantic
  colors."
- "Touch targets are consistently below 44 pt throughout the tab bar and the
  list rows."

### Positive findings

Note what works well. These are good practices to maintain and replicate.

## Recommended actions

List the recommended playbooks in priority order: P0 first, then P1, then P2.

1. **[P?] `playbook-name`:** Brief description with the specific context from
   the audit findings.
2. **[P?] `playbook-name`:** Brief description with the specific context.

**Rules.** Only recommend playbooks from the command set in [README.md](README.md).
Map each finding to the most appropriate playbook. End with the `polish`
playbook as the final step if any fixes were recommended.

After you present the summary, tell the user:

> You can ask me to run these one at a time, all at once, or in any order you
> prefer.
>
> Re-run this audit after the fixes to see your score improve.

Keep the P3 findings few. A long tail of minor issues buries the ones that
matter.

**Avoid**:

- Report issues without explaining the impact.
- Give generic recommendations. Be specific and actionable.
- Skip positive findings. Celebrate what works.
- Forget to prioritize. Everything cannot be P0.
- Report false positives without verification.

## Evidence

The `detect` verb does not apply to native source. When there is no runner, use
these check files for the parts that run on declared values:

- `../checks/check-design-system-color.md`
- `../checks/check-design-system-font.md`
- `../checks/check-design-system-radius.md`
- `../checks/check-design-system-font-size.md`
- `../checks/check-low-contrast.md`
- `../checks/check-undersized-ui-text.md`
- `../checks/check-tiny-text.md`

The touch-target, scaling, inset, gesture, and navigation rules live in
[ios.md](ios.md) and [android.md](android.md). They need source reading and
device capture, not a check file. Read [mobile-extraction.md](mobile-extraction.md)
for the extraction methods.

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

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/audit.native.md`.
