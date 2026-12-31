# Mobile design fact extraction

This playbook tells you how to read design facts from iOS, Android, React
Native, and Flutter apps. It says what each reading can prove and what it
cannot.

## When to use

Use this playbook for a native mobile surface: `ios`, `android`, `swift`,
`kotlin`, `react-native`, or `flutter`. The check files point to this file
from their section 3.4. It is the shared method for native fact extraction.

Do not use it for a web surface. Use [cdp.md](cdp.md) for a live browser and
the server reads in the check files for static pages. Read [ios.md](ios.md)
for the Apple Human Interface Guidelines (HIG) rules. Read [android.md](android.md)
for the Material Design 3 rules.

There is no native detector. The `detect` verb does not apply to native source.
You read the source and the runtime yourself. A source read proves a declared
value. It does not prove a rendered pixel or a real tap target.

## The three evidence levels

**Level 1: source declaration.** You read the code. You find a declared type
size, color, spacing, corner radius, or accessibility label. This proves the
intent in the source. It cannot prove the drawn result, the real layout, or the
device behavior.

**Level 2: accessibility or semantics tree.** You read the runtime tree that a
screen reader sees. It holds labels, roles, states, and often real frames. This
proves what an assistive user gets and, on many platforms, real positions and
sizes. It cannot prove color, contrast, visual occlusion, or motion.

**Level 3: rendered screenshot.** You capture one drawn frame. This proves the
pixels of that frame. It cannot prove intent, semantics, or motion over time.

| Level | Proves | Cannot prove |
|---|---|---|
| 1. Source declaration | Declared type, color, spacing, radius, label, easing curve | Rendered pixels, real layout, device behavior |
| 2. Accessibility or semantics tree | Labels, roles, states, and often real frames | Color, contrast, visual occlusion, motion |
| 3. Rendered screenshot | The drawn pixels of one frame | Intent, semantics, motion over time, any other frame |

```mermaid
flowchart LR
    subgraph L1["Level 1: source declaration"]
        S1["Proves: declared type, color, spacing, radius, label"]
        S2["Cannot prove: pixels, real layout"]
    end
    subgraph L2["Level 2: accessibility or semantics tree"]
        T1["Proves: labels, roles, states, real frames"]
        T2["Cannot prove: color, contrast, occlusion, motion"]
    end
    subgraph L3["Level 3: rendered screenshot"]
        P1["Proves: the drawn pixels of one frame"]
        P2["Cannot prove: intent, semantics, motion over time"]
    end
    L1 --> L2 --> L3
```

## Procedure

1. Read the target source. Record each declared fact: type, color, spacing,
   radius, label.
2. Decide which evidence level must decide the check. Use the coverage matrix
   below.
3. Pick the extraction route for the platform. Read the platform section below.
4. Capture the evidence. Keep the command and the output path.
5. Return the common `CheckResult`. Put the route and the path in `evidence`.
6. Put every limit in `notes`.

## iOS and SwiftUI

### Source application programming interfaces (APIs)

| Fact | SwiftUI | UIKit |
|---|---|---|
| Type | `.font(.body)`, `.font(.system(size:))`, `Font` | `UIFont.preferredFont(forTextStyle:)`, `UILabel.font` |
| Color | `.foregroundColor`, `Color.primary`, `Color(.label)` | `UIColor.label`, `UIColor.secondaryLabel`, `UIColor.systemBackground` |
| Spacing | `.padding(8)`, `HStack(spacing:)`, `VStack(spacing:)` | `UIEdgeInsets`, Auto Layout constraints |
| Corner radius | `.cornerRadius(8)`, `.clipShape(RoundedRectangle(cornerRadius:))` | `layer.cornerRadius`, `layer.maskedCorners` |
| Accessibility label | `.accessibilityLabel`, `.accessibilityHint`, `.accessibilityIdentifier` | `view.accessibilityLabel`, `view.accessibilityIdentifier` |
| Dynamic Type | System text styles, `.dynamicTypeSize`, `@ScaledMetric` | `adjustsFontForContentSizeCategory`, `UIFontMetrics` |

Dynamic Type uses the system text styles. A hard-coded point size breaks it.
A raw hexadecimal (hex) color breaks the semantic color system.

### Runtime routes

- **Xcode Previews.** `#Preview` renders in the canvas on the Mac. It is a
  quick static view. It is not a device proof.
- **Accessibility hierarchy.** The Accessibility Inspector, a tool bundled with
  Xcode, reads the running app's accessibility tree. In a user interface (UI)
  test, the Xcode test framework (XCTest) expression
  `XCUIApplication().debugDescription` prints the hierarchy. Each `XCUIElement` reports its `frame`.
