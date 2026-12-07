---
id: repeated-container-text
name: Same text repeated inside one container
category: quality
severity: warning
engines: [static-html, browser]
surfaces: [server, browser, html]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/text_rules.rs, crates/core/src/browser/text_collectors.rs
  adapters: crates/html/src/page.rs
  fixtures: tests/fixtures/antipatterns/repeated-container-text.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Same text repeated inside one container

## 1. The law

The same literal text rendered three or more times in structurally different
spots inside a single card or panel is redundant messaging.

The check finds a card-like container whose descendants render the same short
text in at least three distinct structural spots. The usual cause is a status
or label wired into every slot of a template.

The category is `quality`. The severity is `warning`. The check matters
because a repeated label says the template, not the content.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `containerTag` | string | The container tag. One of the container tags below. |
| `containerStyle` | object | The container's border, radius, background, and shadow. |
| `descendants` | array | The descendant elements of the container, capped at 250. |
| `directText` | string | The cleaned direct text of one descendant. |
| `signature` | string | The structural path of one descendant inside the container. |

The check needs the text and the structural path of each descendant. A
surface that cannot read the tree structure cannot run it.

## 3. Extraction

### 3.1 Live server

Get the HTTP response bytes. Parse with `html5ever` (or the `scraper`
wrapper). Select every element with `selectors`. Find the container tags and
their descendants. Read each descendant's direct text and its class path. The
static engine treats an element as visible when its `display` is not `none`.

### 3.2 Live browser

Read the DOM through the browser API. Find the container tags and their
descendants. The browser engine reads the same text and class path, and asks
the paint gate so that text a visitor cannot see at capture repeats nothing.

### 3.3 HTML or SVG file

Parse with `html5ever`. Use `scraper` and `selectors` to find the containers
and descendants and to read their text and class attributes. The static read
cannot prove which slots the layout shows; it reads `display: none` as the
visibility stand-in.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a weak native analogue. A SwiftUI `List` or `ForEach` template,
a Jetpack Compose `LazyColumn`, and a React Native `FlatList` can all repeat
a label into every row. A source read can see the template and the repeated
string literal, but it cannot prove that three structurally different spots
render it on one screen. A source read can raise a candidate, not a finding.
Point to `../guidance/mobile-extraction.md`.

## 4. Evaluation

The source function is `collect_repeated_container_text_findings` in
`crates/core/src/browser/text_collectors.rs`, with its static twin
`check_repeated_container_text_from_doc` in `crates/html/src/page.rs`. It
runs the gates below.

Containers:

- The tag is one of `div`, `section`, `article`, `aside`, `main`, `figure`,
  `form`, `fieldset`, `details`, `li`.
- The container is not under the skip selector. The skip selector is `table`,
  `select`, `datalist`, `nav`, `menu`, and the roles `navigation`, `menu`,
  `menubar`, `listbox`, `grid`, `tablist`, `radiogroup`, plus
  `aria-hidden`.
- The container is card-like: a box shadow that is not `none`, at least 3
  border sides at 1px or more, a radius above 0, or a background with alpha
  above 0.1.

Descendants:

- At most 250 descendants.
- A descendant owned by an inner container is skipped, so the same text is
  not counted twice.
- A descendant under the skip selector is skipped.
- A descendant whose class looks like an icon is skipped.
- A descendant whose `display` is `none` is skipped.
- The cleaned direct text length is 4 to 48 UTF-16 code units and contains a
  letter.
- The signature is the path of `tag.sortedClasses` from the container down,
  joined by `>`. Classes that carry an id are stripped.

Charge:

- Group descendants by identical text.
- A group charges when it has at least 3 occurrences and at least 3 distinct
  signatures.

The source constants are:

| Constant | Value | Meaning |
|---|---|---|
| occurrences minimum | 3 | Rendered spots with the same text. |
| distinct signatures | 3 | Structurally different spots. |
| text length | 4 to 48 | UTF-16 code units. |
| descendants cap | 250 | Maximum descendants read. |
| border side | 1.0 | Minimum border width, in px, with 3 sides. |
| background alpha | 0.1 | Minimum background opacity. |

The finding message is
`"{text}" rendered {n}x in distinct spots inside {selector}`.

The pipeline:

```mermaid
flowchart LR
  A["Surface: card-like container tree"] --> B["Inputs: descendant text, signatures"]
  B --> C["Law: same text in three distinct spots inside one container"]
  C --> D["Result: fail or pass"]
```

