---
id: script-error
name: Uncaught script error on load
category: quality
severity: error
engines: [browser]
surfaces: [browser]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/browser/src/cdp.rs
  adapters: crates/browser/src/lib.rs, crates/core/src/script_errors.rs
  fixtures: tests/fixtures/antipatterns/script-error.html, tests/fixtures/antipatterns/script-error-hydration.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Uncaught script error on load

## 1. The law

A page must not throw an uncaught script exception or fail to parse while it
loads. The check reports each uncaught exception the browser records.
Category: quality. Severity: error. Three known classes report as advisory:
an ad-tech script error, a hydration error React recovers from, and an
interrupted media `play()`. This matters because broken JavaScript (JS)
silently kills reveals, interactions, and dynamic content, and can leave most
of a page invisible. The source says to fix the error before judging anything
else.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| `message` | string | The uncaught error message, first line, trimmed, cut at 160 characters. |
| `source` | string or null | The throw location: `at <function>, <url>:<line>:<column>`. |
| vendor | string or null | The ad-tech vendor, when the error is third-party. |
| error class | one of three | Counted, ad-tech advisory, or hydration advisory. |

## 3. Extraction

### 3.1 Live server

A HyperText Transfer Protocol (HTTP) response cannot prove this check. There
is no runtime. Return `unknown` on the server surface.

### 3.2 Live browser

The browser collects the errors over the Chrome DevTools Protocol (CDP). The
`Runtime.exceptionThrown` event is handled in `crates/browser/src/cdp.rs`.
The event counts when it arrives on the page session or on a worker owned by
the page. The handler reads `exceptionDetails`, builds the message with
`page_error_message`, and dedupes by `page_error_key`. The collection cap is
`PAGE_ERROR_CAP`, which is 50 errors. The message body is cut at
`PAGE_ERROR_MESSAGE_MAX`, which is 160 characters, and a script URL at
`PAGE_ERROR_URL_MAX`, which is 160 characters. A production React invariant
number is decoded to its message by `decode_react_invariant`.

### 3.3 HTML or SVG file

A parsed tree cannot prove this check. A file has no runtime and no
exceptions. Return `unknown` on the `html` and `svg` surfaces.

### 3.4 Mobile, Kotlin, or Swift file

Not applicable. The check is about the browser runtime. React Native has a JS
error stream, but the source detector is CDP-only and reads no native log.

## 4. Evaluation

`script_error_result` in `crates/browser/src/lib.rs` classifies each error:

1. Ad-tech: `ad_tech_vendor(message, source)` names a vendor. The finding
   names the vendor and reports as advisory. The fix is the vendor's.
2. Recoverable hydration: the message is one of React's recoverable
   hydration invariants. `REACT_RECOVERABLE_HYDRATION_ERRORS` in
   `crates/core/src/script_errors.rs` is the list `[418, 419, 422, 423,
   425]`. React renders the page again on the client, so the finding reports
   as advisory with its text unchanged.
3. Interrupted play: the message contains `AbortError` and the text `The
   play() request was interrupted`. A later `pause()` interrupted the
   `play()`, and the video does what the last call asked. Advisory.
4. Everything else is a first-party error. Severity: error.

The classification is ordered and the first match wins. Ad-tech runs first:
a message that names an ad-tech vendor reports as ad-tech advisory even when
it also matches a hydration invariant or an interrupted `play()`. React
hydration and interrupted play share the second, non-third-party advisory
bucket, in that order; both leave the text unchanged. Everything else is
counted.

`decode_react_invariant` runs before classification, inside
`page_error_message` in `crates/browser/src/cdp.rs`. For a message
`Minified React error #<n>...` where `<n>` is a known invariant and what
follows the digits is empty or starts with `; visit `, it keeps the
`Minified React error #<n>` prefix and replaces the boilerplate after the
number with `: <decoded message>`. An unknown number, or text after the
digits that is neither empty nor `; visit ...`, leaves the message
unchanged. The decoded message is appended after the 160-character cut, so
it is never cut; the number itself stays, which is why the hydration test
still matches a decoded message.

