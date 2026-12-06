> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Typeset

Typeset improves typography inside the established visual world. Typography
carries information, hierarchy, and voice. It does not replace the identity
unless the user asked to.

## Use it when

- The task is to fix, tune, or complete the type system of an existing surface.
- The confirmed families and roles can be preserved and improved.

## Do not use it when

- Replacing the typography would create a new identity. Route that through
  [new-work.md](new-work.md) and update `DESIGN.md`.
- The surface is native. Follow [ios.md](ios.md) or [android.md](android.md),
  including platform scaling and accessibility behavior.

## What type means by mode

- **Persuade and Experience:** display type may carry the voice. Use decisive
  contrast and a responsive scale when the composition benefits.
- **Operate and Read:** stability, scanability, and measure come first. A single
  well-tuned family and a fixed role scale are often right.

## Procedure

### 1. Run two isolated assessments

When a sub-agent is available and permitted, run the two assessments
independently. Otherwise run them yourself in this order. Do not let the
mechanical findings anchor the design assessment.

**Typographic assessment.** Inspect representative pages and styles. Answer
every question with a file, a selector, or a computed value:

- **Authority and fit:** which faces, weights, and roles are established? Do
  they fit the product and the selected world, or are they unexamined
  defaults? Is every family necessary?
- **Hierarchy:** can heading, body, label, metadata, and data roles be told
  apart at a glance? Are adjacent sizes or weights too close to carry
  different jobs?
- **Scale and consistency:** is there a deliberate role scale, or a collection
  of arbitrary values? Do repeated roles stay identical across screens and
  states?
- **Reading:** does body copy stay within a comfortable 45 to 75 character
  measure? Are line height, paragraph rhythm, contrast, and tracking tuned to
  the actual face, width, language, and surface?
- **Stress:** what happens with long headings, localization expansion, zoom,
  narrow containers, missing weights, and font fallback?
- **Delivery:** are only used assets loaded? Do fallback metrics, loading
  strategy, and variable-font settings avoid invisible text and disruptive
  reflow?

**Mechanical scan.** Run:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The type scan is the check set in the Evidence section. Judge the type
findings from that set.

Also inspect dynamic or arbitrary font values the detector cannot interpret.
Synthesize both assessments before editing, and note what each caught alone. A
clean scan is a floor, not proof of good typography.

### 2. Set the system

Before editing, state:

- the roles the interface needs;
- the intended contrast between those roles;
- the reading measure and density;
- which existing faces and weights are authoritative;
- any performance, localization, or accessibility constraints.

Use the fewest roles and families that make the hierarchy unmistakable. Combine
size, weight, space, and tone deliberately instead of asking size alone to do
all the work. Role names and tokens should describe purpose, not values.

### 3. Apply

- Keep body copy comfortably readable and zoomable. Use 1rem (16 pixels) as the
  ordinary web body floor unless a dense role, a platform convention, or a user
  setting justifies otherwise.
- Keep prose in the 45 to 75 character range. Tune line height inversely with
  measure: wider lines generally need more leading.
- Compensate light text on dark surfaces on all three perceptual axes: slightly
  more line height, a touch more tracking, and one step more weight when the
  face needs it.
- Tune line height to the face, width, language, and contrast, not a universal
  ratio.
- Keep repeated roles consistent across screens and states.
- Use numeric, tabular, code, and label features when their content benefits.
- Load only used font assets and weights. Provide metric-compatible fallbacks
  and avoid blocking text.
- Let marketing display type respond to available space when useful. Keep dense
  product and reading surfaces spatially predictable.
- Preserve browser zoom, user font settings, Dynamic Type, and platform text
  scaling.
- Use paragraph spacing or first-line indentation as the primary paragraph
  rhythm. Combining both usually double-marks the boundary.

Do not make type decorative at the expense of comprehension. Do not introduce a
second family without a clear role that only it can perform.

### 4. Fix line breaks

These rules follow Matthew Butterick's "Practical Typography", paraphrased.
Where his numbers differ from these, these stand.

- Set `text-wrap: balance` on headings and short centered blocks, and
  `text-wrap: pretty` on body copy. Both are progressive: a browser that
  ignores them keeps its default wrap.
- `pretty` pulls a word down beside a lone last word. It does not fill the last
  line, and a two-word tail is fine.
- In a column too narrow for either to help, edit the copy or widen the column.
- Break a heading by hand only between phrases, and check the break at every
  width the heading renders at. A hard break that lands mid-line on a phone is
  worse than the default wrap.