### Portable algorithm

These steps use the input names from section 2. They give the same result as
the embedded code in section 10.

1. Collect every element whose `containerTag` is one of `div`, `section`,
   `article`, `aside`, `main`, `figure`, `form`, `fieldset`, `details`, `li`.
2. Drop a container that is under the skip selector: `table`, `select`,
   `datalist`, `nav`, `menu`, the roles `navigation`, `menu`, `menubar`,
   `listbox`, `grid`, `tablist`, `radiogroup`, or `aria-hidden`.
3. Read `containerStyle`. A container is card-like only when the gate
   `(hasShadow OR hasBorder) AND (hasRadius OR hasBackground)` is true:
   - `hasShadow`: `box-shadow` is not `none` and not empty.
   - `hasBorder`: at least 3 of the 4 border side widths are at or above
     1.0 px.
   - `hasRadius`: `border-radius` parses to a number above 0.
   - `hasBackground`: `background-color` parses to a color whose alpha is
     above 0.1.
   Drop a container that is not card-like.
4. Drop a container that is not visible. Static: `display` is `none`.
   Browser: the container does not paint (the text paint gate).
5. Read the `descendants` of each container. Drop the container when it has
   more than 250 descendants.
6. For each descendant in document order, drop it when:
   - an inner container owns it (an ancestor between it and the container is
     itself a collected container), or
   - it is under the skip selector, or
   - its class matches the icon regex: `icon`, `material-symbols`, or a
     standalone `fa` / `fas` / `far` / `fab` / `fad` token, or
   - it is not visible (same rule as step 4).
7. Read the `directText` of each kept descendant. Keep it only when its
   length is 4 to 48 UTF-16 code units and it contains a letter `[a-zA-Z]`.
8. Compute the `signature` of each kept descendant: walk from the container
   down to the descendant, one hop at a time. For each hop take
   `tag.sortedClasses`; sort the class tokens by UTF-16 code unit and join
   them with `.`. Drop a class token that carries a generated id (a `-` or
   `_` separated part of 4 or more hex digits with at least one decimal
   digit). With no classes the hop is the bare tag. Join the hops with `>`.
9. Group the kept descendants by identical `directText`, in first-seen order.
10. Charge a group when it has at least 3 occurrences and at least 3 distinct
    `signature` values. Every charged group is one finding. Tie-break:
    groups are reported in first-seen order, and the message text is cut to
    the first 40 UTF-16 code units.

Finding message: `"{text}" rendered {n}x in distinct spots inside {selector}`,
where `{n}` is the occurrence count.

## 5. Result JSON

```json
{
  "check": "repeated-container-text",
  "surface": "browser",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "repeated-container-text",
      "severity": "warning",
      "message": "\"Learn more\" rendered 3x in distinct spots inside .card",
      "selector": ".card",
      "file": "index.html",
      "line": 0,
      "snippet": "Learn more",
      "values": {
        "text": "Learn more",
        "occurrences": 3,
        "distinctSignatures": 3
      },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. The fixture
`tests/fixtures/antipatterns/repeated-container-text.html` holds 2 findings.

```html
<div class="card" style="border: 1px solid #e2e8f0; border-radius: 12px;">
  <div class="header"><span>Learn more</span></div>
  <div class="body"><p>Learn more</p></div>
  <div class="footer"><a>Learn more</a></div>
</div>
```

The same text appears in three different structural spots inside one
card-like container. It flags.

Should pass. The fixture
`tests/fixtures/antipatterns/repeated-container-text-carousel.html` is the
pass counterpart. A carousel whose parked slides carry the same label repeats
nothing on screen, so the browser engine does not report it. A container
where the same text appears in fewer than three distinct spots does not flag.

```html
<div class="card" style="border: 1px solid #e2e8f0; border-radius: 12px;">
  <div class="header"><span>Pricing</span></div>
  <div class="body"><p>Plans start at $10 per month.</p></div>
