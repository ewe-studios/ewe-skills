---
id: overused-font
name: Overused font
category: slop
severity: warning
engines: [regex, static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/foundation/src/constants.rs, crates/core/src/browser/page_checks.rs
  adapters: crates/detect/src/regex_matchers.rs, crates/html/src/page.rs
  fixtures: tests/fixtures/antipatterns/overused-font.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: overused-font

## 1. The law

A page whose primary font face is one of the 17 overused faces reads as a
generic generated site. The category is `slop`. The severity is `warning`.

The check catches pages that converge on the same handful of typefaces. Each
new wave of generated interfaces picks the same faces, so the page loses its
own voice.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `fontFamily` | string, one per text element | The computed font stack. |
| `primary` | string | The first family in the stack that is not a CSS generic. |
| `hostname` | string or null | The page host. It names brand fonts that may keep the list. |
| `documentFontFaces` | list of `(family, status)` or null | The faces the page declared. It proves a face never loaded. |
| `renderedFaces` | list of `(family, drawn)` or null | The faces the browser drew. It proves a face never loaded. |

The regex engine reads raw `font-family` declarations and Google Fonts URLs
from source text. It has no hostname and no face status.

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) bytes and the linked Cascading
Style Sheets (CSS). Run the two regex matchers over the text:

- `OVERUSED_FONT_RE` matches a `font-family` declaration that names one of
  the 17 faces, case-insensitive.
- `GOOGLE_FONTS_URL_RE` matches a `fonts.googleapis.com/css` URL. The matcher
  names the first overused family in that URL.

The regex path has no page-level gate. Any matching declaration or URL
reports.

### 3.2 Live browser

Read the computed `font-family` of every element in the Document Object
Model (DOM) that sets visible direct text. The selector is:

```
p, h1, h2, h3, h4, h5, h6, li, td, th, dd, blockquote, figcaption, a, button, label, span
```

Skip elements inside the Impeccable overlay chrome. Skip elements with no
visible direct text. For each element, split the stack on commas, trim each
family, strip one leading and one trailing quote, and lowercase it. The
primary is the first family that is not in `CSS_GENERIC_FONTS`:
`serif, sans-serif, monospace, cursive, fantasy, inherit, initial, unset,
revert`.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. Use `scraper` for the query and `cssparser`
plus `selectors` for the author cascade. Read the same primary face per
element from `fontFamily`. The static engine names each distinct overused
face once. It reports `Primary font: <face>` with no share and no page gate,
because it has no browser to ask about face status.

### 3.4 Mobile, Kotlin, or Swift file

A source read can list the typeface a screen names. SwiftUI uses
`Font.custom(_:size:)`. UIKit uses `UIFont(name:size:)`. Jetpack Compose uses
`FontFamily`. Android Views use `TextView.typeface`. Flag a screen whose main
face matches the deny list. There is no page-level share measurement on
native, so the 20-element and 5 percent gates do not apply. A declared face
is not a rendered face. See `../guidance/mobile-extraction.md`.

## 4. Evaluation

The deny list, exactly, from `OVERUSED_FONTS`:

| Face | Face | Face |
|---|---|---|
| `inter` | `roboto` | `open sans` |
| `lato` | `montserrat` | `arial` |
| `helvetica` | `fraunces` | `instrument sans` |
| `instrument serif` | `geist` | `geist sans` |
| `geist mono` | `mona sans` | `plus jakarta sans` |
| `space grotesk` | `recoleta` | |

The browser law, in order:

1. Count the primary face of each text element. If fewer than 20 elements
   have text, stop and pass.
2. Rank the faces by element count. If the top two counts tie, stop and pass.
3. The top face is the primary. Its share is `count / total_text_elements`.
4. Report the face only when all of these hold:
   - it is in the deny list,
   - it is not a brand font on its own domain,
   - it sets at least 5 percent of the characters in text that has a box
     (`OVERUSED_FONT_MIN_CHAR_SHARE = 0.05`),
   - it is not a Latin face that sets under 5 percent of the letters on a
     mostly Chinese, Japanese, Korean (CJK) page,
   - the browser did not prove the face never loaded.

