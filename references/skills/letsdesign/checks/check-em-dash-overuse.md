---
id: em-dash-overuse
name: Em-dash overuse
category: slop
severity: advisory
engines: [regex, browser]
surfaces: [server, browser, html, svg]
source:
  registry: crates/foundation/src/registry.rs
  logic: crates/core/src/checks/text_rules.rs
  adapters: crates/core/src/browser/text_collectors.rs, crates/detect/src/regex_matchers.rs
  fixtures: tests/fixtures/antipatterns/em-dash-entities.html, tests/fixtures/antipatterns/em-dash-hyphen-rules.html
license: "Apache-2.0. Extracted and adapted from Impeccable, https://github.com/pbakaus/impeccable, copyright Paul Bakaus."
---

# Check: Em-dash overuse

## 1. The law

Body copy must not saturate with em dashes. The check fires only on
saturation: at least 8 em dashes at a density near one per 500 characters of
body text. Category: slop. Severity: advisory. This matters because em-dash
saturation is a known generated-copy cadence. Humans use em dashes
legitimately, so the check never fires on a long article that uses a few. The
source says to prefer commas, colons, periods, or parentheses.

## 2. Inputs

| Input | Type | Meaning |
|---|---|---|
| body text | string | The rendered or extracted body copy, tags stripped. |
| separators | number | Dashes read as list separators, subtracted in the browser path. |

## 3. Extraction

### 3.1 Live server

Read the HyperText Transfer Protocol (HTTP) body. `analyze_em_dash_overuse`
in `crates/detect/src/regex_matchers.rs` first strips the HTML with
`strip_html_to_text`, then replaces the entities `&mdash;`, `&#8212;`, and
`&#x2014;` with the character `—`, then counts. The entity regex is
`EM_DASH_ENTITY_RE`. Use `html5ever` or `scraper` to strip tags if you
reimplement it.

### 3.2 Live browser

`check_em_dash_overuse_dom` in `crates/core/src/browser/text_collectors.rs`
reads `document.body.innerText` when it is a non-empty string, else
`textContent`. It removes choice lines and lone-dash table cells, then calls
`check_em_dash_overuse_less` with a count of list-separator dashes subtracted.

- Choice lines. A rendered `<select>` lists each `<option>` on a line of its
  own inside `innerText`. `without_choice_lines` removes one line whose
  collapsed text equals the collapsed text of an `<option>` inside a painted
  `<select>`. A hidden `<select>` or a `<datalist>` writes nothing, so its
  text does not erase the same words in the copy.
- Lone-dash table cells. `without_lone_dash_cells` removes a cell whose
  whole text is only dashes (`—`, `–`, or `-`). A pricing matrix marks every
  feature a plan lacks with one, and a mark alone in a cell is not
  punctuation in prose. `innerText` separates table cells with a tab and
  block boxes (grid cells included) with a line break, so a cell is a run
  between those.
