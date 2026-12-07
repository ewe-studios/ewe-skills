---
id: flat-type-hierarchy
name: Flat type hierarchy
category: slop
severity: warning
engines: [static-html, browser]
surfaces: [browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/rules.rs, crates/core/src/browser/page_checks.rs
  adapters: crates/html/src/engine.rs
  fixtures: tests/fixtures/antipatterns/flat-type-hierarchy.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: flat-type-hierarchy

## 1. The law

The size ladder of the page has no adjacent step of at least 1.25 times.
The category is `slop`. The severity is `warning`.

A flat ladder leaves no strong step between the heading and the body, so the
reader cannot see what is a title and what is copy. This check has no regex
engine. It needs rendered role and size evidence.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `tagName` | string | The element tag. It decides the role. |
| `fontSize` | number, px | The computed font size of the element. |
| `fontWeight` | number | The computed weight. It can mark an advisory. |
| `ownText` | string | The element's own text, to drop one-character chips. |

The static engine reads these from the author cascade. The browser engine
reads them from the computed style.

## 3. Extraction

### 3.1 Live server

The regex engine does not run this check. A server read must hand the
HyperText Transfer Protocol (HTTP) bytes and linked Cascading Style Sheets
(CSS) to the static engine, which needs the full parsed page and cascade.

### 3.2 Live browser

Query the selector `h1,h2,h3,h4,h5,h6,p,li,td,th,dd,blockquote,figcaption`
in the Document Object Model (DOM).
For each element, skip it when it has no text, when it is not rendered, or
when its computed `fontSize` is below 8px or at or above 200px. The role is
the tag for `h1` to `h6`, and `body` for everything else. Drop a body element
whose own text is one or two characters, because that is a chip, not body
copy. Skip the overlay chrome with
`.impeccable-overlay, .impeccable-label, .impeccable-banner,
.impeccable-tooltip, [id^="impeccable-live-"]`.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Read the resolved `font-size` per
element. The static engine has no layout, so it cannot evaluate media queries
or count rendered lines.

### 3.4 Mobile, Kotlin, or Swift file

The law has a native analogue. Compare the declared sizes of the type scale.
SwiftUI uses `Font.system(size:)`. UIKit uses `UIFont.systemFont(ofSize:)`.
Jetpack Compose uses `MaterialTheme.typography` and `TextStyle.fontSize`.
Android Views use `TextView.setTextSize`. The 1.25 ratio carries over. The
unit is not px: it is pt or sp, and sp scales with the user font size. A
declared value is not a rendered size. See
`../guidance/mobile-extraction.md`.

## 4. Evaluation

Constants, from `crates/core/src/checks/rules.rs`:

| Constant | Value | Meaning |
|---|---|---|
| `TYPE_HIERARCHY_MIN_STEP_RATIO` | `1.25` | The smallest allowed adjacent size step. |
| `TYPE_HIERARCHY_MIN_ROLES` | `3` | The fewest roles for a ladder. |
| `TYPE_ROLE_NEAR_TIE` | `0.25` | Share below the top count a larger second size must reach to drop a heading role. |
| `TYPE_HIERARCHY_WEIGHT_STEP` | `200.0` | Weight gap that separates roles. |
| `TYPE_HIERARCHY_WEIGHT_SHARE` | `0.8` | Share of headings that must be that heavy. |

### Portable algorithm

The algorithm:

1. Group samples by role. For each role, pick its dominant size. Sort the
   role's sizes by count descending, then size ascending. For `h1`, an exact
   tie for the top count keeps the largest of the tied sizes. For another
   heading role, the role drops out when the top two counts tie exactly, or
   when they near-tie: the second count is at least
   `1 - TYPE_ROLE_NEAR_TIE` = 0.75 of the top count AND the second size is at
   least `TYPE_HIERARCHY_MIN_STEP_RATIO` = 1.25 times the top size (a full
   step apart). Two sizes under a full step apart keep the most frequent
   size even in a near tie, because the ladder is flat at either size. The
   `body` keeps its most frequent size; it is not subject to the near-tie
   drop.
2. If fewer than 3 roles settle, pass.
3. If the `h1` size is smaller than the body size, pass: the `h1` is a label,
   not a title.
4. Sort the settled sizes. The largest adjacent step is the largest ratio
   `sizes[i] / sizes[i - 1]`.
5. If the largest step is at least `1.25`, pass.
6. If dropped heading levels hold most of the page headings, and any dropped
   size would make a `1.25` step, pass: the ladder missed the headings a
   reader sees.
7. Otherwise fail. If at least 80 percent of the heading elements are at
   least 200 heavier than the most common body weight, the finding is
   `advisory`, because weight, not size, separates the roles.

The finding message names each role size and the largest step. Example from
the fixture: `Role sizes: body 16px, h2 16px, h1 18px (largest adjacent step
1.13:1; target 1.25:1)`.

## 5. Result JSON

```json
{
  "check": "flat-type-hierarchy",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "flat-type-hierarchy",
      "severity": "warning",
      "message": "The type ladder is flat. The largest adjacent step is 1.13 times, under the 1.25 target.",
      "selector": null,
      "file": null,
      "line": 0,
      "snippet": "Role sizes: body 16px, h2 16px, h1 18px (largest adjacent step 1.13:1; target 1.25:1)",
      "values": { "largestStep": 1.13, "target": 1.25, "roles": { "body": 16, "h2": 16, "h1": 18 } },
      "advisory": false
    }
  ],
  "inputs": { "roles": { "body": 16, "h2": 16, "h1": 18 } },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: the ladder compresses every role into one narrow band -->
<article>
  <h1 style="font-size: 18px">Compressed title</h1>
  <h2 style="font-size: 16px">Section</h2>
  <p style="font-size: 14px">Body copy sits too close to the headings.</p>
</article>
```

```html
<!-- should pass: each role is a clear step above the next -->
<article>
  <h1 style="font-size: 48px">Title</h1>
  <h2 style="font-size: 30px">Section</h2>
  <p style="font-size: 16px">Body copy sits on a clearly separated scale.</p>
</article>
```

Fixture `tests/fixtures/antipatterns/flat-type-hierarchy.html` produces one
finding, the `body 16px, h2 16px, h1 18px` ladder above. The companion
fixtures cover dropped roles, dropped flat ladders, the h1 label, the h1 tie,
the near tie, and the weight-separated advisory.

Verified against: fixture `tests/fixtures/antipatterns/flat-type-hierarchy.html`; golden `tests/oracle/golden/detect-fixture-json-flat-type-hierarchy-html.json` (one finding: body 16px, h2 16px, h1 18px).

## 7. Source fidelity

The Rust logic is `check_flat_type_hierarchy_samples` in
`crates/core/src/checks/rules.rs`. The browser adapter is
`flat_type_samples_from_dom` and `check_typography` in
`crates/core/src/browser/page_checks.rs`. The static adapter is
`check_flat_type_hierarchy_from_doc` in `crates/html/src/page.rs`. The
JavaScript paths are `checks.mjs#checkFlatTypeHierarchySamples` and
`detect-html.mjs`.

The Rust and the JavaScript must stay faithful on the ratio, the role count,
and the order. There is no `JS-PARITY` note for the threshold.

The code is embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, a local script reads the computed `font-size` per selector
with `playwright` or `puppeteer`, groups by role, and computes the largest
adjacent step. It cannot settle a role with many sizes, so it over-reports
pages that mix sizes inside one role.

A runnable browser probe that applies the portable algorithm:

```javascript
// flat-type-hierarchy-probe.mjs — run: node flat-type-hierarchy-probe.mjs <url>
// Needs playwright: npm i playwright.
import { chromium } from "playwright";

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const result = await page.evaluate(() => {
  const selector = "h1,h2,h3,h4,h5,h6,p,li,td,th,dd,blockquote,figcaption";
  const roleOf = (tag) => (/^h[1-6]$/.test(tag) ? tag : "body");
  const byRole = new Map();
  for (const el of document.querySelectorAll(selector)) {
    const size = parseFloat(getComputedStyle(el).fontSize);
    if (!isFinite(size) || size < 8 || size >= 200) continue;
    const role = roleOf(el.tagName.toLowerCase());
    if (!byRole.has(role)) byRole.set(role, []);
    byRole.get(role).push(Math.round(size * 10) / 10);
  }
  const roles = [];
  for (const [role, sizes] of byRole) {
    const counts = new Map();
    for (const s of sizes) counts.set(s, (counts.get(s) || 0) + 1);
    const ranked = [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]);
    if (ranked.length > 1 && ranked[0][1] === ranked[1][1]) {
      if (role === "h1") {
        roles.push([role, Math.max(...ranked.filter((r) => r[1] === ranked[0][1]).map((r) => r[0]))]);
      }
      continue; // another role with no dominant size drops out
    }
    roles.push([role, ranked[0][0]]);
  }
  const MIN_ROLES = 3;
  const MIN_STEP = 1.25;
  if (roles.length < MIN_ROLES) return { status: "pass", note: "fewer than 3 roles" };
  const h1 = roles.find((r) => r[0] === "h1");
  const body = roles.find((r) => r[0] === "body");
  if (h1 && body && h1[1] < body[1]) return { status: "pass", note: "h1 smaller than body" };
  const ladder = roles.map((r) => r[1]).sort((a, b) => a - b);
  let largestStep = 1;
  for (let i = 1; i < ladder.length; i++) largestStep = Math.max(largestStep, ladder[i] / ladder[i - 1]);
  if (largestStep >= MIN_STEP) return { status: "pass", largestStep };
  return {
    status: "fail",
    largestStep,
    roles: Object.fromEntries(roles),
    detail: `Role sizes: ${roles.map((r) => `${r[0]} ${r[1]}px`).join(", ")} (largest adjacent step ${largestStep.toFixed(2)}:1; target ${MIN_STEP}:1)`,
  };
});
console.log(JSON.stringify({ check: "flat-type-hierarchy", ...result }, null, 2));
await browser.close();
```

The probe drops the dropped-heading override and the weight advisory, so it
can over-report a page whose headings sit at many sizes inside one role.

## 9. Limits

A page that separates the roles by weight reports as `advisory`, not a
failure. A dense commerce page that runs a tight size ramp on purpose reports
as `advisory` for the same reason. The static engine cannot count rendered
lines and cannot evaluate media queries. A heading level used at many sizes
drops out, which can hide a flat ladder.

```mermaid
flowchart LR
  A[DOM or parsed file] --> B[fontSize per role]
  B --> C[dominant size per role]
  C --> D[largest adjacent step vs 1.25]
  D --> E[pass, fail, or advisory]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

### Constants

```rust
// crates/core/src/checks/rules.rs:2347-2368
/// JS: checks.mjs#TYPE_HIERARCHY_SELECTOR
pub const TYPE_HIERARCHY_SELECTOR: &str = "h1,h2,h3,h4,h5,h6,p,li,td,th,dd,blockquote,figcaption";
/// JS: checks.mjs#TYPE_HIERARCHY_MIN_ROLES
pub const TYPE_HIERARCHY_MIN_ROLES: usize = 3;
/// JS: checks.mjs#TYPE_HIERARCHY_MIN_STEP_RATIO
pub const TYPE_HIERARCHY_MIN_STEP_RATIO: f64 = 1.25;

/// One `{ role, size }` entry the JS pushes into `samples`, plus the
/// element's computed font weight (`parse_font_weight`; NaN when it does
/// not read as a weight).
#[derive(Debug, Clone, PartialEq)]
pub struct TypeSample {
    pub role: String,
    pub size: f64,
    pub weight: f64,
}

pub const TYPE_HIERARCHY_WEIGHT_STEP: f64 = 200.0;
pub const TYPE_HIERARCHY_WEIGHT_SHARE: f64 = 0.8;
```

### Dominant role size

```rust
// crates/core/src/checks/rules.rs:2454-2510
/// JS: checks.mjs#dominantTypeRoleSize
fn dominant_type_role_size(role: &str, samples: &[f64]) -> Option<f64> {
    // `new Map()` keeps insertion order; the JS sorts by count desc then size asc.
    let mut counts: Vec<(f64, f64)> = Vec::new();
    for size in samples {
        match counts
            .iter_mut()
            .find(|(k, _)| crate::js_ext_b::same_value_zero(*k, *size))
        {
            Some(slot) => slot.1 += 1.0,
            None => counts.push((*size, 1.0)),
        }
    }
    let mut ranked = counts;
    ranked.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then(a.0.partial_cmp(&b.0).unwrap_or(std::cmp::Ordering::Equal))
    });
    // An h1 whose top two sizes tie keeps the largest; every other role with
    // an exact tie has no settled size.
    if ranked.len() > 1 && ranked[0].1 == ranked[1].1 {
        if role != "h1" {
            return None;
        }
        let top = ranked[0].1;
        return ranked
            .iter()
            .take_while(|(_, count)| *count == top)
            .map(|(size, _)| *size)
            .reduce(math_max);
    }
    // A near tie with the larger size second settles nothing either for a
    // heading level under the h1. The h1 and the body keep their most
    // frequent size. Two sizes under a full step apart are flat at either
    // size, and the most frequent stands.
    if role != "h1"
        && role != "body"
        && ranked.len() > 1
        && ranked[1].1 >= ranked[0].1 * (1.0 - TYPE_ROLE_NEAR_TIE)
        && ranked[1].0 >= ranked[0].0 * TYPE_HIERARCHY_MIN_STEP_RATIO
    {
        return None;
    }
    ranked.first().map(|(size, _)| *size)
}