Brand domains, from `BRAND_FONT_DOMAINS`: `roboto` on the Google domains;
`geist`, `geist sans`, `geist mono` on the Vercel domains; `mona sans` on the
GitHub domains. The Google domains are `google.com, youtube.com, android.com,
chromium.org, chrome.com, web.dev, gstatic.com, firebase.google.com`. The
Vercel domains are `vercel.com, nextjs.org, v0.app`. The GitHub domains are
`github.com, githubnext.com`.

`face_never_loaded` takes all of: the face is not a system face
(`OVERUSED_SYSTEM_FACES` = `arial`, `helvetica`, `roboto`); the capture
recorded both face lists (if either list is missing, the face is not proven
never-loaded); among the faces the text asked for (`rendered_faces`), the
face was measured and none of its entries was drawn; and `document.fonts`
(`document_font_faces`) listed no face of that family at any status but
`error`. A family still `loading` or listed `unloaded` keeps the finding, and
so does a face installed on the capture machine, because it is drawn.
Families are matched case-insensitively, trimmed and quote-stripped, and also
by the space-, hyphen-, and underscore-collapsed spelling, so `GeistSans` and
`Geist Sans` name one face.

A mostly CJK page is one whose CJK letters are more than half of its letters:
`cjk * 2 > letters`. Letters are the alphabetic characters of each element's
own text nodes; digits, punctuation, and spaces are neither. A character is
CJK when its code point falls in one of these ranges, from `is_cjk_char`:
Hangul Jamo `0x1100` to `0x11FF`; Hiragana and Katakana `0x3040` to `0x30FF`;
Hangul compatibility Jamo `0x3130` to `0x318F`; Katakana phonetic extensions
`0x31F0` to `0x31FF`; CJK unified ideographs extension A `0x3400` to `0x4DBF`;
CJK unified ideographs `0x4E00` to `0x9FFF`; Hangul Jamo extended-A `0xA960`
to `0xA97F`; Hangul syllables and Jamo extended-B `0xAC00` to `0xD7FF`; CJK
compatibility ideographs `0xF900` to `0xFAFF`; halfwidth Katakana `0xFF66` to
`0xFF9F`; and CJK extensions B and later `0x20000` to `0x3FFFF`. On a mostly
CJK page the Latin (non-CJK) letters are tallied per face, and a Latin face
is dropped when `latin / letters < OVERUSED_FONT_MIN_CHAR_SHARE` = 0.05.

Pass: no overused primary. Fail: the primary face is on the deny list and
none of the four stand-downs apply.

### Portable algorithm

1. For each text element, read the font stack. Split on commas, trim and
   lowercase each family, strip one leading and one trailing quote, and take
   the first family that is not a CSS generic.
2. Normalize the face by collapsing spaces, hyphens, and underscores, so
   `GeistSans` and `Geist Sans` name one face.
3. If fewer than 20 elements have text, pass.
4. Rank the faces by element count. If the top two counts tie, pass.
5. The top face is the primary. Its share is `count / total_text_elements`.
6. Report the primary only when all of these hold: it is in the deny list; it
   is not a brand font on its own domain; it sets at least 5 percent of the
   characters in text that has a box; it is not a Latin face setting under
   5 percent of the letters on a mostly CJK page; and the browser did not
   prove the face never loaded.
7. Pass otherwise. The regex engine has no page gate: any `font-family`
   declaration naming a deny-list face, or any Google Fonts URL naming one,
   reports on its own.

## 5. Result JSON

```json
{
  "check": "overused-font",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "overused-font",
      "severity": "warning",
      "message": "The primary font is inter, an overused face.",
      "selector": null,
      "file": null,
      "line": 0,
      "snippet": "font-family: Inter, sans-serif;",
      "values": { "primaryFont": "inter", "share": 0.62, "totalTextElements": 34 },
      "advisory": false
    }
  ],
  "inputs": { "primaryFont": "inter", "share": 0.62 },
  "evidence": {},
  "notes": []
}
```

## 6. Examples

```html
<!-- should flag: inter is the primary face of this block -->
<article>
  <h2>Overused Inter</h2>
  <p style="font-family: Inter, sans-serif">Inter sets this copy.</p>
</article>
```

```html
<!-- should pass: the stack names a system face, and Roboto is not the primary -->
<p style="font-family: system-ui, sans-serif">The system face sets this copy.</p>
```

