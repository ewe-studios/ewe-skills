# Check Inventory

> Internal provenance. Not required to use the skill. The portable
> specification is in `../checks/` and `../tokens/`.

This file lists every check in the skill. It also lists the source site and the
writing group for each check. It is a scratchpad, not a user-facing page.

## Source and scope

- Source: `/Volumes/Outside/GitSources/src.aidesign/impeccable`
- Registry: `crates/foundation/src/registry.rs`
- Rule data: `crates/live/assets/antipatterns.json`
- Count: 62 rules. 31 `slop`, 31 `quality`.
- Severity: 1 `error`, 51 `warning`, 10 `advisory`.

These paths are provenance, not the specification. The portable law for each
rule id below is the file `../checks/check-<id>.md`.

The registry also holds `testpack/one`, `testpack/two`, and a test copy of
`side-tab`. They are not product rules. Do not write a check file for them.

## Out of scope

The skill does not use the crates that build the harness copies, the repository
automation, or the account system. These parts do not serve a check, a design
playbook, or the agent loop.

The check files and the guidance use only these parts:

`foundation`, `core`, `detect`, `html`, `browser`, `live`, `context`, `hook`,
`comp`, `comp-verbs`, `common`, `wasm`, `cli`, and `browser-bundle`.

## The rule table

The `Group` column names the writing group. The source path is relative to the
repository root. Each row's portable rule, with the embedded code and the
portable algorithm, is `../checks/check-<id>.md`.

