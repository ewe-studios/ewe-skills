# DESIGN.md

`DESIGN.md` is the design system record. It has two layers:

1. A YAML frontmatter with machine-readable tokens. This layer is normative.
2. A Markdown body with eight canonical sections. This layer gives intent,
   named rules, and do and do not lists.

The file follows the official `DESIGN.md` format:
https://raw.githubusercontent.com/google-labs-code/design.md/main/docs/spec.md

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `crates/detect/src/design_system.rs`.

## 1. Frontmatter schema

```yaml
---
name: <project title>
description: <one-line tagline>
colors:
  primary: "#b8422e"
  neutral-bg: "#faf7f2"
typography:
  display:
    fontFamily: "Cormorant Garamond, Georgia, serif"
    fontSize: "4.5rem"
    fontWeight: 300
    lineHeight: 1
    letterSpacing: "0em"
  body:
    fontFamily: "Public Sans, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: "4px"
  md: "8px"
spacing:
  sm: "8px"
  md: "16px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.neutral-bg}"
    rounded: "{rounded.sm}"
    padding: "16px 48px"
  button-primary-hover:
    backgroundColor: "{colors.primary-deep}"
---
```

### The rules

- **Token references** use `{path.to.token}`. A component can reference a
  primitive. A primitive cannot reference another primitive.
- **Colors** accept any valid CSS color. Hex is the portable default. Keep an
  incumbent `rgb()`, `hsl()`, `oklch()`, or wide-gamut value when it is the
  project's source of truth. Do not keep two formats for one token.
- **Component sub-tokens** are limited to eight properties:
  `backgroundColor`, `textColor`, `typography`, `rounded`, `padding`, `size`,
  `height`, and `width`. A shadow, motion, focus ring, or backdrop filter does
  not fit. Put it in the sidecar.
- **Scale keys are open.** Use the names the project already uses:
  `oxblood-deep`, `surface-container-low`, `sm`, `md`. Do not rename them to a
  framework default.
- **Variants are a naming convention, not a schema.** Write
  `button-primary`, `button-primary-hover`, and `button-primary-active` as
  sibling keys.
- **Top-level groups are closed.** The schema accepts `colors`, `typography`,
  `rounded`, `spacing`, and `components`. It does not accept `motion`,
  `shadows`, or `breakpoints` at the top level. Put those in the sidecar.
- **Keep the YAML simple.** The runner parses a custom YAML subset. It accepts
  nested mappings and scalar values only. It does not accept sequence items
  (`- value`), flow collections (`[...]`, `{...}`), anchors, aliases, tags, or
  block scalars (`|`, `>`). Put a list in the sidecar JSON. See "The parser
  rule" below.

### The parser rule

The frontmatter parser is a custom subset in
`crates/detect/src/design_system.rs`. It is not `serde_yaml`. It reads one line
at a time. This table states what it supports.

| Input | Support |
|---|---|
| Nested mappings (a key, then indented keys) | Yes. |
| A scalar value after `key:` | Yes: double-quoted string, single-quoted string, `true`, `false`, `null`, `~`, integer, decimal, or plain string. |
| Blank lines and full-line `#` comments | Skipped. |
| An inline `#` comment after whitespace, outside quotes | Removed. |
| A sequence item (`- value`) | No sequence syntax. A plain `- value` line has no top-level colon, so the parser skips it. A `- key: value` line becomes a mapping key `- key`. |
| A flow sequence or mapping (`[a, b]`, `{a: b}`) | No. The text becomes one plain string. |
| An anchor (`&`), an alias (`*`), or a tag (`!`) | No. |
| A block scalar (`|`, `>`) | No. The marker becomes a plain string, and the indented lines are skipped. |
| A second `---` line inside the block | It ends the frontmatter at the first match after line 1. |
| A tab for indentation | A tab counts as one UTF-16 code unit, the same as one space. YAML normally treats a tab differently. Use spaces. |

A key line has a colon outside quotes. The text before the colon is the key.
Matching quote marks around the key are removed. The text after the colon is
the value. If the value is empty, the key opens a nested mapping. If the value
is not empty, the key gets one scalar.

A list in the frontmatter fails without a message. Write the list in the
sidecar JSON instead. The sidecar accepts arrays.

