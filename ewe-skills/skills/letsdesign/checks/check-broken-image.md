---
id: broken-image
name: Broken or placeholder image
category: quality
severity: warning
engines: [regex, static-html]
surfaces: [server, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/detect/src/regex_matchers.rs
  adapters: crates/html/src/adapters.rs, crates/html/src/engine.rs
  fixtures: none
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Broken or placeholder image

## 1. The law

An image tag must carry a usable source. The check flags an `<img>` element
whose `src` is empty, missing, or the placeholder `#`, when no other
attribute supplies a source. Category: quality. Severity: warning. This
matters because a missing source ships as a broken-image box. The source says
to use a real image, a generated asset, or to remove the tag.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| tag text | string | The `<img>` start tag, for the attribute scan. |
| attributes | list of name and value | The element attributes, for the source test. |
| `src` | string | The `src` attribute value, when present. |
| file extension | string | The source file extension, to read dynamic bindings and spreads. |

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body. The regex engine uses
`find_broken_images` in `crates/detect/src/regex_matchers.rs`, which scans the
markup context for real `<img` start tags and keeps the ones where
`image_source_is_missing` answers true. Use `scraper` or `html5ever` to parse
the tag if you reimplement it.

### 3.2 Live browser

The source has no browser adapter for this rule. A live page can read the
same declared attributes with `document.querySelectorAll("img")` and each
element's `src` and `srcset`, but that is a reimplementation, not the source
rule. A runtime load failure such as a 404 is not part of this rule's static
gate.

### 3.3 HTML or SVG file

Parse the file with `html5ever`. The static engine maps `("broken-image",
"img")` in `crates/html/src/engine.rs` and calls `check_element_broken_image`
in `crates/html/src/adapters.rs`. Limits: no network, so a 404 on a real URL
is not detected. Only the declared value is read.

### 3.4 Mobile, Kotlin, or Swift file

The rule has a native analogue, but Impeccable has no native detector.

- SwiftUI: an `Image` or `AsyncImage` with an empty or placeholder `URL`.
- UIKit: a `UIImageView` with a `nil` image and a placeholder color.
- Jetpack Compose: an `Image` with a missing or placeholder painter.
- Flutter: an `Image.network` with an empty or placeholder URL.
- React Native: an `Image` with an empty `source`.

A source read can name an empty or placeholder source. It cannot prove the
network result. Point to `../guidance/mobile-extraction.md` for the shared
method.

## 4. Evaluation

`check_element_broken_image` in `crates/html/src/adapters.rs`:

1. Pass when any attribute both names a source and holds a non-empty value
   that is not `#`. `names_image_source` in `crates/detect/src/regex_matchers.rs`
   accepts `src`, `srcset`, `ngSrc`, a binding of one (`:src`,
   `v-bind:src`, `[src]`, `[attr.src]`, `bind:src`), and aliases such as
   `data-src`.
2. When no source attribute has a value, look at `src`. When `src` is absent,
   report `"<img> with no src attribute"`.
3. When `src` is present but empty or `#`, report `"<img src=\"{value}\">"`.

The regex engine `image_source_is_missing` adds the dynamic-binding rule: a
source bound to an expression cannot establish a missing source statically,
so it is not flagged. A Svelte or Astro shorthand `{src}` or `{...}`, a JSX
spread `{...}`, and a Vue `:src` or `v-bind` are all treated as unknown, not
missing. The tag window is at most 8 kilobytes.

- Pass: a usable source attribute exists, or the source is dynamically bound.
- Fail: no usable source, an empty `src`, or a `#` placeholder. Severity:
  warning.

### Portable algorithm

Inputs: `tag text` (string), `attributes` (list of name and value), `src`
(string), `file extension` (string).

1. Walk the `<img>` start tag from left to right, past the `<img` opener. A
   window of at most 8 kilobytes is read; anything past that is ignored.
2. Decide whether an attribute name is a source. Strip an Angular `[...]`
   bracket pair, then `[attr.]`. Take the part before the first `.`. The base
   is a source when it equals `src`, `srcset`, or `ngSrc` without case
   sensitivity, or when its last segment after a `:` or `-` is one of those.
3. A template expression `{...}` inside the tag is read first. In a `.svelte`
   or `.astro` file, `{src}`, `{srcset}`, or any `{...}` spread is a bound
   source: present, pass. In a `.jsx`, `.tsx`, or `.js` file, a `{...}`
   spread is a bound source: present, pass. Any other expression is skipped.
4. In a `.vue` file, a source attribute with a `:` directive, or a `v-bind`
   directive, is a bound source: present, pass.
5. A source attribute with no `=` but a directive (`bind:src`) is a bound
   source: present, pass. A source attribute with no `=` and no directive is
   read as empty.
6. Read the value of a static attribute. A quoted value is its text. An
   unquoted value is the token up to the next space or `>`. A `{...}` value is
   a bound source: present, pass.
7. A source attribute whose value is non-empty and not `#`: present, pass.
   A source attribute whose value is empty or `#` does not pass; keep walking.
8. After every attribute: no usable source exists. The tag is missing.
   When the element has no `src` attribute, the finding is
   `"<img> with no src attribute"`. When `src` exists but is empty or `#`, the
   finding is `<img src="{value}">`.

Pass: step 3, 4, 5, 6 (expression), or 7 passes. Fail: step 8. Severity:
warning. A 404 on a real URL is not part of this gate.

## 5. Result JSON

```json
{
  "check": "broken-image",
  "surface": "server",
  "target": "index.html",
  "status": "fail",
  "severity": "warning",
  "findings": [
    {
      "check": "broken-image",
      "severity": "warning",
      "message": "An image tag has no usable source.",
      "selector": "img",
      "file": "index.html",
      "line": 4,
      "snippet": "<img src=\"#\">",
      "values": { "src": "#", "missing": false },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

`values.missing` means the `src` attribute itself is absent. A present but
empty or `#` placeholder `src` prints `missing: false` and carries the value
in `values.src`; a tag with no `src` attribute prints `missing: true` and
`values.src: null`.

## 6. Examples

Should flag.

```html
<img alt="Product">
```

```html
<img src="">
```

```html
<img src="#">
```

Should pass.

```html
<img src="a.png">
```

```html
<img srcset="a.png 1x, a@2x.png 2x" alt="Product">
```

The source has no fixture for this rule. The matcher test in
`crates/detect/src/regex_matchers.rs` records: `run("broken-image", "<img
alt=x>")` returns the tag, and `run("broken-image", "<img src=\"a.png\">")`
returns nothing.

Verified against: no antipattern fixture and no detect golden; the source tests `crates/detect/tests/broken_image_source.rs` and `crates/html/tests/broken_image.rs` cover the rule.

## 7. Source fidelity

Rust logic: `find_broken_images`, `image_source_is_missing`, and
`names_image_source` in `crates/detect/src/regex_matchers.rs`. Static HTML
adapter: `check_element_broken_image` in `crates/html/src/adapters.rs`, wired
by `("broken-image", "img")` in `crates/html/src/engine.rs`. The source says
the Rust and JavaScript (JS) implementations must stay faithful. No known
difference is marked for this rule. The code is embedded in section 10.

## 8. Runner and fallback

The runner runs `impeccable detect` on a file, which uses the regex engine
and the static HTML engine. When there is no runner, the runnable script below
uses Node.js, needs no library, applies the portable algorithm, and prints the
`CheckResult` as JavaScript Object Notation (JSON). It reads the HyperText
Markup Language (HTML) on standard input and takes the file extension (for
example `.svelte`, `.vue`, `.jsx`, or `.html`) as its first argument, so the
dynamic-binding and spread rules run against the framework the file is
written in. It reads only declared attributes and cannot detect a 404 on a
real URL.

```javascript
#!/usr/bin/env node
// Fallback for broken-image. Node.js, no external libraries.
// Reads HTML on stdin, takes the file extension as argv[2], and prints the
// CheckResult JSON.
const fs = require("fs");
const ext = process.argv[2] || ".html";

function namesImageSource(name) {
  const isSource = (n) =>
    n.toLowerCase() === "src" ||
    n.toLowerCase() === "srcset" ||
    n.toLowerCase() === "ngsrc";
  let base = name;
  if (base.startsWith("[") && base.endsWith("]")) {
    base = base.slice(1, -1);
    if (base.startsWith("attr.")) base = base.slice(5);
  }
  base = base.split(".")[0];
  if (isSource(base)) return true;
  const last = base.split(/[:-]/).pop() || "";
  return isSource(last);
}

function tagIsMissing(tag, ext) {
  const shorthand = ext === ".svelte" || ext === ".astro";
  const vue = ext === ".vue";
  const bytes = tag;
  let p = 4; // skip "<img"
  const matchingClose = (s, i) => {
    let depth = 1;
    for (let j = i + 1; j < s.length; j++) {
      if (s[j] === "{") depth++;
      else if (s[j] === "}") depth--;
      if (depth === 0) return j;
    }
    return -1;
  };
  while (p < bytes.length) {
    while (p < bytes.length && (/\s/.test(bytes[p]) || bytes[p] === "/")) p++;
    if (p >= bytes.length || bytes[p] === ">") break;
    if (bytes[p] === "{") {
      const close = matchingClose(bytes, p);
      if (close === -1) return false;
      const expression = bytes.slice(p + 1, close).trim();
      if (shorthand && (expression === "src" || expression === "srcset" || expression.startsWith("..."))) {
        return false;
      }
      if (["jsx", "tsx", "js"].includes(ext.slice(1)) && expression.startsWith("...")) {
        return false;
      }
      p = close + 1;
      continue;
    }
    const start = p;
    while (p < bytes.length && !/\s/.test(bytes[p]) && !["=", ">", "/"].includes(bytes[p])) p++;
    const name = bytes.slice(start, p);
    while (p < bytes.length && /\s/.test(bytes[p])) p++;
    const source = namesImageSource(name);
    const directive = name.includes(":");
    if (vue && ((source && directive) || name === "v-bind")) return false;
    if (p >= bytes.length || bytes[p] !== "=") {
      if (source && directive) return false;
      continue;
    }
    p += 1;
    while (p < bytes.length && /\s/.test(bytes[p])) p++;
    const valueStart = p;
    let value;
    if (p < bytes.length && (bytes[p] === "'" || bytes[p] === '"')) {
      const quote = bytes[p];
      p += 1;
      const s = p;
      while (p < bytes.length && bytes[p] !== quote) p++;
      value = bytes.slice(s, p);
      p = Math.min(p + 1, bytes.length);
    } else if (p < bytes.length && bytes[p] === "{") {
      p = Math.max(matchingClose(bytes, p) + 1, bytes.length);
      value = null;
    } else {
      while (p < bytes.length && !/\s/.test(bytes[p]) && bytes[p] !== ">") p++;
      value = bytes.slice(valueStart, p);
    }
    const empty = value != null && (value.trim() === "" || value.trim() === "#");
    if (source && !empty) return false;
  }
  return true;
}

const html = fs.readFileSync(0, "utf8");
const imgRe = /<img\b[^>]*>/gi;
const findings = [];
for (const match of html.matchAll(imgRe)) {
  const tag = match[0];
  const hasUsable = [...tag.matchAll(/([:\-A-Za-z0-9\[\].]+)\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/g)]
    .some(([, name, rawValue]) => {
      const value = rawValue.replace(/^["']|["']$/g, "");
      return namesImageSource(name) && value.trim() !== "" && value.trim() !== "#";
    });
  if (hasUsable) continue;
  if (!tagIsMissing(tag, ext)) continue;
  // Anchor the name: a source attribute only reads as `src` when the token
  // itself is `src`, never a name like `data-src` whose last segment is
  // `src`.
  const srcMatch = tag.match(/(?:^|\s)(src)\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/i);
  const srcValue = srcMatch ? srcMatch[2].replace(/^["']|["']$/g, "") : null;
  const snippet = srcMatch
    ? `<img src="${srcValue}">`
    : "<img> with no src attribute";
  findings.push({
    check: "broken-image",
    severity: "warning",
    message: "An image tag has no usable source.",
    selector: "img",
    file: "stdin",
    line: 0,
    snippet,
    values: { src: srcValue, missing: !srcMatch },
    advisory: false,
  });
}
console.log(JSON.stringify({
  check: "broken-image",
  surface: "server",
  target: "stdin",
  status: findings.length ? "fail" : "pass",
  severity: "warning",
  findings,
  inputs: {},
  evidence: {},
  notes: [],
}, null, 2));
```

## 9. Limits

- A 404 on a real URL is not detected. Only the declared value is read.
- A source bound to a variable or a spread is treated as unknown, so the
  check cannot flag it even when the variable is empty at runtime.
- A `<picture>` fallback or a lazy-loading alias is read only when the
  attribute name is recognized as a source.
- The static engine reads the tag text, not the network or the rendered box.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.
`find_broken_images_in_line` (`crates/detect/src/regex_matchers.rs:2423-2461`)
walks the shared markup-context index, keeps each real `<img` start tag, and
calls `image_source_is_missing` on it; the index itself is the scanner
framework and is not quoted here.

```rust
// crates/detect/src/regex_matchers.rs:1756-1817
pub(crate) fn image_source_is_missing(tag: &str, ext: &str) -> bool {
    let shorthand = matches!(ext, ".svelte" | ".astro");
    let vue = ext == ".vue";
    let b = tag.as_bytes();
    let mut p = 4; // <img
    while p < b.len() {
        while p < b.len() && (b[p].is_ascii_whitespace() || b[p] == b'/') { p += 1; }
        if p >= b.len() || b[p] == b'>' { break; }
        if b[p] == b'{' {
            let Some(close) = matching_close(b, p) else { return false; };
            let expression = tag[p + 1..close].trim();
            if shorthand && (matches!(expression, "src" | "srcset") || expression.starts_with("...")) {
                return false;
            }
            // JSX spreads also leave the source unknown.
            if matches!(ext, ".jsx" | ".tsx" | ".js") && expression.starts_with("...") {
                return false;
            }
            p = close + 1;
            continue;
        }
        let start = p;
        while p < b.len() && !b[p].is_ascii_whitespace() && !matches!(b[p], b'=' | b'>' | b'/') { p += 1; }
        let name = &tag[start..p];
        while p < b.len() && b[p].is_ascii_whitespace() { p += 1; }
        let source = names_image_source(name);
        let directive = name.contains(':');
        if vue && ((source && directive) || name == "v-bind") {
            return false;
        }
        if p >= b.len() || b[p] != b'=' {
            // Svelte `bind:src` alone is shorthand for `bind:src={src}`;
            // a bare `src` is still empty.
            if source && directive { return false; }
            continue;
        }
        p += 1;
        while p < b.len() && b[p].is_ascii_whitespace() { p += 1; }
        let value_start = p;
        let value = if p < b.len() && matches!(b[p], b'\'' | b'"') {
            let quote = b[p];
            p += 1;
            let start = p;
            while p < b.len() && b[p] != quote { p += 1; }
            let value = &tag[start..p];
            p = (p + 1).min(b.len());
            Some(value)
        } else if p < b.len() && b[p] == b'{' {
            p = matching_close(b, p).map(|close| close + 1).unwrap_or(b.len());
            None
        } else {
            while p < b.len() && !b[p].is_ascii_whitespace() && b[p] != b'>' { p += 1; }
            Some(&tag[value_start..p])
        };
        // Any source with a value, or bound to an expression, is present.
        let empty = value.is_some_and(|v| v.trim().is_empty() || v.trim() == "#");
        if source && !empty {
            return false;
        }
    }
    true
}
```

```rust
// crates/detect/src/regex_matchers.rs:1823-1841
pub fn names_image_source(name: &str) -> bool {
    let is_source = |n: &str| {
        n.eq_ignore_ascii_case("src")
            || n.eq_ignore_ascii_case("srcset")
            || n.eq_ignore_ascii_case("ngSrc")
    };
    let name = match name.strip_prefix('[').and_then(|n| n.strip_suffix(']')) {
        Some(inner) => inner.strip_prefix("attr.").unwrap_or(inner),
        None => name,
    };
    let base = name.split('.').next().unwrap_or(name);
    is_source(base)
        || base
            .rsplit_once(|c| c == ':' || c == '-')
            .is_some_and(|(_, last)| is_source(last))
}

/// How far a tag may run past its `<img`, so an unclosed one costs little.
const MAX_IMG_TAG_BYTES: usize = 8 * 1024;
```

```rust
// crates/html/src/adapters.rs:1534-1555 (static HTML adapter)
pub fn check_element_broken_image(el: &StaticElement<'_>) -> Vec<RuleHit> {
    if el.attributes().any(|(name, value)| {
        let value = js::trim(value);
        impeccable_detect::regex_matchers::names_image_source(name)
            && !value.is_empty()
            && value != "#"
    }) {
        return Vec::new();
    }
    let Some(src) = el.get_attribute("src") else {
        return vec![RuleHit::new(
            "broken-image",
            "<img> with no src attribute".to_string(),
        )];
    };
    vec![RuleHit::new(
        "broken-image",
        format!("<img src=\"{}\">", src),
    )]
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/detect/src/regex_matchers.rs`,
`crates/html/src/adapters.rs`, `crates/html/src/engine.rs`.