| Id | Name | Category | Severity | Group | Principal source files |
|---|---|---|---|---|---|
| `side-tab` | Side-tab accent border | slop | warning | A | `core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`core/src/browser/element_checks.rs`<br>`core/src/checks/css_scan.rs`<br>`core/src/checks/row_stripe.rs` |
| `border-accent-on-rounded` | Border accent on rounded element | slop | warning | A | `core/src/browser/element_checks.rs`<br>`core/src/checks/rules.rs`<br>`detect/src/detect_text.rs`<br>`detect/src/regex_matchers.rs` |
| `overused-font` | Overused font | slop | warning | D | `core/src/browser/page_checks.rs`<br>`core/src/browser/driver.rs`<br>`detect/src/ignores.rs`<br>`detect/src/list_rules.rs`<br>`html/src/page.rs` |
| `flat-type-hierarchy` | Flat type hierarchy | slop | warning | D | `core/src/browser/page_checks.rs`<br>`html/src/engine.rs`<br>`core/src/checks/rules.rs` |
| `gradient-text` | Gradient text | slop | warning | B | `core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`core/src/browser/element_checks.rs`<br>`detect/src/design_system.rs`<br>`core/src/checks/html_patterns.rs` |
| `ai-color-palette` | AI color palette | slop | warning | B | `core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`core/src/browser/element_checks.rs`<br>`core/src/checks/html_patterns.rs`<br>`core/src/checks/rules.rs` |
| `cream-palette` | Cream / beige palette | slop | warning | B | `core/src/browser/page_checks.rs`<br>`html/src/engine.rs`<br>`html/src/page.rs` |
| `nested-cards` | Nested cards | slop | warning | A | `core/src/browser/hidden_mockup.rs`<br>`core/src/browser/page_checks.rs`<br>`core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`detect/src/list_rules.rs` |
| `monotonous-spacing` | Monotonous spacing | slop | warning | F | `core/src/checks/html_patterns.rs`<br>`detect/src/regex_matchers.rs` |
| `bounce-easing` | Bounce or elastic easing | slop | advisory | C | `core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`core/src/browser/element_checks.rs`<br>`detect/src/list_rules.rs`<br>`core/src/checks/html_patterns.rs` |
| `pulsing-dot` | Pulsing status dot | slop | warning | C | `core/src/browser/driver.rs`<br>`core/src/browser/painted.rs`<br>`core/src/checks/css_scan.rs` |
| `blinking-cursor` | Decorative blinking cursor | slop | advisory | C | `core/src/browser/painted.rs`<br>`core/src/browser/element_checks.rs` |
| `shape-assembled-illustration` | Shape-assembled illustration | slop | advisory | A | `core/src/checks/html_patterns.rs` |
| `organic-clip-path` | Organic contour drawn as clip-path | quality | warning | A | `core/src/browser/driver.rs`<br>`core/src/checks/css_scan.rs` |
| `buried-raster` | Raster buried under a wash or opacity | quality | warning | A | `core/src/browser/painted.rs`<br>`core/src/checks/css_scan.rs`<br>`core/src/browser/quality.rs`<br>`html/src/quality.rs` |
| `hard-offset-shadow` | Hard offset shadow | quality | advisory | A | `core/src/browser/painted.rs`<br>`core/src/checks/hard_offset_shadow.rs`<br>`html/src/engine.rs` |
| `dark-glow` | Glowing shadow accents | slop | warning | B | `core/src/browser/driver.rs`<br>`core/src/browser/painted.rs`<br>`core/src/browser/element_checks.rs`<br>`core/src/checks/html_patterns.rs`<br>`core/src/checks/rules.rs` |
| `radial-halo` | Radial-gradient background halo | slop | warning | B | `core/src/browser/driver.rs`<br>`core/src/checks/html_patterns.rs`<br>`detect/src/regex_matchers.rs` |
| `radial-spotlight-glow` | Decorative radial spotlight glow | slop | warning | B | `core/src/browser/element_checks.rs`<br>`core/src/checks/measures.rs`<br>`html/src/engine.rs` |
| `marquee` | Auto-scrolling marquee | slop | warning | C | `core/src/browser/hidden_mockup.rs`<br>`core/src/browser/page_checks.rs`<br>`core/src/browser/painted.rs`<br>`core/src/checks/css_scan.rs`<br>`core/src/browser/driver.rs` |
| `icon-tile-stack` | Icon tile stacked above heading | slop | warning | A | `core/src/browser/element_checks.rs`<br>`core/src/checks/rules.rs`<br>`html/src/engine.rs` |
| `italic-serif-display` | Italic serif display headline | slop | warning | D | `core/src/browser/painted.rs`<br>`core/src/browser/element_checks.rs`<br>`core/src/checks/rules.rs`<br>`html/src/engine.rs` |
| `hero-eyebrow-chip` | Hero eyebrow / pill chip | slop | warning | E | `core/src/checks/rules.rs`<br>`html/src/engine.rs` |
| `kicker-above-heading` | Kicker / eyebrow label above heading | slop | warning | E | `core/src/browser/text_collectors.rs`<br>`core/src/checks/rules.rs`<br>`html/src/engine.rs` |
| `numbered-section-labels` | Tiny numbered section labels | slop | advisory | E | `core/src/checks/text_rules.rs`<br>`html/src/engine.rs` |
| `em-dash-overuse` | Em-dash overuse | slop | advisory | C | `core/src/checks/text_rules.rs`<br>`detect/src/github_annotations.rs`<br>`detect/src/regex_matchers.rs` |
| `marketing-buzzword` | Marketing buzzword | slop | warning | C | `detect/src/regex_matchers.rs` |
| `aphoristic-cadence` | Aphoristic-cadence copy | slop | warning | C | `detect/src/regex_matchers.rs` |
| `oversized-h1` | Oversized hero headline | slop | warning | D | `core/src/checks/measures.rs`<br>`html/src/engine.rs` |
| `extreme-negative-tracking` | Crushed letter spacing | slop | warning | D | `core/src/browser/painted.rs`<br>`core/src/browser/quality.rs`<br>`html/src/quality.rs` |
| `broken-image` | Broken or placeholder image | quality | warning | C | `detect/src/detect_text.rs`<br>`detect/src/regex_matchers.rs`<br>`html/src/adapters.rs`<br>`html/src/engine.rs` |
| `script-error` | Uncaught script error on load | quality | error | C | `detect/src/github_annotations.rs`<br>`browser/src/lib.rs` |
| `content-hidden-at-rest` | Content invisible at rest | quality | error | F | `core/src/checks/measures.rs`<br>`core/src/browser/painted.rs`<br>`browser/src/lib.rs` |
| `edge-flush-cards` | Cards flush against the scroller edge | quality | warning | F | `core/src/browser/page_checks.rs` |
| `text-occlusion` | Text occluded by an overlapping element | quality | warning | F | `core/src/browser/page_checks.rs` |
| `first-viewport-column-overflow` | One column stretches the first viewport | quality | warning | F | `core/src/browser/page_checks.rs` |
| `gray-on-color` | Gray text on colored background | quality | warning | B | `core/src/browser/painted.rs`<br>`core/src/browser/element_checks.rs`<br>`core/src/checks/rules.rs`<br>`detect/src/regex_matchers.rs` |
| `low-contrast` | Low contrast text | quality | warning | B | `core/src/browser/hidden_mockup.rs`<br>`core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`core/src/browser/element_checks.rs`<br>`core/src/browser/visual.rs` |
| `line-length` | Line length too long | quality | warning | E | `core/src/browser/painted.rs`<br>`core/src/browser/quality.rs` |
| `cramped-padding` | Cramped padding | quality | warning | F | `core/src/browser/hidden_mockup.rs`<br>`core/src/browser/painted.rs`<br>`core/src/browser/quality.rs`<br>`html/src/quality.rs` |
| `body-text-viewport-edge` | Body text touching viewport edge | quality | warning | F | `core/src/browser/painted.rs`<br>`core/src/browser/quality.rs` |
| `tight-leading` | Tight line height | quality | warning | E | `core/src/browser/painted.rs`<br>`core/src/browser/quality.rs`<br>`browser/src/lib.rs`<br>`html/src/quality.rs` |
| `skipped-heading` | Skipped heading level | quality | warning | E | `core/src/browser/quality.rs`<br>`html/src/engine.rs`<br>`html/src/quality.rs` |
| `heading-rhythm` | Heading crowded against the previous block | quality | warning | E | `core/src/browser/page_checks.rs` |
| `justified-text` | Justified text | quality | warning | E | `core/src/browser/painted.rs`<br>`core/src/browser/quality.rs`<br>`html/src/quality.rs` |
| `straggler` | Straggler | quality | advisory | E | `core/src/browser/painted.rs`<br>`core/src/browser/line_breaks.rs` |
| `unbalanced-heading` | Unbalanced heading | quality | advisory | E | `core/src/browser/painted.rs`<br>`core/src/browser/line_breaks.rs` |
| `tiny-text` | Tiny body text | quality | warning | D | `core/src/browser/hidden_mockup.rs`<br>`core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`detect/src/cli.rs`<br>`core/src/browser/quality.rs` |
| `undersized-ui-text` | Undersized functional text | quality | warning | D | `core/src/browser/hidden_mockup.rs`<br>`core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`core/src/browser/quality.rs`<br>`html/src/quality.rs` |
| `all-caps-body` | All-caps body text | quality | warning | D | `core/src/browser/painted.rs`<br>`core/src/browser/quality.rs`<br>`html/src/quality.rs` |
| `wide-tracking` | Wide letter spacing on body text | quality | warning | D | `core/src/browser/painted.rs`<br>`core/src/browser/quality.rs`<br>`html/src/quality.rs` |
| `text-overflow` | Content overflowing its container | quality | warning | D | `core/src/browser/painted.rs`<br>`core/src/browser/element_checks.rs` |
| `repeated-container-text` | Same text repeated inside one container | quality | warning | E | `core/src/browser/text_collectors.rs`<br>`html/src/engine.rs`<br>`html/src/page.rs` |
| `clipped-overflow-container` | Positioned child clipped by overflow container | quality | advisory | A | `core/src/browser/hidden_mockup.rs`<br>`core/src/browser/element_checks.rs`<br>`html/src/adapters.rs`<br>`html/src/engine.rs` |
| `design-system-font` | Font outside DESIGN.md | quality | warning | F | `core/src/browser/driver.rs`<br>`detect/src/design_system.rs`<br>`html/src/static_engine.rs`<br>`detect/src/config.rs` |
| `design-system-color` | Color outside DESIGN.md | quality | advisory | F | `core/src/browser/driver.rs`<br>`detect/src/design_system.rs`<br>`detect/src/config.rs`<br>`html/src/static_engine.rs` |
| `design-system-radius` | Radius outside DESIGN.md | quality | advisory | F | `core/src/browser/driver.rs`<br>`detect/src/design_system.rs`<br>`detect/src/config.rs`<br>`html/src/static_engine.rs` |
| `design-system-font-size` | Font size outside DESIGN.md | quality | advisory | F | `core/src/browser/driver.rs`<br>`detect/src/design_system.rs`<br>`detect/src/config.rs` |
| `gpt-thin-border-wide-shadow` | Hairline border with wide shadow | slop | advisory | A | `core/src/browser/element_checks.rs`<br>`core/src/checks/measures.rs`<br>`html/src/engine.rs` |
| `repeating-stripes-gradient` | Repeating-gradient stripes | slop | advisory | B | `core/src/browser/painted.rs`<br>`core/src/browser/driver.rs`<br>`core/src/checks/html_patterns.rs` |
| `codex-grid-background` | Decorative grid-line background | slop | advisory | B | `core/src/browser/driver.rs`<br>`detect/src/detect_text.rs`<br>`core/src/checks/html_patterns.rs` |
| `theater-slop-phrase` | Theater framing copy | slop | advisory | C | `core/src/checks/html_patterns.rs` |

