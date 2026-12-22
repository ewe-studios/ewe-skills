# Validate the system

The design system is only real when the checks can compare code to it. Four
checks do that comparison. This file states what they read, what they allow,
and what to do with a finding.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/detect/src/design_system.rs`,
`crates/html/src/static_engine.rs`, `crates/core/src/browser/driver.rs`.

## The four checks

| Check | Severity | Compares |
|---|---|---|
| `design-system-font` | warning | Font families against `typography.*.fontFamily` |
| `design-system-color` | advisory | Colors against `colors.*` and sidecar `colorMeta` |
| `design-system-radius` | advisory | Radii against `rounded.*` and sidecar `extensions.roundedMeta` |
| `design-system-font-size` | advisory | Font sizes against `typography.*.fontSize` |

A shadow color is compared against the sidecar `shadows` list with the same
color rule.

## Where the allowlists come from

```mermaid
flowchart TD
    D[DESIGN.md] --> T[typography]
    D --> C[colors]
    D --> R[rounded]
    S[design.json] --> MC[colorMeta]
    S --> SR[roundedMeta]
    S --> SH[shadows]
    T --> F[Fonts and sizes]
    C --> CO[Colors]
    MC --> CO
    R --> RA[Radii]
    SR --> RA
    SH --> SC[Shadow colors]
    F --> X[Check]
    CO --> X
    RA --> X
    SC --> X
```

The runner uses one search order. It walks upward from the target directory.
The target directory is the target path when the path is a directory. When the
path is a file, the target directory is its parent. When the path does not
exist and has a file extension, the target directory is its parent. When the
path does not exist and has no extension, the target directory is the path
itself. The walk visits the target directory, then each parent directory, in
order.

At each directory `D`, the runner tries these locations in order, and stops at
the first file that exists:

1. `D/DESIGN.md`
2. `D/Design.md`
3. `D/design.md`
4. `D/.agents/context/DESIGN.md`, `D/.agents/context/Design.md`, and
   `D/.agents/context/design.md`
5. `D/docs/DESIGN.md`, `D/docs/Design.md`, and `D/docs/design.md`

The directory that holds the file is the context directory. The walk stops
when it finds the file. This section is the authoritative discovery order.
`design-md.md` refers here.

Verified against: the tests in `crates/detect/src/design_system.rs` under
`mod tests`: `monorepo_pnpm_workspace_inherits_root_design`,
`workspace_owned_design_md_wins`,
`negated_workspace_package_does_not_inherit`,
`stray_nested_package_outside_globs_does_not_inherit`,
`nested_separate_repo_inherits_nothing`,
`single_package_repo_and_docs_fallback_still_inherit`,
`globstar_negation_spares_sibling_workspaces`,
`star_owns_direct_children_and_their_nested_packages_only`,
`impeccable_project_roots_beat_package_manager_negation`,
`home_directory_is_never_an_owning_root`, and
`symlinked_home_still_stops_the_walk`. The oracle goldens
`detect-config-page-json.json` (a file target), `detect-config-dir-json.json`
(a directory target), `detect-config-from-subdir.json` (a relative target from
a subdirectory), and `detect-config-cross-project.json` (a target in another
project) also cover the walk. No test names the start rule for a path that does not
exist, the order of `Design.md` before `design.md`, or the order of
`.agents/context` before `docs`. Those facts come from
`design_system_start_dir` at `crates/detect/src/design_system.rs:1158-1180`
and `resolve_design_md_path` at `crates/detect/src/design_system.rs:174-191`.

A directory with `.git`, `package.json`, or `.impeccable` and no `DESIGN.md` is
a project boundary. The walk does not cross a boundary. The one exception is a
monorepo root that owns the path below the boundary. The walk also stops at the
home directory and at the filesystem root.

The exact rule:

```text
find_design_root(start, cwd, home):
    dir = absolute(path = start, base = cwd)
    home_dirs = [absolute(path = home, base = cwd), realpath(home)]
    boundary = null
    loop:
        if boundary == null and resolve_design_md(dir) != null:
            return { dir: dir, hasDesign: true }

        if boundary != null:
            if dir not in home_dirs and is_monorepo_root(dir):
                if monorepo_owns_path(dir, boundary.dir):
                    return { dir: dir,
                             hasDesign: resolve_design_md(dir) != null }
                return boundary
            if exists(dir + "/.git"):
                return boundary
        else if exists any of dir/.git, dir/package.json, dir/.impeccable:
            boundary = { dir: dir, hasDesign: false }
            if is_monorepo_root(dir) or exists(dir + "/.git"):
                return boundary

        if dir in home_dirs:
            return boundary
        parent = dirname(dir)
        if parent == dir:
            return boundary
        dir = parent

resolve_design_md(dir):
    for name in ["DESIGN.md", "Design.md", "design.md"]:
        if exists(dir + "/" + name):
            return { path: dir + "/" + name, contextDir: dir }
    for sub in [".agents/context", "docs"]:
        for name in ["DESIGN.md", "Design.md", "design.md"]:
            if exists(dir + "/" + sub + "/" + name):
                return { path: dir + "/" + sub + "/" + name,
                         contextDir: dir + "/" + sub }
    return null
```

`is_monorepo_root(D)` is true when `D` declares a workspace pattern that is not
a negation. The patterns come from `.impeccable/config.json` and
`.impeccable/config.local.json` (`projectRoots`), `package.json` (`workspaces`),
`lerna.json` (`packages`), or `pnpm-workspace.yaml`. It is also true when `D`
has `pnpm-workspace.yaml`, `turbo.json`, `nx.json`, or `lerna.json`, and `apps`
or `packages` holds a directory.

`monorepo_owns_path(D, B)` compares the path of `B` under `D` with the
workspace patterns. A `*` matches one path segment. A `**` matches zero or more
segments. A negation (`!pattern`) wins over a positive match. The
`.impeccable` patterns are tested before the package-manager patterns. A group
with no decisive match falls through to the next group. After both groups, when
no positive pattern exists in either group, a path with at least two segments
is owned only when its first segment is `apps` or `packages`. A later
`package.json` that matches no workspace pattern does not inherit the ancestor
`DESIGN.md`. A separate repository (`.git` with no workspace declaration) does
not inherit it.

#### Monorepo configuration sources

The detection code reads five files, in two groups. It reads each file at the
monorepo root `D`. A missing, unreadable, or unparseable file is an empty list.
The data shapes are exact.

| Source | Field | Data shape |
|---|---|---|
| `.impeccable/config.json` | `projectRoots` | An array. Only string entries are read. Each entry is trimmed. An empty entry is dropped. An object, or any value that is not an array, is ignored. |
| `.impeccable/config.local.json` | `projectRoots` | The same shape and the same rules. |
| `package.json` | `workspaces` | An array, or an object with a `packages` array. An array is read directly. Else a `packages` array is read. Else the file supplies nothing. A non-string entry is converted with JavaScript `String(x)`: `null` becomes `"null"`, a number becomes its decimal text, an object becomes `"[object Object]"`, and an array becomes its comma-joined text. |
| `lerna.json` | `packages` | An array. Any other type supplies nothing. A non-string entry is converted with JavaScript `String(x)`. |
| `pnpm-workspace.yaml` | `packages` | A block list `packages:` with `- value` items, or a flow list `packages: [value, value]`. The exact rules follow. |

The code joins the files into two groups. It tests group 1 first.

1. Impeccable group: the `projectRoots` entries of `.impeccable/config.json`,
   then the entries of `.impeccable/config.local.json`. The list is a
   concatenation, not a merge by key. `config.local.json` does not replace
   `config.json`. Every entry of both files stays, and duplicate entries stay.
2. Package-manager group: the `workspaces` entries of `package.json`, then the
   `packages` entries of `lerna.json`, then the `packages` entries of
   `pnpm-workspace.yaml`. This is the order in `read_workspace_pattern_groups`.
   The list is a concatenation, and duplicate entries stay.
3. The package-manager side has four ownership sources: `package.json`,
   `lerna.json`, `pnpm-workspace.yaml`, and the `apps/` or `packages/` fallback.
   The first three concatenate. The fallback applies only after both groups
   have no positive pattern. A path is owned by the fallback only when it has
   at least two segments and its first segment is `apps` or `packages`.

Within one group a negation wins over a positive match. A group is decisive
when at least one pattern matches, positively or negatively. If group 1 is
decisive, the code returns its answer and does not read group 2. If group 1 is
not decisive and group 2 is decisive, the code returns the group 2 answer.
If neither group is decisive and any normalized pattern that does not start
with `!` exists in either group, the answer is false. An empty normalized
pattern counts here, because this test reads only the `!` prefix. The fallback
applies only when no such pattern exists in either group. The read order
inside one group does not change the result. Any matching negation wins, and
one matching positive is enough.

The exact `pnpm-workspace.yaml` rules are:

- The key is `packages`. The code reads the file one line at a time. It
  removes a `\r` at the end of the line. It removes an inline comment when the
  `#` is outside a quote and the character before it is JavaScript whitespace.
  It trims the line.
- A blank line or a line that starts with `#` is skipped.
- A line that matches `^packages:<js-ws>*\[(.*)\]<js-ws>*$` is a flow list.
  The code splits the text between the brackets on `,`, trims each item,
  removes one leading and one trailing quote, and keeps each non-empty item.
  The flow form ends the read of this file.
- A line that matches `^packages:<js-ws>*$` starts a block list.
- In a block list, a line that matches `^-<js-ws>*(.+)$` is one item. The code
  trims the item and removes one leading and one trailing quote.
- In a block list, a line that matches `^[A-Za-z0-9_-]+:<js-ws>*` is a new
  top-level key. The block list ends.
- Any other line is ignored.

`<js-ws>` is the JavaScript whitespace set: tab, line feed, vertical tab, form
feed, carriage return, space, no-break space, U+1680, U+2000 to U+200A,
U+2028, U+2029, U+202F, U+205F, U+3000, and U+FEFF.

A pattern is normalized before matching. The code trims it, removes one
leading and one trailing quote, removes one leading `./`, and removes each
trailing `/`. An empty pattern is dropped. A leading `!` marks a negation.

`is_monorepo_root(D)` is true when the two groups hold at least one entry
whose trimmed text does not start with `!`, or when a marker file exists and
`apps` or `packages` holds a directory. An empty entry also counts here,
because this test reads only the `!` prefix. The marker files are
`pnpm-workspace.yaml`, `turbo.json`, `nx.json`, and `lerna.json`. A marker file
alone, with no such entry and no such directory, is not a monorepo root.

The reader in `crates/context/src/context.rs` (`read_project_pattern_groups`)
uses this order: `package.json`, `pnpm-workspace.yaml`, `lerna.json`. This
section states the `crates/detect/src/design_system.rs` order, because
`find_design_root` uses it.

Verified against: the tests in `crates/detect/src/design_system.rs` under
`mod tests`: `monorepo_pnpm_workspace_inherits_root_design` (block list),
`monorepo_npm_workspaces_and_yarn_object_form` (`workspaces` array and object
form), `monorepo_lerna_and_impeccable_project_roots` (`lerna.json` and
`projectRoots`), `pnpm_flow_list_with_inline_comment` (flow list and inline
comment), `impeccable_project_roots_beat_package_manager_negation` (group
order and negation), `negated_workspace_package_does_not_inherit` (negation),
`monorepo_marker_roots_own_apps_and_packages` (marker fallback), and
`star_owns_direct_children_and_their_nested_packages_only` (positive ancestor
rule). The oracle goldens `detect-config-cross-project.json`,
`detect-config-dir-json.json`, `detect-config-from-subdir.json`, and
`detect-config-page-json.json` also cover the walk and its inheritance. No
test names the `config.json` then `config.local.json` concatenation order, the
rejection of an object `projectRoots`, the order among the three package-manager
files, the conversion of a non-string `workspaces` or `packages` entry, or the
CRLF and flow-list end rules. Those facts come from
`read_workspace_pattern_groups` at
`crates/detect/src/design_system.rs:1192-1254`, `is_monorepo_root` at
`1272-1288`, normalizing at `1291-1300`, and `monorepo_owns_path` at
`1343-1437`.