Fixture `tests/fixtures/antipatterns/overused-font.html` produces four
findings: `inter`, `geist`, `montserrat`, `lato`. The companion fixtures
`overused-font-share-flag.html`, `overused-font-share-pass.html`,
`overused-font-spellings.html`, and `overused-font-never-loaded.html` cover
the share, spelling, and never-loaded gates.

Verified against: fixture `tests/fixtures/antipatterns/overused-font.html`; golden `tests/oracle/golden/detect-fixture-json-overused-font-html.json` (four findings: inter, geist, montserrat, and lato).

## 7. Source fidelity

The Rust browser function is `check_typography` in
`crates/core/src/browser/page_checks.rs`. The static function is
`check_static_page_typography` in `crates/html/src/page.rs`. The JavaScript
paths are `checks.mjs#checkTypography` (browser) and
`detect-html.mjs#checkStaticPageTypography` (static).

`JS-PARITY`: the primary-face selection skips only the CSS generic fonts, so
a system stack keeps its system face as primary. The browser engine counts
elements and reports a share; the static engine reports each distinct
overused face once with no share.

The code is embedded in section 10.

## 8. Runner and fallback

The runner must return a `CheckResult`. Set `LETS_DESIGN_RUNNER` and run:

```bash
"$LETS_DESIGN_RUNNER" detect <target>
```

With no runner, the smallest local script reads the computed `font-family`
with `playwright` or `puppeteer`, picks the first non-generic family, and
tests it against the deny list. It cannot prove face status or brand
domains, so it over-reports faces that a brand page uses on its own domain.

A runnable browser probe that applies the portable algorithm:

```javascript
// overused-font-probe.mjs — run: node overused-font-probe.mjs <url>
// Needs playwright: npm i playwright. It reads the primary face and its share.
import { chromium } from "playwright";

const OVERUSED_FONTS = [
  "inter", "roboto", "open sans", "lato", "montserrat", "arial", "helvetica",
  "fraunces", "instrument sans", "instrument serif", "geist", "geist sans",
  "geist mono", "mona sans", "plus jakarta sans", "space grotesk", "recoleta",
];
const GENERICS = ["serif", "sans-serif", "monospace", "cursive", "fantasy",
  "inherit", "initial", "unset", "revert"];

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(process.argv[2]);
const result = await page.evaluate(({ OVERUSED_FONTS, GENERICS }) => {
  const usage = new Map();
  const selector =
    "p, h1, h2, h3, h4, h5, h6, li, td, th, dd, blockquote, figcaption, a, button, label, span";
  for (const el of document.querySelectorAll(selector)) {
    const ff = getComputedStyle(el).fontFamily;
    if (!ff) continue;
    const primary = ff
      .split(",")
      .map((f) => f.trim().replace(/^['"]|['"]$/g, "").toLowerCase())
      .find((f) => f && !GENERICS.includes(f));
    if (!primary) continue;
    const key = primary.replace(/[ -_]/g, "");
    const entry = [...usage.entries()].find(([, v]) => v.key === key);
    if (entry) entry[1].count++;
    else usage.set(primary, { key, count: 1, name: primary });
  }
  const ranked = [...usage.entries()].sort((a, b) => b[1].count - a[1].count);
  const total = [...usage.values()].reduce((s, v) => s + v.count, 0);
  if (total < 20) return { status: "pass", note: "fewer than 20 text elements" };
  if (ranked[0] && ranked[1] && ranked[0][1].count === ranked[1][1].count) {
    return { status: "pass", note: "top two faces tie" };
  }
  const [name, { count, key }] = ranked[0];
  const inDeny = OVERUSED_FONTS.map((f) => f.replace(/[ -_]/g, "")).includes(key);
  const share = count / total;
  if (!inDeny) return { status: "pass", primary: name, share };
  return { status: "fail", primary: name, share, findings: [`Primary font: ${name} (${Math.round(share * 100)}% of text)`] };
}, { OVERUSED_FONTS, GENERICS });
console.log(JSON.stringify({ check: "overused-font", ...result }, null, 2));
await browser.close();
```

The probe cannot prove the brand-domain, character-share, CJK, or
never-loaded gates, so it over-reports a face a brand page uses on its own
domain.

## 9. Limits