- **Screenshot.** `xcrun simctl io booted screenshot <path>` captures a
  Portable Network Graphics (PNG) file of the booted Simulator. Use the unique
  device identifier (UDID) from `xcrun simctl list devices booted` instead of
  `booted` when several are booted.
- **UI test snapshot.** `XCUIScreen.main.screenshot()` returns an
  `XCUIScreenshot`. Its `pngRepresentation` gives the bytes.

### Limits

A Simulator screenshot is one frame at one appearance and one Dynamic Type
size. Change the text size in the Simulator Settings, then capture again, to
catch truncation. The screenshot does not show the accessibility tree or
motion. Previews are not device-accurate. They have no true safe area and no
real performance. The accessibility tree has no color, so it cannot prove
contrast.

## Android and Jetpack Compose

### Source APIs

Spacing uses density-independent pixels (dp). Type uses scale-independent
pixels (sp), never pixels (px). A raw hexadecimal (hex) color breaks the
Material color roles.

| Fact | Compose | Views |
|---|---|---|
| Type | `TextStyle(fontSize, fontWeight, lineHeight, letterSpacing, fontFamily)`, `MaterialTheme.typography.bodyLarge` | `TextView` with `textSize`, `fontFamily`, `setTextSize` |
| Color | `MaterialTheme.colorScheme.primary`, `lightColorScheme()`, `darkColorScheme()` | `android:textColor`, `ContextCompat.getColor` |
| Spacing | `Modifier.padding(8.dp)` | `view.setPadding(...)`, `layout_margin` |
| Corner radius | `RoundedCornerShape(12.dp)`, `Modifier.clip(...)` | `GradientDrawable.setCornerRadius` |
| Semantics | `Modifier.semantics { contentDescription = "..." }`, `Modifier.testTag("id")` | `android:contentDescription`, `importantForAccessibility` |
| Content description | `contentDescription` on `Image` or `Icon` | `android:contentDescription` |

### Runtime routes

- **`uiautomator dump`.** `adb shell uiautomator dump` writes the window
  hierarchy as Extensible Markup Language (XML). `adb exec-out uiautomator
  dump /dev/tty` prints it. It holds `text`, `content-desc`, `resource-id`,
  `class`, and `bounds`. The Android Debug Bridge (ADB) is the `adb` command.
- **Screenshot.** `adb exec-out screencap -p > <path>` captures a rendered PNG.
  Use `adb -s <serial>` when several devices are attached.
- **Layout Inspector.** This Android Studio tool shows the Compose or View
  hierarchy, its properties, and a rendered snapshot. It needs a debuggable
  build.
- **Compose semantics.** In an instrumented Compose test,
  `composeTestRule.onRoot().printToString()` prints the semantics tree. A
  `SemanticsNodeInteraction` reads one node.

### Limits

`uiautomator dump` shows the accessibility window hierarchy, not exact pixels.
It has no color, so it cannot prove contrast. `screencap` is one frame. The
Layout Inspector needs Android Studio and a debuggable build. Compose semantics
needs an instrumented test. None of these proves motion.

## React Native

### Source APIs

- **Styles.** `StyleSheet.create` and the `style` prop declare type, color,
  spacing, and radius.
- **Text.** `<Text>` holds the text and its style.
- **Pressable.** `<Pressable>` declares a touch area.
- **Accessibility props.** `accessible`, `accessibilityLabel`,
  `accessibilityRole`, `accessibilityHint`, `accessibilityState`,
  `accessibilityValue`, `testID`, and `importantForAccessibility`.

### Runtime routes

- **Inspector.** The in-app Dev Menu has "Toggle Inspector". It shows the
  React Native component tree and the box model (padding, margin, and frame).
  React Native DevTools shows the same tree. It does not show the native
  accessibility tree or rendered pixels.
- **Screenshots.** Use the platform command. On iOS, use
  `xcrun simctl io booted screenshot <path>`. On Android, use
  `adb exec-out screencap -p > <path>`. React Native has no screenshot command
  of its own.
- **Native accessibility tree.** The platform tools read the compiled native
  tree. Use the Accessibility Inspector or XCTest on iOS. Use `uiautomator
  dump` on Android.

### Limits

React Native source declares accessibility props. Only the native tree proves
what a screen reader gets. The React Native inspector shows the JavaScript
component tree, not native layout and not pixels. Screenshots come from the
platform, one frame at a time.

## Flutter

### Source APIs

- **Type.** `TextStyle(fontSize, fontWeight, color, height, letterSpacing,
  fontFamily)`.
- **Theme.** `ThemeData` with `textTheme` and `colorScheme`.
  `Theme.of(context).textTheme.bodyLarge` reads a role.
- **Semantics.** The `Semantics` widget with `label`, plus `MergeSemantics` and
  `ExcludeSemantics`.

### Runtime routes