### Scalar numbers

A plain scalar becomes a number only when it matches one of two patterns:

| Pattern | Rule |
|---|---|
| `INT_RE` | `^-?[0-9]+$` |
| `FLOAT_RE` | `^-?[0-9]*\.[0-9]+$` |

`INT_RE` needs at least one digit after an optional minus. `FLOAT_RE` needs a
decimal point and at least one digit after it. The digits before the point are
optional. So `12`, `-3`, `.5`, and `-0.25` are numbers. `1.` and `.` are
strings. A matched value then goes through JavaScript `Number` conversion.

### Double-quoted escapes

A double-quoted string decodes these escapes:

| Escape | Result |
|---|---|
| `\0` | NUL (U+0000) |
| `\a` | BEL (U+0007) |
| `\b` | Backspace (U+0008) |
| `\t` | Tab (U+0009) |
| `\n` | Line feed (U+000A) |
| `\v` | Vertical tab (U+000B) |
| `\f` | Form feed (U+000C) |
| `\r` | Carriage return (U+000D) |
| `\e` | Escape (U+001B) |
| `\ ` (backslash, space) | Space (U+0020) |
| `\"` | Double quote |
| `\/` | Slash |
| `\\` | Backslash |
| `\N` | Next line (U+0085) |
| `\_` | No-break space (U+00A0) |
| `\L` | Line separator (U+2028) |
| `\P` | Paragraph separator (U+2029) |
| `\xHH` | Code point from 2 hex digits |
| `\uHHHH` | Code point from 4 hex digits |
| `\UHHHHHHHH` | Code point from 8 hex digits |

A hex escape must have exactly the stated number of hex digits. Every digit
must be ASCII hexadecimal, and the code point must be at most `0x10FFFF`. When
a hex escape fails these rules, the backslash is kept as a literal character
and parsing continues from the next character. A lone surrogate code point is
emitted as U+FFFD, because a Rust `char` cannot hold a surrogate.

## 2. The eight body sections

Use these headings, in this order. Omit a section that has no content. Do not
rename a heading.

1. `## Overview`
2. `## Colors`
3. `## Typography`
4. `## Layout`
5. `## Elevation & Depth`
6. `## Shapes`
7. `## Components`
8. `## Do's and Don'ts`

The runner reads the frontmatter for values. The body explains where and why a
token is used. It also declares class-selector exceptions, such as "no ALL CAPS
outside the `.eyebrow` class". The parser reads backticked class selectors and
their surrounding clauses to learn which classes the document sanctions.

### Section content

- **Overview:** a named creative direction, two or three paragraphs, and a
  short key-characteristics list.
- **Colors:** group by role: Primary, Secondary, Tertiary, and Neutral. Give a
  descriptive name and a value. Omit a role the project does not have.
- **Typography:** name the display and body faces. Give the hierarchy with
  weight, size, line height, and purpose. State a line-length target when one
  is established.
- **Layout:** the grid, container, density, breakpoints, and spacing rhythm.
- **Elevation & Depth:** shadows, tonal layering, or both. State "no shadows"
  when that is the truth, and explain how depth is made instead.
- **Shapes:** radius, border, clipping, and the form language.
- **Components:** 5 to 10 components that define the system. Give shape,
  color, states, padding, and any signature behavior.
- **Do's and Don'ts:** concrete visual guardrails with exact values when they
  are established.

### Named rules

Use a named rule for a durable doctrine:

```markdown
**The One Voice Rule.** The primary accent covers no more than 10 percent of a
screen. Its rarity is the point.
```

A named rule is easy to cite and easy to audit. Aim for one to three per
section. Do not turn a surface-specific choice into a system-wide ban.

## 3. The sidecar

The frontmatter cannot hold everything. The sidecar at
`.impeccable/design.json` holds the rest. It extends the frontmatter. It does
not duplicate it.

`<design root>` is the directory that the discovery walk returns. The runner
looks for the sidecar in this order:

1. `<design root>/.impeccable/design.json`
2. `<design root>/DESIGN.json`
3. `<DESIGN.md directory>/DESIGN.json`