The sidecar is read from the first existing file of:

1. `<design root>/.workbenches/<workbench>/design/core/design.json`
2. `<design root>/DESIGN.json`
3. `<DESIGN.md directory>/DESIGN.json`

`<design root>` is the `dir` that the walk returns. It is not always the
original target directory. In this repository, do not store the sidecar under
`.impeccable/`. Create `.workbenches/<workbench>/design/core/design.json` only
when the user indicates a design is needed.

Verified against: `resolve_design_sidecar_path` at
`crates/detect/src/design_system.rs:194-210`. No test names the sidecar order.
It comes from that function.

## Tolerance table

| Value | Rule | Tolerance |
|---|---|---|
| Color | Maximum absolute difference in any red, green, or blue channel | 6.0 of 255 |
| Shadow color alpha | Absolute difference in alpha | 0.02 |
| Radius | Absolute difference in pixels | 0.5 px |
| Font size | Absolute difference in pixels | 0.5 px |

Do not change a tolerance without a source. A tolerance is part of the law.

## What each check allows

### Font

The allowed set is the primary font of each `typography.*.fontFamily` stack.
The primary font is the first family in the stack that is not a generic family.
The comparison is exact.

These always pass:

- an empty family,
- a generic family from the full set below,
- a stack that contains `var(...)`,
- a target with no declared fonts.

If no `typography.*.fontFamily` exists, the check has no allowlist and proves
nothing. It must not report a pass.

#### Generic font set

The set is `GENERIC_FONTS` in
`crates/foundation/src/constants.rs:180-198`. It has 17 entries. The
comparison is exact and lower-case:

`serif`, `sans-serif`, `monospace`, `cursive`, `fantasy`, `inherit`,
`initial`, `unset`, `revert`, `system-ui`, `ui-serif`, `ui-sans-serif`,
`ui-monospace`, `ui-rounded`, `-apple-system`, `blinkmacsystemfont`,
`segoe ui`.

#### Font stack split

`split_font_stack` splits on a comma at parenthesis depth 0 and outside a
quote. A comma inside `(...)` or inside `"..."` or `'...'` does not split.
`split_top_level` tracks the depth, the quote mark, and a backslash escape.
Each part then goes through `normalize_font_name`, in this order:

1. Trim the part.
2. Remove a trailing `!important` and the whitespace around it
   (`IMPORTANT_TAIL_RE`).
3. Trim again.
4. Remove one leading quote and one trailing quote (`EDGE_QUOTE_RE`,
   `^["']|["']$`).
5. Replace each `+` with a space.
6. Collapse each whitespace run to one space.
7. Lowercase the text.
8. Drop the part when it is empty.

The caller also removes a trailing `!important` before the split. The first
part that is not in the generic set is the primary font. A stack that contains
`var(` returns an empty primary font and passes. A non-literal stack, one that
contains `$`, a backtick, `{`, `}`, whitespace plus `+` plus whitespace, or
`||`, returns an empty primary font and passes.

### Color

The allowed set is every color in the frontmatter `colors` object, every color
in the sidecar `colorMeta` entries, and every value in their tonal ramps.

These always pass:

- an empty value,
- `transparent`, `currentcolor`, `inherit`, `initial`,
- a value that contains `var(...)`,
- a value with alpha at or below 0.05,
- a value the parser cannot read.

#### Color grammar

The parser is `parse_any_color` in `crates/foundation/src/color.rs`. The
design-system check calls it through `parse_design_color` in
`crates/detect/src/design_system.rs`. It accepts these forms:

| Form | Rule |
|---|---|
| `rgb()`, `rgba()` | Three numeric channels. Space or comma separated. An optional alpha comes after `/` or `,`. The parser rounds each channel with `math_round(string_to_number(...))` and does not clamp it. |
| Hex `#rgb`, `#rgba`, `#rrggbb`, `#rrggbbaa` | 3, 4, 6, or 8 hexadecimal digits. A 4- or 8-digit form reads the last digit or byte as alpha, divided by 255. |
| Hex with 5 or 7 digits | The hex pattern matches, but no length branch reads it. The value falls through and is not a color. |
| `oklch()` | Lightness, chroma, hue. A `%` on lightness divides by 100. A `%` on chroma does not match `ANY_OKLCH`, so the value is not a color here. The hue takes an optional `deg`. An optional alpha comes after `/`, with an optional `%`. |
| `oklab()` | Lightness, a, b. A `%` on lightness divides by 100. A `%` on a or b multiplies by 0.004. An optional alpha. |
| `lch()` | Lightness, chroma, hue. `none` gives 0 for lightness and chroma. A `%` on lightness divides by 100 and multiplies by 100, so `50%` is `50`. A `%` on chroma divides by 100 and multiplies by 150. The hue takes an optional `deg`. An optional alpha. |
| `lab()` | Lightness, a, b. A `%` on lightness divides by 100 and multiplies by 100. A `%` on a or b divides by 100 and multiplies by 125. An optional alpha. |
| `color(space c1 c2 c3 [/ alpha])` | Space separated. Each channel is a number with an optional `%`, or `none`. A `%` channel divides by 100. The space name selects the conversion. An optional alpha. |
| `hsl()`, `hsla()` | Hue, saturation `%`, lightness `%`. The hue takes an optional `deg`. Comma or space separated. An optional alpha. |
| `hwb()` | Hue, whiteness `%`, blackness `%`. The hue takes an optional `deg`. An optional alpha. |
| `color-mix()` | A separate function. |
| A named color | The case-folded name is looked up in the CSS named-color table. |

The alpha default is 1.0. An alpha token with `%` divides by 100. Without `%`,
the number is used directly. `parse_any_color` returns None for `transparent`,
`currentcolor`, and `inherit`; the allow rule above catches them before the
parser.

Angle units: the parser accepts a bare number (degrees) or `deg`, and both are
case-insensitive. It does not accept `rad`, `grad`, or `turn` in these
patterns.

#### Numeric patterns

`NUM` and `UNUM` are in `crates/foundation/src/color.rs:84-86`:

```text
NUM  = [-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?
UNUM = (?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?
```

`NUM` accepts a sign. `UNUM` does not. Both accept an exponent. `NONE_RE` is
the anchored ASCII case-insensitive form of `none`:
`^[nN][oO][nN][eE]$` (`crates/foundation/src/color.rs:827`). A `none` channel
becomes 0. A `none` alpha becomes 1.

#### Conversion to sRGB

The parser stores 8-bit sRGB channels in `r`, `g`, `b`, and an optional alpha
`a` in 0..1. It rounds each channel with JavaScript `Math.round`. It does not
clamp an `rgb()` channel. Every color-space conversion clamps its final linear
channels through `encode_srgb_channel`.

Gamut handling is a clamp, not a perceptual gamut map. `encode_srgb_channel`
does these steps:

1. Clamp the linear channel to 0..1. A non-finite channel becomes 0.
2. If the value is at or below 0.0031308, multiply by 12.92.
3. Else use `1.055 * value^(1/2.4) - 0.055`.
4. Multiply by 255 and round.

The accepted `color()` spaces are `srgb`, `srgb-linear`, and `display-p3`.
The comparison is exact after lowercasing. Any other space name returns None.
`srgb` clamps each channel to 0..1, multiplies by 255, and rounds.
`srgb-linear` treats each channel as linear light and encodes it to sRGB.
`display-p3` decodes each channel, applies the P3-to-sRGB matrix, and encodes
the result.

`oklch_to_rgb(L, C, H)` and `lch_to_rgb(L, C, H)` turn the hue into radians and
call the matching rectangular function:

```text
oklch_to_rgb(L, C, H) = oklab_to_rgb(L, C*cos(H*pi/180), C*sin(H*pi/180))
lch_to_rgb(L, C, H)   = lab_to_rgb(L, C*cos(H*pi/180), C*sin(H*pi/180))
```

`oklab_to_rgb` uses these constants:

```text
l_ = L + 0.3963377774*a + 0.2158037573*b
m_ = L - 0.1055613458*a - 0.0638541728*b
s_ = L - 0.0894841775*a - 1.2914855480*b
l3 = l_^3, m3 = m_^3, s3 = s_^3
r = 4.0767416621*l3 - 3.3077115913*m3 + 0.2309699292*s3
g = -1.2684380046*l3 + 2.6097574011*m3 - 0.3413193965*s3
b = -0.0041960863*l3 - 0.7034186147*m3 + 1.7076147010*s3
```

`lab_to_rgb` uses these constants:

```text
kappa = 24389/27
epsilon = 216/24389
fy = (L + 16)/116
fx = fy + a/500
fz = fy - b/200
invert(t) = t^3 if t^3 > epsilon, else (116*t - 16)/kappa
yr = ((L + 16)/116)^3 if L > kappa*epsilon, else L/kappa
xn = 0.3457/0.3585
zn = (1 - 0.3457 - 0.3585)/0.3585
x = invert(fx)*xn, y = yr, z = invert(fz)*zn
r = 3.1341359569958707*x - 1.6173863321612538*y - 0.4906619460083532*z
g = -0.9787955029120890*x + 1.9162545672595240*y + 0.0334427311613195*z
b = 0.0719553798841168*x - 0.2289768264158322*y + 1.4053860583241250*z
```

`hsl_to_rgb(h, s, l)` does these steps:

1. Normalize the hue to 0..360.
2. `c = (1 - |2l - 1|) * s`.
3. `x = c * (1 - |((h/60) mod 2) - 1|)`.
4. `m = l - c/2`.
5. Select `(r, g, b)` by the hue sector: 0..60 is `(c,x,0)`, 60..120 is
   `(x,c,0)`, 120..180 is `(0,c,x)`, 180..240 is `(0,x,c)`, 240..300 is
   `(x,0,c)`, and 300..360 is `(c,0,x)`.
6. Each channel is `round((component + m) * 255)`.

`hwb_to_rgb(h, w, b)` does these steps:

1. If `w + b >= 1`, the color is gray `round((w/(w+b)) * 255)`.
2. Else take `base = hsl_to_rgb(h, 1, 0.5)`.
3. Each channel is `round(((base/255) * (1 - w - b) + w) * 255)`.

`named_color(name)` looks up the lowercased name in `CSS_NAMED_COLORS`
(`crates/foundation/src/color.rs:650-690`). The table has 39 entries. The
parser returns the entry with alpha 1.

#### `color-mix()`

The grammar is:

```text
color-mix( in <space> , <color> [<percentage>] , <color> [<percentage>] )
```

Rules:

- The head `color-mix(` is case-insensitive. The function must close.
- The first top-level argument must start with `in` and one whitespace
  character. The parser does not read the space name and does not use it.
- There must be exactly three top-level arguments. A comma inside parentheses
  does not split.
- A component percentage can come before or after the color. The parser tries
  a trailing percentage first, then a leading one.
- A `transparent` component is `rgba(0, 0, 0, 0)`. Any other component goes
  through `parse_any_color`.
- If both percentages are absent, the weights are 50 and 50. If one is absent,
  it is `100 - p`. If both are present, the parser uses them as given.
- If the sum is at or below 0, the result is None.
- Normalize the weights: `w1 = p1/sum`, `w2 = p2/sum`.
- `alpha_scale` is `sum/100` when the sum is below 100, else 1.
- `alpha = (a1*w1 + a2*w2) * alpha_scale`. If `alpha <= 0`, the result is
  transparent black.
