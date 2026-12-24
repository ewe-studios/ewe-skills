# Example

This is one small system from the record to the code. It is illustrative. It
is not a preset. The values come from a fictional operations console called
Harbor Ledger.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `crates/detect/src/design_system.rs`.

## 1. The record

```markdown
---
name: Harbor Ledger
description: A calm operations console for small port teams.
colors:
  ink: "#14212b"
  ink-muted: "#4b5a63"
  paper: "#eef1f2"
  surface: "#ffffff"
  signal: "#b8422e"
  signal-deep: "#8f3121"
typography:
  display:
    fontFamily: "Newsreader, Georgia, serif"
    fontSize: "3.5rem"
    fontWeight: 400
    lineHeight: 1
    letterSpacing: "-0.02em"
  body:
    fontFamily: "Public Sans, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Public Sans, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "0.08em"
rounded:
  sm: "4px"
  md: "10px"
spacing:
  sm: "8px"
  md: "16px"
  lg: "32px"
components:
  button-primary:
    backgroundColor: "{colors.signal}"
    textColor: "{colors.paper}"
    rounded: "{rounded.sm}"
    padding: "12px 20px"
  button-primary-hover:
    backgroundColor: "{colors.signal-deep}"
    textColor: "{colors.paper}"
    rounded: "{rounded.sm}"
    padding: "12px 20px"
---

# Design System: Harbor Ledger

## Overview

**Creative North Star: "The Harbor Ledger"**

The console reads like a well-kept paper log: quiet surfaces, one signal
color, and numbers that line up. The system is dense but never crowded.

**Key Characteristics:**
- One signal color, used for action and alert only.
- Cool paper, not warm cream.
- Flat at rest; depth comes from tonal layers.

## Colors

The palette is a cool ink-and-paper pair with one rust signal.

### Primary
- **Signal Rust** (`#b8422e`): The primary action and the alert mark. It
  covers less than 10 percent of a screen.

### Neutral
- **Ink** (`#14212b`): Body text and headings.
- **Ink Muted** (`#4b5a63`): Secondary text and metadata.
- **Paper** (`#eef1f2`): The page surface.
- **Surface** (`#ffffff`): Raised rows and cards.

**The One Voice Rule.** The signal color appears once per action group. Two
signal elements side by side are a defect.

## Typography

**Display Font:** Newsreader (with Georgia, serif)
**Body Font:** Public Sans (with system-ui, sans-serif)

**Character:** A newspaper masthead over a clean operations sheet.

### Hierarchy
- **Display** (400, 3.5rem, 1): The page title only.
- **Body** (400, 1rem, 1.5): All reading text.
- **Label** (600, 0.75rem, 0.08em): Table headers and field labels.

## Shapes

Corners are gently cut: 4px on controls, 10px on panels. No pill shapes.

## Do's and Don'ts

### Do:
- **Do** use the signal color for one action per group.
- **Do** use a 4px radius on every control.