The regex engine flags every `font-family` declaration that names a deny-list
face, even a fallback that never renders. The browser engine needs at least
20 text elements and a unique most-used face. The static engine cannot check
the 5 percent character gate, the CJK gate, or the never-loaded gate. A page
that names a deny-list face in a stack but renders another face is a false
positive for the regex engine only.

```mermaid
flowchart LR
  A[Server or DOM or file] --> B[fontFamily per text element]
  B --> C[primary face not a CSS generic]
  C --> D[deny list and gates]
  D --> E[pass or fail]
```

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`re!` is the crate's regex macro; `ci` wraps a case-insensitive fragment;
`{B}` and `{WS}` expand to word boundary and whitespace.

### Regex matcher

```rust
// crates/detect/src/regex_matchers.rs:1648-1686
static OVERUSED_FONT_RE: Lazy<Regex> = Lazy::new(|| {
    let names = [
        "Inter",
        "Roboto",
        "Open Sans",
        "Lato",
        "Montserrat",
        "Arial",
        "Helvetica",
        "Fraunces",
        "Geist Sans",
        "Geist Mono",
        "Geist",
        "Mona Sans",
        "Plus Jakarta Sans",
        "Space Grotesk",
        "Recoleta",
        "Instrument Sans",
        "Instrument Serif",
    ];
    let alts: Vec<String> = names.iter().map(|n| ci(n)).collect();
    Regex::new(&format!(
        "{}{WS}*:{WS}*['\"]?({}){B}",
        ci("font-family"),
        alts.join("|")
    ))
    .unwrap()
});
re!(
    GOOGLE_FONTS_URL_RE,
    format!(
        "{}\\.{}\\.{}/{}2?\\?[^\"'{ws})<>]*",
        ci("fonts"),
        ci("googleapis"),
        ci("com"),
        ci("css"),
        ws = WS_CHARS
    )
);
```

```rust
// crates/detect/src/regex_matchers.rs:2587-2598
Matcher {
    id: "overused-font",
    find_all: |l| all(&OVERUSED_FONT_RE, l),
    test: |_, _| true,
    fmt: |m, _| m.whole().to_string(),
},
Matcher {
    id: "overused-font",
    find_all: |l| all(&GOOGLE_FONTS_URL_RE, l),
    test: |m, _| !first_overused_google_font(m.whole()).is_empty(),
    fmt: |m, _| format!("Google Fonts: {}", first_overused_google_font(m.whole())),
},
```

### Deny list

```rust
// crates/foundation/src/constants.rs:85-118
pub const OVERUSED_FONTS: &[&str] = &[
    // Older monoculture (still ubiquitous):
    "inter",
    "roboto",
    "open sans",
    "lato",
    "montserrat",
    "arial",
    "helvetica",
    // Newer monoculture (the Anthropic-skill / Vercel / GitHub default wave):
    "fraunces",
    "instrument sans",
    "instrument serif",
    "geist",
    "geist sans",
    "geist mono",
    "mona sans",
    "plus jakarta sans",
    "space grotesk",
    "recoleta",
];

pub fn overused_font_name(face: &str) -> Option<&'static str> {
    let squash = |s: &str| -> String { s.chars().filter(|c| !matches!(c, ' ' | '-' | '_')).collect() };
    let key = squash(face);
    if key.is_empty() {
        return None;
    }
    OVERUSED_FONTS.iter().copied().find(|f| squash(f) == key)
}
```

### Browser adapter