- Each channel is `round((x1*a1*w1 + x2*a2*w2) / (a1*w1 + a2*w2))`.
- The final alpha is `min(1, alpha)`.

The mix uses the stored sRGB channels. It does not convert the colors to the
space named after `in`. The mix is premultiplied by alpha.

Verified against:

- `oklch()` and `oklab()`: the test `node_recorded_edges` in
  `crates/foundation/src/color.rs` (`oklch(0.5 0.1 -50deg / 20%)` gives
  `rgb(117, 82, 142)` with alpha 0.2), the test
  `computed_channels_with_exponents_parse`, and the vectors
  `tests/oracle/vectors/calls/shared.color/oklchToRgb.jsonl` and
  `oklabToRgb.jsonl`. The browser test
  `crates/browser/tests/design_system_palette.rs`
  (`ai_palette_respects_a_documented_oklch_palette`) confirms that Chrome and
  this parser agree on `oklch()`.
- `lch()` and `lab()`: the test `node_recorded_edges`
  (`lab(50% 20% -30%)` gives `rgb(135, 105, 183)`) and the vectors
  `tests/oracle/vectors/calls/shared.color/lchToRgb.jsonl` and
  `labToRgb.jsonl`.
- `color(space ...)`: the test `node_recorded_edges`
  (`color(display-p3 1 0.5 0)` gives `rgb(255, 118, 0)`) and the vector
  `tests/oracle/vectors/calls/shared.color/colorFunctionToRgb.jsonl`. The same
  vector holds `srgb` and `display-p3` calls, and a `rec2020` call that
  returns `null`.
- `hsl()` and `hwb()`: the test `node_recorded_edges`
  (`hsl(400deg, 50%, 50%)` gives `rgb(191, 149, 64)` and
  `hwb(200 20% 30% / 0.5)` gives `rgb(51, 136, 179)` with alpha 0.5) and the
  vector `tests/oracle/vectors/calls/shared.color/hslToRgb.jsonl`.
- `color-mix()`: the test `node_recorded_edges`
  (`color-mix(in srgb, red 30%, blue 30%)` gives `rgb(128, 0, 128)` with
  alpha 0.6) and the vector
  `tests/oracle/vectors/calls/shared.color/parseColorMix.jsonl`.
- The dispatch and the accepted-form patterns: the vector
  `tests/oracle/vectors/calls/shared.color/parseAnyColor.jsonl` (503 recorded
  calls) and the test `basics` in `crates/foundation/src/color.rs`.

No test names the `%` scale on `lch()` lightness or chroma, the `%` scale on
`oklab()` a and b, the `srgb-linear` space, the `%` channel scale in
`color()`, or the `oklch()` chroma `%` rejection. Those facts come from
`parse_color_component` at `crates/foundation/src/color.rs:830-844`, the
`parse_any_color` dispatch at `crates/foundation/src/color.rs:999-1096`, and
`color_function_to_rgb` at `crates/foundation/src/color.rs:584-607`.

#### The color-literal gate

`CSS_COLOR_RE` finds candidate spans. A candidate is a color literal only when
`is_probably_color_literal` returns true. The function does not parse Cascading
Style Sheets (CSS), JavaScript, HyperText Markup Language (HTML), comments,
strings, or Uniform Resource Locators (URLs). It reads the text before the
match, applies three guards, and tests three context patterns. It holds for
every candidate form: a hex value, `rgb()` or `rgba()`, `oklch()`, or `hsl()`
or `hsla()`.

`CSS_COLOR_RE` is a hex value of 3 to 8 digits and an ASCII (American Standard
Code for Information Interchange) word boundary, an `rgb()` or `rgba()`
function, an `oklch()` function, or an `hsl()` or `hsla()` function. A function match runs to the first `)`. The pattern does not match
`hwb()`, `oklab()`, `lab()`, `lch()`, `color()`, or a named color.

The function is exact:

```rust
// crates/detect/src/design_system.rs:1730-1753
fn is_probably_color_literal(line: &str, start: usize, raw: &str) -> bool {
    if is_inside_css_attribute_selector(line, start) {
        return false;
    }
    let before = &line[..start];
    let after = &line[start + raw.len()..];
    if raw.starts_with('#') {
        if before.ends_with('&') {
            return false;
        }
        let prev_non_space = before.trim_end_matches(js::is_js_whitespace).chars().last();
        let next_non_space = after
            .trim_start_matches(js::is_js_whitespace)
            .chars()
            .next();
        if prev_non_space == Some('>') && next_non_space == Some('<') {
            return false;
        }
    }
    STYLE_CONTEXT_RE.is_match(before)
        || CSS_FUNCTION_CONTEXT_RE.is_match(before)
        || JS_COLOR_KEY_CONTEXT_RE.is_match(before)
}
```

`before` is the text from the start of the line to the match. `after` is the
text from the end of the match to the end of the line. `is_js_whitespace` is
the JavaScript whitespace set: tab, line feed, vertical tab, form feed,
carriage return, space, no-break space, U+1680, U+2000 to U+200A, U+2028,
U+2029, U+202F, U+205F, U+3000, and U+FEFF.

The three context patterns are these. Each one is case-insensitive.