### Don't:
- **Don't** add a second accent.
- **Don't** use a shadow on a resting surface.
```

## 2. The sidecar

```json
{
  "schemaVersion": 2,
  "generatedAt": "2026-12-06T10:00:00Z",
  "title": "Design System: Harbor Ledger",
  "extensions": {
    "colorMeta": {
      "signal": {
        "role": "primary",
        "displayName": "Signal Rust",
        "canonical": "oklch(50% 0.14 35)",
        "tonalRamp": ["#2b0d08", "#4a1710", "#6b2217", "#8f3121", "#b8422e", "#d06a58", "#e5a092", "#f3d2cb"]
      }
    },
    "typographyMeta": {
      "display": { "displayName": "Display", "purpose": "The page title only." }
    },
    "shadows": [],
    "motion": [
      { "name": "ease-standard", "value": "cubic-bezier(0.4, 0, 0.2, 1)", "purpose": "State transition." }
    ],
    "breakpoints": [{ "name": "md", "value": "768px" }]
  },
  "components": [
    {
      "name": "Primary Button",
      "kind": "button",
      "refersTo": "button-primary",
      "description": "The main action in a group.",
      "html": "<button class=\"ds-btn-primary\">DISPATCH</button>",
      "css": ".ds-btn-primary { background: var(--color-signal); color: var(--color-paper); padding: 12px 20px; border: 0; border-radius: var(--radius-sm); font: 600 0.75rem/1.2 'Public Sans', system-ui, sans-serif; letter-spacing: 0.08em; text-transform: uppercase; } .ds-btn-primary:hover { background: var(--color-signal-deep); } .ds-btn-primary:focus-visible { outline: 2px solid var(--color-ink); outline-offset: 2px; }"
    }
  ],
  "narrative": {
    "northStar": "The Harbor Ledger",
    "overview": "The console reads like a well-kept paper log.",
    "keyCharacteristics": ["One signal color", "Cool paper", "Flat at rest"],
    "rules": [
      { "name": "The One Voice Rule", "body": "The signal color appears once per action group.", "section": "colors" }
    ],
    "dos": ["Do use the signal color for one action per group."],
    "donts": ["Don't add a second accent."]
  }
}
```

## 3. The derived tokens

```css
/* Generated from DESIGN.md. Do not edit. */
:root {
  --color-ink: #14212b;
  --color-ink-muted: #4b5a63;
  --color-paper: #eef1f2;
  --color-surface: #ffffff;
  --color-signal: #b8422e;
  --color-signal-deep: #8f3121;
  --font-display: "Newsreader", Georgia, serif;
  --font-body: "Public Sans", system-ui, sans-serif;
  --radius-sm: 4px;
  --radius-md: 10px;
  --space-sm: 8px;
  --space-md: 16px;
  --space-lg: 32px;
}
```

## 4. A finding and the fix

The code uses a brighter hover color:

```css
.button:hover { background: #d94a3a; }
```

The `design-system-color` check returns an advisory finding:

```json
{
  "check": "design-system-color",
  "surface": "browser",
  "target": "src/Button.css",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "design-system-color",
      "severity": "advisory",
      "message": "The hover color #d94a3a is not a declared color.",
      "selector": ".button:hover",
      "file": "src/Button.css",
      "line": 12,
      "snippet": "background: #d94a3a;",
      "values": {
        "declared": ["#b8422e", "#8f3121"],
        "found": "#d94a3a"
      },
      "advisory": true
    }
  ],
  "inputs": { "designSystem": "DESIGN.md" },
  "evidence": {},
  "notes": []
}
```

The correct fix is to use the declared deep signal:

```css
.button:hover { background: var(--color-signal-deep); }
```

If the team truly wants a lighter hover, the new color is a missing token. Add
it to `DESIGN.md` after approval, regenerate the sidecar and `tokens.css`, and
run the check again.

## 5. The flow

```mermaid
flowchart LR
    C[Code value] --> K[Check]
    D[DESIGN.md] --> K
    K -->|inside| P[Pass]
    K -->|outside| Q{Code defect or missing token?}
    Q -->|defect| F[Fix code]
    Q -->|missing| A[Add token after approval]
    A --> G[Regenerate]
    F --> K
    G --> K
```

## Embedded source

The code that makes the section 4 finding real. The path and the line range
name the source. The four checks and their tolerances are in
`validation.md`; this embeds the color check the example demonstrates.

```rust
// crates/detect/src/design_system.rs:648-651 — colors_close
fn colors_close(a: &Rgba, b: &Rgba) -> bool {
    js::math_max3((a.r - b.r).abs(), (a.g - b.g).abs(), (a.b - b.b).abs())
        <= COLOR_CHANNEL_TOLERANCE
}

// crates/detect/src/design_system.rs:699-711 — parse_design_color
pub fn parse_design_color(value: &str) -> Option<Rgba> {
    let text = js::trim(value);
    if let Some(parsed) = parse_any_color(Some(text)) {
        return Some(parsed);
    }
    let m = HSL_FALLBACK_RE.captures(text)?;
    Some(hsl_to_rgb(
        parse_float(&m[1]),
        parse_float(&m[2]) / 100.0,
        parse_float(&m[3]) / 100.0,
        m.get(4).map(|a| parse_float(a.as_str())).unwrap_or(1.0),
    ))
}

// crates/detect/src/design_system.rs:1556-1581 — is_allowed_color_raw
pub fn is_allowed_color_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| d.has_colors) else {
        return true;
    };
    let text = js::to_lower_case(js::trim(raw));
    if text.is_empty()
        || text == "transparent"
        || text == "currentcolor"
        || text == "inherit"
        || text == "initial"
    {
        return true;
    }
    if text.contains("var(") {
        return true;
    }
    let Some(parsed) = parse_design_color(&text) else {
        return true;
    };
    if parsed.alpha_or_one() <= 0.05 {
        return true;
    }
    ds.allowed_color_keys
        .iter()
        .any(|(_, entry)| colors_close(&parsed, &entry.color))
}
```

### Portable algorithm for the color check

1. Load the frontmatter `colors` and the sidecar `colorMeta` into the allowed
   color set. For the Harbor Ledger example that set is `#14212b`, `#4b5a63`,
   `#eef1f2`, `#ffffff`, `#b8422e`, `#8f3121`, plus the signal tonal ramp.
2. Normalize the found value to lowercase and trim. An empty value,
   `transparent`, `currentcolor`, `inherit`, `initial`, a `var(...)` value, or
   a value the parser cannot read always passes.
3. Parse the value to red, green, and blue. The hover color `#d94a3a` parses
   to `(217, 74, 58)`.
4. Pass only when an allowed color differs by at most 6.0 in every channel.
   No allowed color is within 6.0 of `(217, 74, 58)`, so the check reports an
   advisory finding. The fix is the declared deep signal, not a new hex.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `crates/detect/src/design_system.rs`.