- **Widget inspector.** Run `flutter run`, then open DevTools. The widget
  inspector shows the widget tree, the render objects, and the constraints.
  In the `flutter run` console, press `w` to dump the widget tree and `t` to
  dump the render tree.
- **Semantics tree.** DevTools has an accessibility view that shows the
  semantics tree. In the `flutter run` console, press `S` to dump it. In a
  widget test, `tester.ensureSemantics()` turns it on.
- **Screenshot.** `flutter screenshot --out <path>.png` captures the connected
  device screen.

### Limits

The widget inspector shows the widget and render tree, not pixels. The
semantics tree shows what a screen reader sees, with some bounds, but no color
and no contrast. `flutter screenshot` is one frame. Motion needs a running app
plus a recording.

## The extraction routes

```mermaid
flowchart TD
    S[Target native app] --> IOS[iOS and SwiftUI]
    S --> AND[Android and Jetpack Compose]
    S --> RN[React Native]
    S --> FL[Flutter]

    IOS --> I1["xcrun simctl io booted screenshot"]
    IOS --> I2["Accessibility Inspector or XCTest debugDescription"]
    IOS --> I3["Xcode Previews"]

    AND --> A1["uiautomator dump"]
    AND --> A2["adb exec-out screencap"]
    AND --> A3["Layout Inspector"]
    AND --> A4["Compose semantics in a test"]

    RN --> R1["Platform screenshots: simctl or adb"]
    RN --> R2["Dev Menu inspector"]

    FL --> F1["flutter screenshot"]
    FL --> F2["DevTools widget inspector"]
    FL --> F3["DevTools semantics tree"]
```

## Surface coverage matrix

The check index groups the checks into four passes: structure, layout, color
and type, then motion and content. The table maps each pass to the evidence
level that decides it.

| Pass and check family | Example checks | Deciding evidence | What a lower level gives |
|---|---|---|---|
| Structure and decoration | `side-tab`, `border-accent-on-rounded`, `nested-cards`, `gradient-text`, `ai-color-palette`, `cream-palette`, `overused-font`, `flat-type-hierarchy`, `hero-eyebrow-chip`, `kicker-above-heading` | Source declaration | Declared values only, not a rendered proof |
| Layout and spacing | `monotonous-spacing`, `cramped-padding`, `edge-flush-cards`, `body-text-viewport-edge`, `first-viewport-column-overflow`, `line-length`, `text-overflow`, `heading-rhythm` | Accessibility or semantics tree for real frames, or a rendered screenshot | Source gives declared spacing, not real positions or a measured line length |
| Color and type | `low-contrast`, `gray-on-color`, `text-occlusion`, `tiny-text`, `undersized-ui-text`, `tight-leading`, `all-caps-body`, `wide-tracking`, `skipped-heading`, `design-system-font`, `design-system-color` | Rendered screenshot for contrast and occlusion, semantics tree for heading order, source for a declared type size | Source cannot prove contrast, real line breaks, or occlusion |
| Motion | `bounce-easing`, `pulsing-dot`, `blinking-cursor`, `marquee` | A running app, with recorded frames or animation values | A static frame cannot prove motion |
| Content | `em-dash-overuse`, `marketing-buzzword`, `aphoristic-cadence`, `theater-slop-phrase`, `repeated-container-text`, `content-hidden-at-rest`, `script-error`, `broken-image` | Source text for copy checks, accessibility tree for visibility, rendered screenshot for occlusion | Source text is enough only for copy checks |

A declared type size is a source fact. A real line length, an occlusion, and a
tap-target size need the tree or a rendered frame. The 44 points (pt) rule on
iOS and the 48 dp rule on Android need the tree bounds or a measured
screenshot, never the declared padding alone.

## The rule for every check file

- Use `not-applicable` when the rule is web-only or does not exist on the
  platform. Say why in `notes`. Do not force a web rule onto native code.
- Use `unknown` when the input is unavailable. No device, no Simulator, no
  emulator, and no readable source all mean `unknown`. This is not a pass.
- Never turn a declared value into a rendered proof. A declared type size is
  not a measured rendered size. A declared accessibility label is not a screen
  reader proof. A declared padding is not a measured tap target.
- Record which evidence level produced each value. Put the route, the command,
  and the output path in `evidence`.

## Report shape

Return the common `CheckResult` from [../checks/README.md](../checks/README.md).
Use JavaScript Object Notation (JSON) as that file defines. Fill `surface` with
`ios`, `android`, `swift`, `kotlin`, `react-native`, or `flutter`. Fill
`evidence` with the route and the path or command. Put every limit in `notes`.
A check that cannot run returns `unknown`, never `pass`.

## Attribution

This file is not from Impeccable. It is added practice for the letsdesign
skill.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