```text
STYLE_CONTEXT_RE =
  (?:^|[{<js-ws>;"'`(,])
  (?: color
    | background(?:-color|-image)?
    | border(?:-(?:top|right|bottom|left))?(?:-color)?
    | outline(?:-color)?
    | box-shadow | text-shadow | fill | stroke )
  <js-ws>* : <js-ws>* [^;{}"'`]*

CSS_FUNCTION_CONTEXT_RE =
  (?:linear-gradient|radial-gradient|conic-gradient|color-mix)\([^)]*$

JS_COLOR_KEY_CONTEXT_RE =
  (?:^|[,{]<js-ws>*)
  (?:color|background|backgroundColor|borderColor|outlineColor|fill|stroke|boxShadow|textShadow)
  <js-ws>* [:]=] <js-ws>* ["'`]? [^"'`,}]*
```

`STYLE_CONTEXT_RE` and `JS_COLOR_KEY_CONTEXT_RE` use `is_match` on `before`.
They are not anchored to the end. A style declaration or a JavaScript color
key anywhere before the match is sufficient. The pattern does not have to
reach the match. `CSS_FUNCTION_CONTEXT_RE` is anchored to the end. It is true
only when `before` ends inside an open gradient or `color-mix()` argument.

The attribute selector guard is also exact:

```rust
// crates/detect/src/design_system.rs:1789-1806
fn is_inside_css_attribute_selector(line: &str, index: usize) -> bool {
    let before = &line[..index];
    let Some(last_open) = before.rfind('[') else {
        return false;
    };
    if let Some(last_close) = before.rfind(']') {
        if last_close > last_open {
            return false;
        }
    }
    let after = &line[index..];
    let close = after.find(']');
    let block = after.find('{');
    match close {
        None => false,
        Some(c) => block.map(|b| c < b).unwrap_or(true),
    }
}
```

The guard is true when an unclosed `[` is before the match, a `]` is after the
match, and either there is no `{` after the match or the `]` comes before the
`{`. A match inside `<selector>[ ... ]` before the declaration block is not a
color literal.

The caller also skips a whole line before it reads any match. `line_looks_commented`
trims the line. It is true when the trimmed line starts with `//`, `/*`, `*`,
or `<!--`. The color branch does not run on that line. A line whose trimmed
start is not one of those four markers is scanned, even when a comment comes
later on the line. A `#` comment line is not skipped. A continuation line
inside a block comment is skipped only when it starts with `*`.

These examples use a style or JavaScript color context before the span unless
the row states a different case. In this table, Accept means the gate returns
true. It does not mean the allowlist accepts the color. Reject means the gate
returns false, so the span is not a candidate.

| Text | Gate result | Reason |
|---|---|---|
| `color: #abc` | Accept | `STYLE_CONTEXT_RE` matches `color:` in `before`. |
| `background-image: url(#abc)` | Accept | `background-image` is a style context. |
| `{ color: "#abc" }` | Accept | `JS_COLOR_KEY_CONTEXT_RE` matches `{ color:`. |
| `linear-gradient(#abc, #def)` | Accept | `CSS_FUNCTION_CONTEXT_RE` matches the open call. |
| `const label = "#abc"` | Reject | No context pattern matches `before`. |
| `src="data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' fill='#abc'>"` | Reject | `src` is not a color key, and the space before `fill=` is not the start, a comma, or a `{`. |
| `background: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' fill='#abc'>")` | Accept | `background:` earlier in the line matches. The function does not parse the quoted URL. |
| `fill: url(#abc)` | Accept | `fill:` is a style context. |
| `content: url(#abc)` | Reject | `content` is not a context. |
| `%23abc` inside a data URI | Not a candidate | `CSS_COLOR_RE` finds no `#`. |
| `color: red; content: "#abc"` | Accept | The function does not parse the string. `color:` earlier in the line matches. |
| `const msg = "use color: #abc"` | Accept | The function does not parse the string. `color:` inside the string matches. |
| `[data-color="#abc"]` | Reject | `is_inside_css_attribute_selector` is true. |
| `&#abc` | Reject | The character directly before `#` is `&`. |
| `>#abc<` | Reject | The last non-space before is `>`, and the first non-space after is `<`. |
| `# color: #abc` | Accept | `#` is not a comment marker for this scan. |
| `color: #abc` on a line inside `/* ... */` that does not start with a comment marker | Accept | The trimmed line does not start with a comment marker, and `color:` matches. |
| `call(); /* color: #abc */` | Accept | The trimmed line does not start with a comment marker, and `color:` matches. |
| `// color: #abc` at the start of the trimmed line | Not scanned | `line_looks_commented` skips the line. |
| `/* color: #abc */` at the start of the trimmed line | Not scanned | `line_looks_commented` skips the line. |
| `* color: #abc` at the start of the trimmed line | Not scanned | `line_looks_commented` skips the line. |
| `<!-- color: #abc -->` at the start of the trimmed line | Not scanned | `line_looks_commented` skips the line. |
| `call(); // color: #abc` | Accept | The trimmed line does not start with a comment marker, and `color:` matches. |
| `call(); // #abc` | Reject | The trimmed line does not start with a comment marker, and no context pattern matches. |
| `#abc` | Accept | 3 hex digits, then an ASCII word boundary. |
| `#abcd` | Accept | 4 hex digits, then an ASCII word boundary. |
| `#abcde` | Accept by the gate; no finding | 5 hex digits. The parser cannot read it. |
| `#abcdef1` | Accept by the gate; no finding | 7 hex digits. The parser cannot read it. |
| `#123456789` | Reject | 9 hex digits. No length from 3 to 8 leaves an ASCII word boundary. |
| `#abcg` | Reject | `g` is an ASCII word character. No 3-to-8-digit prefix leaves a boundary. |
| `#abc_` | Reject | `_` is an ASCII word character. |
| `#abc-def` | Accept, as the partial token `#abc` | The match stops at the hyphen, a non-word character. |
| `#abcé` | Accept, as the partial token `#abc` | The ASCII word boundary treats `é` as a non-word character. |
| `#ab` | Reject | Fewer than 3 hex digits. |

The gate accepts a 5- or 7-digit hex span because `CSS_COLOR_RE` reads 3 to 8
digits. The parser rejects it. The hex branch reads only 3, 4, 6, or 8 digits
(see the color grammar table). `is_allowed_color_raw` returns true for a value
the parser cannot read. The check does not report the value. The same rule
applies to the shadow path.

Verified against: the color branch of `check_source_design_system` at
`crates/detect/src/design_system.rs:1997-2018`, and the test
`frontmatter_and_fonts` in `crates/detect/src/design_system.rs` under
`mod tests` (a `color: #ff0000` declaration gives a `design-system-color`
finding). The oracle goldens `detect-config-cross-project.json`
(`background: #33d17a` and `border: 2px solid #999`) and
`detect-config-css-json.json` (`box-shadow: ... rgba(99, 102, 241, 0.6)`) show
accepted style declarations and accepted hex and function forms. The test
`node_recorded_edges` at
`crates/foundation/src/color.rs:1193` proves that `parse_any_color("#12345")`
returns None. The test `is_accent_color_cases` at
`crates/core/src/checks/text_rules.rs:657` also rejects `#12345`. No test
covers a color inside a comment, a quoted string, a URL or data-URI, a CSS
attribute selector, an `&` entity, a `>#...<` span, or the exact
partial-token boundary. Those facts come from `line_looks_commented` at
`crates/detect/src/design_system.rs:1679-1682`, `is_probably_color_literal`
at `1730-1753`, and `is_inside_css_attribute_selector` at `1789-1806`.

#### Shadow colors

The design-system check gets shadow colors from two places: the sidecar
`extensions.shadows` list and a source scan.

The sidecar supplies the allowlist. For each entry in `extensions.shadows`,
take its string `value`. Find every `CSS_COLOR_RE` match in that value. Parse
each match with `parse_design_color`. Add each parsed color to the shadow
allowlist. `CSS_COLOR_RE` matches a hex value of 3 to 8 digits, an `rgb()` or
`rgba()` function, an `oklch()` function, or an `hsl()` or `hsla()` function.
It does not match `hwb()`, `oklab()`, `lab()`, `lch()`, `color()`, or a named
color.

The source scan supplies the candidate. For each line, find every
`CSS_COLOR_RE` match. A match must first pass `is_probably_color_literal`. It
must also sit in a color context: a style declaration, a gradient or
`color-mix()` argument, or a JavaScript color key. A match is a shadow color
when the text before it matches `SHADOW_CSS_CONTEXT_RE` or
`SHADOW_JS_CONTEXT_RE`. The Cascading Style Sheets (CSS) form is a
`box-shadow` or `text-shadow` declaration. The JavaScript form is a
`boxShadow` or `textShadow` assignment. The color can come before or after the
lengths and `inset`. For example, in `0 4px 24px rgba(20, 33, 43, 0.12)`, the
match is `rgba(20, 33, 43, 0.12)`. The lengths and `inset` do not affect the
match. `css_color_label` trims the match and collapses each whitespace run to
one space. Then `parse_design_color` reads it.

A multi-shadow list is not split into layers by the design-system check. The
scan finds every color literal in the list. Each literal is a candidate. A
comma inside a color function does not split the list, because `CSS_COLOR_RE`
matches the whole function. The shadow context pattern accepts commas, so a
color in a later layer still sees its `box-shadow` or `boxShadow` keyword.

The comparison uses the 6.0 channel tolerance and the 0.02 alpha tolerance.
`is_allowed_shadow_color_raw` returns false when the shadow allowlist is empty.
A color that the general `colors` or `colorMeta` allowlist accepts passes
before the shadow test runs.

Verified against: the helper test
`crates/core/src/checks/rules.rs::shadow_helpers_match_node` (a function
color, a hex color, a named color, a `var()` that yields no color, and a
`color(display-p3 ...)` span) and the `split_helpers` test at
`crates/foundation/src/js_ext_a.rs:221-233`. No test names the design-system
shadow-allowlist branch. It comes from `add_sidecar_shadows` at
`crates/detect/src/design_system.rs:1079-1096`, `is_allowed_shadow_color_raw`
at `crates/detect/src/design_system.rs:1584-1595`, and the shadow branch at
`crates/detect/src/design_system.rs:1997-2018`.

To extract one color from one layer, use the general helper
`find_shadow_color`. It searches by kind, not by position:

1. The first color function in this set: `rgb`/`rgba`, `hsl`/`hsla`, `hwb`,
   `oklch`, `oklab`, `lch`, `lab`, `color`. The function match runs to the
   first `)`.
2. Else the first hex value `#[0-9a-fA-F]{3,8}` with a word boundary.
3. Else the first word that is a CSS named color.

A function match or a hex match goes through `parse_any_color`. The helper
returns the byte span of the color, so `extract_shadow_lengths` can ignore it.
To split a multi-shadow value into layers, use `split_commas_outside_parens`.
It does not split at a comma when the next parenthesis after the comma is `)`.
It splits at a comma when the next parenthesis is `(` or when no parenthesis
follows.

`parse_design_color` first calls `parse_any_color`. When that returns None, it
uses one fallback: `hsl()` or `hsla()` with a hue, saturation percent,
lightness percent, and optional alpha. The commas are optional. The fallback
uses the local four-argument `hsl_to_rgb(hh, ss, ll, alpha)` in
`crates/detect/src/design_system.rs:653-687`.

A `var(...)` value passes in a source scan because the scan cannot resolve it.
The browser surface resolves it to a computed color, so the browser route can
still judge it.

### Radius

The allowed set is every radius in the frontmatter `rounded` object and the
sidecar `extensions.roundedMeta` object.

The frontmatter `rounded` object is name to length only. Each value is a string
or a number.

The sidecar `roundedMeta` object is name to entry. An entry is one of:

- a scalar string or number (a length);
- an object with these optional fields:
  - `canonical` (string or number),
  - `value` (string or number),
  - `values` (array of string or number),
  - `aliases` (array of string or number),
  - `role` (string).

Only a sidecar `roundedMeta` object entry can hold `values`, `aliases`, and
`role`. The frontmatter `rounded` object never holds them.

```json
{
  "extensions": {
    "roundedMeta": {
      "card": {
        "canonical": "12px",
        "value": "12px",
        "values": ["12px", "0.75rem"],
        "aliases": ["radius-card"],
        "role": "surface"
      },
      "pill": { "canonical": "999px", "role": "pill" },
      "input": "8px"
    }
  }
}
```

A value joins the allowed set only when it is a string or number, is not empty,
does not contain `var(`, does not contain `%`, and resolves to a finite pixel
length at a 16 px root.

A system declares a pill radius in two ways. A frontmatter `rounded` name
matches `(^|\.)(full|pill|round|rounded-full)$`. A sidecar `roundedMeta` name
matches the exact form `^(full|pill|round|rounded-full)$`, or its `role`
matches `^(full|pill|round)$`.

These always pass:

- an empty value,
- `0`, `none`, `initial`, `inherit`,
- a value that contains `var(...)` or `%`,
- a value at or below 0.5 px,
- a pill radius at or above 99 px when the system declares a pill radius.

### Font size

The allowed set is every literal pixel or rem value in
`typography.*.fontSize`. A fluid `clamp()` value is checked at its two
endpoints. A map, variable, or non-literal value is not judged.

The literal pattern is `FONT_SIZE_LITERAL_RE`: `^-?[0-9.]+(?:px|rem)$`.
`resolve_length_px` reads the leading number and converts `px` as-is, `rem` as
16 px per unit, `em` as the given font size per unit, `%` as a percent of the
font size, and a unitless value as a multiple of the font size. The
design-system check passes a 16 px font-size context.

The `typography.scale` member is a mapping. Each value is a string or a number.
Each such value is a font-size step and is not fluid. The keys have no special
meaning. Every other member of `typography` is a role object. The runner reads
its `fontSize` value, lowercases and trims it, then reads a `clamp()` value as
its first and third arguments or reads the value as one literal.

```json
{
  "typography": {
    "scale": { "xs": "0.75rem", "sm": "0.875rem", "lg": "1.125rem" },
    "body": { "fontFamily": "Public Sans, system-ui, sans-serif", "fontSize": "1rem" }
  }
}
```

The check runs only when at least one non-fluid size exists. If every size is
fluid, the check has no ramp and proves nothing.

## Status rules

| Situation | Status |
|---|---|
| No `DESIGN.md` | `not-applicable`. Say that no system exists. |
| `DESIGN.md` exists but has no colors, radii, fonts, or sizes | `not-applicable` for that check. |
| The input contains `var()` in a source scan | `pass` for that value, because the source scan cannot resolve it. The browser route resolves it and can still judge it. |
| The value is outside the allowlist | `fail` or `advisory`, per the check severity. |
| Every sampled value is allowed | `pass`. State the sample. |

A check with no allowlist is not a pass. It is a check with no evidence.

## The drift loop

1. Run the four checks on a sample of the code.
2. Run them again on the rendered page in the browser surface.
3. Compare the two results. A source-only pass and a browser fail means a
   `var()` or a runtime style resolved to a value outside the system.
4. Decide: fix the code, or add the token after user approval.
5. Regenerate the sidecar and every derived file.
6. Re-run the checks.

```mermaid
flowchart LR
    S[Source scan] --> R{Browser same?}
    R -->|Yes| D[Done]
    R -->|No| Q[Find the resolved value]
    Q --> F[Fix code or add token]
    F --> G[Regenerate derived files]
    G --> S
```

## Reading a finding

A finding gives the selector, the file and line when known, the snippet, and
the values. Read it in context before you act.

Three outcomes are possible:

- **Real code defect:** the value is a one-off. Replace it with the token.
- **Missing token after approval:** add the token to `DESIGN.md`. Then
  regenerate.
- **False positive:** the value is an approved exception. Record the exception
  in `DESIGN.md` so the next run knows. Do not hide it in a local ignore
  unless the user agrees.

## Limits

- A source scan cannot resolve `var()` or a runtime theme. It passes a
  `var()` value. A pass on that value is not evidence.
- The color parser reads a bare hue number or `deg` only. It does not read
  `rad`, `grad`, or `turn`. It reads 3, 4, 6, and 8 hex digits. A 5- or
  7-digit hex value is not a color.
- The font-size check reads only `px` and `rem` literals. It does not read
  `em`, `%`, `vh`, `vw`, or a unitless size as a ramp step, although
  `resolve_length_px` can convert some of these.
- A static HTML read cannot evaluate media queries or a framework state.
- A browser scan sees the computed value, but not the source that produced it.
- A native screen has no detector. Use `../guidance/mobile-extraction.md`.
- A design-system check does not judge taste. It judges membership in the
  declared system.

## Embedded source

The four allowlist comparisons and the tolerance constants. The path and the
line range name the source. `parse_any_color` reads the forms in the Color
grammar table. `parse_design_color` adds one comma-separated `hsl()` fallback.
`resolve_length_px` resolves a length to pixels at a 16 px root.

### Library contracts

- `regex = "1"` in `Cargo.toml`. The patterns are `regex::Regex` values. The
  `re!` macro makes a `once_cell::sync::Lazy<Regex>` (`once_cell = "1"`). It
  calls `Regex::new`, `is_match`, and `captures`.
- `serde_json = "1"` in `Cargo.toml`, with the `preserve_order` feature. The
  frontmatter and the sidecar arrive as `serde_json::Value`. The checks read
  `Value::{Object, Array, String, Number, Null}`.

The `js::*` calls are JavaScript-compatibility shims in
`crates/foundation/src/js.rs`: `trim`, `to_lower_case`, `string_to_number`,
`parse_float`, `math_round`, and `is_js_whitespace`. `WS` and `WS_CHARS` are
the JavaScript whitespace classes in the same file. `js_string` is the string
conversion in `crates/detect/src/util.rs`.

```rust
// crates/detect/src/design_system.rs:31-34 — tolerance constants
const COLOR_CHANNEL_TOLERANCE: f64 = 6.0;
const SHADOW_ALPHA_TOLERANCE: f64 = 0.02;
const RADIUS_TOLERANCE_PX: f64 = 0.5;
const FONT_SIZE_TOLERANCE_PX: f64 = 0.5;
```

### Font

```rust
// crates/foundation/src/constants.rs:180-198 — the full generic set
pub const GENERIC_FONTS: &[&str] = &[
    "serif",
    "sans-serif",
    "monospace",
    "cursive",
    "fantasy",
    "inherit",
    "initial",
    "unset",
    "revert",
    "system-ui",
    "ui-serif",
    "ui-sans-serif",
    "ui-monospace",
    "ui-rounded",
    "-apple-system",
    "blinkmacsystemfont",
    "segoe ui",
];
```

```rust
// crates/detect/src/design_system.rs:569-587 — normalize_font_name, split_font_stack
pub fn normalize_font_name(value: &str) -> String {
    let t = js::trim(value);
    let t = IMPORTANT_TAIL_RE.replace(t, "");
    let t = js::trim(&t);
    let t = EDGE_QUOTE_RE.replace_all(t, "");
    let t = t.replace('+', " ");
    let t = WS_RUN_RE.replace_all(&t, " ");
    js::to_lower_case(&t)
}

pub fn split_font_stack(stack: &str) -> Vec<String> {
    let t = IMPORTANT_TAIL_RE.replace(stack, "");
    split_top_level_args(&t)
        .into_iter()
        .map(|font| normalize_font_name(&font))
        .filter(|f| !f.is_empty())
        .collect()
}
```

```rust
// crates/detect/src/design_system.rs:924-966 — split_top_level_args, split_top_level
fn split_top_level_args(s: &str) -> Vec<String> {
    split_top_level(s, |ch| ch == ',')
}

/// Splits on `is_sep` outside parens and quotes; each part is trimmed.
fn split_top_level(s: &str, is_sep: impl Fn(char) -> bool) -> Vec<String> {
    let mut args = Vec::new();
    let mut depth = 0i32;
    let mut current = String::new();
    let mut quote = None;
    let mut escaped = false;
    for ch in s.chars() {
        if escaped {
            current.push(ch);
            escaped = false;
            continue;
        }
        if quote.is_some() && ch == '\\' {
            current.push(ch);
            escaped = true;
            continue;
        }
        if quote == Some(ch) {
            quote = None;
        } else if quote.is_none() && (ch == '\'' || ch == '"') {
            quote = Some(ch);
        } else if quote.is_none() && ch == '(' {
            depth += 1;
        } else if quote.is_none() && ch == ')' {
            depth -= 1;
        }
        if is_sep(ch) && depth == 0 && quote.is_none() {
            args.push(js::trim(&current).to_string());
            current.clear();
            continue;
        }
        current.push(ch);
    }
    if !js::trim(&current).is_empty() {
        args.push(js::trim(&current).to_string());
    }
    args
}
```

```rust
// crates/detect/src/design_system.rs:147-154 — font normalization patterns
re!(EDGE_QUOTE_RE, r#"^["']|["']$"#);
re!(WS_RUN_RE, format!("{WS}+"));
re!(VAR_RE, format!("{}\\(", ci("var")));
re!(
    IMPORTANT_TAIL_RE,
    format!("{WS}*{}{WS}*$", ci("!important"))
);
// The case-sensitive twin, used after the value is lowercased.
re!(
    IMPORTANT_TAIL_CS_RE,
    format!("{WS}*!important{WS}*$")
);
```

```rust
// crates/detect/src/design_system.rs:623-631 — primary_font
pub fn primary_font(stack: &str) -> String {
    if stack.is_empty() || VAR_RE.is_match(stack) || !is_literal_font_stack(stack) {
        return String::new();
    }
    split_font_stack(stack)
        .into_iter()
        .find(|f| !is_generic_font(f))
        .unwrap_or_default()
}

// crates/detect/src/design_system.rs:1545-1553 — is_allowed_font
pub fn is_allowed_font(font: &str, ds: Option<&DesignSystem>) -> bool {
    if font.is_empty() || is_generic_font(font) {
        return true;
    }
    match ds {
        Some(ds) if ds.has_fonts => ds.allowed_fonts.iter().any(|f| f == font),
        _ => true,
    }
}
```

### Color

The accepted-form patterns. `D` is `[0-9]`. `WS` is the JavaScript whitespace
class. `NUM` and `UNUM` are the signed and unsigned numeric patterns in
`crates/foundation/src/color.rs:84-86`. `NONE_RE` is the anchored ASCII
case-insensitive form of `none`, `^[nN][oO][nN][eE]$`, at
`crates/foundation/src/color.rs:827`. `B` is the ASCII word boundary
`(?-u:\b)`. `WSC` is the JavaScript whitespace character class.

```rust
// crates/foundation/src/color.rs:84-86 — numeric patterns
const NUM: &str = r"[-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?";
const UNUM: &str = r"(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?";

// crates/foundation/src/color.rs:827 — NONE_RE
re!(NONE_RE, format!(r"^{}$", ci("none")));
```

```rust
// crates/foundation/src/color.rs:866-942 — the accepted-form patterns
re!(
    ANY_RGB,
    format!(
        r"rgba?\({WS}*({D}+(?:\.{D}+)?){WS}*,?{WS}*({D}+(?:\.{D}+)?){WS}*,?{WS}*({D}+(?:\.{D}+)?)(?:{WS}*[,/]{WS}*([0-9.]+)(%)?)?{WS}*\)"
    )
);
re!(ANY_HEX, r"^#([0-9a-fA-F]{3,8})$".to_string());
re!(
    ANY_OKLCH,
    format!(
        r"{}\({WS}*({UNUM})(%?){WS}*[{WSC},]*{WS}*({UNUM}){WS}*[{WSC},]+{WS}*({NUM})(?:{})?(?:{WS}*/{WS}*({UNUM})(%)?)?{WS}*\)",
        ci("oklch"),
        ci("deg"),
        WSC = js::WS_CHARS
    )
);
re!(
    ANY_OKLAB,
    format!(
        r"{}\({WS}*({UNUM})(%?){WS}+({NUM})(%?){WS}+({NUM})(%?)(?:{WS}*/{WS}*({UNUM})(%)?)?{WS}*\)",
        ci("oklab")
    )
);
re!(
    ANY_LCH,
    format!(
        r"^{}\({WS}*({UNUM}%?|{none}){WS}+({UNUM}%?|{none}){WS}+({NUM})(?:{deg})?(?:{WS}*/{WS}*({UNUM}%?|{none}))?{WS}*\)$",
        ci("lch"),
        none = ci("none"),
        deg = ci("deg")
    )
);
re!(
    ANY_LAB,
    format!(
        r"^{}\({WS}*({UNUM}%?|{none}){WS}+({NUM}%?|{none}){WS}+({NUM}%?|{none})(?:{WS}*/{WS}*({UNUM}%?|{none}))?{WS}*\)$",
        ci("lab"),
        none = ci("none")
    )
);
re!(
    ANY_COLOR_FN,
    format!(
        r"^{}\({WS}*([a-zA-Z0-9\-]+){WS}+(-?[0-9.eE+\-]+%?|{none}){WS}+(-?[0-9.eE+\-]+%?|{none}){WS}+(-?[0-9.eE+\-]+%?|{none})(?:{WS}*/{WS}*([0-9.]+%?|{none}))?{WS}*\)$",
        ci("color"),
        none = ci("none")
    )
);
re!(
    ANY_HSL,
    format!(
        r"{}{}?\({WS}*(-?[0-9.]+)(?:{deg})?{WS}*[,{WSC}]{WS}*([0-9.]+)%{WS}*[,{WSC}]{WS}*([0-9.]+)%(?:{WS}*[,/]{WS}*([0-9.]+)(%)?)?{WS}*\)",
        ci("hsl"),
        ci("a"),
        deg = ci("deg"),
        WSC = js::WS_CHARS
    )
);
re!(
    ANY_HWB,
    format!(
        r"{}\({WS}*(-?[0-9.]+)(?:{deg})?{WS}+([0-9.]+)%{WS}+([0-9.]+)%(?:{WS}*/{WS}*([0-9.]+)(%)?)?{WS}*\)",
        ci("hwb"),
        deg = ci("deg")
    )
);

/// JS `m[a] === '%' ? parseFloat(m[n]) / 100 : parseFloat(m[n])` alpha rule.
fn alpha_from(num: &str, pct: Option<&str>) -> f64 {
    let alpha = parse_float(num);
    if pct == Some("%") {
        alpha / 100.0
    } else {
        alpha
    }
}
```

```rust
// crates/foundation/src/color.rs:467-507 — gamut helpers
fn clamp01(x: f64) -> f64 {
    if x.is_finite() {
        math_max(0.0, math_min(1.0, x))
    } else {
        0.0
    }
}

fn encode_srgb_channel(x: f64) -> f64 {
    let c = clamp01(x);
    let v = if c <= 0.0031308 {
        12.92 * c
    } else {
        1.055 * math_pow(c, 1.0 / 2.4) - 0.055
    };
    math_round(v * 255.0)
}

fn decode_srgb_channel(x: f64) -> f64 {
    let c = if x.is_finite() { x } else { 0.0 };
    let sign = if c < 0.0 { -1.0 } else { 1.0 };
    let abs = c.abs();
    sign * if abs <= 0.04045 {
        abs / 12.92
    } else {
        math_pow((abs + 0.055) / 1.055, 2.4)
    }
}

fn linear_srgb_to_color(r: f64, g: f64, b: f64) -> Rgba {
    Rgba::new(
        encode_srgb_channel(r),
        encode_srgb_channel(g),
        encode_srgb_channel(b),
        1.0,
    )
}
```

```rust
// crates/foundation/src/color.rs:510-645 — color-space conversions
pub fn oklab_to_rgb(l: f64, a: f64, b: f64) -> Rgba {
    let l_ = l + 0.3963377774 * a + 0.2158037573 * b;
    let m_ = l - 0.1055613458 * a - 0.0638541728 * b;
    let s_ = l - 0.0894841775 * a - 1.2914855480 * b;
    let lc = l_ * l_ * l_;
    let mc = m_ * m_ * m_;
    let sc = s_ * s_ * s_;
    linear_srgb_to_color(
        4.0767416621 * lc - 3.3077115913 * mc + 0.2309699292 * sc,
        -1.2684380046 * lc + 2.6097574011 * mc - 0.3413193965 * sc,
        -0.0041960863 * lc - 0.7034186147 * mc + 1.7076147010 * sc,
    )
}

pub fn oklch_to_rgb(l: f64, c: f64, h: f64) -> Rgba {
    let h_rad = (h * std::f64::consts::PI) / 180.0;
    oklab_to_rgb(l, c * math_cos(h_rad), c * math_sin(h_rad))
}

pub fn lab_to_rgb(l: f64, a: f64, b: f64) -> Rgba {
    let kappa = 24389.0 / 27.0;
    let epsilon = 216.0 / 24389.0;
    let fy = (l + 16.0) / 116.0;
    let fx = fy + a / 500.0;
    let fz = fy - b / 200.0;
    let invert = |t: f64| {
        if t * t * t > epsilon {
            t * t * t
        } else {
            (116.0 * t - 16.0) / kappa
        }
    };
    let yr = if l > kappa * epsilon {
        math_pow((l + 16.0) / 116.0, 3.0)
    } else {
        l / kappa
    };
    let xn = 0.3457 / 0.3585;
    let zn = (1.0 - 0.3457 - 0.3585) / 0.3585;
    let x = invert(fx) * xn;
    let y = yr;
    let z = invert(fz) * zn;
    linear_srgb_to_color(
        3.1341359569958707 * x - 1.6173863321612538 * y - 0.4906619460083532 * z,
        -0.9787955029120890 * x + 1.9162545672595240 * y + 0.0334427311613195 * z,
        0.0719553798841168 * x - 0.2289768264158322 * y + 1.4053860583241250 * z,
    )
}

pub fn lch_to_rgb(l: f64, c: f64, h: f64) -> Rgba {
    let h_rad = (h * std::f64::consts::PI) / 180.0;
    lab_to_rgb(l, c * math_cos(h_rad), c * math_sin(h_rad))
}

pub fn color_function_to_rgb(space: &str, c1: f64, c2: f64, c3: f64) -> Option<Rgba> {
    match space {
        "srgb" => Some(Rgba::new(
            math_round(clamp01(c1) * 255.0),
            math_round(clamp01(c2) * 255.0),
            math_round(clamp01(c3) * 255.0),
            1.0,
        )),
        "srgb-linear" => Some(linear_srgb_to_color(c1, c2, c3)),
        "display-p3" => {
            let (r, g, b) = (
                decode_srgb_channel(c1),
                decode_srgb_channel(c2),
                decode_srgb_channel(c3),
            );
            Some(linear_srgb_to_color(
                1.2249401762805587 * r - 0.2249404646817506 * g + 0.0000002884022551 * b,
                -0.0420569547096138 * r + 1.0420571661298634 * g - 0.0000002113202247 * b,
                -0.0196375587040044 * r - 0.0786360772174755 * g + 1.0982736359214800 * b,
            ))
        }
        _ => None,
    }
}

pub fn hsl_to_rgb(h: f64, s: f64, l: f64) -> Rgba {
    let h = ((h % 360.0) + 360.0) % 360.0;
    let c = (1.0 - (2.0 * l - 1.0).abs()) * s;
    let x = c * (1.0 - (((h / 60.0) % 2.0) - 1.0).abs());
    let m0 = l - c / 2.0;
    let (r, g, b) = if h < 60.0 {
        (c, x, 0.0)
    } else if h < 120.0 {
        (x, c, 0.0)
    } else if h < 180.0 {
        (0.0, c, x)
    } else if h < 240.0 {
        (0.0, x, c)
    } else if h < 300.0 {
        (x, 0.0, c)
    } else {
        (c, 0.0, x)
    };
    Rgba::new(
        math_round((r + m0) * 255.0),
        math_round((g + m0) * 255.0),
        math_round((b + m0) * 255.0),
        1.0,
    )
}

pub fn hwb_to_rgb(h: f64, w: f64, bl: f64) -> Rgba {
    if w + bl >= 1.0 {
        let g = math_round((w / (w + bl)) * 255.0);
        return Rgba::new(g, g, g, 1.0);
    }
    let base = hsl_to_rgb(h, 1.0, 0.5);
    let mix = |c: f64| math_round(((c / 255.0) * (1.0 - w - bl) + w) * 255.0);
    Rgba::new(mix(base.r), mix(base.g), mix(base.b), 1.0)
}
```

```rust
// crates/foundation/src/color.rs:650-698 — the named-color table and lookup
pub const CSS_NAMED_COLORS: &[(&str, Rgba)] = &[
    ("black", Rgba::named(0.0, 0.0, 0.0)),
    ("white", Rgba::named(255.0, 255.0, 255.0)),
    ("gray", Rgba::named(128.0, 128.0, 128.0)),
    ("grey", Rgba::named(128.0, 128.0, 128.0)),
    ("silver", Rgba::named(192.0, 192.0, 192.0)),
    ("dimgray", Rgba::named(105.0, 105.0, 105.0)),
    ("darkgray", Rgba::named(169.0, 169.0, 169.0)),
    ("lightgray", Rgba::named(211.0, 211.0, 211.0)),
    ("gainsboro", Rgba::named(220.0, 220.0, 220.0)),
    ("whitesmoke", Rgba::named(245.0, 245.0, 245.0)),
    ("red", Rgba::named(255.0, 0.0, 0.0)),
    ("crimson", Rgba::named(220.0, 20.0, 60.0)),
    ("tomato", Rgba::named(255.0, 99.0, 71.0)),
    ("coral", Rgba::named(255.0, 127.0, 80.0)),
    ("salmon", Rgba::named(250.0, 128.0, 114.0)),
    ("orange", Rgba::named(255.0, 165.0, 0.0)),
    ("gold", Rgba::named(255.0, 215.0, 0.0)),
    ("yellow", Rgba::named(255.0, 255.0, 0.0)),
    ("olive", Rgba::named(128.0, 128.0, 0.0)),
    ("lime", Rgba::named(0.0, 255.0, 0.0)),
    ("green", Rgba::named(0.0, 128.0, 0.0)),
    ("teal", Rgba::named(0.0, 128.0, 128.0)),
    ("turquoise", Rgba::named(64.0, 224.0, 208.0)),
    ("cyan", Rgba::named(0.0, 255.0, 255.0)),
    ("aqua", Rgba::named(0.0, 255.0, 255.0)),
    ("skyblue", Rgba::named(135.0, 206.0, 235.0)),
    ("dodgerblue", Rgba::named(30.0, 144.0, 255.0)),
    ("blue", Rgba::named(0.0, 0.0, 255.0)),
    ("navy", Rgba::named(0.0, 0.0, 128.0)),
    ("indigo", Rgba::named(75.0, 0.0, 130.0)),
    ("rebeccapurple", Rgba::named(102.0, 51.0, 153.0)),
    ("purple", Rgba::named(128.0, 0.0, 128.0)),
    ("violet", Rgba::named(238.0, 130.0, 238.0)),
    ("orchid", Rgba::named(218.0, 112.0, 214.0)),
    ("magenta", Rgba::named(255.0, 0.0, 255.0)),
    ("fuchsia", Rgba::named(255.0, 0.0, 255.0)),
    ("hotpink", Rgba::named(255.0, 105.0, 180.0)),
    ("pink", Rgba::named(255.0, 192.0, 203.0)),
    ("maroon", Rgba::named(128.0, 0.0, 0.0)),
];

pub fn named_color(name: &str) -> Option<&'static Rgba> {
    CSS_NAMED_COLORS
        .iter()
        .find(|(n, _)| *n == name)
        .map(|(_, c)| c)
}
```

```rust
// crates/foundation/src/color.rs:700-810 — split_top_level_commas and
// parse_color_mix
pub fn split_top_level_commas(s: &str) -> Vec<String> {
    let mut parts = Vec::new();
    let mut depth: i64 = 0;
    let mut start = 0usize;
    for (i, ch) in s.char_indices() {
        if ch == '(' {
            depth += 1;
        } else if ch == ')' {
            depth = std::cmp::max(0, depth - 1);
        } else if ch == ',' && depth == 0 {
            parts.push(js::trim(&s[start..i]).to_string());
            start = i + 1;
        }
    }
    let tail = js::trim(&s[start..]);
    if !tail.is_empty() {
        parts.push(tail.to_string());
    }
    parts
}

re!(COLOR_MIX_HEAD, format!(r"^{}\(", ci("color-mix")));
re!(IN_SPACE, format!(r"^{}{WS}", ci("in")));
re!(PCT_TRAIL, format!(r"{WS}+([0-9.]+)%$"));
re!(PCT_LEAD, format!(r"^([0-9.]+)%{WS}+"));
re!(TRANSPARENT_RE, format!(r"^{}$", ci("transparent")));

fn grp<'a>(c: &regex::Captures<'a>, i: usize) -> Option<&'a str> {
    c.get(i).map(|m| m.as_str())
}

struct MixComponent {
    color: Rgba,
    pct: Option<f64>,
}

fn parse_mix_component(component: &str) -> Option<MixComponent> {
    let mut pct = None;
    let mut color_str = component;
    if let Some(m) = PCT_TRAIL.captures(component) {
        pct = Some(parse_float(grp(&m, 1).unwrap()));
        color_str = js::trim(&component[..m.get(0).unwrap().start()]);
    } else if let Some(m) = PCT_LEAD.captures(component) {
        pct = Some(parse_float(grp(&m, 1).unwrap()));
        color_str = js::trim(&component[m.get(0).unwrap().end()..]);
    }
    let color = if TRANSPARENT_RE.is_match(color_str) {
        Some(Rgba::new(0.0, 0.0, 0.0, 0.0))
    } else {
        parse_any_color(Some(color_str))
    };
    color.map(|color| MixComponent { color, pct })
}

pub fn parse_color_mix(s: &str) -> Option<Rgba> {
    if !COLOR_MIX_HEAD.is_match(js::trim(s)) {
        return None;
    }
    let bytes = s.as_bytes();
    let open = s.find('(')?;
    let mut depth = 0i64;
    let mut end: Option<usize> = None;
    let mut i = open;
    while i < bytes.len() {
        if bytes[i] == b'(' {
            depth += 1;
        } else if bytes[i] == b')' {
            depth -= 1;
            if depth == 0 {
                end = Some(i);
                break;
            }
        }
        i += 1;
    }
    let end = end?;
    let args = split_top_level_commas(&s[open + 1..end]);
    if args.len() != 3 || !IN_SPACE.is_match(&args[0]) {
        return None;
    }
    let c1 = parse_mix_component(&args[1])?;
    let c2 = parse_mix_component(&args[2])?;
    let (p1, p2) = match (c1.pct, c2.pct) {
        (None, None) => (50.0, 50.0),
        (None, Some(p2)) => (100.0 - p2, p2),
        (Some(p1), None) => (p1, 100.0 - p1),
        (Some(p1), Some(p2)) => (p1, p2),
    };
    let sum = p1 + p2;
    if sum <= 0.0 {
        return None;
    }
    let w1 = p1 / sum;
    let w2 = p2 / sum;
    let alpha_scale = if sum < 100.0 { sum / 100.0 } else { 1.0 };
    let a1 = c1.color.alpha_or_one();
    let a2 = c2.color.alpha_or_one();
    let a = (a1 * w1 + a2 * w2) * alpha_scale;
    if a <= 0.0 {
        return Some(Rgba::new(0.0, 0.0, 0.0, 0.0));
    }
    let mix = |x1: f64, x2: f64| math_round((x1 * a1 * w1 + x2 * a2 * w2) / (a1 * w1 + a2 * w2));
    Some(Rgba::new(
        mix(c1.color.r, c2.color.r),
        mix(c1.color.g, c2.color.g),
        mix(c1.color.b, c2.color.b),
        math_min(1.0, a),
    ))
}
```

```rust
// crates/foundation/src/color.rs:830-862 — channel and alpha tokens
fn parse_color_component(token: Option<&str>, scale: f64) -> Option<f64> {
    let t = js::trim(token?);
    if NONE_RE.is_match(t) {
        return Some(0.0);
    }
    let num = parse_float(t);
    if !num.is_finite() {
        return None;
    }
    Some(if t.ends_with('%') {
        (num / 100.0) * scale
    } else {
        num
    })
}

fn parse_alpha_token(token: Option<&str>) -> f64 {
    let Some(token) = token else { return 1.0 };
    let t = js::trim(token);
    if NONE_RE.is_match(t) {
        return 1.0;
    }
    let num = parse_float(t);
    if !num.is_finite() {
        return 1.0;
    }
    if t.ends_with('%') {
        num / 100.0
    } else {
        num
    }
}
```

```rust
// crates/detect/src/design_system.rs:689-711 — parse_design_color and the
// comma-separated hsl() fallback
re!(
    HSL_FALLBACK_RE,
    format!(
        "{hsl}[aA]?\\({WS}*([-0-9.]+)(?:{deg})?{WS}*,?{WS}*([0-9.]+)%{WS}*,?{WS}*([0-9.]+)%(?:{WS}*[,/]{WS}*([0-9.]+))?{WS}*\\)",
        hsl = ci("hsl"),
        deg = ci("deg")
    )
);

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
```

```rust
// crates/detect/src/design_system.rs:653-687 — local four-argument hsl_to_rgb
fn hsl_to_rgb(hh: f64, ss: f64, ll: f64, alpha: f64) -> Rgba {
    let h = (((hh % 360.0) + 360.0) % 360.0) / 360.0;
    let s = js::math_max(0.0, js::math_min(1.0, ss));
    let l = js::math_max(0.0, js::math_min(1.0, ll));
    let hue2rgb = |p: f64, q: f64, mut t: f64| {
        if t < 0.0 {
            t += 1.0;
        }
        if t > 1.0 {
            t -= 1.0;
        }
        if t < 1.0 / 6.0 {
            return p + (q - p) * 6.0 * t;
        }
        if t < 1.0 / 2.0 {
            return q;
        }
        if t < 2.0 / 3.0 {
            return p + (q - p) * (2.0 / 3.0 - t) * 6.0;
        }
        p
    };
    let q = if l < 0.5 {
        l * (1.0 + s)
    } else {
        l + s - l * s
    };
    let p = 2.0 * l - q;
    Rgba::new(
        math_round(hue2rgb(p, q, h + 1.0 / 3.0) * 255.0),
        math_round(hue2rgb(p, q, h) * 255.0),
        math_round(hue2rgb(p, q, h - 1.0 / 3.0) * 255.0),
        alpha,
    )
}
```

The fallback uses the local `hsl_to_rgb(hh, ss, ll, alpha)` at
`crates/detect/src/design_system.rs:653-687`. The dispatch body of
`parse_any_color` is at `crates/foundation/src/color.rs:944-1110`. It tests
these forms and returns `None` when no form matches. The color-space conversions are
in the same file: `oklab_to_rgb` 510, `oklch_to_rgb` 541, `lab_to_rgb` 547,
`lch_to_rgb` 578, `color_function_to_rgb` 584, `hsl_to_rgb` 610,
`hwb_to_rgb` 637, `named_color` 693, and `parse_color_mix` 756.

```rust
// crates/detect/src/design_system.rs:648-651 — colors_close
fn colors_close(a: &Rgba, b: &Rgba) -> bool {
    js::math_max3((a.r - b.r).abs(), (a.g - b.g).abs(), (a.b - b.b).abs())
        <= COLOR_CHANNEL_TOLERANCE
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

// crates/detect/src/design_system.rs:1584-1595 — is_allowed_shadow_color_raw
pub fn is_allowed_shadow_color_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| !d.allowed_shadow_colors.is_empty()) else {
        return false;
    };
    let Some(parsed) = parse_design_color(&js::to_lower_case(js::trim(raw))) else {
        return false;
    };
    ds.allowed_shadow_colors.iter().any(|entry| {
        colors_close(&parsed, entry)
            && (parsed.alpha_or_one() - entry.alpha_or_one()).abs() <= SHADOW_ALPHA_TOLERANCE
    })
}
```

```rust
// crates/detect/src/design_system.rs:97-105 — CSS_COLOR_RE
re!(
    CSS_COLOR_RE,
    format!(
        "#[0-9a-fA-F]{{3,8}}(?-u:\\b)|{rgb}[aA]?\\([^)]+\\)|{oklch}\\([^)]+\\)|{hsl}[aA]?\\([^)]+\\)",
        rgb = ci("rgb"),
        oklch = ci("oklch"),
        hsl = ci("hsl")
    )
);
```

```rust
// crates/detect/src/design_system.rs:1079-1096 — add_sidecar_shadows
fn add_sidecar_shadows(out: &mut DesignSystem, sidecar: Option<&Value>) {
    let Some(Value::Array(shadows)) = sidecar
        .and_then(|s| s.get("extensions"))
        .and_then(|e| e.get("shadows"))
    else {
        return;
    };
    for entry in shadows {
        let Some(Value::String(value)) = entry.get("value") else {
            continue;
        };
        for m in CSS_COLOR_RE.find_iter(value) {
            if let Some(parsed) = parse_design_color(m.as_str()) {
                out.allowed_shadow_colors.push(parsed);
            }
        }
    }
}
```

```rust
// crates/detect/src/design_system.rs:1755-1787 — shadow context patterns and
// is_shadow_property_context
const QUOTED_STRING_SRC: &str = r#""[^"]*"|'[^']*'"#;
static INTERPOLATION_SRC: Lazy<String> = Lazy::new(|| {
    format!(
        "\\$\\{{(?:{q}|\\{{(?:{q}|[^{{}}\"'`])*\\}}|[^{{}}\"'`])*\\}}",
        q = QUOTED_STRING_SRC
    )
});
static SHADOW_CSS_CONTEXT_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        "(?:^|[{{{WS_CHARS};\"'`(,])(?:{box_shadow}|{text_shadow}){WS}*:{WS}*(?:{interp}|[^;{{}}\"'`])*$",
        WS_CHARS = impeccable_core::js::WS_CHARS,
        WS = WS,
        box_shadow = ci("box-shadow"),
        text_shadow = ci("text-shadow"),
        interp = *INTERPOLATION_SRC
    ))
    .unwrap()
});
static SHADOW_JS_CONTEXT_RE: Lazy<Regex> = Lazy::new(|| {
    Regex::new(&format!(
        "(?:^|[,{{]{WS}*)(?:{box_shadow}|{text_shadow}){WS}*[:=]{WS}*[\"'`]?(?:{interp}|[^\"'`}}])*$",
        WS = WS,
        box_shadow = ci("boxShadow"),
        text_shadow = ci("textShadow"),
        interp = *INTERPOLATION_SRC
    ))
    .unwrap()
});