- An uneven break can carry meaning: a headline that lands on one word for
  weight, a poster line, a pull quote. Make it deliberate with a hard break or
  a wrap set on that element, and keep it rare. The `straggler` and
  `unbalanced-heading` findings are advisory for this reason. Say which breaks
  are intended.

### 5. Verify

- Primary, secondary, body, and metadata roles are recognizable without
  reading the copy.
- Long text remains comfortable across relevant widths and languages.
- The typography belongs to the product and its established world.
- Loading does not create disruptive reflow or invisible text.
- Zoom, text scaling, focus, contrast, and reduced viewport paths remain
  usable.
- The final mechanical scan has no unexplained findings.

Answer each item with rendered or source evidence, then rerun the scan. Do not
substitute a bare "yes" for verification.

When the hierarchy holds, hand off to [polish.md](polish.md) for the final
pass.

## Evidence to collect

Run the mechanical scan above and keep the raw result. The type scan is this
check set. A reader who has no runner can implement each check from the
numbered algorithm and the embedded code below. The full per-check spec,
examples, and fallback scripts live in `../checks/`.

### The type checks

1. `flat-type-hierarchy` (warning). Group the samples by role and pick each
   role's most frequent size; an `h1` tie keeps the largest, and any other
   role whose top two sizes are a near tie (the second count within 25 percent
   of the first and the second size at least 1.25 times the first) settles no
   size. A heading role with no settled size is dropped, and its sizes are
   kept. Pass when fewer than 3 roles settle, or the `h1` is smaller than the
   body. Fail when the largest adjacent step `sizes[i] / sizes[i - 1]` of the
   settled ladder is under 1.25. Pass instead when the dropped heading roles
   hold more elements than the settled ones and adding any dropped size to the
   ladder would reach a 1.25 step. Advisory when at least 80 percent of the
   headings are 200 or more heavier than the most common body weight.
2. `overused-font` (warning). Fail the primary face when it is on the
   overused list and none of these pass conditions holds: it is a brand font
   on its own domain; it sets under 5 percent of the characters in boxed
   text; it is a Latin face that sets under 5 percent of the letters on a
   mostly Chinese, Japanese, or Korean page; or the capture proves the face
   is never drawn. Pass under 20 text elements, or when the top two face
   counts tie.

   - Overused list, in source order: Inter, Roboto, Open Sans, Lato,
     Montserrat, Arial, Helvetica, Fraunces, Instrument Sans, Instrument
     Serif, Geist, Geist Sans, Geist Mono, Mona Sans, Plus Jakarta Sans, Space
     Grotesk, Recoleta. Match a face after lowercase and after removing
     spaces, hyphens, and underscores, so `GeistSans` and `Geist Sans` count
     once.
   - Primary face. Take the first family in the computed `font-family` stack
     that is not a CSS generic (`serif`, `sans-serif`, `monospace`, and the
     other generic keywords). Count one text element per element that matches
     `p, h1, h2, h3, h4, h5, h6, li, td, th, dd, blockquote, figcaption, a,
     button, label, span`, holds visible direct text, and has a non-generic
     primary face. The primary face is the uniquely most-used face. A tie for
     first place passes.
   - Boxed text. A text element has a box when the element and every ancestor
     fail none of these tests: `hidden` attribute or hidden property,
     `display: none`, `visibility: hidden` or `collapse`, and
     `content-visibility: hidden`. Opacity is not read, because reveal
     animations hold real copy at 0. The character count is the sum of the
     element's own direct text nodes, each after white space collapse and
     trim. A face that sets under 5 percent of those characters stands down.
   - Own domain. Only a mapped brand face has one, and the domain is the
     face owner's site, not the site under review. Roboto, Google Sans, and
     Product Sans own `google.com`, `youtube.com`, `android.com`,
     `chromium.org`, `chrome.com`, `web.dev`, `gstatic.com`, and
     `firebase.google.com`. Geist, Geist Sans, and Geist Mono own
     `vercel.com`, `nextjs.org`, and `v0.app`. Mona Sans owns `github.com` and
     `githubnext.com`. A host matches a domain when it equals the domain or
     ends with a dot and the domain. No host name means not on its own
     domain. Any other face has no own domain.
   - Chinese, Japanese, or Korean page. Count alphabetic letters in boxed
     text and how many are Han, kana, or Hangul. The page is mostly that
     script when those letters are more than half of all letters. The face is
     exempt when its Latin letters are under 5 percent of all letters on the
     page. Digits, punctuation, and spaces count as neither.
   - Never drawn. Arial, Helvetica, and Roboto are system faces and never
     take this exemption. For another face, the capture must show that the
     page's rendered faces did not draw it and that `document.fonts` held no
     face of that family at any status except `error`. Missing measurements
     keep the finding.
