# Android platform

This playbook holds Material Design 3 distilled for native Android apps.

## When to use

Use this playbook for a native Android surface: Jetpack Compose, Android
Views, React Native, Expo, or Flutter shipping to Android hardware.

Do not use it for a web surface or for an iOS surface. Use [ios.md](ios.md)
for iOS.

On native, the visitor mode narrows what expression may override. Material
Design 3 governs structure, navigation, and interaction in every mode. The
brand expresses through Material theming: color roles, type scale, shape, and
motion. A Material-everywhere cross-platform app that also ships to iPhone
still owes iOS its platform guarantees on that hardware: safe-area insets,
Reduce Motion, and edge-swipe back.

## The Android slop test

Would a fluent Android user trust this app, or trip on off-spec components?
The most common tell is an iOS app wearing Android's skin: a bottom-only
navigation copied from iPhone, a back arrow that ignores the system Back
gesture, Cupertino-shaped switches and dialogs. Material 3 is the rulebook.
Follow its components and theme the brand through it.

## Layout and structure

- **Material navigation, matched to size.** A navigation bar (bottom, 3 to 5
  destinations) on compact width. A navigation rail or drawer on expanded
  width. Never ship a phone bottom-bar untouched on a tablet.
- **System Back always works.** Honor the predictive Back gesture and the Back
  button. Never trap the user or hijack the gesture.
- **Edge-to-edge with window insets.** Apply the status bar, navigation bar,
  display cutout, and input method editor (IME) insets, so content never hides
  behind system bars or the keyboard.
- **Top app bar for screen context.** Pair it with a floating action button
  (FAB) when the screen has a single primary action.

## Touch targets

- **48 by 48 density-independent pixels (dp) minimum** for every touch target,
  with at least 8 dp between them.

## Typography

- **Material type scale.** Display, Headline, Title, Body, and Label roles,
  each large, medium, or small. Map text to roles. Never hand-pick sizes per
  screen.
- **Roboto is the system face.** Theme a brand face in through the type scale,
  keeping body, labels, and controls legible and consistent.
- **Scale-independent pixels (sp), never fixed pixels (px).** Type then follows
  the system font-size setting.

## Color and theming

- **Material color roles**, such as primary, on-primary, surface,
  surface-variant, secondary-container, outline, and error. Role tokens resolve
  light, dark, and contrast variants automatically. A raw hexadecimal (hex)
  value breaks there.
- **Dynamic Color (Material You) where it fits.** Derive the scheme from the
  user's wallpaper on Android 12 and later, with a static fallback.
- **Dark theme is a first-class scheme.** Design and test it. Never a quick
  invert.
- **Tonal elevation.** Convey elevation through the standard surface tonal
  levels, plus shadow where appropriate. No arbitrary drop shadows.

## Components and motion

- **Material components.** Buttons (filled, tonal, outlined, text), FAB,
  switches, chips, snackbars, bottom sheets, Material dialogs, and the
  navigation bar, rail, or drawer. Never port iOS controls or invent
  equivalents.
- **One FAB, one primary action.** Never stack FABs or spend one on a
  secondary task.
- **Snackbars for transient feedback**, actionable when useful, never a toast
  for that. Dialogs only for decisions that must interrupt.
- **Material motion patterns.** Container transform, shared-axis, and
  fade-through, with standard easing and durations. Honor the system Remove
  animations setting with a crossfade or an instant cut.

## Verifying the build

- **Screenshots come from the emulator or a connected device, never a
  browser.** Build and install, then capture with the Android Debug Bridge
  (adb) command `adb exec-out screencap -p > <path>`. Pick a device with
  `adb -s <serial>` when several are attached. Capture every device class the
  app ships to: at least one phone, and one tablet when tablets are a target.
  Write the files where the review flow expects them.
- **Dark theme and font scale belong in the pass.** `adb shell cmd uimode night
  yes` flips the theme. `adb shell settings put system font_scale 1.3` catches
  the clipped labels a fixed layout hides. Read both settings first with
  `adb shell cmd uimode night` and `adb shell settings get system font_scale`,
  and restore them after. With several targets attached, put the capture's
  `-s <serial>` on these commands too.
- **Emulators give breadth.** Gestures, refresh rates, and performance need
  hardware. Say which one produced the evidence.

## Evidence

A source read proves a declared value, such as a dp or sp size, a color role,
or an accessibility label. It does not prove a rendered pixel, a real touch
target, or runtime layout. For what each surface can and cannot prove, read
[mobile-extraction.md](mobile-extraction.md).

## Report shape

Report one line per capture: the device, the theme, the font scale, and the
path. Name the device that produced each piece of hardware evidence.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/android.md`.