fn is_shadow_property_context(line: &str, start: usize) -> bool {
    let before = &line[..start];
    SHADOW_CSS_CONTEXT_RE.is_match(before) || SHADOW_JS_CONTEXT_RE.is_match(before)
}
```

```rust
// crates/detect/src/design_system.rs:1997-2018 — the shadow color branch
if ds.has_colors {
    for m in CSS_COLOR_RE.find_iter(line) {
        if !is_probably_color_literal(line, m.start(), m.as_str()) {
            continue;
        }
        let raw = css_color_label(m.as_str());
        if is_allowed_color_raw(&raw, Some(ds)) {
            continue;
        }
        if is_shadow_property_context(line, m.start())
            && is_allowed_shadow_color_raw(&raw, Some(ds))
        {
            continue;
        }
        findings.push(make_design_finding(
            "design-system-color",
            file_path,
            &format!("Undocumented color {raw} is outside DESIGN.md colors"),
            line_num,
            &raw,
        ));
    }
}
```

```rust
// crates/foundation/src/rules/types.rs:464-537 — ShadowColor,
// find_shadow_color, and extract_shadow_lengths
pub struct ShadowColor {
    pub color: Option<Rgba>,
    pub start: usize,
    pub end: usize,
}

re!(
    SHADOW_COLOR_FN,
    format!(
        r"(?:{}[aA]?|{}[aA]?|{}|{}|{}|{}|{}|{})\([^)]*\)",
        ci("rgb"),
        ci("hsl"),
        ci("hwb"),
        ci("oklch"),
        ci("oklab"),
        ci("lch"),
        ci("lab"),
        ci("color")
    )
);

