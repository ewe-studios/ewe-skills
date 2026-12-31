> **Attribution.** This playbook is extracted and adapted from Impeccable,
> https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.

# Animate

Animate uses motion to explain state, relationship, and hierarchy, or to create
one authored moment the surface has earned. Decoration without purpose is
animation debt.

## Use it when

- Motion will acknowledge an action, explain a state change, preserve
  continuity, or direct attention.
- The surface has earned one authored moment.

## Do not use it when

- A static area is animated merely because it exists.
- The surface is native. Follow the Motion section of [ios.md](ios.md) or
  [android.md](android.md), including the platform's Reduce Motion behavior. Do
  not apply the web tooling below.

## Motion over time needs a live browser surface

A static snapshot or a source read cannot prove how motion changes over time.
The browser snapshot probe reads declared values and running animations. It
does not sample the animation over time. See
[../tools/inbrowser_extraction.md](../tools/inbrowser_extraction.md) and the
surface limits in [../checks/README.md](../checks/README.md).

To verify timing, easing, and smoothness, use a live browser surface. If the
environment has no live browser, say that the motion checks did not run. An
unrun check is not a pass.

## What motion means by mode

- **Persuade and Experience:** motion may carry the voice. Prefer one rehearsed
  focal sequence to repeated section reveals.
- **Operate and Read:** motion serves feedback, state, and continuity. Keep
  routine transitions fast, and do not make users wait through page-load
  choreography.

## Procedure

### 1. Find the job

Inspect the existing motion language, interaction states, target devices, and
performance budget. Find only the places where motion would:

- acknowledge an action;
- make a state change or spatial relationship legible;
- preserve continuity through navigation or layout change;
- direct attention at a meaningful moment;
- embody the selected visual world.

Ask only when a material constraint cannot be inferred. Do not animate a static
area merely because it exists.

### 2. Set the motion thesis

Write a short plan before implementation:

- **Focal moment:** the one sequence or interaction that deserves authorship,
  if any.
- **Continuity:** the state, layout, or navigation changes that need
  explanation.
- **Feedback:** the controls and outcomes that need acknowledgment.
- **Budget:** which effects may be expensive and how often they run.

The focal moment must come from this product and surface concept. A generic
fade-and-rise, hover lift, parallax layer, or scroll reveal is not a thesis.

### 3. Choose material by meaning

Transform and opacity are reliable foundations, not the entire palette. Choose
properties for what the transition communicates:

- **Continuity and relationship:** shared-element motion, First, Last, Invert,
  Play (FLIP) style transforms, view transitions, or deliberate spatial
  movement.
- **Focus and depth:** bounded blur, filter, backdrop, light, or shadow
  changes.
- **Reveal and composition:** masks, clip paths, cropping, or controlled
  occlusion.
- **Material and energy:** color, gradient position, texture, distortion, or
  shader effects when the world and runtime support them.
- **State and feedback:** the smallest change that makes cause and result
  unmistakable.

Do not stack techniques for spectacle. One strong material idea, carried
through the focal sequence and quiet supporting states, is usually enough.

Sibling stagger is appropriate when a list appears as a list. Cap the total
delay, and never reinterpret every scrolled section as a staggered list.

### 4. Time and ease

Timing should express distance and consequence:

| Duration | Typical use |
|---|---|
| 100 to 150 ms | immediate feedback |
| 150 to 300 ms | routine state change |
| 300 to 500 ms | layout, overlay, or view transition |
| 500 to 800 ms | a deliberately authored focal entrance |

Exit faster than entrance. Use natural deceleration such as
`cubic-bezier(0.16, 1, 0.3, 1)` for confident arrivals. Do not use bounce or
elastic curves by reflex. Long feedback feels like latency.

### 5. Implement to the runtime

- Use Cascading Style Sheets (CSS) transitions and keyframes for declarative
  state and bounded sequences.
- Use the Web Animations Application Programming Interface (API) or the
  project's existing motion library for interruption, sequencing, and dynamic
  values.
- Use View Transitions or shared-element techniques when continuity across
  states is the point.
- Use scroll-driven motion only when the scroll relationship itself carries
  meaning, with a robust fallback.
- Do not add a dependency for an effect the existing stack can express cleanly.

