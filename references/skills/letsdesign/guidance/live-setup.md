# Live setup

`live-setup` is the one-time project setup for Live mode. Live mode injects a
helper into the project so the runner can drive a local browser and iterate on
the rendered page.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/live-setup.md`.

## When to use

Use this when the `live` verb reports a missing or invalid config, when config
drift needs handling, or when the config lacks `cspChecked`. It is not part of
the per-session hot path.

Do not use it on a native or non-runnable project. Do not weaken a production
Content Security Policy (CSP) to make Live mode work. Live mode is for a local
checkout.

## Browser driver

How the runner drives Chrome over the Chrome DevTools Protocol (CDP) and takes
screenshots is in `cdp.md`. Read it before you wire or debug a browser
surface. The inject below only puts the helper in the page. The driver is what
uses it.

## Write the config

Create the file at the path the boot reported. The default is
`.impeccable/live/config.json`:

```json
{
  "files": ["<path-or-glob>", "<path-or-glob>"],
  "exclude": ["<optional-glob>"],
  "insertBefore": "</body>",
  "commentSyntax": "html",
  "cspChecked": true
}
```

- `files` is the inject target: the HTML files the browser actually loads, not
  necessarily the source. Entries are literal paths or globs.
- `exclude` skips files a `files` glob would otherwise include, such as email
  templates or demo fixtures.
- `cspChecked` records that the CSP step below has run. It is absent on first
  setup.

Hard-excluded paths, which cannot be overridden: `**/node_modules/**` and
`**/.git/**`. Injecting there would instrument third-party code.

Glob syntax: `**` matches any number of segments, including zero. `*` matches
within a segment. `?` matches one character. Paths are project-root-relative
with forward slashes.

| Framework | `files` | `insertBefore` | `commentSyntax` |
|---|---|---|---|
| Single-page application (SPA) with one shell: Vite, React, plain HTML | `["index.html"]` | `</body>` | `html` |
| Next.js App Router | `["app/layout.tsx"]` | `</body>` | `jsx` |
| Next.js Pages | `["pages/_document.tsx"]` | `</body>` | `jsx` |
| Nuxt | `["app.vue"]` | `</body>` | `html` |
| Svelte or SvelteKit | `["src/app.html"]` | `</body>` | `html` |
| TanStack Router, an SPA on Vite | `["index.html"]` | `</body>` | `html` |
| TanStack Start, server-side rendering (SSR) | `["src/routes/__root.tsx"]` | `<Scripts` | `jsx` |
| Astro | `["<root layout .astro>"]` | `</body>` | `html` |
| Multi-page, one HTML per route | `["public/**/*.html"]` | `</body>` | `html` |

Pick an anchor that exists in every file. `</body>` almost always works.
`insertAfter` matches after a line instead. For multi-page sites prefer a glob
so new pages are picked up automatically. For sites whose pages a generator
rebuilds, re-run the `live` verb after each build.

The inject journal records what it wrote in `.impeccable/live/inject-journal.json`.
The next inject or remove heals artifacts a crash left behind.

## Config drift

On every boot the project is scanned for HTML files under common page roots,
`public/`, `src/`, `app/`, and `pages/`, that the resolved `files` list does
not cover. They surface as `configDrift.orphans` with a hint. Tell the user
once per session which files are uncovered and offer to add them or switch
`files` to a glob. Never auto-update the config. The user decides.

## CSP detection, first-time only

Keep every allowance development-only, including manual middleware and meta-tag
edits. Do not change a deployed production site's CSP to load the local helper.

If `config.cspChecked` is true, skip this whole section. The user was already
asked once.

```bash
"$LETS_DESIGN_RUNNER" detect-csp
```

The output is `{ shape, signals }`. The shape names the patch mechanism, so one
template covers many frameworks:

- **Null.** No CSP. Write the config with `cspChecked: true` and stop here.
- **append-arrays.** CSP as structured directive arrays. Auto-patchable.
- **append-string.** CSP as a literal value string. Auto-patchable.
- **middleware** or **meta-tag.** Detected but not auto-patched. Show the user
  the detected files, ask them to add `http://localhost:8400` to `script-src`
  and `connect-src` manually, then mark `cspChecked: true` and proceed.

### Consent prompt

Use this phrasing:

> **CSP patch needed.** I detected a Content Security Policy in your project
> that blocks `http://localhost:8400`: the live picker will not load without
> an allowance. Here is the change I would make:
>
> ```diff
> [file: <patchTarget>]
> [exact diff, 2-5 lines]
> ```
>
> It is guarded by `NODE_ENV === "development"` so the extra entry only appears
> in dev and never reaches production. You can remove it any time by reverting
> this file. Apply? [y/n]