## Writing groups

| Group | Check ids | Count |
|---|---|---|
| A | `side-tab`, `border-accent-on-rounded`, `nested-cards`, `icon-tile-stack`, `gpt-thin-border-wide-shadow`, `hard-offset-shadow`, `shape-assembled-illustration`, `organic-clip-path`, `buried-raster`, `clipped-overflow-container` | 10 |
| B | `gradient-text`, `ai-color-palette`, `cream-palette`, `gray-on-color`, `low-contrast`, `dark-glow`, `radial-halo`, `radial-spotlight-glow`, `repeating-stripes-gradient`, `codex-grid-background` | 10 |
| C | `bounce-easing`, `pulsing-dot`, `blinking-cursor`, `marquee`, `em-dash-overuse`, `marketing-buzzword`, `aphoristic-cadence`, `theater-slop-phrase`, `broken-image`, `script-error` | 10 |
| D | `overused-font`, `flat-type-hierarchy`, `italic-serif-display`, `oversized-h1`, `extreme-negative-tracking`, `tiny-text`, `undersized-ui-text`, `all-caps-body`, `wide-tracking`, `text-overflow` | 10 |
| E | `hero-eyebrow-chip`, `kicker-above-heading`, `numbered-section-labels`, `line-length`, `tight-leading`, `skipped-heading`, `heading-rhythm`, `justified-text`, `straggler`, `unbalanced-heading`, `repeated-container-text` | 11 |
| F | `monotonous-spacing`, `content-hidden-at-rest`, `edge-flush-cards`, `text-occlusion`, `first-viewport-column-overflow`, `cramped-padding`, `body-text-viewport-edge`, `design-system-font`, `design-system-color`, `design-system-radius`, `design-system-font-size` | 11 |