```rust
// crates/core/src/browser/page_checks.rs:238-339
/// JS: checks.mjs#checkTypography()
pub fn check_typography(dom: &dyn Dom) -> Vec<BrowserFinding> {
    let mut findings = Vec::new();

    let mut font_usage: Vec<(String, f64)> = Vec::new();
    let mut total_text_elements = 0.0f64;
    let mut font_chars: Vec<(String, f64)> = Vec::new();
    let mut total_text_chars = 0.0f64;
    let mut letter_tally = LetterTally::default();
    for el in dom
        .query_all(
            None,
            "p, h1, h2, h3, h4, h5, h6, li, td, th, dd, blockquote, figcaption, a, button, label, span",
        )
        .unwrap_or_default()
    {
        if closest_or_none(dom, el, IMPECCABLE_OWN).is_some() {
            continue;
        }
        if !has_visible_direct_text(dom, el) {
            continue;
        }
        let has_a_box = font_text_has_a_box(dom, el);
        let weight = if has_a_box { direct_text_chars(dom, el) } else { 0.0 };
        let (letters, cjk) = if has_a_box { direct_text_letters(dom, el) } else { (0.0, 0.0) };
        let ff = dom.style(el, "fontFamily");
        if ff.is_empty() {
            continue;
        }
        let stack: Vec<String> = ff
            .split(',')
            .map(|f| js::to_lower_case(&strip_edge_quotes(js::trim(f))))
            .collect();
        let Some(primary) = stack
            .iter()
            .find(|f| !f.is_empty() && !CSS_GENERIC_FONTS.contains(&f.as_str()))
        else {
            continue;
        };
        let primary = &overused_font_name(primary).map_or_else(|| primary.clone(), str::to_string);
        if let Some(slot) = font_usage.iter_mut().find(|(k, _)| k == primary) {
            slot.1 += 1.0;
        } else {
            font_usage.push((primary.clone(), 1.0));
        }
        total_text_elements += 1.0;
        if weight > 0.0 {
            if let Some(slot) = font_chars.iter_mut().find(|(k, _)| k == primary) {
                slot.1 += weight;
            } else {
                font_chars.push((primary.clone(), weight));
            }
            total_text_chars += weight;
        }
        if letters > 0.0 {
            letter_tally.letters += letters;
            letter_tally.cjk += cjk;
            if let Some(slot) = letter_tally.latin_by_face.iter_mut().find(|(k, _)| k == primary) {
                slot.1 += letters - cjk;
            } else {
                letter_tally.latin_by_face.push((primary.clone(), letters - cjk));
            }
        }
    }

    if total_text_elements >= 20.0 {
        let hostname = dom.hostname();
        let mut ranked: Vec<&(String, f64)> = font_usage.iter().collect();
        ranked.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
        if let Some((font, count)) = ranked.first().map(|(f, c)| (f, *c)) {
            let tied = ranked.get(1).map(|r| r.1) == Some(count);
            if !tied {
                let share = count / total_text_elements;
                if OVERUSED_FONTS.contains(&font.as_str())
                    && !is_brand_font_on_own_domain(font, Some(&hostname))
                    && !sets_next_to_none_of_the_text(font, &font_chars, total_text_chars)
                    && !latin_face_on_a_cjk_page(font, &letter_tally)
                    && !face_never_loaded(dom, font)
                {
                    findings.push(BrowserFinding::new(
                        "overused-font",
                        format!(
                            "Primary font: {} ({}% of text)",
                            font,
                            number_to_string(math_round(share * 100.0))
                        ),
                    ));
                }
            }
        }
    }

    let samples = flat_type_samples_from_dom(dom, Some(TYPE_HIERARCHY_SKIP_SELECTOR));
    let severity = flat_type_hierarchy_severity(&samples);
    for hit in check_flat_type_hierarchy_samples(&samples) {
        let mut f = BrowserFinding::new(&hit.id, hit.snippet);
        f.severity = severity.map(String::from);
        findings.push(f);
    }

    findings
}
```

The four stand-down helpers are short: `is_brand_font_on_own_domain`
(`constants.rs:137-163`) allows a face on its owner's domains,
`sets_next_to_none_of_the_text` (`page_checks.rs:115-140`) uses
`OVERUSED_FONT_MIN_CHAR_SHARE = 0.05`,
`latin_face_on_a_cjk_page` (`page_checks.rs:163-190`) drops a Latin face that
sets under 5 percent of the letters on a mostly CJK page, and
`face_never_loaded` (`page_checks.rs:204-232`) drops a face the capture proved
was never drawn.