</div>
```

The text does not repeat. It passes.

Verified against: fixture `tests/fixtures/antipatterns/repeated-container-text.html`; golden `tests/oracle/golden/detect-fixture-json-repeated-container-text-html.json` (two findings).

## 7. Source fidelity

The pure law is `collect_repeated_container_text_findings` in
`crates/core/src/browser/text_collectors.rs`, plus the container predicate
`is_repeated_text_container` in `crates/core/src/checks/text_rules.rs`. The
static twin is `check_repeated_container_text_from_doc` in
`crates/html/src/page.rs`. The shared selectors and tag sets live in
`crates/foundation/src/rules/text.rs`. Both engines share the same gates and
the same 3-by-3 charge rule. The code is embedded in section 10.

## 8. Runner and fallback

The runner's `detect` verb returns the common `CheckResult`. With no runner,
write a small script with `scraper` and `selectors` that finds the container
tags, walks their descendants, groups by text, and applies the 3-by-3 rule.
For a live page, use `playwright` or `puppeteer` and add the paint gate. The
script cannot prove which slots render on one screen on the static surface;
it proves the tree structure and the repeated text.

Runnable fallback, static HTML surface:

```python
#!/usr/bin/env python3
"""repeated-container-text on an HTML file. Uses BeautifulSoup (bs4).

It reads inline `style` attributes only, not a resolved cascade, and it
treats `display: none` as the visibility stand-in. It cannot run the browser
paint gate, so a carousel whose parked slides repeat one label may report
where the browser passes.
"""
import json, re, sys
from bs4 import BeautifulSoup

CONTAINER_TAGS = {"div", "section", "article", "aside", "main",
                  "figure", "form", "fieldset", "details", "li"}
ICON_RE = re.compile(r"icon|material-symbols|(?:^|\s)fa[srlbd]?(?:\s|-|$)", re.I)
ALPHA_RE = re.compile(r"[a-zA-Z]")
SKIP_TAGS = {"table", "select", "datalist", "nav", "menu"}
SKIP_ROLES = {"navigation", "menu", "menubar", "listbox", "grid", "tablist",
              "radiogroup"}


def under_skip(el):
    node = el
    while node is not None:
        if node.name in SKIP_TAGS:
            return True
        if (node.get("role") or "").lower() in SKIP_ROLES:
            return True
        if node.get("aria-hidden") == "true":
            return True
        node = node.parent
    return False


def id_like(token):
    for part in re.split(r"[-_]", token):
        if (len(part) >= 4
                and all(c in "0123456789abcdefABCDEF" for c in part)
                and any(c.isdigit() for c in part)):
            return True
    return False


def sorted_classes(el):
    raw = el.get("class") or ""
    toks = [t for t in re.split(r"\s+", raw) if t and not id_like(t)]
    toks.sort(key=lambda s: s.encode("utf-16-le"))
    return ".".join(toks)


def visible(el):
    style = re.sub(r"\s+", " ", el.get("style") or "").lower()
    return "display: none" not in style


def parse_px(v):
    m = re.match(r"^([0-9.]+)px$", (v or "").strip())
    return float(m.group(1)) if m else None


def parse_alpha(v):
    v = (v or "").strip().lower()
    if v.startswith("#") and len(v) == 9:
        try:
            return int(v[7:9], 16) / 255.0
        except ValueError:
            return None
    m = re.search(r"rgba?\(([^)]+)\)", v)
    if not m:
        return 1.0
    parts = [p.strip() for p in m.group(1).split(",")]
    return float(parts[3]) if len(parts) == 4 else 1.0


def decl(style, prop):
    for part in style.split(";"):
        if ":" in part:
            k, _, val = part.partition(":")
            if k.strip().lower() == prop:
                return val.strip()
    return None


def is_card_like(style_str):
    style = (style_str or "").lower()
    shadow = decl(style, "box-shadow") or ""
    has_shadow = bool(shadow) and shadow.strip() != "none"
    sides = 0
    for side in ["top", "right", "bottom", "left"]:
        w = parse_px(decl(style, f"border-{side}-width"))
        if w is not None and w >= 1.0:
            sides += 1
    has_border = sides >= 3
    radius = parse_px(decl(style, "border-radius"))
    has_radius = radius is not None and radius > 0.0
    bg = decl(style, "background-color") or ""
    has_bg = parse_alpha(bg) is not None and parse_alpha(bg) > 0.1
    return (has_shadow or has_border) and (has_radius or has_bg)


def signature(container, el):
    hops = []
    cur = el
    while cur is not None and cur != container:
        cls = sorted_classes(cur)
        hops.append(f"{cur.name}.{cls}" if cls else cur.name)
        cur = cur.parent
    return ">".join(reversed(hops))


