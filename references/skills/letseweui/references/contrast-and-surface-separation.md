# Platform design contrast and surface separation standard

This mandatory standard applies to the entire `component_explorer` application and every component showcase and scenario across Desktop, Web, Android, and iPhone Operating System (iOS).
Treat every theme violation as an acceptance failure across all four platforms.

## Covered platform themes

Verify every surface and token across all eight theme variants:

| Platform / System | Themes | Design authority |
| --- | --- | --- |
| Android `Material` | `Material` Light and Dark | Material Design 3 |
| iOS `AppleIos` | `AppleIos` Light and Dark | Apple Human Interface Guidelines (HIG) |
| Desktop and Mobile `GpuiKit` | `GpuiKit` (`GPUIKit`) Light and Dark | `GPUIKit` surface and contrast standard |
| Browser Web | Web Light and Dark | Material Design 3, Apple HIG, and `GPUIKit` parity |

## Tonal surface separation rules

Every theme must keep clear tonal separation across four distinct user interface (UI) layers:

1. **Page canvas background**: The outer viewport or screen background behind showcase groups.
2. **Showcase and scenario card boxes**: The elevated or grouped containers that hold each component demo.
3. **Nested component and message surfaces**: Interactive controls, input fields, popups, banners, and message boxes inside cards.
4. **Borders and dividers**: Hairlines, card outlines, input strokes, and focus rings that bound adjacent surfaces.

Never render showcase cards with the same tone as the page canvas background.
Never allow nested controls, message surfaces, or popups to blend into their parent card without a clear surface step or border.

## Web Content Accessibility Guidelines (WCAG) AA contrast rules

Every foreground element on any background surface must satisfy WCAG AA contrast ratios:

- **Normal text**: Maintain a contrast ratio of at least `4.5:1` (`>= 4.5:1`) against the resolved background surface.
- **Large text**: Maintain a contrast ratio of at least `3.0:1` (`>= 3.0:1`) against the resolved background surface.
- **Non-text UI boundaries and icons**: Maintain a contrast ratio of at least `3.0:1` (`>= 3.0:1`) for borders, dividers, focus indicators, and icons.

## Explicit `GPUIKit` (Light and Dark) enforcement

Treat `GpuiKit` (`GPUIKit` Light and Dark) with the exact same strictness as Material Design 3 and Apple HIG.
Any `GPUIKit` theme token or showcase surface must fail the contrast acceptance test when it violates any rule below:

- Text contrast falls below `4.5:1` for normal text or below `3.0:1` for large text.
- Non-text UI boundary or icon contrast falls below `3.0:1`.
- Canvas-to-card-to-control tonal separation is missing, flat, or washed out.

Fix the failing token or surface definition in the theme before marking any check as passed.

## Automated and visual acceptance gates

Enforce contrast and surface separation in both test layers:

1. **Automated contrast acceptance checks**: Run automated contrast ratio assertions in `foundation_ui` and `component_explorer` across every theme variant.
2. **RED-before-fix validation**: Confirm RED failure before the fix, then confirm GREEN pass after the fix.
3. **Visual acceptance rejection**: Reject any visual capture in `tests/visuals/` that shows washed-out contrast or indistinguishable background-versus-box surfaces.
4. **No test waivers**: Never suppress contrast failures with `#[ignore]`, loosened thresholds, or theme-specific exemptions.