3. `tiny-text` (warning). Fail body text drawn under 12 px. Stand down for
   `sub`, `sup`, `code`, `kbd`, `samp`, `var`, `caption`, `figcaption`,
   uppercase runs, code runs, and user-interface contexts.
4. `undersized-ui-text` (warning). Fail functional text under 11 px, or under
   10 px for non-interactive smallprint. Report only when the size is 0.1 px
   or more under the floor, so 10.9 px reports against 11 and 9.9 px against
   10. Stand down for code, `option`, `sub`, and `sup`.
5. `oversized-h1` (warning). Fail an `h1` whose font size is 72 px or more and
   whose text is 40 or more Unicode Transformation Format 16-bit (UTF-16)
   units. In the browser, also fail when the
   height ratio `rect.height / viewportHeight` is 0.28 or more, or the area
   ratio `(rect.width * rect.height) / (viewportWidth * viewportHeight)` is
   0.25 or more. Pass a shorter or smaller `h1`.
6. `line-length` (warning). Fail a reading block whose measured lines run
   long. A line is long when its estimated count is above `lineMax + 5` (85
   with the default 80). Charge only when 2 or more lines run long. Estimate
   a line's characters as `renderedLen * w / totalWidth`.
7. `tight-leading` (warning). Fail body text whose ratio
   `linePitchPx / fontSize`, rounded to two decimals, is under 1.3. Require
   all of these base gates: the element has visible direct text; its own text
   is over 50 UTF-16 units; it is not a heading; its font size is above 0 and
   under 24 px; its computed line height exists; and its text rectangle is at
   least 1.5 line boxes tall. The line pitch is the block's
   line height, or the taller of the run's line height and the block strut
   around an inline run.

   Any one exemption passes the element. Fail only when every exemption is
   false.
   - Lead text. Font size is 20 px or more, the shown ratio is 1.15 or more,
     and the text renders on 3 lines or fewer. Clipped lines do not render.
   - Caps label. The shown ratio is 1.0 or more, and either the computed
     `text-transform` is `uppercase` with 3 rendered lines or fewer, or the
     text is typed in capitals: under 80 UTF-16 units after white space
     collapse and trim, a capitalized run, and every alphabetic character is
     uppercase. The static engine cannot count lines and uses the 80-unit
     limit for the declared uppercase branch too.
   - Code run. The family is monospace, white space starts with `pre` and is
     not `pre-line`, or white space is `break-spaces`; and the run sits in a
     `pre`, `code`, or `samp`, or its direct text holds a box-drawing
     character in `U+2500` to `U+257F`.
   - Bold title. Font weight is 600 or more, and either a line clamp holds
     the text or the rendered lines are 2 or fewer. A box that only clips
     with `overflow: hidden` does not clamp.
   - Heading. The element is a heading or has `role="heading"`, or it sits
     under one with no reading block (`p`, `li`, `td`, `th`, `dd`,
     `blockquote`, `figcaption`) between them.
8. `all-caps-body` (warning). Fail an element whose computed
   `text-transform` is `uppercase` and whose own text, trimmed and collapsed,
   is 80 or more UTF-16 units. A short uppercase kicker, button, or eyebrow
   stays silent.
9. `wide-tracking` (warning). Fail body text whose
   `letterSpacing / fontSize` is above 0.05 em. Stand down for caps labels
   under 80 characters, control labels, and Chinese, Japanese, or Korean text.
10. `extreme-negative-tracking` (warning). Fail crushed negative tracking:
    `letterSpacing / fontSize` under -0.09 when the font size is 40 px or
    more, or under -0.07 otherwise. Pass Chinese, Japanese, or Korean text.
11. `italic-serif-display` (warning). Fail an oversized italic serif display
    headline (Fraunces, Recoleta, Playfair, Newsreader italic). Judge the
    editorial register in context.
12. `straggler` (advisory). Fail a paragraph whose last line holds one word.
    Keep it when the break is intended.
13. `unbalanced-heading` (advisory). Fail a heading of two or three lines
    whose last line is under 35 percent (ratio 0.35) as wide as the line
    above, when it has at least three words. Keep it when the break carries
    weight.