### Schema version 2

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
        "canonical": "oklch(52% 0.16 36)",
        "tonalRamp": ["#2a0d08", "#4a1710", "..."]
      }
    },
    "typographyMeta": {
      "display": { "displayName": "Display", "purpose": "Hero headings only." }
    },
    "roundedMeta": {
      "card": {
        "canonical": "12px",
        "value": "12px",
        "values": ["12px", "0.75rem"],
        "aliases": ["radius-card"],
        "role": "surface"
      },
      "pill": { "canonical": "999px", "role": "pill" }
    },
    "shadows": [
      {
        "name": "ambient-low",
        "value": "0 4px 24px rgba(20, 33, 43, 0.12)",
        "purpose": "The only resting shadow."
      }
    ],
    "motion": [
      {
        "name": "ease-standard",
        "value": "cubic-bezier(0.4, 0, 0.2, 1)",
        "purpose": "Default state transition."
      }
    ],
    "breakpoints": [{ "name": "sm", "value": "640px" }]
  },
  "components": [
    {
      "name": "Primary Button",
      "kind": "button",
      "refersTo": "button-primary",
      "description": "The main action on a screen.",
      "html": "<button class=\"ds-btn-primary\">SAVE</button>",
      "css": ".ds-btn-primary { background: #b8422e; color: #faf7f2; padding: 16px 48px; border: 0; border-radius: 4px; } .ds-btn-primary:hover { background: #96331f; }"
    }
  ],
  "narrative": {
    "northStar": "The Harbor Ledger",
    "overview": "A calm operations console.",
    "keyCharacteristics": ["Low chroma", "One signal color"],
    "rules": [
      { "name": "The One Voice Rule", "body": "...", "section": "colors" }
    ],
    "dos": ["Do keep the signal color rare."],
    "donts": ["Don't add a second accent."]
  }
}
```

### Sidecar rules

- **Colors:** `colorMeta` is keyed by the frontmatter token name. It can hold a
  display name, a role, a canonical color, and an eight-step tonal ramp. The
  ramp goes from dark to light at the same hue. Use the project's existing
  ramp when it has one. Otherwise synthesize it in OKLCH from about 15 percent
  to about 95 percent lightness, with lower chroma near white and black.
- **Radius:** `roundedMeta` is keyed by token name. An entry is a scalar string
  or number, or an object. An object can hold `canonical`, `value`,
  `values[]`, `aliases[]`, and `role`. Only this sidecar object can hold the
  `values` and `aliases` arrays and the `role`. The frontmatter `rounded`
  object is name to length only.
- **Shadows:** a list of name, value, and purpose. These colors join the
  shadow-color allowlist.
- **Motion:** a list of name, value, and purpose. Motion does not become a
  top-level frontmatter group.
- **Breakpoints:** a list of name and value.
- **Components:** 5 to 10 entries. The `html` and `css` fields must be
  self-contained. The live panel injects them into a shadow Document Object
  Model (DOM).
- **Component CSS:** expand framework utilities to literal CSS. Resolve design
  tokens to `var(--token)` when the page exposes them, or to a literal value
  when it does not. Inline icons as Scalable Vector Graphics (SVG). Include
  `:hover` and `:focus-visible`. Skip universal resets. Prefix every class
  with `ds-`.
- **Narrative:** copy the overview, key characteristics, named rules, do list,
  and do-not list from `DESIGN.md` verbatim. Do not reword them.

Regenerate the sidecar whenever you regenerate `DESIGN.md`. If only the
sidecar is stale, keep `DESIGN.md` and rewrite the sidecar alone.

If `DESIGN.md` is newer than the sidecar by more than 1000 milliseconds, the
runner marks the sidecar as stale. Refresh it.

## 4. Scan mode and seed mode

### Scan mode

Use scan mode when the project has code, tokens, components, or a rendered
site. Find the assets in this order:

1. CSS custom properties: `--color-`, `--font-`, `--spacing-`, `--radius-`,
   `--shadow-`, `--ease-`, `--duration-`.
2. A Tailwind configuration: `theme.extend`.
3. CSS-in-JS theme files: styled-components, emotion, vanilla-extract,
   stitches.
4. Design token files: `tokens.json`, `design-tokens.json`, Style Dictionary,
   or the W3C Design Tokens Community Group format.
5. The component library: button, card, input, navigation, dialog.
6. The global stylesheet.
7. The rendered page: sample the computed style of `body`, `h1`, `a`,
   `button`, and `.card` in a browser.

Treat the repository as a hypothesis. Confirm the qualitative language with
the user before you write it.

### Seed mode

Use seed mode when the project has no visual system yet. `PRODUCT.md` must
exist first. Run the visual-world workshop in `../guidance/new-work.md`.

A seed file has a marker:

```markdown
<!-- SEED: established with the user before implementation; re-run document once there is code. -->
```

A seed has only `name` and `description` in the frontmatter. It has no token
groups and no sidecar. Write `[to be resolved during implementation]` where a
value is not established. Re-run scan mode after the first build.

## 5. Do not overwrite

If `DESIGN.md` already exists, show it to the user first. Ask whether to
refresh, overwrite, or merge. The one exception is the first build on a seeded
world: refresh without asking, because the seed asked for that.

A file written from a catalog world keeps its `world: "<id>"` frontmatter line
and its `seededFrom` sidecar object. Copy both through every refresh.

## 6. Pitfalls

- Do not duplicate a token value between the frontmatter and prose.
- Do not extract every value. One-off values pollute the system.
- Do not invent components that do not exist.
- Do not paste raw utility class names. Translate them to descriptive
  language.
- Do not add a top-level group the schema does not accept.
- Do not rename a canonical section.
- Do not copy product strategy into `DESIGN.md`. It is a visual record.

## Embedded source

The parser and the discovery. The path and the line range name the source.
The parser reads a YAML subset: nested mappings, scalar values, and comments
only. It has no sequence syntax, no anchors, no aliases, no tags, and no block
scalars.

### Library contracts

The parser calls these third-party crates. The reader uses these crates and
does not reimplement them.

- `regex = "1"` in `Cargo.toml`. The source makes a `regex::Regex` with
  `Regex::new`. It calls `is_match`, `captures`, `find`, `replace`, and
  `replace_all`. The `re!` macro makes a `once_cell::sync::Lazy<Regex>`
  (`once_cell = "1"`).
- `serde_json = "1"` in `Cargo.toml`, with the `preserve_order` and
  `float_roundtrip` features. The source uses `Map<String, Value>`,
  `Value::{Object, String, Bool, Null, Number, Array}`, and
  `serde_json::Number::from_f64`. `preserve_order` keeps key insertion order,
  so the allowlists keep the order of the document.

The source does not call `serde_yaml`.

```rust
// crates/detect/src/design_system.rs:27-34 — discovery constants
const DESIGN_NAMES: &[&str] = &["DESIGN.md", "Design.md", "design.md"];
const FALLBACK_DIRS: &[&str] = &[".agents/context", "docs"];
const PROJECT_ROOT_MARKERS: &[&str] = &[".git", "package.json", ".impeccable"];
const COLOR_CHANNEL_TOLERANCE: f64 = 6.0;
const SHADOW_ALPHA_TOLERANCE: f64 = 0.02;
const RADIUS_TOLERANCE_PX: f64 = 0.5;
const FONT_SIZE_TOLERANCE_PX: f64 = 0.5;
```

```rust
// crates/detect/src/design_system.rs:1157-1176 — design_system_start_dir
pub fn design_system_start_dir(target_path: &str, cwd: &str) -> String {
    let abs = if jsp::is_absolute(target_path) {
        target_path.to_string()
    } else {
        jsp::resolve(cwd, &[target_path])
    };
    match std::fs::metadata(&abs) {
        Ok(m) => {
            if m.is_dir() {
                abs
            } else {
                jsp::dirname(&abs)
            }
        }
        Err(_) => {
            if !jsp::extname(&abs).is_empty() {
                jsp::dirname(&abs)
            } else {
                abs
            }
        }
    }
}