The ad-tech vendor list, from `crates/core/src/third_party.rs`.
`ad_tech_vendor(message, source)` reads the script `source` first (the hosts
and file names it names), and only when that names nothing falls back to the
ad API the `message` names.

`AD_TECH_VENDORS`, one row per vendor:

| Vendor | Hosts | File-name prefixes |
|---|---|---|
| AnyMind | `anymind360.com` | — |
| Prebid | — | `prebid` |
| Meta Pixel | `connect.facebook.net` | — |
| Google Tag Manager | `googletagmanager.com` | — |
| OneTrust | `cookielaw.org` | — |
| Google Ads | `googlesyndication.com`, `doubleclick.net`, `googleadservices.com` | — |
| Nagich | `nagich.co.il` | — |
| Vector | `cdn.vector.co` | — |
| Chase Reporting | `asset.chase.com/web/library/digddsautomation/reportingjs/` | — |

A host matches when the script's host equals the entry or is a subdomain of
it; an entry with a path also requires the path to start with that prefix. A
file prefix matches when the script file name starts with it (the file is
the vendor's wherever it is hosted; a directory named after it is not).

`AD_TECH_APIS`, a message substring mapped to a vendor:

| Message contains | Vendor |
|---|---|
| `browsingTopics` | ad tech |
| `joinAdInterestGroup` | ad tech |
| `runAdAuction` | ad tech |
| `adsbygoogle` | Google Ads |
| `_prebidjs` | Prebid |

`tag_detail(detail, vendor)` in the same file appends the vendor to a
finding's text: `{detail} (third-party: {vendor})`. An ad-tech finding's
snippet is `tag_detail` applied to `message (source)`.

`capped_script_errors` applies `SCRIPT_ERROR_CAP`, which is 3, to each class
separately: counted errors, ad-tech advisory errors, and hydration advisory
errors. Three failing ad scripts ahead of a broken app bundle still report
the bundle as an error. The message becomes the snippet, with the source in
parentheses when present.

- Pass: no uncaught error arrives.
- Advisory: only the advisory classes above.
- Fail: at least one first-party error. Severity: error.

### Portable algorithm

Inputs: `message` (string), `source` (string or null), `vendor` (string or
null), `error class` (one of three).

1. Collect every uncaught exception on the page session and on any worker the
   page owns, in arrival order, while the page loads.
2. For each one, `message` is the first line, trimmed, cut at 160 characters.
   A production React invariant number is decoded to its message first. `source`
   is the top stack frame: `at <function>, <url>:<line>:<column>`, or
   `at <url>:<line>:<column>` with no function name. The script URL is cut at
   160 characters. Positions are one-based.
3. Deduplicate by message, with an `Uncaught (in promise)` marker read as a
   plain `Uncaught`. A throw that surfaces twice reports once. Keep at most 50
   errors.
4. Classify each error in order:
   - A script `source` names an `AD_TECH_VENDORS` host or subdomain (or a
     host and path prefix), or a script file whose name starts with a
     vendor's file prefix: advisory, third party, and the finding text gets
     ` (third-party: <vendor>)` appended. When `source` names nothing, a
     `message` containing an `AD_TECH_APIS` substring (`browsingTopics`,
     `joinAdInterestGroup`, `runAdAuction`, `adsbygoogle`, `_prebidjs`)
     names its vendor: advisory, third party, tagged the same way.
   - The message is a React recoverable hydration error: it contains
     `Minified React error #<n>` with `n` in 418, 419, 422, 423, 425:
     advisory, text unchanged.
   - The message contains `AbortError` and `The play() request was
     interrupted`: advisory.
   - Everything else: error, counted.
5. Cap each of the three classes at 3, counted separately in arrival order.
6. The snippet is `message`, with ` (source)` added when a source exists.

Pass: no error arrives. Advisory: only advisory classes, none counted. Fail:
at least one counted error, severity error.

## 5. Result JSON

```json
{
  "check": "script-error",
  "surface": "browser",
  "target": "https://example.com/",
  "status": "fail",
  "severity": "error",
  "findings": [
    {
      "check": "script-error",
      "severity": "error",
      "message": "A script threw an uncaught error while the page loaded.",
      "selector": null,
      "file": null,
      "line": 0,
      "snippet": "Uncaught ReferenceError: missingAnalyticsQueue is not defined (at eval, <anonymous>:3:1)",
      "values": { "class": "counted", "source": "at eval, <anonymous>:3:1" },
      "advisory": false
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. Fixture: `tests/fixtures/antipatterns/script-error.html`, which
is browser-only and expects 3 counted errors: the thrown object, the
anonymous script's reference error, and the syntax error. The source test
`script_errors_name_the_thrown_value_and_where_it_was_thrown` in
`crates/browser/tests/evidence_findings.rs` asserts all three.

```html
<script>
  function loadConsentConfig() { throw { code: 'E_CONSENT', message: 'consent config missing' }; }
  setTimeout(loadConsentConfig, 0);
  setTimeout(new Function('missingAnalyticsQueue.push({ event: "view" })'), 0);
</script>
<script>
  const label = 'unterminated
</script>
```

Should pass, or report as advisory. A caught error never reaches the page
error stream.

```html
<script>
  try { throw new Error('handled quietly'); } catch (e) { console.error('handled quietly', e); }
</script>
```

A recoverable React hydration error reports as advisory.

```text
Uncaught Error: Minified React error #418: Hydration failed because the initial UI does not match what was rendered on the server.
```

Verified against: fixture `tests/fixtures/antipatterns/script-error.html`; the browser-only rule has no detect golden, and the source test `crates/browser/tests/evidence_findings.rs` names the three counted errors.

## 7. Source fidelity

Rust logic: the CDP `Runtime.exceptionThrown` handler, `page_error_message`,
`page_error_source`, and `PAGE_ERROR_CAP` in `crates/browser/src/cdp.rs`.
Reporting: `capped_script_errors` and `script_error_result` in
`crates/browser/src/lib.rs`. Advisory classification:
`react_recoverable_hydration_error` and `media_play_interrupted` in
`crates/core/src/script_errors.rs`. The origin name is `origin::SCRIPT_ERROR`
in `crates/browser/src/lib.rs`. The source says the Rust and JavaScript (JS)
implementations must stay faithful. The origin is recorded, not replayable:
a replay of the capture cannot reproduce the error. The code is embedded in section 10.

## 8. Runner and fallback

The runner uses the browser engine only. There is no static fallback. The
runnable script below uses `playwright`. It attaches the error listener before
the page loads, waits for load plus a settle delay, applies the portable
algorithm, and prints the `CheckResult`. It names an ad-tech vendor from the
first stack frame's script URL and the message, and tags the finding with
` (third-party: <vendor>)`. It classifies ad-tech before hydration and
interrupted play, matching the source. It cannot see worker-owned errors the
way the CDP handler does, and it does not decode a React invariant number to
its message, but the hydration test still matches because the decoded message
keeps the number.

```javascript
#!/usr/bin/env node
// Fallback for script-error. Node.js + playwright (browser surface).
const { chromium } = require("playwright");

const HYDRATION = [418, 419, 422, 423, 425];

const AD_TECH_VENDORS = [
  { name: "AnyMind", sources: ["anymind360.com"], files: [] },
  { name: "Prebid", sources: [], files: ["prebid"] },
  { name: "Meta Pixel", sources: ["connect.facebook.net"], files: [] },
  { name: "Google Tag Manager", sources: ["googletagmanager.com"], files: [] },
  { name: "OneTrust", sources: ["cookielaw.org"], files: [] },
  { name: "Google Ads", sources: ["googlesyndication.com", "doubleclick.net", "googleadservices.com"], files: [] },
  { name: "Nagich", sources: ["nagich.co.il"], files: [] },
  { name: "Vector", sources: ["cdn.vector.co"], files: [] },
  { name: "Chase Reporting", sources: ["asset.chase.com/web/library/digddsautomation/reportingjs/"], files: [] },
];
const AD_TECH_APIS = [
  ["browsingTopics", "ad tech"],
  ["joinAdInterestGroup", "ad tech"],
  ["runAdAuction", "ad tech"],
  ["adsbygoogle", "Google Ads"],
  ["_prebidjs", "Prebid"],
];

function scriptHosts(source) {
  if (!source) return [];
  return source.split(/[\s,()]+/).flatMap((token) => {
    const rest = token.split("://")[1];
    if (!rest) return [];
    const clean = rest.split(/[?#]/)[0];
    const slash = clean.indexOf("/");
    const authority = slash === -1 ? clean : clean.slice(0, slash);
    const path = slash === -1 ? "" : clean.slice(slash + 1);
    const host = (authority.split("@").pop() || "").split(":")[0].toLowerCase();
    return host ? [{ host, path: path.toLowerCase() }] : [];
  });
}
function hostIsOrUnder(host, domain) {
  return host === domain || host.endsWith("." + domain);
}
function servedFrom(host, path, source) {
  const slash = source.indexOf("/");
  if (slash === -1) return hostIsOrUnder(host, source);
  return hostIsOrUnder(host, source.slice(0, slash)) && path.startsWith(source.slice(slash + 1));
}
function scriptFileNames(source) {
  if (!source) return [];
  return source.split(/[\s,()]+/).flatMap((token) => {
    const rest = token.split("://")[1];
    if (!rest) return [];
    const clean = rest.split(/[?#]/)[0];
    if (!clean.includes("/")) return [];
    let file = clean.split("/").pop() || "";
    for (let i = 0; i < 2; i++) {
      const idx = file.lastIndexOf(":");
      if (idx > 0 && /^\d+$/.test(file.slice(idx + 1))) file = file.slice(0, idx);
    }
    return file ? [file.toLowerCase()] : [];
  });
}
function adTechVendor(message, source) {
  const hosts = scriptHosts(source);
  const files = scriptFileNames(source);
  for (const v of AD_TECH_VENDORS) {
    if (v.sources.some((s) => hosts.some((h) => servedFrom(h.host, h.path, s))) ||
        v.files.some((p) => files.some((f) => f.startsWith(p)))) {
      return v.name;
    }
  }
  for (const [api, name] of AD_TECH_APIS) {
    if ((message || "").includes(api)) return name;
  }
  return null;
}
function tagDetail(detail, vendor) {
  return `${detail} (third-party: ${vendor})`;
}

function classify(message, source) {
  const vendor = adTechVendor(message, source);
  if (vendor) {
    return { severity: "advisory", kind: "ad_tech", thirdParty: vendor };
  }
  const hydration = /Minified React error #(\d+)/.exec(message || "");
  if (hydration && HYDRATION.includes(Number(hydration[1]))) {
    return { severity: "advisory", kind: "hydration", thirdParty: null };
  }
  if ((message || "").includes("AbortError") &&
      (message || "").includes("The play() request was interrupted")) {
    return { severity: "advisory", kind: "hydration", thirdParty: null };
  }
  return { severity: "error", kind: "counted", thirdParty: null };
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (err) => {
    const message = String(err && err.message || err)
      .split("\n")[0].trim().slice(0, 160);
    const stackLine = String(err && err.stack || "").split("\n").slice(1)
      .find((l) => /https?:\/\//.test(l));
    const source = stackLine ? "at " + stackLine.trim().replace(/^\s*at\s+/, "") : null;
    if (message && !errors.some((e) => e.message === message)) {
      errors.push({ message, source });
    }
  });
  await page.goto(process.argv[2] || "https://example.com/", { waitUntil: "load" });
  await page.waitForTimeout(1000);

  const caps = { counted: 0, ad_tech: 0, hydration: 0 };
  const findings = [];
  for (const e of errors.slice(0, 50)) {
    const c = classify(e.message, e.source);
    const slot = c.kind;
    if (caps[slot] >= 3) continue;
    caps[slot] += 1;
    const snippet = e.source ? `${e.message} (${e.source})` : e.message;
    findings.push({
      check: "script-error",
      severity: c.severity,
      message: "A script threw an uncaught error while the page loaded.",
      selector: null,
      file: null,
      line: 0,
      snippet: c.thirdParty ? tagDetail(snippet, c.thirdParty) : snippet,
      values: { class: c.kind === "counted" ? "counted" : "advisory", source: e.source, vendor: c.thirdParty },
      advisory: c.severity === "advisory",
    });
  }

  const counted = findings.filter((f) => f.values.class === "counted").length;
  console.log(JSON.stringify({
    check: "script-error",
    surface: "browser",
    target: process.argv[2] || "https://example.com/",
    status: counted > 0 ? "fail" : (findings.length ? "advisory" : "pass"),
    severity: counted > 0 ? "error" : "advisory",
    findings,
    inputs: {},
    evidence: {},
    notes: [],
  }, null, 2));

  await browser.close();
})();
```

## 9. Limits

- A replay cannot reproduce the errors. The origin is recorded once.
- The message cut at 160 characters can hide the tail of a long error.
- A cross-origin script throws with a bare CDP text; the source may be absent.
- A benign third-party error may still be reported as advisory. The vendor
  list decides the class.
- The cap of 3 per class bounds the report. More errors of one class are
  dropped.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/core/src/script_errors.rs:14-40
pub const REACT_RECOVERABLE_HYDRATION_ERRORS: &[u32] = &[418, 419, 422, 423, 425];

pub fn react_recoverable_hydration_error(message: &str) -> Option<u32> {
    const MARK: &str = "Minified React error #";
    let rest = &message[message.find(MARK)? + MARK.len()..];
    let digits = rest.bytes().take_while(u8::is_ascii_digit).count();
    let code = rest[..digits].parse::<u32>().ok()?;
    REACT_RECOVERABLE_HYDRATION_ERRORS.contains(&code).then_some(code)
}

pub fn media_play_interrupted(message: &str) -> bool {
    message.contains("AbortError") && message.contains("The play() request was interrupted")
}
```

```rust
// crates/core/src/third_party.rs:177-195, 260-266, 271-292
pub const AD_TECH_VENDORS: &[AdTechVendor] = &[
    AdTechVendor { name: "AnyMind", sources: &["anymind360.com"], files: &[] },
    AdTechVendor { name: "Prebid", sources: &[], files: &["prebid"] },
    AdTechVendor { name: "Meta Pixel", sources: &["connect.facebook.net"], files: &[] },
    AdTechVendor { name: "Google Tag Manager", sources: &["googletagmanager.com"], files: &[] },
    AdTechVendor { name: "OneTrust", sources: &["cookielaw.org"], files: &[] },
    AdTechVendor {
        name: "Google Ads",
        sources: &["googlesyndication.com", "doubleclick.net", "googleadservices.com"],
        files: &[],
    },
    AdTechVendor { name: "Nagich", sources: &["nagich.co.il"], files: &[] },
    AdTechVendor { name: "Vector", sources: &["cdn.vector.co"], files: &[] },
    AdTechVendor {
        name: "Chase Reporting",
        sources: &["asset.chase.com/web/library/digddsautomation/reportingjs/"],
        files: &[],
    },
];

pub const AD_TECH_APIS: &[(&str, &str)] = &[
    ("browsingTopics", "ad tech"),
    ("joinAdInterestGroup", "ad tech"),
    ("runAdAuction", "ad tech"),
    ("adsbygoogle", "Google Ads"),
    ("_prebidjs", "Prebid"),
];

pub fn ad_tech_vendor(message: &str, source: Option<&str>) -> Option<&'static str> {
    if let Some(source) = source {
        let hosts = script_hosts(source);
        let files = script_file_names(source);
        for vendor in AD_TECH_VENDORS {
            if vendor.sources.iter().any(|s| hosts.iter().any(|(h, p)| served_from(h, p, s)))
                || vendor.files.iter().any(|p| files.iter().any(|f| f.starts_with(p)))
            {
                return Some(vendor.name);
            }
        }
    }
    AD_TECH_APIS
        .iter()
        .find(|(api, _)| message.contains(api))
        .map(|(_, name)| *name)
}

pub fn tag_detail(detail: &str, vendor: &str) -> String {
    format!("{detail} (third-party: {vendor})")
}
```

```rust
// crates/browser/src/lib.rs:1540-1603
const SCRIPT_ERROR_CAP: usize = 3;

fn capped_script_errors<'a>(errors: impl IntoIterator<Item = (&'a str, Option<&'a str>)>) -> Vec<RawResult> {
    let (mut counted, mut ad_tech, mut hydration) = (0usize, 0usize, 0usize);
    let mut out = Vec::new();
    for (message, source) in errors {
        let r = script_error_result(message, source);
        let slot = if r.third_party.is_some() {
            &mut ad_tech
        } else if r.severity == "advisory" {
            &mut hydration
        } else {
            &mut counted
        };
        if *slot < SCRIPT_ERROR_CAP {
            *slot += 1;
            out.push(r);
        }
    }
    out
}

fn script_error_result(message: &str, source: Option<&str>) -> RawResult {
    let snippet = match source {
        Some(source) => format!("{message} ({source})"),
        None => message.to_string(),
    };
    match impeccable_core::third_party::ad_tech_vendor(message, source) {
        Some(vendor) => RawResult {
            severity: "advisory".to_string(),
            third_party: Some(vendor.to_string()),
            ..RawResult::new(
                origin::SCRIPT_ERROR,
                "script-error".to_string(),
                impeccable_core::third_party::tag_detail(&snippet, vendor),
            )
        },
        None if impeccable_core::script_errors::react_recoverable_hydration_error(message).is_some()
            || impeccable_core::script_errors::media_play_interrupted(message) =>
        {
            RawResult {
                severity: "advisory".to_string(),
                ..RawResult::new(origin::SCRIPT_ERROR, "script-error".to_string(), snippet)
            }
        }
        None => RawResult::new(origin::SCRIPT_ERROR, "script-error".to_string(), snippet),
    }
}
```

```rust
// crates/browser/src/cdp.rs:1084-1110 (exceptionThrown handler)
            "Runtime.exceptionThrown" => {
                let counts = session == self.session_id
                    || self
                        .browser
                        .worker_owner
                        .get(session)
                        .map(|owner| *owner == self.session_id)
                        .unwrap_or(false);
                if counts && self.page_errors.len() < PAGE_ERROR_CAP {
                    if let Some(details) = params.get("exceptionDetails") {
                        let message = page_error_message(details);
                        let key = page_error_key(&message);
                        if !message.is_empty()
                            && !self.page_errors.iter().any(|e| page_error_key(&e.message) == key)
                        {
                            self.page_errors.push(PageError {
                                message,
                                source: page_error_source(details),
                            });
                        }
                    }
                }
            }
```

```rust
// crates/browser/src/cdp.rs:1934-1936
pub fn page_error_message(details: &Value) -> String {
    decode_react_invariant(&typed_page_error_message(details))
}
```

```rust
// crates/browser/src/cdp.rs:2133-2164
pub fn page_error_source(details: &Value) -> Option<String> {
    let names_script = |v: &Value| v.get("url").and_then(Value::as_str).is_some_and(|u| !u.is_empty());
    let top = details.pointer("/stackTrace/callFrames/0");
    let (at, frame) = match top {
        Some(f) if names_script(f) => (f, Some(f)),
        _ if names_script(details) => (details, None),
        Some(f) => (f, Some(f)),
        None => return None,
    };
    let url = at
        .get("url")
        .and_then(Value::as_str)
        .filter(|u| !u.is_empty())
        .unwrap_or(ANONYMOUS_SCRIPT);
    // CDP positions are 0-based; stack traces and editors count from 1.
    let position = |key: &str| at.get(key).and_then(Value::as_f64).unwrap_or(0.0).max(0.0) as u64 + 1;
    let url = if url.chars().count() > PAGE_ERROR_URL_MAX {
        format!("{}...", url.chars().take(PAGE_ERROR_URL_MAX).collect::<String>())
    } else {
        url.to_string()
    };
    let location = format!("{url}:{}:{}", position("lineNumber"), position("columnNumber"));
    let function = frame
        .and_then(|f| f.get("functionName"))
        .and_then(Value::as_str)
        .unwrap_or("");
    Some(if function.is_empty() {
        format!("at {location}")
    } else {
        format!("at {function}, {location}")
    })
}
```

```rust
// crates/browser/src/cdp.rs:1941-2005
const REACT_INVARIANTS: &[(u32, &str)] = &[
    (31, "Objects are not valid as a React child."),
    (130, "Element type is invalid: expected a string (for built-in components) or a class/function (for composite components)."),
    (185, "Maximum update depth exceeded."),
    (300, "Rendered fewer hooks than expected. This may be caused by an accidental early return statement."),
    (301, "Too many re-renders. React limits the number of renders to prevent an infinite loop."),
    (310, "Rendered more hooks than during the previous render."),
    (321, "Invalid hook call. Hooks can only be called inside of the body of a function component."),
    (418, "Hydration failed because the initial UI does not match what was rendered on the server."),
    (419, "The server could not finish this Suspense boundary, likely due to an error during server rendering. Switched to client rendering."),
    (421, "This Suspense boundary received an update before it finished hydrating."),
    (422, "There was an error while hydrating this Suspense boundary. Switched to client rendering."),
    (423, "There was an error while hydrating. Because the error happened outside of a Suspense boundary, the entire root will switch to client rendering."),
    (425, "Text content does not match server-rendered HTML."),
    (426, "A component suspended while responding to synchronous input."),
];

/// A production React build throws `Minified React error #418; visit <url>
/// ...`, which says nothing on its own. For a number in [`REACT_INVARIANTS`]
/// the boilerplate after the number is replaced by the message, the number
/// kept. The message is added after the 160-character cut, so it is never
/// cut. A number the table does not know, and any other text, stays as it
/// was.
pub fn decode_react_invariant(message: &str) -> String {
    const MARK: &str = "Minified React error #";
    let Some(at) = message.find(MARK) else {
        return message.to_string();
    };
    let rest = &message[at + MARK.len()..];
    let digits_len = rest.bytes().take_while(u8::is_ascii_digit).count();
    let Ok(code) = rest[..digits_len].parse::<u32>() else {
        return message.to_string();
    };
    let Some((_, text)) = REACT_INVARIANTS.iter().find(|(c, _)| *c == code) else {
        return message.to_string();
    };
    let tail = &rest[digits_len..];
    if !(tail.is_empty() || tail.starts_with("; visit ")) {
        return message.to_string();
    }
    format!("{}: {text}", &message[..at + MARK.len() + digits_len])
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/browser/src/cdp.rs`, `crates/browser/src/lib.rs`,
`crates/core/src/script_errors.rs`.