- List-separator dashes. `list_separator_dashes` subtracts a dash that
  separates a short leading term from its description inside a list item,
  which sets punctuation in no sentence. The separator term is at most
  `SEPARATOR_TERM_MAX_WORDS` (6) words and `SEPARATOR_TERM_MAX_CHARS` (60)
  characters, holds no sentence end, and reads as a label (an element of its
  own, or a description that opens capitalised or in an uncased script).
  At least `SEPARATOR_MIN_ITEMS` (3) items of one list, under one ancestor
  (the list's own parent), must share the shape before their dashes are
  read as separators; at most `SEPARATOR_MAX_ITEMS` (2000) items are read.

### 3.3 HTML or SVG file

Parse the file with `html5ever` or `scraper`. Strip the script, style, and
tag text, decode the three entities, and count. Limits: no rendered text, so
`text-transform` and hidden text are not modeled. A file with 8 real em
dashes in one 4000-character paragraph is flagged the same way a browser
would flag it.

### 3.4 Mobile, Kotlin, or Swift file

The rule applies to copy on every surface. Read the user-facing strings.

- Swift / SwiftUI: the `String` literals in views and `Localizable.strings`.
- Kotlin / Jetpack Compose: the `stringResource` values and the
  `strings.xml` entries.
- React Native: the `Text` component strings.
- Flutter: the `Text` widget strings and the `.arb` files.

A source read can count the dashes in the declared copy. It cannot prove the
rendered line breaks. Point to `../guidance/mobile-extraction.md` for the
shared method.

## 4. Evaluation

`count_em_dashes` in `crates/core/src/checks/text_rules.rs`:

1. `—`: a run counts once per dash, except a run of exactly two side by side
   counts once. The pair is the Chinese dash form and is one mark.
2. `-`: a run of exactly two hyphens followed by a non-whitespace character
   counts once. This is the plain-text em dash.
3. `-`: a run of exactly three hyphens between two alphanumeric characters
   counts once. This is the LaTeX and SmartyPants em dash left unconverted.
4. Any other hyphen run is a rule, not a dash. It does not count.

`check_em_dash_overuse_less` then:

1. Collapse runs of whitespace to one space.
2. `count = count_em_dashes(body) - separators`.
3. Return nothing when `count < EM_DASH_FLOOR`. `EM_DASH_FLOOR` is 8.
4. Return nothing when the UTF-16 length of the body is more than
   `count * EM_DASH_CHARS_PER_DASH`. `EM_DASH_CHARS_PER_DASH` is 500.
5. Otherwise report one finding: `"{count} em-dashes in body text"`.

- Pass: fewer than 8 em dashes, or the text is longer than 500 characters per
  dash.
- Advisory: at least 8 em dashes and the text is at most 500 characters per
  dash. Severity: advisory, so it never fails an automation gate.

### Portable algorithm

Use the input names from section 2.

1. Collapse every run of whitespace in `body text` to one space.
2. Count the em dashes:
   - A run of `—`: count once per dash, except a run of exactly two side by
     side counts once (the Chinese dash form).
   - A run of exactly two `-` followed by a non-whitespace character counts
     once.
   - A run of exactly three `-` between two alphanumeric characters counts
     once.
   - Any other hyphen run counts zero; it is a rule, not a dash.
3. `count = counted dashes - separators`. The browser path subtracts
   list-separator dashes: a dash inside a list item whose leading term is
   at most 6 words and 60 characters, holds no sentence end, and reads as a
   label, counted only when at least 3 items of one list share that shape.
   The regex engine passes `separators = 0`.
4. If `count < 8`, pass.
5. If the UTF-16 length of the body is more than `count * 500`, pass.
6. Otherwise report one advisory finding: `"{count} em-dashes in body
   text"`.

## 5. Result JSON

```json
{
  "check": "em-dash-overuse",
  "surface": "browser",
  "target": "src/Copy.tsx",
  "status": "advisory",
  "severity": "advisory",
  "findings": [
    {
      "check": "em-dash-overuse",
      "severity": "advisory",
      "message": "Body copy saturates with em dashes.",
      "selector": null,
      "file": "src/Copy.tsx",
      "line": 0,
      "snippet": "9 em-dashes in body text",
      "values": { "count": 9, "textLengthUtf16": 3400, "densityCharsPerDash": 377 },
      "advisory": true
    }
  ],
  "inputs": {},
  "evidence": {},
  "notes": []
}
```

## 6. Examples

Should flag. Fixture: `tests/fixtures/antipatterns/em-dash-entities.html`,
expected 1 finding with the snippet `8 em-dashes in body text`.

```html
<p>
  The product is fast &mdash; it is also cheap &mdash; and it is honest
  &mdash; which matters &mdash; more than speed &mdash; or price
  &mdash; in the short term &mdash; and the long run &mdash; always.
</p>
```

Should pass. A long article that uses a few dashes.

```html
<p>
  We ship on Friday. The review process takes two days, one for the read and
  one for the fixes, and the release goes out on Monday.
</p>
```

Verified against: fixture `tests/fixtures/antipatterns/em-dash-entities.html`; golden `tests/oracle/golden/detect-fixture-json-em-dash-entities-html.json` (one advisory finding, `8 em-dashes in body text`).

## 7. Source fidelity

Rust logic: `count_em_dashes` and `check_em_dash_overuse_less` in
`crates/core/src/checks/text_rules.rs`. Constants: `EM_DASH_FLOOR` (8) and
`EM_DASH_CHARS_PER_DASH` (500) in `crates/foundation/src/constants.rs`. Regex
engine: `analyze_em_dash_overuse` and `EM_DASH_ENTITY_RE` in
`crates/detect/src/regex_matchers.rs`. Browser adapter:
`check_em_dash_overuse_dom` in `crates/core/src/browser/text_collectors.rs`.
The source says the Rust and JavaScript (JS) implementations must stay
faithful. The browser path subtracts list-separator dashes; the regex engine
does not, so the two can differ on a page whose dashes are list separators.
Mark this difference `JS-PARITY`. The code is embedded in section 10.

## 8. Runner and fallback

The runner runs `impeccable detect` on a file, or the browser engine on a
live page. When there is no runner, run this Python script on an HTML file.
It strips the tags and the script and style blocks, decodes the three
entities, counts the dashes, and prints the `CheckResult`. It uses the
standard library `re` only.

```python
#!/usr/bin/env python3
"""em-dash-overuse fallback: strip tags, decode entities, count dashes,
print the CheckResult. Stdlib re only."""
import json
import re
import sys

EM_DASH_FLOOR = 8
EM_DASH_CHARS_PER_DASH = 500

def count_em_dashes(body):
    chars = list(body)
    count, i, n = 0, 0, len(chars)
    while i < n:
        if chars[i] == "—":
            start = i
            while i < n and chars[i] == "—":
                i += 1
            run = i - start
            count += 1 if run == 2 else run
        elif chars[i] == "-":
            start = i
            while i < n and chars[i] == "-":
                i += 1
            run = i - start
            nxt = chars[i] if i < n else None
            if run == 2 and nxt is not None and not nxt.isspace():
                count += 1
            elif run == 3 and start > 0 and chars[start - 1].isalnum() and nxt is not None and nxt.isalnum():
                count += 1
        else:
            i += 1
    return count

def utf16_len(s):
    return sum(2 if ord(c) > 0xFFFF else 1 for c in s)

def strip_html(text):
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&mdash;|&#0*8212;|&#[xX]0*2014;", "—", text, flags=re.I)
    text = re.sub(r"&[a-zA-Z]+;|&#\d+;", " ", text)
    return text

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "<stdin>"
    text = open(target, encoding="utf-8").read() if len(sys.argv) > 1 else sys.stdin.read()
    body = re.sub(r"\s+", " ", strip_html(text))
    count = count_em_dashes(body)
    findings = []
    if count >= EM_DASH_FLOOR and utf16_len(body) <= count * EM_DASH_CHARS_PER_DASH:
        findings.append({"count": count, "textLengthUtf16": utf16_len(body),
                         "densityCharsPerDash": utf16_len(body) // count if count else 0,
                         "snippet": "%d em-dashes in body text" % count})
    result = {
        "check": "em-dash-overuse", "surface": "html", "target": target,
        "status": "advisory" if findings else "pass", "severity": "advisory",
        "findings": [{"check": "em-dash-overuse", "severity": "advisory",
                      "message": "Body copy saturates with em dashes.", "selector": None,
                      "file": None, "line": 0, "snippet": f["snippet"],
                      "values": {k: v for k, v in f.items() if k != "snippet"},
                      "advisory": True} for f in findings],
        "inputs": {}, "evidence": {},
        "notes": ["The script cannot subtract list-separator dashes; the browser path does."],
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
```

The script cannot subtract list-separator dashes; the browser path does, so
the two can differ on a page whose dashes set list separators.

## 9. Limits

- The regex engine cannot tell a dash that separates a list term from its
  description, so it can overcount next to the browser path.
- The count is on body text, not on headings alone.
- The density gate uses UTF-16 length, so astral characters count as two
  units.
- The check reads punctuation, not prose quality.

## 10. Embedded source

The code that makes this check run. The path and line range name the source.

```rust
// crates/foundation/src/constants.rs:205-208
/// JS `EM_DASH_FLOOR`.
pub const EM_DASH_FLOOR: usize = 8;
/// JS `EM_DASH_CHARS_PER_DASH`.
pub const EM_DASH_CHARS_PER_DASH: usize = 500;
```

```rust
// crates/core/src/checks/text_rules.rs:483-520
pub fn count_em_dashes(body: &str) -> usize {
    let chars: Vec<char> = body.chars().collect();
    let mut count = 0usize;
    let mut i = 0usize;
    while i < chars.len() {
        if chars[i] == '—' {
            // Chinese sets its dash as two em dashes side by side (破折号,
            // `——`): one mark, counted once (taste call r14-t6). Any other
            // run counts each dash, as before.
            let start = i;
            while i < chars.len() && chars[i] == '—' {
                i += 1;
            }
            count += if i - start == 2 { 1 } else { i - start };
        } else if chars[i] == '-' {
            let start = i;
            while i < chars.len() && chars[i] == '-' {
                i += 1;
            }
            let run = i - start;
            let next = chars.get(i).copied();
            if run == 2 && next.is_some_and(|c| !js::is_js_whitespace(c)) {
                count += 1;
            } else if run == 3
                && start > 0
                && chars[start - 1].is_alphanumeric()
                && next.is_some_and(char::is_alphanumeric)
            {
                // `word---word` is the em dash of LaTeX and SmartyPants
                // left unconverted; a table rule `|---|` is not.
                count += 1;
            }
        } else {
            i += 1;
        }
    }
    count
}
```

```rust
// crates/core/src/checks/text_rules.rs:522-549
/// JS: checks.mjs#checkEmDashOveruse. Two gates (absolute floor + density)
/// over already-rendered text. `None` for a non-string input.
pub fn check_em_dash_overuse(text: Option<&str>) -> Vec<Finding> {
    check_em_dash_overuse_less(text, 0)
}

/// [`check_em_dash_overuse`], with `separators` of the text's em dashes
/// left out of the count: dashes the caller has read as list separators
/// (a short term, a dash, its description), which set punctuation in no
/// sentence.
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

The regex engine strips the HTML and decodes the three entities before it
counts.

```rust
// crates/detect/src/regex_matchers.rs:2863-2891
re!(
    EM_DASH_ENTITY_RE,
    format!("&{mdash};|&#0*8212;|&#[xX]0*2014;", mdash = ci("mdash"))
);

/// The page engines' count ([`impeccable_core::checks::text_rules::count_em_dashes`]):
/// a run of more than two hyphens is a rule, not a dash.
fn count_em_dashes(text: &str) -> usize {
    impeccable_core::checks::text_rules::count_em_dashes(text)
}

fn analyze_em_dash_overuse(content: &str, file_path: &str) -> Vec<Finding> {
    let text = EM_DASH_ENTITY_RE
        .replace_all(&strip_html_to_text(content), "\u{2014}")
        .into_owned();
    let count = count_em_dashes(&text);
    if count < EM_DASH_FLOOR {
        return vec![];
    }
    if utf16_length(&text) > count * EM_DASH_CHARS_PER_DASH {
        return vec![];
    }
    vec![finding(
        "em-dash-overuse",
        file_path,
        &format!("{count} em-dashes in body text"),
        0.0,
    )]
}
```

The browser path: choice lines and lone-dash cells come off the text first,
then list-separator dashes are subtracted.

```rust
// crates/core/src/browser/text_collectors.rs:648-661
/// JS: checks.mjs#checkEmDashOveruseDOM()
pub fn check_em_dash_overuse_dom(dom: &dyn Dom) -> Vec<RuleHit> {
    let Some(body) = dom.body() else {
        return Vec::new();
    };
    // innerText when it is a non-empty string, else textContent.
    let text = match dom.inner_text(body) {
        Some(t) => without_choice_lines(dom, &without_lone_dash_cells(&t)),
        None => dom.text_content(body),
    };
    // Lowercased: `text-transform` changes the case `innerText` reports.
    let rendered = collapse_ws(&text).to_lowercase();
    hits(check_em_dash_overuse_less(Some(&text), list_separator_dashes(dom, &rendered)))
}
```

```rust
// crates/core/src/browser/text_collectors.rs:663-693
/// Whether `term` is the whole text of an element inside `li` (a link, a
/// `strong`, a `code`), a few levels down at most.
fn term_is_own_element(dom: &dyn Dom, li: ElId, term: &str) -> bool {
    let mut stack: Vec<(ElId, usize)> = dom.children(li).into_iter().map(|k| (k, 1)).collect();
    let mut visited = 0usize;
    while let Some((el, depth)) = stack.pop() {
        visited += 1;
        if visited > 32 {
            return false;
        }
        if collapsed_text_content(dom, el) == term {
            return true;
        }
        if depth < 3 {
            stack.extend(dom.children(el).into_iter().map(|k| (k, depth + 1)));
        }
    }
    false
}

/// The most words a list item's leading term has before the dash that
/// separates it from its description ([`list_separator_dashes`]).
const SEPARATOR_TERM_MAX_WORDS: usize = 6;
/// The longest a leading term runs, in characters: a term in a language set
/// without spaces is one "word" by the count above.
const SEPARATOR_TERM_MAX_CHARS: usize = 60;
/// How many items of one list have to share the shape before their dashes
/// are read as separators.
const SEPARATOR_MIN_ITEMS: usize = 3;
/// The most list items read for the shape.
const SEPARATOR_MAX_ITEMS: usize = 2000;
```

```rust
// crates/core/src/browser/text_collectors.rs:695-762
/// How many em dashes on the page separate a short leading term from its
/// description in a list item (`Weather — Current conditions for any
/// city`, `<a>Your first ten minutes</a> — the demo, signing up, ...`), in
/// lists where at least [`SEPARATOR_MIN_ITEMS`] items under one ancestor
/// (the list's own parent, so a docs index of one-item lists counts too)
/// share that shape. Such a dash is a separator, like a colon or a tab
/// stop, not punctuation in a sentence: karmaboard.app's 20 "em dashes" are
/// its widget list, takejournal.com's its docs index. The term is the
/// item's leading text, up to [`SEPARATOR_TERM_MAX_WORDS`] words and no
/// sentence end, a bullet or check glyph before it aside, and it reads as a
/// label: an element of its own, or followed by a description that opens
/// capitalised or in an uncased script. The item has to be painted, and its
/// term and dash have to be in the rendered text the count reads. Prose items
/// whose dash falls later, and every dash in paragraphs, still count. Each
/// item gives at most its first dash; an item that holds a nested list is
/// read through its own items.
fn list_separator_dashes(dom: &dyn Dom, rendered: &str) -> usize {
    let mut groups: Vec<(Option<ElId>, usize)> = Vec::new();
    for li in dom.query_all(None, "li").unwrap_or_default().into_iter().take(SEPARATOR_MAX_ITEMS) {
        let r = dom.rect(li);
        if !(r.width >= 1.0 && r.height >= 1.0) {
            continue;
        }
        if !dom.query_all(Some(li), "li").unwrap_or_default().is_empty() {
            continue;
        }
        let text = collapsed_text_content(dom, li);
        let text = text.trim_start_matches(|c: char| !c.is_alphanumeric());
        let Some((term, rest)) = text.split_once('—') else { continue };
        let term = term.trim();
        let rest = rest.trim();
        if term.is_empty()
            || term.chars().count() > SEPARATOR_TERM_MAX_CHARS
            || term.split_whitespace().count() > SEPARATOR_TERM_MAX_WORDS
            || term.contains(['.', '!', '?', '。', '！', '？'])
            || rest.is_empty()
        {
            continue;
        }
        // The term reads as a label, not a clause: it is an element of its
        // own (takejournal.com's linked titles), or what follows the dash
        // opens like a description, capitalised or in a script with no case
        // (karmaboard.app's "Weather — Current conditions"). Prose runs on in
        // lowercase ("We ship every week — and every update is free").
        let opens_description = rest.chars().next().is_some_and(|c| c.is_alphabetic() && !c.is_lowercase());
        if !opens_description && !term_is_own_element(dom, li, term) {
            continue;
        }
        // Text a visitor does not see is not in `innerText`, so its dashes
        // were never counted (a closed menu at `visibility: hidden`): the
        // item has to be painted, and the term with its dash has to be in
        // the rendered text the count was taken from.
        if super::painted::unpainted_at_capture(dom, li, super::painted::OwnOpacity::Counts).is_some()
            || !{
                let term = term.to_lowercase();
                rendered.contains(&format!("{term} —")) || rendered.contains(&format!("{term}—"))
            }
        {
            continue;
        }
        let key = dom.parent(li).and_then(|list| dom.parent(list));
        match groups.iter_mut().find(|(k, _)| *k == key) {
            Some((_, n)) => *n += 1,
            None => groups.push((key, 1)),
        }
    }
    groups.iter().filter(|(_, n)| *n >= SEPARATOR_MIN_ITEMS).map(|(_, n)| n).sum()
}
```

```rust
// crates/core/src/browser/text_collectors.rs:764-834
/// `innerText` without the lines a rendered `<select>`'s choices put there.
/// A `<select>` lists each `<option>` on a line of its own, and a currency
/// picker that writes "USD", a dash, "US Dollar" a hundred and fifty times
/// (vaultlykeep.com) holds no sentence. Each choice removes one line whose
/// collapsed text equals it, so the same words in the copy stay.
fn without_choice_lines(dom: &dyn Dom, text: &str) -> String {
    // Only a rendered `<select>` writes its options into `innerText`; a
    // hidden one, or a `<datalist>`, writes nothing, and its text must not
    // erase the same words in the copy.
    let mut choices: Vec<String> = dom
        .query_all(None, "option")
        .unwrap_or_default()
        .into_iter()
        .filter(|&o| {
            dom.closest(o, "select")
                .ok()
                .flatten()
                .is_some_and(|select| super::element_checks::is_painted_for_browser_rule(dom, select))
        })
        .map(|o| collapsed_text_content(dom, o))
        .filter(|t| !t.is_empty())
        .collect();
    if choices.is_empty() {
        return text.to_string();
    }
    let mut out = String::with_capacity(text.len());
    for (i, line) in text.split('\n').enumerate() {
        let key = js::trim(&collapse_ws(line)).to_string();
        if let Some(at) = choices.iter().position(|c| *c == key) {
            choices.swap_remove(at);
            continue;
        }
        if i > 0 {
            out.push('\n');
        }
        out.push_str(line);
    }
    out
}

/// `innerText` without the cells whose whole text is a dash. A pricing matrix
/// marks every feature a plan lacks with one, and a mark alone in a cell is
/// not punctuation in prose. `innerText` separates table cells with a tab and
/// block boxes (grid cells included) with a line break, so a cell is a run
/// between those.
fn without_lone_dash_cells(text: &str) -> String {
    let is_dash_cell = |segment: &str| {
        let t = js::trim(segment);
        !t.is_empty() && t.chars().all(|c| matches!(c, '—' | '–' | '-'))
    };
    if !text.split(['\n', '\t']).any(is_dash_cell) {
        return text.to_string();
    }
    let mut out = String::with_capacity(text.len());
    let mut start = 0usize;
    for (i, c) in text.char_indices() {
        if c == '\n' || c == '\t' {
            let segment = &text[start..i];
            if !is_dash_cell(segment) {
                out.push_str(segment);
            }
            out.push(c);
            start = i + c.len_utf8();
        }
    }
    let segment = &text[start..];
    if !is_dash_cell(segment) {
        out.push_str(segment);
    }
    out
}
```

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source files: `crates/core/src/checks/text_rules.rs`,
`crates/foundation/src/constants.rs`, `crates/detect/src/regex_matchers.rs`,
`crates/core/src/browser/text_collectors.rs`.