14. `justified-text` (warning). Fail justification without hyphenation in a
    narrow column. The column is narrow when its estimated characters per
    line is 45 or fewer: `width / (fontSize * 0.5) <= 45`, so the width is at
    most 22.5 times the font size. Require `text-align: justify`, a hyphen
    value other than `auto`, a positive block width, and two or more rendered
    lines. For an inline run, measure the block around it, and use that block
    only when it has no direct text of its own to report. Chinese, Japanese,
    Korean, Thai, and Arabic scripts pass when more than half of the
    alphabetic letters in the first 400 characters belong to one of them.
15. `skipped-heading` (warning). Fail a heading level that jumps, such as `h1`
    then `h3` with no `h2`.
16. `heading-rhythm` (warning). Fail a heading whose space above is at or
    under its space below, so it reads as a caption of the block above.
17. `em-dash-overuse` (advisory). Fail body copy with at least 8 em dashes
    when its white-space-collapsed length is at most 500 UTF-16 units per
    dash: `length <= count * 500`. A long article with a few dashes passes.
    Count each `—` character. A run of exactly two `—` characters is the
    Chinese paired dash and counts once; any other run counts each character.
    A run of exactly 2 hyphens counts once when no white space follows. A run
    of exactly 3 hyphens counts once when it sits between alphanumeric
    characters. A longer hyphen run is a rule and counts zero.
18. `design-system-font` (warning). Fail a font family not declared in
    `DESIGN.md` typography.
19. `design-system-font-size` (advisory). Fail a literal font size off the
    `DESIGN.md` type ramp.

### Embedded source

The code that turns a scope into a check set, then the decisive function per
check. The path and line range name the source.

```rust
// crates/foundation/src/registry.rs:812-844
pub fn rule_scopes() -> Vec<&'static str> {
    let mut out: Vec<&'static str> = Vec::new();
    for rule in all_antipatterns() {
        for scope in rule.scopes.unwrap_or(&[]) {
            if !out.contains(scope) {
                out.push(scope);
            }
        }
    }
    out
}

pub fn filter_by_scopes<F, G>(findings: Vec<F>, scopes: &[&str], antipattern_of: G) -> Vec<F>
where
    G: Fn(&F) -> &str,
{
    if scopes.is_empty() {
        return findings;
    }
    findings
        .into_iter()
        .filter(|f| {
            get_antipattern(antipattern_of(f))
                .and_then(|rule| rule.scopes)
                .unwrap_or(&[])
                .iter()
                .any(|scope| scopes.contains(scope))
        })
        .collect()
}
```

```rust
// crates/core/src/checks/rules.rs:2347-2368
pub const TYPE_HIERARCHY_SELECTOR: &str = "h1,h2,h3,h4,h5,h6,p,li,td,th,dd,blockquote,figcaption";
pub const TYPE_HIERARCHY_MIN_ROLES: usize = 3;
pub const TYPE_HIERARCHY_MIN_STEP_RATIO: f64 = 1.25;

// One `{ role, size }` entry the samples hold, plus the computed font weight
// (NaN when it does not read as a weight).
pub struct TypeSample {
    pub role: String,
    pub size: f64,
    pub weight: f64,
}

pub const TYPE_HIERARCHY_WEIGHT_STEP: f64 = 200.0;
pub const TYPE_HIERARCHY_WEIGHT_SHARE: f64 = 0.8;
```

```rust
// crates/core/src/checks/rules.rs:2444-2452,2510 (role and near-tie gate)
pub fn type_hierarchy_role(tag: &str) -> String {
    let tag = js::to_lower_case(tag);
    let b = tag.as_bytes();
    if b.len() == 2 && b[0] == b'h' && (b'1'..=b'6').contains(&b[1]) {
        tag
    } else {
        "body".to_string()
    }
}

// How close in count, as a share of the most frequent size, a larger second
// size has to come before a heading role has no settled size.
const TYPE_ROLE_NEAR_TIE: f64 = 0.25;
```

```rust
// crates/core/src/checks/rules.rs:2455-2506 (dominant size per role)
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
    if ranked.len() > 1 && ranked[0].1 == ranked[1].1 {
        // A page whose h1 is set at two sizes equally often still has a top of
        // its ladder, at the larger size. Every other role with no dominant
        // size stays out.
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
    // heading level under the h1. The h1 and the body keep their most frequent
    // size. Two sizes a full step apart straddle the ladder and stay flat at
    // either size, so the most frequent stands.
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
```