## Source packets

Each rule has a packet in `/tmp/letsdesign-src/<id>.txt`. A packet holds:

1. The registry entry.
2. Every matching line in `crates/core`, `crates/detect`, `crates/html`,
   `crates/browser`, `crates/live`, and `browser-bundle`.
3. The fixture names that start with the rule id.
4. The golden file names that contain the rule id.

The packet is a map, not the grandfather. Read the function around a match.

## Engines

A rule can run on one or more engines. The same threshold can appear in more
than one engine. When the engines differ, the check file must say so.

| Engine | Entry | Language |
|---|---|---|
| Text regex | `crates/detect/src/regex_matchers.rs` | Rust, compiled from the JavaScript rules |
| Static HTML | `crates/html/src/engine.rs`, `crates/html/src/page.rs` | Rust with `html5ever` |
| Browser native | `crates/core/src/browser/` | Rust over a DOM snapshot |
| Live page | `browser-bundle/10-probe.js`, `browser-bundle/15-snapshot.js`, `browser-bundle/50-scan.js` | JavaScript |

The source says the Rust and JavaScript implementations must stay faithful.
`JS-PARITY` marks a known difference.

## Review gates

Before a check file is done, it must pass these gates:

1. **Grandfather:** every name and number matches the source.
2. **Fresh reader:** a reader with no source can run the check from the file.
3. **Surface honesty:** a surface that cannot prove the check says so.
4. **Attribution:** the Apache-2.0 notice and the source path are present.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