On "no": skip the patch, note that live will not work until the allowance is
added manually, and still write `cspChecked: true`. The question has been
asked. On "yes": apply the shape's patch below, then write `cspChecked: true`.
The helper's port is not known until the first successful boot, so the
allowance names 8400, the helper's first choice. If that boot then reports a
different port, add that port to the same allowance before picking.

### append-arrays

Declare near the top of the file that holds the CSP arrays, then append the
dev-only entry to the script-src and connect-src arrays:

```ts
// Dev-only allowance so live mode can load. Guarded by NODE_ENV.
const __liveDevAllowance =
  process.env.NODE_ENV === "development" ? ["http://localhost:8400"] : [];
```

If `__liveDevAllowance` already exists in the file, the patch is applied. Just
mark `cspChecked: true`.

### append-string

Two-point patch. Declare a dev-only string and interpolate it into the CSP
value at both directives, with a leading space so it concatenates cleanly:

```ts
// Dev-only allowance so live mode can load.
const __liveDevAllowance =
  process.env.NODE_ENV === "development" ? " http://localhost:8400" : "";
```

Then:

- `script-src 'self' 'unsafe-inline'` becomes
  `` `script-src 'self' 'unsafe-inline'${__liveDevAllowance}` ``
- `connect-src 'self'` becomes
  `` `connect-src 'self'${__liveDevAllowance}` ``

### The classification algorithm

The `detect-csp` verb scans the project files and returns `{ shape, signals }`.
The shape is the first match in priority order: `append-arrays`, then
`append-string`, then `middleware`, then `meta-tag`. It is `null` when nothing
matches. The walk and the classification:

```rust
// crates/context/src/detect_csp.rs:10-15
const SKIP_DIRS: [&str; 11] =
    ["node_modules", ".git", ".next", ".turbo", ".svelte-kit", ".nuxt", ".astro", "dist", "build", "out", ".vercel"];
const SCAN_EXTS: [&str; 8] = [".js", ".mjs", ".cjs", ".ts", ".mts", ".cts", ".tsx", ".jsx"];
const LAYOUT_EXTS: [&str; 6] = [".tsx", ".jsx", ".astro", ".vue", ".svelte", ".html"];
const MAX_DEPTH: usize = 6;
const MAX_READ_BYTES: usize = 64 * 1024;
```

```rust
// crates/context/src/detect_csp.rs:118-144
fn visit(root: &str, abs: &str, rel: &str, body: &str, hits: &mut Hits) {
    let ext = jsp::extname(abs);
    let base = jsp::basename(abs).to_lowercase();
    let scan = SCAN_EXTS.contains(&ext.as_str());
    if scan && MONOREPO_PATH.is_match(rel) && MONOREPO_HELPER.iter().any(|r| r.is_match(body)) {
        hits.append_arrays.push(rel.to_string());
        return;
    }
    if scan && is_config(rel, "svelte") && SVELTEKIT.iter().all(|r| r.is_match(body)) {
        hits.append_arrays.push(rel.to_string());
        return;
    }
    if scan && is_config(rel, "nuxt") && NUXT_SECURITY.iter().all(|r| r.is_match(body)) {
        hits.append_arrays.push(rel.to_string());
        return;
    }
    if scan && CONFIG_PATH.is_match(rel) && INLINE_HEADER.iter().all(|r| r.is_match(body)) {
        hits.append_string.push(rel.to_string());
        return;
    }
    if is_next_request_hook_file(root, abs, rel, &base) && MIDDLEWARE_HINT.is_match(body) {
        hits.middleware.push(rel.to_string());
    }
    if LAYOUT_EXTS.contains(&ext.as_str()) && META_TAG_HINT.is_match(body) {
        hits.meta_tag.push(rel.to_string());
    }
}
```