// crates/detect/src/design_system.rs:1439-1455 — home_dir_forms
fn home_dir_forms(cwd: &str, home: &str) -> Vec<String> {
    let home_dir = jsp::resolve(cwd, &[home]);
    let mut forms = vec![home_dir.clone()];
    if let Ok(real) = std::fs::canonicalize(&home_dir) {
        let real = real.to_string_lossy().into_owned();
        let real = real.strip_prefix("\\\\?\\").map(|s| s.to_string()).unwrap_or(real);
        if !forms.contains(&real) {
            forms.push(real);
        }
    }
    forms
}

// crates/detect/src/design_system.rs:1457-1505 — find_design_root
pub fn find_design_root(start_dir: &str, cwd: &str, home: &str) -> Option<DesignRoot> {
    let mut dir = jsp::resolve(cwd, &[start_dir]);
    let home_dirs = home_dir_forms(cwd, home);
    let mut boundary: Option<DesignRoot> = None;
    loop {
        if boundary.is_none() && resolve_design_md_path(&dir).is_some() {
            return Some(DesignRoot { dir, has_design: true });
        }
        if let Some(b) = &boundary {
            if !home_dirs.contains(&dir) && is_monorepo_root(&dir) {
                if monorepo_owns_path(&dir, &b.dir) {
                    let has_design = resolve_design_md_path(&dir).is_some();
                    return Some(DesignRoot { dir, has_design });
                }
                return boundary;
            }
            if exists(&jsp::join(&[&dir, ".git"])) {
                return boundary;
            }
        } else if PROJECT_ROOT_MARKERS.iter().any(|marker| exists(&jsp::join(&[&dir, marker]))) {
            boundary = Some(DesignRoot { dir: dir.clone(), has_design: false });
            if is_monorepo_root(&dir) || exists(&jsp::join(&[&dir, ".git"])) {
                return boundary;
            }
        }
        if home_dirs.contains(&dir) {
            return boundary;
        }
        let parent = jsp::dirname(&dir);
        if parent == dir {
            return boundary;
        }
        dir = parent;
    }
}

