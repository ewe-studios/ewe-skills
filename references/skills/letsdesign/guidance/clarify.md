> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Clarify

Clarify rewrites unclear interface text so users understand what happened, what
matters, and what to do next. It preserves factual meaning, product
terminology, and brand voice.

## Use it when

- Interface text is ambiguous, jargon-heavy, or missing consequences.
- The task is copy, not visual design.

## Do not use it when

- The product voice itself is wrong. That is part of
  [new-work.md](new-work.md).
- A factual claim, legal meaning, or a domain-specific term must change. Ask the
  user before changing it.

## Procedure

### 1. Audit the language

Read the entire interaction path, not isolated strings. Identify:

- ambiguous nouns, verbs, and actions;
- internal jargon or assumed knowledge;
- vague labels, outcomes, and system states;
- missing consequences, recovery, or timing;
- inconsistent terminology and capitalization;
- redundant headings, intros, helper text, and confirmations;
- text that breaks at realistic widths or in translation;
- tone that ignores stress, risk, success, or urgency.

Infer the audience and the task from the product context and the surrounding
interface. Ask before changing a factual claim, legal meaning, or a term that
may be domain-specific.

### 2. Set the message hierarchy

For each state, decide:

1. the one fact the user needs now;
2. the action available next;
3. the supporting context that changes the decision;
4. the tone for this moment.

Say each idea once. If the heading already explains the state, the introduction
must add new information or disappear.

### 3. Rewrite by function

**Actions and navigation.** Use a specific verb and object when the outcome is
not already obvious. Labels should describe what will happen, not the gesture
used to trigger it. Keep the same noun and verb for the same concept throughout
the product.

For destructive actions, name the object and the consequence. Prefer undo over
confirmation when recovery is safe. When confirmation is necessary, name the
action on both the message and the button. Do not use `Yes`, `No`, `OK`, or
`Submit`.

**Forms.** Use persistent labels. Placeholders are examples, not labels. Put
format and eligibility requirements before submission. Explain why information
is requested only when it is not obvious. Treat required and optional fields
consistently.

Validation says what needs attention and how to correct it, without blaming the
user. Keep related instructions near the field, and announce errors
accessibly.

**Errors and permissions.** An actionable error answers:

1. what failed;
2. why, when known and useful;
3. how to recover, or what alternative remains.

Do not expose internal codes as the primary message. Do not promise a cause or
a resolution the system cannot know. Treat privacy, payment, deletion, access
loss, and blocked work seriously. Warmth is welcome. Jokes are not.

**Loading, empty, and success states.** Loading text names the real operation
and sets an honest expectation when the wait is meaningful. Show determinate
progress when available. Never invent progress.

An empty state distinguishes first use, no results, filters, permissions, and
failure. Explain the state and provide the next useful action.

Success confirms the completed outcome. Mention the next consequence only when
it changes what the user should do. Routine success should be brief.

**Help and instructional text.** Helper text answers an implicit question
instead of restating the control. Use progressive disclosure for uncommon
detail. Link text must make sense out of context. Icon-only controls need
accessible names.

### 4. Keep voice, accessibility, and localization

Voice stays consistent. Tone adapts to the moment. Use plain language without
flattening terminology the audience genuinely knows.

- Write complete translatable messages, not concatenated fragments.
- Keep variables and numbers structured so translators can reorder them.
- Allow expansion instead of abbreviating prematurely.
- Make alt text convey the image's information. Use empty alt for decoration.
- Keep screen-reader names aligned with visible labels and outcomes.
- Do not rely on punctuation, color, or iconography to carry the message alone.

Keep a short terminology glossary when inconsistency spans the product. Do not
vary words for literary effect in an interface.

### 5. Verify

Read the flow in context and test:

- comprehension without hidden product knowledge;
- actionability at errors, empty states, and decision points;
- factual accuracy and consistent terminology;
- scanability at target widths and 200 percent zoom;
- long names, localization expansion, pluralization, and dynamic values;
- accessible names and announced state changes;
- tone appropriate to the consequence and the emotional context.

The final copy is as short as it can be without removing meaning or recovery.

When the language reads cleanly, hand off to [polish.md](polish.md) for the
final pass.

## Evidence to collect

Run the checks runner over the target:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The copy scan is this check set. The source registers only `type` and
`layout` as `--scope` tags, so a copy scan is a check list, not a scope
value. A reader who has no runner can implement each check from the numbered
algorithm and the embedded code below. The full per-check spec, examples, and
fallback scripts live in `../checks/`.

### The copy checks

1. `repeated-container-text` (warning). Fail the same literal text rendered 3
   or more times in 3 or more structurally different spots inside one
   card-like container. The text must be 4 to 48 Unicode Transformation
   Format 16-bit (UTF-16) units and contain a letter. The container is
   card-like when it has a shadow, 3 or more border sides at 1 px, a radius
   above 0, or a background with alpha above 0.1.
2. `marketing-buzzword` (warning). Fail when any phrase in the closed
   `BUZZWORDS` list appears once or more. One finding per page, not one per
   phrase.
3. `aphoristic-cadence` (warning). Fail when 3 or more sentences land on the
   manufactured-contrast patterns: "Not a X. A Y." or "X. No Y." / "X. Just
   Y.".
4. `theater-slop-phrase` (advisory). Fail the first match of
   `\b(\w+)\s+theater\b` whose head word is in the closed dismissive-head
   list.
5. `em-dash-overuse` (advisory). Fail body copy with 8 or more em dashes when
   the text is at most 500 characters per dash. A run of two `—` side by side
   and a run of two or three `-` in the plain-text forms each count once.
6. `all-caps-body` (warning). Fail an element whose computed
   `text-transform` is `uppercase` and whose own text, trimmed and collapsed,
   is 80 or more UTF-16 units. A short uppercase kicker, button, or eyebrow
   stays silent.

### Embedded source

The code that turns a scope into a check set, then the decisive lists and
constants per check. The path and line range name the source.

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

The `BUZZWORDS` list, from `crates/detect/src/regex_matchers.rs`:

```text
streamline your
empower your
supercharge your
unleash your
unleash the power
leverage the power
built for the modern
trusted by leading
trusted by the world
best-in-class
industry-leading
world-class
enterprise-grade
next-generation
cutting-edge
transform your business
revolutionize
game-changer
game changing
mission-critical
best of breed
future-proof
future proof
seamless experience
seamlessly integrate
drive engagement
drive growth
drive results
harness the power
```

The `THEATER_DISMISSIVE_HEADS` list, from
`crates/core/src/checks/html_patterns.rs`:

```text
accessibility
accountability
agile
alignment
compliance
diversity
engagement
governance
growth
hiring
hygiene
innovation
inclusion
kindness
leadership
metrics
privacy
process
productivity
quality
safety
security
strategy
sustainability
transparency
trust
wellness
```

The em-dash constants, from `crates/core/src/checks/text_rules.rs`:

```rust
pub const EM_DASH_FLOOR: usize = 8;
pub const EM_DASH_CHARS_PER_DASH: usize = 500;
```

Keep the raw results. Judge each finding in context. A brand term that a check
flags may be correct for this product.

## Report

Return, in order:

1. the states you audited and the message hierarchy you set for each;
2. the rewrites, with the before and after text;
3. any factual claim, legal meaning, or domain term you left unchanged and why;
4. the accessible-name and localization checks you ran;
5. the check results, with each finding judged in context;
6. one line on the voice and tone per state.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/clarify.md`.