def utf16_len(s):
    return len(s.encode("utf-16-le")) // 2


def run(path):
    with open(path, encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    containers = []
    for el in soup.find_all(True):
        if el.name not in CONTAINER_TAGS:
            continue
        if under_skip(el):
            continue
        if not is_card_like(el.get("style")):
            continue
        containers.append(el)
    findings = []
    for container in containers:
        if not visible(container):
            continue
        descendants = [d for d in container.find_all(True)
                       if any(a is container for a in d.parents)]
        if len(descendants) > 250:
            continue
        groups = {}
        for d in descendants:
            if any(a in containers and a is not container for a in d.parents):
                continue
            if under_skip(d):
                continue
            if ICON_RE.search(d.get("class") or ""):
                continue
            if not visible(d):
                continue
            direct = re.sub(r"\s+", " ", d.get_text("", strip=False)).strip()
            if not direct or not (4 <= utf16_len(direct) <= 48):
                continue
            if not ALPHA_RE.search(direct):
                continue
            groups.setdefault(direct, []).append(signature(container, d))
        for text, sigs in groups.items():
            if len(sigs) < 3 or len(set(sigs)) < 3:
                continue
            findings.append({
                "check": "repeated-container-text",
                "severity": "warning",
                "message": f'"{text[:40]}" rendered {len(sigs)}x in distinct spots inside {container.name}',
                "selector": container.name,
                "values": {"text": text, "occurrences": len(sigs),
                           "distinctSignatures": len(set(sigs))},
                "advisory": False,
            })
    result = {"check": "repeated-container-text", "surface": "html",
              "target": path, "status": "fail" if findings else "pass",
              "severity": "warning", "findings": findings,
              "inputs": {}, "evidence": {}, "notes": []}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
```

## 9. Limits

- The check reads only card-like containers. A repeated label in a plain
  unstyled block is not read.
- The same text in the same structural spot is not a violation; it needs
  three distinct signatures.
- The browser engine drops text that is not painted, so a carousel with the
  same label on every slide passes when only one slide shows.
- The direct text is cleaned inline text; a descendant whose text lives only
  in child nodes is read through the same cleaner.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/foundation/src/rules/text.rs:34-40
/// JS: checks.mjs#REPEATED_TEXT_SKIP_SELECTOR.
pub const REPEATED_TEXT_SKIP_SELECTOR: &str = "table,select,datalist,nav,menu,[role=\"navigation\"],[role=\"menu\"],[role=\"menubar\"],[role=\"listbox\"],[role=\"grid\"],[role=\"tablist\"],[role=\"radiogroup\"],[aria-hidden=\"true\"]";

/// JS: checks.mjs#REPEATED_TEXT_CONTAINER_TAGS.
pub const REPEATED_TEXT_CONTAINER_TAGS: &[&str] = &[
    "div", "section", "article", "aside", "main", "figure", "form", "fieldset", "details", "li",
];
```

```rust
// crates/core/src/checks/text_rules.rs:77-87,435-441,555-578
fn is_card_like_from_props(
    has_shadow: bool,
    has_border: bool,
    has_radius: bool,
    has_bg: bool,
) -> bool {
    if !has_shadow && !has_border {
        return false;
    }
    has_radius || has_bg
}

pub fn is_id_like_class(token: &str) -> bool {
    token.split(['-', '_']).any(|part| {
        part.len() >= 4
            && part.bytes().all(|b| b.is_ascii_hexdigit())
            && part.bytes().any(|b| b.is_ascii_digit())
    })
}

pub fn is_repeated_text_container(style: Option<&dyn StyleMap>) -> bool {
    let Some(style) = style else { return false };
    let box_shadow = style.prop("boxShadow");
    let has_shadow = matches!(box_shadow.as_deref(), Some(v) if v != "none" && !v.is_empty());
    let border_sides = ["Top", "Right", "Bottom", "Left"]
        .iter()
        .filter(|side| {
            let w = parse_float(
                &style
                    .prop(&format!("border{}Width", side))
                    .unwrap_or_default(),
            );
            let w = if num_truthy(w) { w } else { 0.0 };
            w >= 1.0
        })
        .count();
    let has_border = border_sides >= 3;
    let radius = parse_float(&style.prop("borderRadius").unwrap_or_default());
    let has_radius = num_truthy(radius) && radius > 0.0;
    let bgc = style.prop("backgroundColor");
    let bg = color::parse_rgb(bgc.as_deref()).or_else(|| color::parse_any_color(bgc.as_deref()));
    let has_bg = matches!(bg, Some(c) if c.alpha_or_one() > 0.1);
    is_card_like_from_props(has_shadow, has_border, has_radius, has_bg)
}
```

```rust
// crates/core/src/browser/text_collectors.rs:941-1078
static ICON_CLASS_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        "{icon}|{ms}|(?:^|{ws}){fa}[srlbdSRLBD]?(?:{ws}|-|$)",
        icon = js::ci("icon"),
        ms = js::ci("material-symbols"),
        fa = js::ci("fa"),
        ws = js::WS
    ))
    .expect("ICON_CLASS_RE")
});
static ALPHA_RE: Lazy<Regex> = Lazy::new(|| Regex::new("[a-zA-Z]").expect("ALPHA_RE"));

pub fn collect_repeated_container_text_findings(
    dom: &dyn Dom,
    is_visible: &dyn Fn(ElId) -> bool,
) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let mut containers: Vec<ElId> = Vec::new();
    for el in dom.query_all(None, "*").unwrap_or_default() {
        if !REPEATED_TEXT_CONTAINER_TAGS.contains(&tag_lower(dom, el).as_str()) {
            continue;
        }
        if super::dom::closest_or_none(dom, el, REPEATED_TEXT_SKIP_SELECTOR).is_some() {
            continue;
        }
        let style = ElStyle { dom, el };
        if !is_repeated_text_container(Some(&style)) {
            continue;
        }
        containers.push(el);
    }

    for &container in &containers {
        if !is_visible(container) {
            continue;
        }
        let descendants = dom.query_all(Some(container), "*").unwrap_or_default();
        if descendants.len() > 250 {
            continue;
        }
        // text -> signatures, in first-seen order (JS Map).
        let mut groups: Vec<(String, Vec<String>)> = Vec::new();
        for &d in &descendants {
            let mut anc = dom.parent(d);
            let mut owned_by_inner = false;
            while let Some(a) = anc {
                if a == container {
                    break;
                }
                if containers.contains(&a) {
                    owned_by_inner = true;
                    break;
                }
                anc = dom.parent(a);
            }
            if owned_by_inner {
                continue;
            }
            if super::dom::closest_or_none(dom, d, REPEATED_TEXT_SKIP_SELECTOR).is_some() {
                continue;
            }
            if ICON_CLASS_RE.is_match(&dom.attr(d, "class").unwrap_or_default()) {
                continue;
            }
            if !is_visible(d) {
                continue;
            }
            let direct = clean_inline_text(dom, d);
            let len = utf16_len(&direct);
            if !(4..=48).contains(&len) {
                continue;
            }
            if !ALPHA_RE.is_match(&direct) {
                continue;
            }
            let mut sig: Vec<String> = Vec::new();
            let mut cur = Some(d);
            while let Some(c) = cur {
                if c == container {
                    break;
                }
                let raw = dom.attr(c, "class").unwrap_or_default();
                let raw_cls = js::trim(&raw);
                let mut cls: Vec<&str> = if raw_cls.is_empty() {
                    Vec::new()
                } else {
                    WS_RE
                        .split(raw_cls)
                        .filter(|s| !s.is_empty() && !crate::checks::text_rules::is_id_like_class(s))
                        .collect()
                };
                cls.sort_by(|a, b| a.encode_utf16().cmp(b.encode_utf16()));
                let cls = cls.join(".");
                sig.push(if cls.is_empty() {
                    tag_lower(dom, c)
                } else {
                    format!("{}.{}", tag_lower(dom, c), cls)
                });
                cur = dom.parent(c);
            }
            let joined = sig.join(">");
            match groups.iter_mut().find(|(t, _)| *t == direct) {
                Some((_, sigs)) => sigs.push(joined),
                None => groups.push((direct, vec![joined])),
            }
        }
        for (text, sigs) in &groups {
            if sigs.len() < 3 {
                continue;
            }
            let mut distinct: Vec<&String> = Vec::new();
            for s in sigs {
                if !distinct.contains(&s) {
                    distinct.push(s);
                }
            }
            if distinct.len() < 3 {
                continue;
            }
            findings.push(RuleHit::new(
                "repeated-container-text",
                format!(
                    "\"{}\" rendered {}× in distinct spots inside {}",
                    slice_utf16_prefix(text, 40),
                    sigs.len(),
                    class_selector(dom, container)
                ),
            ));
        }
    }
    findings
}
```

```rust
// crates/html/src/page.rs:508-636
static ICON_CLASS_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        r"(?i)icon|material-symbols|(?:^|{ws})fa[srlbd]?(?:{ws}|-|$)",
        ws = js::WS
    ))
    .expect("ICON_CLASS_RE")
});
static ALPHA_RE: Lazy<Regex> = Lazy::new(|| Regex::new("[a-zA-Z]").expect("ALPHA_RE"));

fn is_visible(el: &StaticElement<'_>) -> bool {
    sv(el.style(), "display") != "none"
}

pub fn check_repeated_container_text_from_doc(doc: &StaticDocument) -> Vec<RuleHit> {
    let mut findings = Vec::new();
    let mut containers: Vec<StaticElement<'_>> = Vec::new();
    let mut container_set: HashSet<ego_tree::NodeId> = HashSet::new();
    for el in doc.query_selector_all("*") {
        if !REPEATED_TEXT_CONTAINER_TAGS.contains(&el.tag_lower().as_str()) {
            continue;
        }
        if el.closest(REPEATED_TEXT_SKIP_SELECTOR).is_some() {
            continue;
        }
        if !is_repeated_text_container(Some(&StyleRef(el.style()))) {
            continue;
        }
        containers.push(el);
        container_set.insert(el.id());
    }

    for container in &containers {
        if !is_visible(container) {
            continue;
        }
        let descendants = container.query_selector_all("*");
        if descendants.len() > 250 {
            continue;
        }
        // text -> signatures, in first-seen order.
        let mut groups: Vec<(String, Vec<String>)> = Vec::new();
        for d in &descendants {
            let mut anc = d.parent_element();
            let mut owned_by_inner = false;
            while let Some(a) = anc {
                if a == *container {
                    break;
                }
                if container_set.contains(&a.id()) {
                    owned_by_inner = true;
                    break;
                }
                anc = a.parent_element();
            }
            if owned_by_inner {
                continue;
            }
            if d.closest(REPEATED_TEXT_SKIP_SELECTOR).is_some() {
                continue;
            }
            if ICON_CLASS_RE.is_match(d.get_attribute("class").unwrap_or("")) {
                continue;
            }
            if !is_visible(d) {
                continue;
            }
            let direct = crate::adapters::clean_inline_text(d);
            let len = utf16_len(&direct);
            if !(4..=48).contains(&len) {
                continue;
            }
            if !ALPHA_RE.is_match(&direct) {
                continue;
            }
            let mut sig: Vec<String> = Vec::new();
            let mut cur = Some(*d);
            while let Some(c) = cur {
                if c == *container {
                    break;
                }
                let raw_cls = js::trim(c.get_attribute("class").unwrap_or(""));
                let mut cls: Vec<&str> = if raw_cls.is_empty() {
                    Vec::new()
                } else {
                    WS_RE
                        .split(raw_cls)
                        .filter(|s| !s.is_empty() && !impeccable_core::checks::text_rules::is_id_like_class(s))
                        .collect()
                };
                cls.sort_by(|a, b| a.encode_utf16().cmp(b.encode_utf16()));
                let cls = cls.join(".");
                sig.push(if cls.is_empty() {
                    c.tag_lower()
                } else {
                    format!("{}.{}", c.tag_lower(), cls)
                });
                cur = c.parent_element();
            }
            let joined = sig.join(">");
            match groups.iter_mut().find(|(t, _)| *t == direct) {
                Some((_, sigs)) => sigs.push(joined),
                None => groups.push((direct, vec![joined])),
            }
        }
        for (text, sigs) in &groups {
            if sigs.len() < 3 {
                continue;
            }
            let distinct: HashSet<&String> = sigs.iter().collect();
            if distinct.len() < 3 {
                continue;
            }
            findings.push(RuleHit::new(
                "repeated-container-text",
                format!(
                    "\"{}\" rendered {}× in distinct spots inside {}",
                    slice_utf16_prefix(text, 40),
                    sigs.len(),
                    class_selector(container)
                ),
            ));
        }
    }
    findings
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/browser/text_collectors.rs`,
`crates/core/src/checks/text_rules.rs`, `crates/html/src/page.rs`,
`crates/foundation/src/rules/text.rs`.