re!(SHADOW_HEX, format!(r"#[0-9a-fA-F]{{3,8}}{B}"));
re!(SHADOW_WORD, r"[a-zA-Z][a-zA-Z]*".to_string());

pub fn find_shadow_color(layer: &str) -> Option<ShadowColor> {
    if let Some(m) = SHADOW_COLOR_FN.find(layer) {
        return Some(ShadowColor {
            color: parse_any_color(Some(m.as_str())),
            start: m.start(),
            end: m.end(),
        });
    }
    if let Some(m) = SHADOW_HEX.find(layer) {
        return Some(ShadowColor {
            color: parse_any_color(Some(m.as_str())),
            start: m.start(),
            end: m.end(),
        });
    }
    for m in SHADOW_WORD.find_iter(layer) {
        if let Some(named) = named_color(&js::to_lower_case(m.as_str())) {
            return Some(ShadowColor {
                color: Some(Rgba::new(named.r, named.g, named.b, 1.0)),
                start: m.start(),
                end: m.end(),
            });
        }
    }
    None
}

re!(SHADOW_LEN, format!(r"(-?{D}*\.?{D}+)(px|rem|em)?"));

pub fn extract_shadow_lengths(layer: &str, color_span: Option<(usize, usize)>) -> Vec<f64> {
    let stripped: String = match color_span {
        Some((s, e)) => format!("{} {}", &layer[..s], &layer[e..]),
        None => layer.to_string(),
    };
    let mut vals = Vec::new();
    for m in SHADOW_LEN.captures_iter(&stripped) {
        let mut v = parse_float(&m[1]);
        if matches!(m.get(2).map(|u| u.as_str()), Some("rem") | Some("em")) {
            v *= 16.0;
        }
        vals.push(v);
    }
    vals
}
```

```rust
// crates/foundation/src/js_ext_a.rs:71-98 — split_commas_outside_parens
pub fn split_commas_outside_parens(s: &str) -> Vec<&str> {
    let bytes = s.as_bytes();
    let mut parts = Vec::new();
    let mut start = 0usize;
    for (i, &b) in bytes.iter().enumerate() {
        if b != b',' {
            continue;
        }
        let mut closes_first = false;
        for &c in &bytes[i + 1..] {
            if c == b'(' {
                break;
            }
            if c == b')' {
                closes_first = true;
                break;
            }
        }
        if closes_first {
            continue;
        }
        parts.push(&s[start..i]);
        start = i + 1;
    }
    parts.push(&s[start..]);
    parts
}
```

### Radius

```rust
// crates/detect/src/design_system.rs:1598-1621 — is_allowed_radius_raw
pub fn is_allowed_radius_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| d.has_radii) else {
        return true;
    };
    let text = js::to_lower_case(js::trim(raw));
    if text.is_empty() || text == "0" || text == "none" || text == "initial" || text == "inherit" {
        return true;
    }
    if text.contains("var(") || text.contains('%') {
        return true;
    }
    let Some(px) = resolve_length_px(Some(&text), 16.0) else {
        return true;
    };
    if !px.is_finite() || px <= RADIUS_TOLERANCE_PX {
        return true;
    }
    if ds.has_pill_radius && px >= 99.0 {
        return true;
    }
    ds.allowed_radii
        .iter()
        .any(|entry| (entry.px - px).abs() <= RADIUS_TOLERANCE_PX)
}
```

```rust
// crates/detect/src/design_system.rs:999-1077 — rounded schema consumption
re!(PILL_NAME_RE, "(^|\\.)(full|pill|round|rounded-full)$");
re!(PILL_EXACT_RE, "^(full|pill|round|rounded-full)$");
re!(PILL_ROLE_RE, format!("^({}|{}|{})$", ci("full"), ci("pill"), ci("round")));