// crates/detect/src/design_system.rs:174-191 — resolve_design_md_path
pub fn resolve_design_md_path(cwd: &str) -> Option<DesignMdPath> {
    if let Some(root) = first_existing(cwd, DESIGN_NAMES) {
        return Some(DesignMdPath {
            path: root,
            context_dir: cwd.to_string(),
        });
    }
    for rel in FALLBACK_DIRS {
        let dir = jsp::resolve(cwd, &[rel]);
        if let Some(found) = first_existing(&dir, DESIGN_NAMES) {
            return Some(DesignMdPath {
                path: found,
                context_dir: dir,
            });
        }
    }
    None
}

pub fn resolve_design_sidecar_path(cwd: &str, context_dir: &str) -> Option<String> {
    let candidates = [
        jsp::join(&[cwd, ".impeccable", "design.json"]),
        jsp::join(&[cwd, "DESIGN.json"]),
        jsp::join(&[context_dir, "DESIGN.json"]),
    ];
    for (index, candidate) in candidates.iter().enumerate() {
        let first = candidates
            .iter()
            .position(|c| c == candidate)
            .unwrap_or(index);
        if first == index && exists(candidate) {
            return Some(candidate.clone());
        }
    }
    None
}
```

`is_monorepo_root(D)` is true when `D` declares a workspace pattern that is not
a negation, or when `D` has `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, or
`lerna.json` and `apps` or `packages` holds a directory. `monorepo_owns_path`
uses the workspace patterns; a negation wins over a positive match. The full
rule is in `validation.md`, under "Where the allowlists come from".

```rust
// crates/detect/src/design_system.rs:343-395 — parse_frontmatter, parse_yaml_subset
pub fn parse_frontmatter(md: &str) -> Option<Map<String, Value>> {
    let lines: Vec<&str> = CRLF_RE.split(md).collect();
    if js::trim(lines.first().copied().unwrap_or("")) != "---" {
        return None;
    }
    let mut end = None;
    for (i, line) in lines.iter().enumerate().skip(1) {
        if js::trim(line) == "---" {
            end = Some(i);
            break;
        }
    }
    let end = end?;
    Some(parse_yaml_subset(&lines[1..end].join("\n")))
}

pub fn parse_yaml_subset(yaml: &str) -> Map<String, Value> {
    let mut root = Map::new();
    let mut stack: Vec<(i64, Vec<String>)> = vec![(-1, vec![])];
    for raw in CRLF_RE.split(yaml) {
        if js::trim(raw).is_empty() || COMMENT_LINE_RE.is_match(raw) {
            continue;
        }
        let indent_bytes = LEADING_WS_RE.find(raw).map(|m| m.end()).unwrap_or(0);
        let indent = raw[..indent_bytes]
            .chars()
            .map(|c| c.len_utf16())
            .sum::<usize>() as i64;
        let content = &raw[indent_bytes..];
        let Some(colon_idx) = find_top_level_colon(content) else {
            continue;
        };
        while stack.len() > 1 && stack.last().map(|s| s.0 >= indent).unwrap_or(false) {
            stack.pop();
        }
        let key = unquote_yaml_key(js::trim(&content[..colon_idx])).to_string();
        let rest = strip_inline_yaml_comment(js::trim(&content[colon_idx + 1..]));
        let parent_path = stack.last().map(|s| s.1.clone()).unwrap_or_default();
        let parent = get_path_mut(&mut root, &parent_path);
        if rest.is_empty() {
            parent.insert(key.clone(), Value::Object(Map::new()));
            let mut path = parent_path;
            path.push(key);
            stack.push((indent, path));
        } else {
            parent.insert(key, parse_scalar(&rest));
        }
    }
    root
}
```

