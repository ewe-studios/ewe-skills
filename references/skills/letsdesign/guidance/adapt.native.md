# Native adaptation

Adapt an existing native design to a different context: another device class,
orientation, platform, or origin.

> **Additional context needed:** the target platforms and devices and the usage
> contexts.

## When to use

Use this playbook to adapt a native design for `ios`, `android`, or `adaptive`
to a different context. The trap is treating adaptation as scaling. The job is
rethinking the experience for the new context, inside the platform conventions
of [ios.md](ios.md) and [android.md](android.md). Read the target platform's
reference before you plan, if the context step has not already loaded it.

## No native detector

There is no native detector. The agent reads the source and the platform
declarations. A source read cannot prove rendered pixels or real tap targets.
For the extraction methods, read [mobile-extraction.md](mobile-extraction.md).

## Assess the adaptation challenge

1. **Source context.** What was it designed for, and what assumptions did it
   make? Phone-only? Portrait-only? One platform's idioms? A website?
2. **Target context.** Which device class (phone, tablet, foldable),
   orientation, platform, and usage posture, such as one-handed on the go
   versus two-handed at rest?
3. **What breaks.** Navigation that does not fit the target, layouts that
   stretch instead of restructure, gestures or controls that do not exist
   there?

## Adaptation strategies

```mermaid
flowchart TD
    A[Assess source context] --> B[Assess target context]
    B --> C[Name what breaks]
    C --> D[Choose adaptation strategy]
    D --> E[Restructure in the target platform vocabulary]
    E --> F[Verify on simulators, then hardware]
    F --> G[Hand off to polish]
```

### Phone to tablet (iPad and large screens)

- **Restructure, do not stretch.** A scaled-up phone user interface on a tablet
  is the failure mode. Use size classes on iOS, or window size classes on
  Android, to switch structure.
- **Navigation changes shape.** A tab bar stays or becomes a sidebar on iPad.
  An Android navigation bar becomes a rail or drawer on expanded width.
- **Use the width.** A split view or master-detail, with list and detail side
  by side. Multi-column grids. Popovers where phones used sheets.
- **Multitasking is a size, not an edge case.** iPad Split View and Android
  multi-window can hand you a phone-width window on a tablet. Size-class-driven
  layout handles both for free.

### Orientation and foldables

- Landscape restructures: side-by-side panes, repositioned controls. Never clip
  or letterbox. Lock orientation only when the task truly demands it.
- Foldables (Android): react to posture and hinge through window size classes.
  Test folded, unfolded, and tabletop.

### Platform to platform (iOS to Android)

Translate idioms. Never transplant them.

| iOS | Android |
|---|---|
| Tab bar | Navigation bar, rail, or drawer |
| Edge-swipe back, back chevron | Predictive Back gesture or button |
| Switch, segmented control, system pickers | Material switch, chips, Material pickers |
| Action sheet | Bottom sheet or Material dialog |
| San Francisco (SF) Symbols, SF Pro, Dynamic Type | Material Symbols, Roboto, scale-independent pixel (sp) scaling |
| Semantic system colors, materials | Material color roles, tonal elevation |
| System push and sheet transitions | Container transform, shared-axis, fade-through |

Rebuild navigation and controls in the target's vocabulary. Carry over the
brand's expressive layer, its palette intent, type accent, and motion
personality, through the target's theming system.

### Web to native

Reconform, do not reflow. Replace web navigation with the platform's model.
Replace HyperText Markup Language (HTML) shaped controls with platform
controls. Replace hover affordances with touch-first ones. Replace pixel (px)
based type with Dynamic Type or sp.
Then treat the result to the full platform reference. The slop test there is
the acceptance bar.

## Implement and verify

- Drive structure from size classes or window size classes, never from
  device-model checks.
- Respect safe areas and window insets in every new configuration: the notch,
  the hinge, the status bar, the keyboard.
- Test on simulators for breadth, then real hardware for truth. Use at least
  one phone and one tablet per shipped platform, both orientations, and
  split-screen where supported.

When the adaptation feels native to each context, hand off to the
[polish.md](polish.md) playbook for the final pass.

## Invariants

- Restructure, do not stretch.
- Drive structure from size classes or window size classes, never from
  device-model checks.
- Respect safe areas and window insets in every new configuration.
- Translate idioms, never transplant them.

## Absolute bans

- Ship a stretched phone layout on a tablet.
- Port one platform's controls or navigation onto the other.
- Hide core functionality on smaller devices. If it matters, make it work.
- Lock orientation to dodge a layout bug.
- Trust simulators alone. Posture, gestures, and performance need hardware.

## Evidence

Collect the source context, the target context, what breaks, the strategy, and
one capture per shipped device class and orientation. Read
[mobile-extraction.md](mobile-extraction.md) for the capture methods.

## Report shape

Report the source context, the target context, what breaks, the strategy, and
the verification captures, naming the device that produced each.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/adapt.native.md`.