fn add_rounded_scale(out: &mut DesignSystem, rounded: Option<&Value>) {
    let Some(Value::Object(rounded)) = rounded else { return; };
    for (raw_name, value) in rounded {
        let name = js::to_lower_case(unquote_yaml_key(raw_name));
        add_rounded_token(out, &name, value);
    }
}

fn add_rounded_token(out: &mut DesignSystem, name: &str, value: &Value) {
    if !is_string_or_number(value) { return; }
    let raw = js::trim(&js_string(value)).to_string();
    if raw.is_empty() || VAR_RE.is_match(&raw) || raw.contains('%') { return; }
    let Some(px) = resolve_length_px(Some(&raw), 16.0) else { return; };
    if !px.is_finite() { return; }
    out.allowed_radii.push(AllowedRadius { name: name.to_string(), value: raw, px });
    if PILL_NAME_RE.is_match(name) { out.has_pill_radius = true; }
}

fn add_sidecar_radii(out: &mut DesignSystem, sidecar: Option<&Value>) {
    let Some(rounded_meta) = sidecar
        .and_then(|s| s.get("extensions"))
        .and_then(|e| e.get("roundedMeta"))
        .and_then(|c| c.as_object())
    else { return; };
    for (raw_name, meta) in rounded_meta {
        let name = js::to_lower_case(unquote_yaml_key(raw_name));
        if is_string_or_number(meta) {
            add_rounded_token(out, &format!("sidecar.{name}"), meta);
            continue;
        }
        let Some(meta) = meta.as_object() else { continue; };
        for key in ["canonical", "value"] {
            if let Some(v) = meta.get(key) {
                if is_string_or_number(v) {
                    add_rounded_token(out, &format!("sidecar.{name}.{key}"), v);
                }
            }
        }
        for key in ["values", "aliases"] {
            let Some(Value::Array(list)) = meta.get(key) else { continue; };
            for (index, value) in list.iter().enumerate() {
                add_rounded_token(out, &format!("sidecar.{name}.{key}[{index}]"), value);
            }
        }
        let role = value_to_string_nullish(meta.get("role"));
        if PILL_EXACT_RE.is_match(&name) || PILL_ROLE_RE.is_match(&role) {
            out.has_pill_radius = true;
        }
    }
}
```

### Font size

```rust
// crates/foundation/src/css/measures.rs:368-390 — resolve_length_px
pub fn resolve_length_px(value: Option<&str>, font_size_px: f64) -> Option<f64> {
    let value = value?;
    if value.is_empty() || value == "normal" || value == "auto" || value == "inherit" {
        return None;
    }
    let num = parse_float(value);
    if num.is_nan() {
        return None;
    }
    if value.ends_with("px") {
        return Some(num);
    }
    if value.ends_with("rem") {
        return Some(num * 16.0);
    }
    if value.ends_with("em") {
        return Some(num * font_size_px);
    }
    if value.ends_with('%') {
        return Some((num / 100.0) * font_size_px);
    }
    Some(num * font_size_px)
}
```

```rust
// crates/detect/src/design_system.rs:93-96 — the literal pattern
re!(
    FONT_SIZE_LITERAL_RE,
    format!("^-?[{D}.]+(?:px|rem)$", D = "0-9")
);
```

```rust
// crates/detect/src/design_system.rs:875-898 — value_to_string_nullish,
// add_font_size_step
fn value_to_string_nullish(v: Option<&Value>) -> String {
    match v {
        None | Some(Value::Null) => String::new(),
        Some(v) => js_string(v),
    }
}