```rust
// crates/context/src/detect_csp.rs:178-196
pub fn detect_csp(cwd: &str) -> Value {
    let mut hits = Hits { append_arrays: vec![], append_string: vec![], middleware: vec![], meta_tag: vec![] };
    walk(cwd, cwd, 0, &mut hits);
    let (shape, signals): (Option<&str>, Vec<String>) = if !hits.append_arrays.is_empty() {
        (Some("append-arrays"), hits.append_arrays)
    } else if !hits.append_string.is_empty() {
        (Some("append-string"), hits.append_string)
    } else if !hits.middleware.is_empty() {
        (Some("middleware"), hits.middleware)
    } else if !hits.meta_tag.is_empty() {
        (Some("meta-tag"), hits.meta_tag)
    } else {
        (None, vec![])
    };
    let mut m = Map::new();
    m.insert("shape".into(), shape.map(|s| Value::String(s.to_string())).unwrap_or(Value::Null));
    m.insert("signals".into(), Value::Array(signals.into_iter().map(Value::String).collect()));
    Value::Object(m)
}
```

### The eight classification regexes

`MONOREPO_PATH` and `CONFIG_PATH` match the relative path. The other six
match the file body. `(?-u:\b)` is an American Standard Code for Information
Interchange (ASCII) word boundary. A group that says "all" must match every
pattern. A group that says "any" needs one.

```rust
// crates/context/src/detect_csp.rs:19-36
static MONOREPO_HELPER: Lazy<Vec<Regex>> = Lazy::new(|| {
    ["buildCSPConfig", "buildSecurityHeaders", "additionalScriptSrc", "additionalConnectSrc", "createBaseNextConfig"]
        .iter()
        .map(|w| Regex::new(&format!(r"(?-u:\b){}(?-u:\b)", w)).unwrap())
        .collect()
}); // any
static SVELTEKIT: Lazy<Vec<Regex>> = Lazy::new(|| {
    [r"(?-u:\b)kit\s*:", r"(?-u:\b)csp\s*:", r"(?-u:\b)directives\s*:"].iter().map(|r| Regex::new(r).unwrap()).collect()
}); // all
static NUXT_SECURITY: Lazy<Vec<Regex>> = Lazy::new(|| {
    [r#"['"]nuxt-security['"]"#, r"(?-u:\b)contentSecurityPolicy(?-u:\b)"].iter().map(|r| Regex::new(r).unwrap()).collect()
}); // all
static INLINE_HEADER: Lazy<Vec<Regex>> = Lazy::new(|| {
    [r#"(?i)["']Content-Security-Policy["']"#, r"(?-u:\b)script-src(?-u:\b)", r"(?-u:\b)connect-src(?-u:\b)"]
        .iter()
        .map(|r| Regex::new(r).unwrap())
        .collect()
}); // all
static MIDDLEWARE_HINT: Lazy<Regex> = Lazy::new(|| Regex::new(r#"(?i)headers\.set\(\s*["']Content-Security-Policy["']"#).unwrap());
static META_TAG_HINT: Lazy<Regex> = Lazy::new(|| Regex::new(r#"(?i)http-equiv\s*=\s*["']Content-Security-Policy["']"#).unwrap());
static MONOREPO_PATH: Lazy<Regex> = Lazy::new(|| Regex::new(r"packages/[^/]+/src/.*(config|next-config|security)").unwrap());
static CONFIG_PATH: Lazy<Regex> = Lazy::new(|| Regex::new(r"(^|/)(next|nuxt|vite|astro|svelte)\.config\.").unwrap());
```

Only `INLINE_HEADER`'s first pattern, `MIDDLEWARE_HINT`, and `META_TAG_HINT`
are case-insensitive. `MONOREPO_PATH`, `CONFIG_PATH`, the helper names, the
SvelteKit patterns, the Nuxt patterns, and `INLINE_HEADER`'s other two
patterns are case-sensitive. `MONOREPO_PATH` is not anchored at the start, so
a nested path matches. It needs one path segment between `packages/` and
`/src/`. `CONFIG_PATH` has no end anchor, so every extension passes.

Verified against: `tests/framework-fixtures/nextjs-turborepo/fixture.json`
(`MONOREPO_PATH` and `MONOREPO_HELPER`, shape `append-arrays`),
`tests/framework-fixtures/sveltekit-csp/fixture.json` (`SVELTEKIT`),
`tests/framework-fixtures/nextjs-inline-csp/fixture.json` and
`tests/framework-fixtures/nuxt-csp/fixture.json` (`CONFIG_PATH` and
`INLINE_HEADER`), `tests/framework-fixtures/nextjs-proxy-csp/fixture.json`
(`MIDDLEWARE_HINT`), `tests/framework-fixtures/vite8-react-csp-meta/fixture.json`
(`META_TAG_HINT`), and `tests/oracle/golden/csp-nuxt-security.json`
(`NUXT_SECURITY`). The harness runs `detect-csp` on each; the oracle goldens
also pin the exact ordered signal list.