```rust
// crates/core/src/checks/rules.rs:2513-2623 (flat-type-hierarchy decision)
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

    // The ladder is read from the roles whose size the samples settle. A
    // heading level with no dominant size drops out, and which of its sizes
    // stands for it is not something the samples say.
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

    // An h1 set smaller than the body text is not the page's title but a
    // label wearing the tag; the page's real headline sits in some other
    // element, and a ladder topped by the label measures nothing a reader sees.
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

    // When the dropped heading levels hold most of the page's headings, the
    // ladder leaves out the headings a reader sees, and the verdict rests on
    // what they would add. When no dropped size would break the flatness, the
    // ramp is flat whichever size stands for them, and it reports as before.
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

```rust
// crates/core/src/browser/quality.rs:2291-2322 (line-length decision)
        if (has_direct_text || prose_in_phrasing)
            && (QUALITY_TEXT_TAGS.contains(&tag) || prose_block)
            && rect.width > 0.0
            && (text_len as f64) > line_max
        {
            if let Some((widths, rendered_len)) = own_line_widths(dom, el) {
                let total: f64 = widths.iter().sum();
                if total > 0.0 {
                    let over = line_max + 5.0;
                    let chars = |w: f64| rendered_len * w / total;
                    let long = widths.iter().filter(|w| chars(**w) > over).count();
                    if long >= 2 {
                        findings.extend(fine_print_hit(RuleHit::new(
                            "line-length",
                            format!("~{} chars on {} of {} rendered lines (aim for <{})",
                                number_to_string(math_round(chars(longest))),
                                number_to_string(long as f64),
                                number_to_string(widths.len() as f64),
                                number_to_string(line_max)),
                        )));
                    }
                }
            }
        }
```

```rust
// crates/foundation/src/rules/text.rs:52-64 (leading floor constants)
pub const LEADING_DISPLAY_TYPE_PX: f64 = 24.0;
pub const LEADING_LEAD_TEXT_PX: f64 = 20.0;
pub const LEADING_LEAD_TEXT_MAX_LINES: f64 = 3.0;
pub const LEADING_LEAD_TEXT_MIN_RATIO: f64 = 1.15;
pub const LEADING_CAPS_LABEL_MIN_RATIO: f64 = 1.0;
pub const LEADING_MIN_LINE_BOXES: f64 = 1.5;
pub const LEADING_BOLD_TITLE_WEIGHT: f64 = 600.0;
pub const LEADING_BOLD_TITLE_MAX_LINES: f64 = 2.0;
```

```rust
// crates/foundation/src/rules/text.rs:154-161 (bold-title gate)
pub fn is_bold_title_leading(weight: f64, lines: Option<f64>, line_clamped: bool) -> bool {
    weight >= LEADING_BOLD_TITLE_WEIGHT
        && (line_clamped || lines.is_some_and(|l| l <= LEADING_BOLD_TITLE_MAX_LINES))
}
```

```rust
// crates/core/src/browser/quality.rs:2843-2869 (the other three exemptions)
let lead_text = || {
    font_size >= LEADING_LEAD_TEXT_PX
        && shown >= LEADING_LEAD_TEXT_MIN_RATIO
        && shown_line_count(dom, el, &text_rect, lh, font_size)
            <= LEADING_LEAD_TEXT_MAX_LINES
};
let caps = || {
    shown >= LEADING_CAPS_LABEL_MIN_RATIO
        && ((st("textTransform") == "uppercase"
            && shown_line_count(dom, el, &text_rect, lh, font_size)
                <= LEADING_LEAD_TEXT_MAX_LINES)
            || typed_caps_text(dom, el))
};
let is_code_run = || {
    is_monospace_family(&st("fontFamily"))
        && ((st("whiteSpace").starts_with("pre") && st("whiteSpace") != "pre-line")
            || st("whiteSpace") == "break-spaces")
        && (closest_or_none(dom, el, "pre, code, samp").is_some()
            || direct_text(dom, el)
                .chars()
                .any(|c| ('\u{2500}'..='\u{257F}').contains(&c)))
};
```

`typed_caps_text` is under 80 UTF-16 units, a capitalized run, and every
alphabetic character uppercase:

```rust
// crates/core/src/browser/quality.rs:1859-1864
fn typed_caps_text(dom: &dyn Dom, el: ElId) -> bool {
    let text = collapse_ws(js::trim(&dom.text_content(el)));
    utf16_len(&text) < ALL_CAPS_LONG_RUN
        && is_capitalized_run(&text)
        && text.chars().filter(|c| c.is_alphabetic()).all(|c| c.is_uppercase())
}
```

```rust
// crates/foundation/src/constants.rs:136-162 (own domain)
pub const BRAND_FONT_DOMAINS: &[(&str, &[&str])] = &[
    ("roboto", GOOGLE_DOMAINS),
    ("google sans", GOOGLE_DOMAINS),
    ("product sans", GOOGLE_DOMAINS),
    ("geist", VERCEL_DOMAINS),
    ("geist sans", VERCEL_DOMAINS),
    ("geist mono", VERCEL_DOMAINS),
    ("mona sans", GITHUB_DOMAINS),
];