```rust
// crates/core/src/browser/page_checks.rs:115-232
pub const OVERUSED_FONT_MIN_CHAR_SHARE: f64 = 0.05;
pub const OVERUSED_SYSTEM_FACES: &[&str] = &["arial", "helvetica", "roboto"];

/// The letters a page sets in text that has a box, for the CJK test in
/// [`latin_face_on_a_cjk_page`].
#[derive(Default)]
struct LetterTally {
    letters: f64,
    cjk: f64,
    /// Latin (non-CJK) letters per primary face.
    latin_by_face: Vec<(String, f64)>,
}

fn sets_next_to_none_of_the_text(font: &str, chars: &[(String, f64)], total: f64) -> bool {
    if !(total > 0.0) {
        return false;
    }
    let own = chars.iter().find(|(k, _)| k == font).map_or(0.0, |(_, c)| *c);
    own / total < OVERUSED_FONT_MIN_CHAR_SHARE
}

fn direct_text_letters(dom: &dyn Dom, el: ElId) -> (f64, f64) {
    let (mut letters, mut cjk) = (0.0, 0.0);
    for node in dom.direct_text_nodes(el) {
        for c in node.chars().filter(|c| c.is_alphabetic()) {
            letters += 1.0;
            if crate::checks::text_rules::is_cjk_char(c) {
                cjk += 1.0;
            }
        }
    }
    (letters, cjk)
}

fn latin_face_on_a_cjk_page(font: &str, tally: &LetterTally) -> bool {
    if !(tally.letters > 0.0) || tally.cjk * 2.0 <= tally.letters {
        return false;
    }
    let latin = tally.latin_by_face.iter().find(|(k, _)| k == font).map_or(0.0, |(_, c)| *c);
    latin / tally.letters < OVERUSED_FONT_MIN_CHAR_SHARE
}

fn face_never_loaded(dom: &dyn Dom, font: &str) -> bool {
    if OVERUSED_SYSTEM_FACES.contains(&font) {
        return false;
    }
    let names_font = |family: &str| {
        let family = js::to_lower_case(&strip_edge_quotes(js::trim(family)));
        overused_font_name(&family) == Some(font) || family == font
    };
    let (Some(faces), Some(rendered)) = (dom.document_font_faces(), dom.rendered_faces()) else {
        return false;
    };
    let measured: Vec<bool> = rendered.iter().filter(|(f, _)| names_font(f)).map(|(_, drawn)| *drawn).collect();
    if measured.is_empty() || measured.iter().any(|drawn| *drawn) {
        return false;
    }
    !faces.iter().any(|(family, status)| names_font(family) && status != "error")
}
```

```rust
// crates/core/src/checks/text_rules.rs:338-353
pub(crate) fn is_cjk_char(c: char) -> bool {
    matches!(
        c as u32,
        0x1100..=0x11FF        // Hangul Jamo
        | 0x3040..=0x30FF      // Hiragana and Katakana
        | 0x3130..=0x318F      // Hangul compatibility Jamo
        | 0x31F0..=0x31FF      // Katakana phonetic extensions
        | 0x3400..=0x4DBF      // CJK unified ideographs extension A
        | 0x4E00..=0x9FFF      // CJK unified ideographs
        | 0xA960..=0xA97F      // Hangul Jamo extended-A
        | 0xAC00..=0xD7FF      // Hangul syllables and Jamo extended-B
        | 0xF900..=0xFAFF      // CJK compatibility ideographs
        | 0xFF66..=0xFF9F      // halfwidth Katakana
        | 0x20000..=0x3FFFF // CJK extensions B and later
    )
}
```

### Static HTML adapter

```rust
// crates/html/src/page.rs:40-74
/// JS: detect-html.mjs#checkStaticPageTypography(document, window)
pub fn check_static_page_typography(doc: &StaticDocument) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let mut overused_found: Vec<String> = Vec::new();
    for el in doc.query_selector_all(
        "p, h1, h2, h3, h4, h5, h6, li, td, th, dd, blockquote, figcaption, a, button, label, span, div",
    ) {
        if !has_nonblank_direct_text(&el) {
            continue;
        }
        let ff = sv(el.style(), "fontFamily");
        let primary = ff
            .split(',')
            .map(font_token)
            .find(|f| !f.is_empty() && !CSS_GENERIC_FONTS.contains(&f.as_str()));
        let Some(primary) = primary else {
            continue;
        };
        let primary = overused_font_name(&primary).map_or(primary, str::to_string);
        if OVERUSED_FONTS.contains(&primary.as_str()) && !overused_found.contains(&primary) {
            overused_found.push(primary);
        }
    }
    for font in &overused_found {
        findings.push(RuleHit::new(
            "overused-font",
            format!("Primary font: {}", font),
        ));
    }
    findings.extend(check_flat_type_hierarchy_from_doc(doc));
    findings
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/foundation/src/constants.rs`,
`crates/core/src/browser/page_checks.rs`,
`crates/detect/src/regex_matchers.rs`, `crates/html/src/page.rs`.