Keep content visible in the default state so failed scripts do not hide the
page. Avoid casually animating layout-driving properties such as `width`,
`height`, `top`, `left`, and margins. Use FLIP, transforms, or grid techniques
when appropriate. Bound blur, filter, shadow, canvas, and shader work to
isolated regions. Apply `will-change` only during a known animation. Measure on
target viewports and devices rather than assuming transform means fast.

### 6. Respect accessibility and control

Respect autoplay and sound preferences. Any nonessential loop must stop when
offscreen or hidden.

Every web animation needs a `prefers-reduced-motion` path with an intentional
alternative. Remove or reduce spatial movement while preserving opacity, color,
and state transitions that carry meaning. Reduced motion means fewer and
gentler animations, not disabling all motion. Feedback that confirms an action
should stay legible.

### 7. Verify

- The focal motion is specific to the selected world and surface.
- Every supporting animation explains feedback, state, or relationship.
- Interruption and repeated use behave correctly.
- Desktop, mobile, and keyboard paths remain usable.
- The `prefers-reduced-motion` path reduces movement without erasing meaningful
  feedback or state changes.
- Expensive effects stay smooth on the target device.
- Removing an animation would lose meaning or authored character, not merely
  decoration.

When motion earns its place, hand off to [polish.md](polish.md) for the final
pass.

## Evidence to collect

Run the checks runner over the target:

```bash
"$LETS_DESIGN_RUNNER" detect --json [target files or dirs]
```

The motion scan is this check set. The source registers only `type` and
`layout` as `--scope` tags, so a motion scan is a check list, not a scope
value. A reader who has no runner can implement each check from the numbered
algorithm and the embedded code below. The full per-check spec, examples, and
fallback scripts live in `../checks/`.

### The motion checks

1. `bounce-easing` (advisory). Fail an element whose animation name contains
   `bounce`, `elastic`, `wobble`, `jiggle`, or `spring` (case-insensitive),
   or whose class list holds `animate-bounce`, or whose `cubic-bezier(x1, y1,
   x2, y2)` has `y1` or `y2` below -0.1 or above 1.1. Drop a bounce-named
   finding when the page keyframes for every bounce-named name only pulse:
   they scale between 0 and 1 or fade, and nothing moves or passes its end
   value.
2. `marquee` (warning). Fail a `<marquee>` element, or a selector whose
   infinite animation runs a keyframe with translate-X travel of 20 percent
   or more, when that loop carries content. A loop with nothing a visitor
   reads or looks at passes.
3. `pulsing-dot` (warning; error in a header, a nav, or the first viewport).
   Fail an infinite pulse animation (`pulse`, `blink`, or `ping`) on a box
   whose width and height are each 2 to 16 px, whose longest side is at most
   1.5 times the shortest, and whose radius is round. The Tailwind form is
   `animate-ping` or `animate-pulse` plus `rounded-full` plus a `w-1` through
   `w-4` or `h-1` through `h-4` class.
4. `blinking-cursor` (advisory; warning in the hero). Fail a blinking cursor
   drawn in the first 1200 px of the page. A glyph cursor is one character
   that matches `^[_|▀-▟■▮❙❚｜]$`; a block cursor is a filled or bordered
   vertical bar 1 to 24 px wide and 6 to 48 px tall, or an underscore 1 to 6
   px tall and 4 to 24 px wide. Skip editable elements and real input fields.
   The hero region is the first 900 px or a `header`, a `nav`, or a banner
   role.

### Embedded source

The code that turns a scope into a check set, then the decisive constants per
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

The bounce-easing name alternation and curve band, from
`crates/core/src/checks/rules.rs` (the `BOUNCE_NAME` token and the
`cubic-bezier` read):

```text
name:  bounce|elastic|wobble|jiggle|spring   (case-insensitive)
class: animate-bounce                        (word boundary)
curve: cubic-bezier(x1, y1, x2, y2) with y1 or y2 < -0.1 or > 1.1
```

For timing, easing, and smoothness over time, record a screen capture from a
live browser surface. If no live browser is available, report `unknown` for the
time-based checks and say what is missing.

## Report

Return, in order:

1. the motion thesis (focal moment, continuity, feedback, budget);
2. the material choices and the job each serves;
3. the check results, with each finding judged in context;
4. the timing and easing you used;
5. the `prefers-reduced-motion` alternative;
6. the live-browser capture, or the `unknown` note when none ran.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `skill/reference/animate.md`.