### The walk order and symlink policy

The walk is depth-first and sorted by name at every directory:

- The scan root is depth 0. `walk` returns without reading a directory at
  depth 7 and above, so it reads files in a directory at depth 6 and does not
  enter a directory at depth 6.
- `read_dir_entries` sorts every directory's entries by file name with the
  Rust `String` byte order, then `walk` processes them in that order. A
  directory is recursed at its place in the sorted order, before the next
  sibling. The signals therefore come out sorted and depth-first.
- A directory whose exact name is in `SKIP_DIRS` is not entered. The names
  are case-sensitive.
- An entry that is a symbolic link is neither a file nor a directory, so the
  walk skips it. A symlinked file is not read. A symlinked directory is not
  followed. This copies Node's `readdirSync` with `withFileTypes`: a
  `Dirent` for a link reports `isSymbolicLink()`, and `isFile()` and
  `isDirectory()` are false.
- Other special entries are skipped the same way.

```rust
// crates/context/src/util.rs:154-175
pub fn read_dir_entries(p: &str) -> Option<Vec<DirEntry>> {
    let rd = std::fs::read_dir(p).ok()?;
    let mut out: Vec<DirEntry> = rd
        .filter_map(|e| e.ok())
        .map(|e| {
            let name = e.file_name().to_string_lossy().into_owned();
            let ft = e.file_type().ok();
            let (is_dir, is_file) = match ft {
                Some(t) if t.is_symlink() => (false, false),
                Some(t) => (t.is_dir(), t.is_file()),
                None => (false, false),
            };
            DirEntry { name, is_dir, is_file }
        })
        .collect();
    out.sort_by(|a, b| a.name.cmp(&b.name));
    Some(out)
}
```

```rust
// crates/context/src/detect_csp.rs:146-175
fn walk(root: &str, dir: &str, depth: usize, hits: &mut Hits) {
    if depth > MAX_DEPTH {
        return;
    }
    let Some(entries) = read_dir_entries(dir) else { return };
    for e in entries {
        let abs = jsp::join(&[dir, &e.name]);
        if e.is_dir {
            if SKIP_DIRS.contains(&e.name.as_str()) {
                continue;
            }
            walk(root, &abs, depth + 1, hits);
            continue;
        }
        if !e.is_file {
            continue;
        }
        // ... read the first 64 KiB and visit it ...
    }
}
```

Verified against: `tests/oracle/golden/csp-meta.json` (signals
`public/index.html` then `src/layouts/Base.astro`) and
`tests/oracle/golden/csp-append-arrays.json` (signals
`packages/core/src/security.ts` then `svelte.config.js`) pin the sorted
depth-first order. No test covers the symlink policy; the source in
`crates/context/src/util.rs` defines it.

### The file-name tests

`is_config` is true when the relative path matches `(^|/)<name>\.config\.`.
The match is case-sensitive and has no end anchor, so every extension passes.
The verb calls it with `svelte` and `nuxt`. It accepts `svelte.config.js`,
`svelte.config.ts`, and `packages/app/svelte.config.mjs`. It accepts the same
forms for `nuxt`.

`is_next_request_hook_file` receives the lowercased basename as `base`. It is
true for `middleware.ts`, `middleware.js`, and `middleware.mjs` at any path.
For `proxy.ts`, `proxy.js`, and `proxy.mjs` it is true when the lowercased
posix relative path is exactly the base name or `src/<base>`. For any other
depth it is true when the hook directory equals the scan root, or when the
directory above a `src` hook directory equals the scan root, or when that
project root holds a Next.js project marker. The marker is one of the six
`next.config` files, or an `app`, `pages`, `src/app`, or `src/pages`
directory, or a `next` entry in `dependencies`, `devDependencies`, or
`peerDependencies` in `package.json`. Any other basename is false.

```rust
// crates/context/src/detect_csp.rs:47-49
fn is_config(rel: &str, name: &str) -> bool {
    Regex::new(&format!(r"(^|/){}\.config\.", name)).map(|r| r.is_match(rel)).unwrap_or(false)
}
```

```rust
// crates/context/src/detect_csp.rs:51-60
const NEXT_MIDDLEWARE_FILES: &[&str] = &["middleware.ts", "middleware.js", "middleware.mjs"];
const NEXT_PROXY_FILES: &[&str] = &["proxy.ts", "proxy.js", "proxy.mjs"];
const NEXT_CONFIG_FILES: &[&str] = &[
    "next.config.js",
    "next.config.mjs",
    "next.config.cjs",
    "next.config.ts",
    "next.config.mts",
    "next.config.cts",
];
```

