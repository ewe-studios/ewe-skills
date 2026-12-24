# iOS platform

This playbook holds the Apple Human Interface Guidelines (HIG) distilled for
native iOS and iPadOS apps.

## When to use

Use this playbook for a native iOS or iPadOS surface: SwiftUI, UIKit, React
Native, Expo, or Flutter shipping to Apple hardware.

Do not use it for a web surface or for an Android surface. Use
[android.md](android.md) for Android.

On native, the visitor mode narrows what expression may override. HIG
conformance governs structure, navigation, and interaction in every mode. The
brand expresses through the layer the platform leaves open: tint, type, motion,
and content.

## The iOS slop test

Would a fluent iPhone user trust this app, or pause at off-spec controls? The
tell is "ported from a website": reinvented navigation bars, custom back
gestures, web-shaped buttons, hover-dependent affordances. Default to the
platform's components. Depart only for a reason the user would thank you for.

## Layout and structure

- **Safe area.** Lay out inside the safe-area insets. No controls under the
  notch, the Dynamic Island, the home indicator, or the rounded corners.
- **System navigation.** A tab bar for 2 to 5 top-level sections (sections,
  never actions). A navigation stack for hierarchy. A sheet for self-contained
  tasks. No custom global navigation. No mixed metaphors.
- **Edge-swipe back stays alive.** The left-edge back gesture is muscle memory.
  Never disable or overlay it.
- **Large titles** on top-level screens, collapsing to inline on scroll. Deep
  detail screens stay inline.

## Touch targets

- **44 by 44 points (pt) minimum** for every tappable control, with breathing
  room between adjacent targets.

## Typography

- **Dynamic Type.** Use the system text styles, from Large Title through
  Caption, so text follows the user's reading size. No hard-coded point sizes.
- **San Francisco carries the user interface (UI).** Body, labels, and controls
  stay on San Francisco Pro (SF Pro) and San Francisco Compact (SF Compact). A
  brand face may appear in display moments.
- **11 pt floor.** Body is 17 pt.

## Color and materials

- **Semantic system colors**, such as label, secondaryLabel, systemBackground,
  separator, and tint. They adapt to Dark Mode and increased contrast
  automatically. A raw hexadecimal (hex) value breaks there.
- **Dark Mode is a first-class appearance.** Design and test both.
- **One tint color** drives interactive elements. Decoration is not its job.
- **System materials** for blur and translucency behind bars and sheets. No
  hand-rolled glassmorphism.

## Components and controls

- **Platform controls.** Switch, segmented control, stepper, system pickers,
  action sheets, alerts, context menus, swipe actions. Reinventing these for
  flavor is the most common native slop.
- **San Francisco (SF) Symbols** for iconography: baseline-aligned, Dynamic
  Type-aware, with weight and scale variants. Do not mix in a web icon set.
- **Deliberate modality.** A sheet for a focused dismissible sub-task, a
  full-screen cover for immersion. Clear Cancel and Done. Honor swipe-to-
  dismiss unless data loss requires a guard.
- **Grouped and inset lists** for settings-shaped content. No bespoke card
  stacks.

## Motion

- **System transitions.** Push slides, sheets rise, dismiss reverses the
  entrance. Custom transitions that fight the navigation model disorient.
- **Honor Reduce Motion.** Crossfade instead of parallax and large slides.

## Verifying the build

- **Screenshots come from the Simulator, never a browser.** Build and run, then
  capture with `xcrun simctl io booted screenshot <path>`. With several
  running, replace `booted` with the target's unique device identifier (UDID)
  from `xcrun simctl list devices booted`. Display names can collide. The UDID
  never does. Capture every device class the app ships to: at least one iPhone,
  and one iPad when iPad is a target. Write the files where the review flow
  expects them.
- **Dark Mode and Dynamic Type belong in the pass.** `xcrun simctl ui booted
  appearance dark` flips the appearance. Reuse the capture's UDID when several
  are booted. A check at a large Dynamic Type size catches the truncation a
  fixed layout hides.
- **Simulators give breadth.** Posture, gestures, and performance need
  hardware. Say which one produced the evidence.

## Evidence

A source read proves a declared value, such as a point size, a color token, or
an accessibility label. It does not prove a rendered pixel, a real tap target,
or runtime layout. For what each surface can and cannot prove, read
[mobile-extraction.md](mobile-extraction.md).

## Report shape

Report one line per capture: the device, the appearance, the Dynamic Type size,
and the path. Name the device that produced each piece of hardware evidence.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/ios.md`.