fn add_font_size_step(out: &mut DesignSystem, raw: &str, fluid: bool) {
    let text = js::to_lower_case(js::trim(raw));
    if !FONT_SIZE_LITERAL_RE.is_match(&text) {
        return;
    }
    let Some(px) = resolve_length_px(Some(&text), 16.0) else {
        return;
    };
    if !px.is_finite() || px <= 0.0 {
        return;
    }
    out.allowed_font_sizes.push(AllowedFontSize {
        value: text,
        px,
        fluid,
    });
}

fn is_string_or_number(v: &Value) -> bool {
    matches!(v, Value::String(_) | Value::Number(_))
}
```

```rust
// crates/detect/src/design_system.rs:1630-1677 — the font-size ramp check
fn font_size_step_status(raw: &str, ds: &DesignSystem) -> StepStatus {
    let text = js::to_lower_case(js::trim(raw));
    if !FONT_SIZE_LITERAL_RE.is_match(&text) {
        return StepStatus::Unjudgeable;
    }
    let Some(px) = resolve_length_px(Some(&text), 16.0) else {
        return StepStatus::Unjudgeable;
    };
    if !px.is_finite() || px <= 0.0 {
        return StepStatus::Unjudgeable;
    }
    if ds
        .allowed_font_sizes
        .iter()
        .any(|entry| (entry.px - px).abs() <= FONT_SIZE_TOLERANCE_PX)
    {
        StepStatus::OnRamp
    } else {
        StepStatus::OffRamp
    }
}

pub fn off_ramp_clamp_endpoints(raw: &str, ds: Option<&DesignSystem>) -> Option<Vec<String>> {
    let ds = ds.filter(|d| d.has_font_sizes)?;
    let cleaned = IMPORTANT_TAIL_RE.replace(js::trim(raw), "");
    let args = parse_clamp_args(&cleaned)?;
    Some(
        [args[0].clone(), args[2].clone()]
            .into_iter()
            .filter(|endpoint| font_size_step_status(endpoint, ds) == StepStatus::OffRamp)
            .collect(),
    )
}

pub fn is_allowed_font_size_raw(raw: &str, ds: Option<&DesignSystem>) -> bool {
    let Some(ds) = ds.filter(|d| d.has_font_sizes) else {
        return true;
    };
    let text = js::to_lower_case(js::trim(raw));
    let text = IMPORTANT_TAIL_CS_RE.replace(&text, "");
    if let Some(off) = off_ramp_clamp_endpoints(&text, Some(ds)) {
        return off.is_empty();
    }
    font_size_step_status(&text, ds) != StepStatus::OffRamp
}
```

`ANY` is the constant `(?s:.)` in `crates/detect/src/util.rs:15`. It matches any
one character, including `)` and a line break. So `{ANY}+` can capture a nested
function such as `calc(...)`, and the final literal `\)` matches the last
closing parenthesis. The capture is greedy.

The exact pattern is
`^clamp\({WS}*({ANY}+){WS}*\)$`. The `clamp` head is case-insensitive. The
greedy `{ANY}+` takes the inner argument text, and the final `{WS}*\)` takes
the last closing parenthesis.

Verified against: no test names `CLAMP_RE` or `ANY`. Both come from
`crates/detect/src/util.rs:15` and
`crates/detect/src/design_system.rs:900-921`.

```rust
// crates/detect/src/util.rs:15 — ANY
pub const ANY: &str = "(?s:.)";
```

```rust
// crates/detect/src/design_system.rs:900-922 — CLAMP_RE, parse_clamp_args,
// add_clamp_endpoints
re!(
    CLAMP_RE,
    format!("^{}\\({WS}*({ANY}+){WS}*\\)$", ci("clamp"))
);

fn parse_clamp_args(raw: &str) -> Option<Vec<String>> {
    let m = CLAMP_RE.captures(js::trim(raw))?;
    let args = split_top_level_args(&m[1]);
    if args.len() == 3 {
        Some(args)
    } else {
        None
    }
}

fn add_clamp_endpoints(out: &mut DesignSystem, raw: &str) -> bool {
    let Some(args) = parse_clamp_args(raw) else {
        return false;
    };
    add_font_size_step(out, &args[0], true);
    add_font_size_step(out, &args[2], true);
    true
}
```

```rust
// crates/detect/src/design_system.rs:972-997 — add_typography_sizes
fn add_typography_sizes(out: &mut DesignSystem, typography: Option<&Value>) {
    let Some(Value::Object(typography)) = typography else {
        return;
    };
    if let Some(Value::Object(scale)) = typography.get("scale") {
        for value in scale.values() {
            if !is_string_or_number(value) {
                continue;
            }
            add_font_size_step(out, &js_string(value), false);
        }
    }
    for (name, role) in typography {
        if name == "scale" {
            continue;
        }
        let Some(role) = role.as_object() else {
            continue;
        };
        let raw = js::to_lower_case(js::trim(&value_to_string_nullish(role.get("fontSize"))));
        if add_clamp_endpoints(out, &raw) {
            continue;
        }
        add_font_size_step(out, &raw, false);
    }
}
```

`parse_clamp_args` calls `split_top_level_args`, which is the comma splitter in
the Font section above.

### Portable algorithms

**Font.**

1. Drop a trailing `!important`. Split on a comma at parenthesis depth 0 and
   outside a quote. For each part: trim, drop `!important`, trim, strip one
   leading and one trailing quote, replace `+` with a space, collapse
   whitespace, lowercase, and drop an empty part.
2. Take the first family that is not in `GENERIC_FONTS` (the 17-name set
   above). An empty family, a generic family, a stack that contains
   `var(...)`, or a missing stack always passes.
3. Compare the primary font exactly against the `typography.*.fontFamily`
   allowlist. No allowlist means the check proves nothing.

**Color.**

1. Normalize to lowercase and trim. An empty value, `transparent`,
   `currentcolor`, `inherit`, or `initial` always passes.
2. A value that contains `var(...)` always passes in a source scan, because the
   scan cannot resolve it. The browser surface resolves it and can still judge
   it.
3. Parse the value. A value the parser cannot read always passes. A value with
   alpha at or below 0.05 always passes.
4. Pass when any allowed color (frontmatter `colors`, sidecar `colorMeta`
   canonical values, and tonal ramps) differs by at most 6.0 in every red,
   green, and blue channel.
5. A shadow color compares against the sidecar `shadows` values with the same
   6.0 channel rule plus an alpha difference of at most 0.02.

**Color conversion.**

1. Read the numeric token with `NUM` or `UNUM`. A `none` token is 0 for a
   channel and 1 for alpha.
2. Convert the space form with the formulas in "Conversion to sRGB". A
   `color()` space that is not `srgb`, `srgb-linear`, or `display-p3` returns
   None.
3. Clamp each final linear channel to 0..1 through `encode_srgb_channel`. This
   clamp is the gamut handling.
4. For `color-mix()`, split the three top-level arguments. Read an optional
   leading or trailing percentage on each color. Use 50/50 when both are
   absent, and `100 - p` when one is absent. Normalize the weights by their
   sum. Mix the premultiplied channels. Set alpha to
   `(a1*w1 + a2*w2) * alpha_scale` and cap it at 1. The space name does not
   change the mix.

**Shadow color extraction.**

1. For the sidecar, take each `extensions.shadows[].value` string. Add every
   `CSS_COLOR_RE` match that `parse_design_color` can parse.
2. For a source line, take each `CSS_COLOR_RE` match that passes
   `is_probably_color_literal`. Treat it as a shadow color when the text
   before it is a `box-shadow` or `text-shadow` declaration, or a
   `boxShadow` or `textShadow` assignment.
3. Do not split a multi-shadow list for the design-system check. Each color
   literal in the list is a candidate.
4. To parse one layer, split the value with `split_commas_outside_parens`.
   It does not split at a comma when the next parenthesis is `)`. Then take
   the first color function, else the first hex value, else the first named
   color with `find_shadow_color`.

Verified against: `crates/core/src/checks/rules.rs::shadow_helpers_match_node`
and `crates/foundation/src/js_ext_a.rs` `split_helpers`.

**Radius.**

1. Normalize to lowercase and trim. An empty value, `0`, `none`, `initial`, or
   `inherit` always passes.
2. A value that contains `var(...)` or `%` always passes.
3. Resolve to pixels. A value at or below 0.5 px always passes. A pill radius
   at or above 99 px passes when the system declares a pill radius.
4. Pass when any allowed radius is within 0.5 px. The allowed radius set is
   the frontmatter `rounded` name-to-length entries plus the sidecar
   `extensions.roundedMeta` entries. A sidecar entry expands to its scalar
   value, or to its `canonical`, `value`, `values[]`, and `aliases[]` members.
   The frontmatter `rounded` object is name to length only.

**Font size.**

1. Normalize to lowercase and trim, and drop `!important`.
2. A fluid `clamp()` value checks its two endpoints. Pass only when no
   endpoint is off the ramp.
3. Otherwise resolve a literal `px` or `rem` value to pixels. A map, a
   variable, or a non-literal value is not judged.
4. Pass when any allowed size (frontmatter `typography.*.fontSize` and a
   `typography.scale`) is within 0.5 px. When every size is fluid, the check
   has no ramp and proves nothing.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/detect/src/design_system.rs`,
`crates/html/src/static_engine.rs`, `crates/core/src/browser/driver.rs`.