```rust
// crates/context/src/detect_csp.rs:95-116
fn is_next_request_hook_file(root: &str, abs_path: &str, rel_path: &str, base: &str) -> bool {
    if NEXT_MIDDLEWARE_FILES.contains(&base) {
        return true;
    }
    if !NEXT_PROXY_FILES.contains(&base) {
        return false;
    }
    let normalized = jsp::to_posix(rel_path).to_lowercase();
    if normalized == base || normalized == format!("src/{base}") {
        return true;
    }
    let hook_dir = jsp::dirname(abs_path);
    let project_root = if jsp::basename(&hook_dir).to_lowercase() == "src" {
        jsp::dirname(&hook_dir)
    } else {
        hook_dir
    };
    if jsp::resolve(&project_root, &[]) == jsp::resolve(root, &[]) {
        return true;
    }
    has_next_project_marker(&project_root)
}
```

### Portable algorithm

1. Walk the project tree depth-first to at most depth 6. Sort each
   directory's entries by file name with the Rust `String` byte order, and
   recurse a directory at its place in that order. Skip a directory whose
   exact name is `node_modules`, `.git`, `.next`, `.turbo`, `.svelte-kit`,
   `.nuxt`, `.astro`, `dist`, `build`, `out`, or `.vercel`. Skip every
   symbolic link and every other special entry. Do not follow a symlinked
   directory and do not read a symlinked file.
2. Read the first 64 kilobytes of each file whose extension is a scan
   extension (`.js`, `.mjs`, `.cjs`, `.ts`, `.mts`, `.cts`, `.tsx`, `.jsx`) or
   a layout extension (`.tsx`, `.jsx`, `.astro`, `.vue`, `.svelte`, `.html`).
3. `append-arrays`: a scan extension whose relative path matches
   `packages/<pkg>/src/...config|next-config|security` and whose body names one
   of `buildCSPConfig`, `buildSecurityHeaders`, `additionalScriptSrc`,
   `additionalConnectSrc`, or `createBaseNextConfig`. Also a file whose
   relative path matches `(^|/)svelte\.config\.` and whose body has `kit:`,
   `csp:`, and `directives:`. Also a file whose relative path matches
   `(^|/)nuxt\.config\.` and whose body has `nuxt-security` and
   `contentSecurityPolicy`.
4. `append-string`: a scan extension on a config path
   (`(^|/)(next|nuxt|vite|astro|svelte)\.config\.`) whose body holds all three
   of `'Content-Security-Policy'`, `script-src`, and `connect-src`.
5. `middleware`: a Next.js request hook file whose body holds
   `headers.set('Content-Security-Policy'`. A request hook is
   `middleware.ts`, `middleware.js`, or `middleware.mjs` at any path. It is
   also `proxy.ts`, `proxy.js`, or `proxy.mjs` at `proxy.<ext>` or
   `src/proxy.<ext>`, or at another depth whose project root equals the scan
   root or carries a Next.js project marker.
6. `meta-tag`: a layout extension whose body holds
   `http-equiv="Content-Security-Policy"`.
7. The shape is the first non-empty group in the order `append-arrays`,
   `append-string`, `middleware`, `meta-tag`. When all four are empty, the
   shape is `null` and there is no CSP.

## Troubleshooting

If the user said "no" to the CSP patch and later reports live not working,
their dev CSP blocks `http://localhost:8400`. Delete `cspChecked` from
`.impeccable/live/config.json` and re-run the `live` verb. Setup asks again.

After setup, re-run:

```bash
"$LETS_DESIGN_RUNNER" live
```

## Invariants

- Live mode is for a local checkout, never a deployed production site.
- Never weaken a production CSP.
- Never auto-update the config. The user decides.
- `**/node_modules/**` and `**/.git/**` can never be inject targets.

## Evidence

The config drift scan and the CSP detection are the evidence. When no runner
implements `detect-csp`, read the project's CSP yourself: search for
`Content-Security-Policy` in the server config, middleware, and meta tags, and
classify it by the four shapes above. The browser side of the loop is in
`cdp.md`.

## Report shape

Return:

1. The config path written and the `files` entries.
2. The CSP shape found and the action taken, or `cspChecked: true` already
   set.
3. The uncovered files from config drift, if any.
4. One line telling the user to re-run the `live` verb.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/live-setup.md`.