pub fn is_brand_font_on_own_domain(font: &str, hostname: Option<&str>) -> bool {
    let Some(hostname) = hostname else {
        return false;
    };
    let Some((_, allowed)) = BRAND_FONT_DOMAINS.iter().find(|(name, _)| *name == font) else {
        return false;
    };
    let host = crate::js::to_lower_case(hostname);
    allowed
        .iter()
        .any(|suffix| host == *suffix || host.ends_with(&format!(".{}", suffix)))
}
```

```rust
// crates/core/src/browser/page_checks.rs:103-176 (boxed text and the CJK gate)
pub const OVERUSED_FONT_MIN_CHAR_SHARE: f64 = 0.05;

fn sets_next_to_none_of_the_text(font: &str, chars: &[(String, f64)], total: f64) -> bool {
    if !(total > 0.0) {
        return false;
    }
    let own = chars.iter().find(|(k, _)| k == font).map_or(0.0, |(_, c)| *c);
    own / total < OVERUSED_FONT_MIN_CHAR_SHARE
}

fn latin_face_on_a_cjk_page(font: &str, tally: &LetterTally) -> bool {
    if !(tally.letters > 0.0) || tally.cjk * 2.0 <= tally.letters {
        return false;
    }
    let latin = tally.latin_by_face.iter().find(|(k, _)| k == font).map_or(0.0, |(_, c)| *c);
    latin / tally.letters < OVERUSED_FONT_MIN_CHAR_SHARE
}
```

```rust
// crates/foundation/src/rules/text.rs:263-267, crates/foundation/src/css/measures.rs:395-397
pub const JUSTIFY_NARROW_CHARS_PER_LINE: f64 = 45.0;

pub fn chars_per_line(width_px: f64, font_size_px: f64) -> f64 {
    width_px / (font_size_px * 0.5)
}
```

```rust
// crates/foundation/src/constants.rs:205-208, crates/core/src/checks/text_rules.rs:532-549
pub const EM_DASH_FLOOR: usize = 8;
pub const EM_DASH_CHARS_PER_DASH: usize = 500;

pub fn check_em_dash_overuse_less(text: Option<&str>, separators: usize) -> Vec<Finding> {
    re!(WS_RE, format!("{}+", WS));
    let body: String = match text {
        Some(t) => WS_RE.replace_all(t, " ").into_owned(),
        None => String::new(),
    };
    let count = count_em_dashes(&body).saturating_sub(separators);
    if count < EM_DASH_FLOOR {
        return vec![];
    }
    if utf16_len(&body) > count * EM_DASH_CHARS_PER_DASH {
        return vec![];
    }
    vec![Finding::new(
        "em-dash-overuse",
        format!("{} em-dashes in body text", count),
    )]
}
```

Limits. `overused-font` needs a browser capture for the element count, the
boxed-text characters, the rendered faces, and the host name. A file read
proves declarations only. `tight-leading` and `justified-text` need rendered
line boxes. A single-line block has no leading to crowd and passes. A font
face that is not drawn is not a typographic decision.

Judge each finding in context. A `straggler` or `unbalanced-heading` finding is
advisory when the break is intended. Say which breaks are intended.

## Live-mode parameters

Every variant declares a coarse `scale` parameter and authors its type ramp
against `var(--p-scale, 1)`.

```json
{"id":"scale","kind":"range","min":0.85,"max":1.3,"step":0.05,"default":1,"label":"Scale"}
```

Add at most one pairing or weight parameter when it represents a real system
choice. Follow the parameter contract in [live.md](live.md).

## Report

Return, in order:

1. the typographic assessment, one answer per question with a file, selector,
   or computed value;
2. the mechanical scan result, with each finding judged in context;
3. the system you set (roles, contrast, measure, authoritative faces,
   constraints);
4. the changes you made;
5. the verification answers with rendered or source evidence;
6. the rerun scan result.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/typeset.md`.