```rust
// crates/detect/src/design_system.rs:536-537 — the scalar number patterns
re!(INT_RE, "^-?[0-9]+$");
re!(FLOAT_RE, "^-?[0-9]*\\.[0-9]+$");
```

```rust
// crates/detect/src/design_system.rs:539-564 — parse_scalar
fn parse_scalar(raw: &str) -> Value {
    let s = js::trim(raw);
    let n = s.chars().count();
    if n >= 2 && s.starts_with('"') && s.ends_with('"') {
        return Value::String(unescape_yaml_double_quoted(&s[1..s.len() - 1]));
    }
    if n >= 2 && s.starts_with('\'') && s.ends_with('\'') {
        return Value::String(s[1..s.len() - 1].replace("''", "'"));
    }
    if s == "true" {
        return Value::Bool(true);
    }
    if s == "false" {
        return Value::Bool(false);
    }
    if s == "null" || s == "~" {
        return Value::Null;
    }
    if INT_RE.is_match(s) || FLOAT_RE.is_match(s) {
        let v = js::string_to_number(s);
        return serde_json::Number::from_f64(v)
            .map(Value::Number)
            .unwrap_or(Value::String(s.to_string()));
    }
    Value::String(s.to_string())
}
```

```rust
// crates/detect/src/design_system.rs:466-534 — yaml_simple_escape and
// unescape_yaml_double_quoted (the same list is in crates/live/src/design_md.rs)
fn yaml_simple_escape(c: char) -> Option<char> {
    Some(match c {
        '0' => '\0',
        'a' => '\x07',
        'b' => '\x08',
        't' => '\t',
        'n' => '\n',
        'v' => '\x0B',
        'f' => '\x0C',
        'r' => '\r',
        'e' => '\x1b',
        ' ' => ' ',
        '"' => '"',
        '/' => '/',
        '\\' => '\\',
        'N' => '\u{85}',
        '_' => '\u{a0}',
        'L' => '\u{2028}',
        'P' => '\u{2029}',
        _ => return None,
    })
}

fn unescape_yaml_double_quoted(body: &str) -> String {
    let chars: Vec<char> = body.chars().collect();
    let mut out = String::new();
    let mut i = 0;
    while i < chars.len() {
        let ch = chars[i];
        if ch != '\\' || i == chars.len() - 1 {
            out.push(ch);
            i += 1;
            continue;
        }
        let next = chars[i + 1];
        if let Some(mapped) = yaml_simple_escape(next) {
            out.push(mapped);
            i += 2;
            continue;
        }
        let hex_len = match next {
            'x' => Some(2),
            'u' => Some(4),
            'U' => Some(8),
            _ => None,
        };
        if let Some(hex_len) = hex_len {
            let hex: String = chars[(i + 2).min(chars.len())..(i + 2 + hex_len).min(chars.len())]
                .iter()
                .collect();
            let code_point: i64 =
                if hex.chars().count() == hex_len && hex.chars().all(|c| c.is_ascii_hexdigit()) {
                    parse_int(&hex, 16) as i64
                } else {
                    -1
                };
            if (0..=0x10ffff).contains(&code_point) {
                // A surrogate has no Rust char; use U+FFFD.
                out.push(char::from_u32(code_point as u32).unwrap_or('\u{fffd}'));
                i += 2 + hex_len;
                continue;
            }
        }
        out.push(ch);
        i += 1;
    }
    out
}
```