/// How close in count, as a share of the most frequent size, a larger
/// second size has to come before a heading role has no settled size.
const TYPE_ROLE_NEAR_TIE: f64 = 0.25;
```

### Core law

```rust
// crates/core/src/checks/rules.rs:2513-2623
/// JS: checks.mjs#checkFlatTypeHierarchySamples
pub fn check_flat_type_hierarchy_samples(samples: &[TypeSample]) -> Vec<RuleHit> {
    // `new Map()` keyed by role, in first-seen order.
    let mut by_role: Vec<(String, Vec<f64>)> = Vec::new();
    for sample in samples {
        let size = math_round(sample.size * 10.0) / 10.0;
        if sample.role.is_empty() || !size.is_finite() || size < 8.0 || size >= 200.0 {
            continue;
        }
        match by_role.iter_mut().find(|(r, _)| *r == sample.role) {
            Some(slot) => slot.1.push(size),
            None => by_role.push((sample.role.clone(), vec![size])),
        }
    }

    let (mut settled_headings, mut dropped_headings) = (0usize, 0usize);
    let mut dropped_sizes: Vec<f64> = Vec::new();
    let mut roles: Vec<(String, f64)> = Vec::new();
    for (role, sizes) in by_role {
        let heading = role != "body";
        match dominant_type_role_size(&role, &sizes) {
            Some(size) => {
                if heading {
                    settled_headings += sizes.len();
                }
                roles.push((role, size));
            }
            None if heading => {
                dropped_headings += sizes.len();
                dropped_sizes.extend(sizes);
            }
            None => {}
        }
    }

    if roles.len() < TYPE_HIERARCHY_MIN_ROLES {
        return Vec::new();
    }

    let size_of = |name: &str| roles.iter().find(|(r, _)| r == name).map(|(_, size)| *size);
    if let (Some(h1), Some(body)) = (size_of("h1"), size_of("body")) {
        if h1 < body {
            return Vec::new();
        }
    }

    roles.sort_by(|a, b| {
        a.1.partial_cmp(&b.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then_with(|| a.0.cmp(&b.0))
    });
    let largest_step_of = |sizes: &[f64]| -> f64 {
        let mut step = 1.0f64;
        for i in 1..sizes.len() {
            step = math_max(step, sizes[i] / sizes[i - 1]);
        }
        step
    };
    let ladder: Vec<f64> = roles.iter().map(|(_, size)| *size).collect();
    let largest_step = largest_step_of(&ladder);
    if largest_step >= TYPE_HIERARCHY_MIN_STEP_RATIO {
        return Vec::new();
    }

    if dropped_headings > settled_headings
        && dropped_sizes.iter().any(|&extra| {
            let mut with = ladder.clone();
            with.push(extra);
            with.sort_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal));
            largest_step_of(&with) >= TYPE_HIERARCHY_MIN_STEP_RATIO
        })
    {
        return Vec::new();
    }

    let role_sizes: Vec<String> = roles
        .iter()
        .map(|(role, size)| format!("{} {}px", role, number_to_string(*size)))
        .collect();
    let weight_note = if type_roles_separated_by_weight(samples) {
        "; weight separates headings from body text"
    } else {
        ""
    };
    vec![RuleHit::new(
        "flat-type-hierarchy",
        format!(
            "Role sizes: {} (largest adjacent step {}:1; target {}:1{weight_note})",
            role_sizes.join(", "),
            to_fixed(largest_step, 2),
            number_to_string(TYPE_HIERARCHY_MIN_STEP_RATIO)
        ),
    )]
}
```

`dominant_type_role_size` (`rules.rs:2455-2506`) picks each role's most
frequent size; an `h1` tie keeps the largest size, and another heading level
with no settled size (an exact tie or a near tie a full step apart) returns
`None` so the role drops out. `type_roles_separated_by_weight`
(`rules.rs:2399-2431`) reports the advisory when at least 80 percent of the
headings are 200 or more heavier than the most common body weight.

### Static and browser adapters

The static adapter `check_flat_type_hierarchy_from_doc`
(`crates/html/src/page.rs:109-112`) and the browser path in
`check_typography` (`crates/core/src/browser/page_checks.rs:341-347`) both
collect `TypeSample`s and call `check_flat_type_hierarchy_samples`, then set
the severity from `flat_type_hierarchy_severity` (`rules.rs:2435-2441`), which
returns `advisory` when weight separates the roles. `html/src/engine.rs:327-338`
applies that severity on the static page.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/rules.rs`,
`crates/core/src/browser/page_checks.rs`, `crates/html/src/page.rs`,
`crates/html/src/engine.rs`.