```rust
// crates/detect/src/design_system.rs:214-216 — line and comment patterns
re!(CRLF_RE, "\r?\n");
re!(COMMENT_LINE_RE, format!("^{WS}*#"));
re!(LEADING_WS_RE, format!("^{WS}*"));
```

```rust
// crates/detect/src/design_system.rs:416-464 — the parser rule helpers
fn find_top_level_colon(s: &str) -> Option<usize> {
    let mut in_quote: Option<char> = None;
    let mut prev: Option<char> = None;
    for (i, ch) in s.char_indices() {
        if let Some(q) = in_quote {
            if ch == q && prev != Some('\\') {
                in_quote = None;
            }
        } else if ch == '"' || ch == '\'' {
            in_quote = Some(ch);
        } else if ch == ':' {
            return Some(i);
        }
        prev = Some(ch);
    }
    None
}

/// JS: design-system.mjs#unquoteYamlKey
pub fn unquote_yaml_key(key: &str) -> &str {
    if (key.starts_with('"') && key.ends_with('"'))
        || (key.starts_with('\'') && key.ends_with('\''))
    {
        if key.chars().count() >= 2 {
            return &key[1..key.len() - 1];
        }
        // JS slice(1, -1) on a one-char string yields ''.
        return "";
    }
    key
}

fn strip_inline_yaml_comment(s: &str) -> String {
    let mut in_quote: Option<char> = None;
    let mut prev: Option<char> = None;
    for (i, ch) in s.char_indices() {
        if let Some(q) = in_quote {
            if ch == q && prev != Some('\\') {
                in_quote = None;
            }
        } else if ch == '"' || ch == '\'' {
            in_quote = Some(ch);
        } else if ch == '#' && i > 0 && prev.map(js::is_js_whitespace).unwrap_or(false) {
            return s[..i].trim_end_matches(js::is_js_whitespace).to_string();
        }
        prev = Some(ch);
    }
    s.to_string()
}
```

`strip_inline_yaml_comment` removes a `#` only when whitespace comes before it
and it is outside quotes. A `#` at the start of the value is part of the
value. `unescape_yaml_double_quoted` decodes YAML double-quoted escapes, as
the table above states.

### Portable algorithm

1. Split the file into lines. The first line must trim to exactly `---`.
2. Find the next line that trims to `---`. Everything between the two is the
   frontmatter.
3. Parse the frontmatter line by line. Skip blank lines and lines that start
   with `#`.
4. Measure the leading whitespace as indentation. Find the first top-level
   colon (outside quotes). A line with no such colon, such as a `- item`
   sequence line, is ignored.
5. Pop the key stack while the current indentation is at or below the top.
6. Unquote the key. When the value after the colon is empty, open a nested
   mapping. Otherwise parse the scalar: double-quoted string, single-quoted
   string, `true`, `false`, `null`, `~`, an integer, a decimal, or a plain
   string. An integer must match `^-?[0-9]+$`. A decimal must match
   `^-?[0-9]*\.[0-9]+$`. A double-quoted string decodes the escape table
   above.
7. Discover the file with an upward walk. Start at the target directory: the
   target itself when it is a directory, its parent when it is a file, its
   parent when it does not exist and has a file extension, or the path itself
   when it does not exist and has no extension. At each directory
   `D`, try `DESIGN.md`, `Design.md`, and `design.md` in `D`, then the same
   three names in `D/.agents/context`, then the same three names in `D/docs`.
   The first file found wins.
   A directory with `.git`, `package.json`, or `.impeccable` and no `DESIGN.md`
   is a boundary. The walk does not cross it, except when a monorepo root owns
   the path below the boundary. The walk stops at the home directory and at the
   filesystem root. The exact pseudo-code is in `validation.md`, under "Where
   the allowlists come from".
   The sidecar is the first existing of `.impeccable/design.json` and
   `DESIGN.json` in the design root, then `DESIGN.json` beside the `DESIGN.md`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/document.md`, `skill/reference/extract.md`,
`crates/detect/src/design_system.rs`.
