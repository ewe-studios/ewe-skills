# Portability report

Date: 2026-12-07.

This report records the result of the fresh-reader portability test. A fresh
agent read one document with no access to Impeccable, no other skill file, and
no web search. It rebuilt the behavior or named the exact missing fact.

The standard is strict. A named library with its exact calls is valid. A named
sibling file that carries the rule is valid. An internal helper with no body is
not.

## Deterministic gate

`checks/validate-self-contained.py` reports **62 of 62 check files pass**. Each
check has embedded source with a line range, a numbered portable algorithm, a
runnable fallback, and the attribution.

## Final fresh-test results

| Area | Files tested | Result |
|---|---|---|
| `checks/` | 62 | All have `Verified against:` fixture and golden lines, or a stated source/test substitute. |
| `browser/` | 9 | 8 reproduce fully. `live` has residual facts listed below. |
| `guidance/` core | 23 | All reproduce. `new-work`, `region-map`, `live-setup`, and `cdp` were re-tested after fixes. |
| `guidance/` commands | 20 | All reproduce. `colorize`, `typeset`, `layout`, and `live` were re-tested after fixes. |
| `images/` | 9 | All reproduce. `raster`, `metrics`, `fonts`, and `comp` were re-tested after fixes. |
| `tokens/` | 6 | All reproduce. `design-md` and `validation` were re-tested after fixes. |
| `tools/` | 1 | Reproduces. `capture`, `answer`, `visualIO`, and the property contract are embedded. |
| `scratchpad/` | 2 | Internal provenance, not a specification. |

The `browser/live.md` and `tokens/validation.md` final confirmations are the
last two tests. Their fixes are in place: the sanitizer records the edit-marked
nodes before it removes their attributes, and `validation.md` defines
`IMPORTANT_TAIL_CS_RE`.

## Check corpus

The audit used:

- `tests/fixtures/antipatterns/` with 296 fixture files.
- `tests/oracle/golden/` with 1,369 golden JSON files.
- `tests/oracle/vectors/` with 84 vector files.
- `tests/fixtures/concept-catalog/` for the direction roll.
- `tests/framework-fixtures/` for CSP detection.
- `tests/fixtures/comp-fidelity/` and the `crates/comp` tests for image work.
- `crates/browser/tests/`, `crates/detect/tests/`, and the other crate tests.

Every check file now names the fixture, golden, test, or source that decides
its law. Real mismatches were corrected, including the `gradient-text` count,
the `script-error` count, the `dark-glow`, `radial-halo`,
`repeating-stripes-gradient`, `marketing-buzzword`, and `theater-slop-phrase`
fixture links, and the `tiny-text` plain-paragraph case.

Six checks have no antipattern fixture or golden:

`aphoristic-cadence`, `broken-image`, `design-system-color`,
`design-system-font`, `design-system-font-size`, and `design-system-radius`.

Each says so and names the source test or source range it uses instead.

Some browser-only rules have a golden file but no finding for that rule, or no
golden at all. They are backed by the named source tests: `blinking-cursor`,
`body-text-viewport-edge`, `content-hidden-at-rest`, `edge-flush-cards`,
`first-viewport-column-overflow`, `heading-rhythm`, `line-length`,
`script-error`, `straggler`, `text-occlusion`, `text-overflow`, and
`unbalanced-heading`.

## Library contracts

| Area | Library and version |
|---|---|
| PNG | `png` 0.18.1: `Decoder`, `EXPAND | STRIP_16`, `next_frame`, `Encoder` |
| JPEG, GIF, WebP | `image` 0.25.10 with the `jpeg`, `gif`, and `webp` features |
| SHA-256 and SHA-1 | `sha2` 0.10 |
| JSON | `serde_json` 1, `preserve_order`, `float_roundtrip` |
| Regex | `regex` 1 |
| Lazy static | `once_cell` 1 |

The YAML frontmatter parser is a custom subset, not `serde_yaml`. The sRGB to
Lab conversion, dominant-colour clustering, font fingerprint, snap-to-ink, the
comp hash, and the capture and stitch loops are custom code and are embedded.

## Notes that are not gaps

- Some source-defined facts have no test that pins them: the unit draw exactly
  1.0, the equal-digest locale tie, the symlink walk policy, the pinned clock,
  the one-in-16 surround sampling, and a few stitch thresholds. The document
  states the source behavior and says the test does not pin it.
- `$LETS_DESIGN_RUNNER` is the named platform command that the skill
  environment provides. It is not an undefined library.
- A `var()` value passes a source scan because the scan cannot resolve it. The
  document states that the pass is not evidence.
- A native source read proves a declared value, not a rendered pixel. The
  native documents state this limit.

## Residual: `browser/live.md`

The browser live driver is a large script. A final fresh test found these five
facts still missing from the Markdown. They are the only open items.

1. The session-creation gate: its representation, whether the send call, the
   HTTP success, or a server acknowledgement opens it, and what waiters do
   when the gate event fails.
2. `parentContext` in the element payload: the exact construction rule for the
   parent opening tag, including attribute order, quoting and escaping, and
   the no-parent value.
3. The `steer_submitted` checkpoint `message`: the checkpoint schema and
   builder have no `message` key, so the field or envelope that carries it is
   missing.
4. The manual-edit stash operation shapes: `leaf`, `nearbyEditableTexts`,
   `restore`, `sourceHint`, `contextRef`, and `container`. The table gives
   presence, not types or object shapes.
5. The Svelte prop-contract matcher: how `text` and `raw` expressions map to
   live text after block removal, how `collection` slots are filled, and the
   fetch route for `params.json`.

Everything else in `live.md` reproduces: the picker, context, insert,
transport, SSE, variant loop, parameters, session, checkpoints, accept,
discard, carbonize, retries, ignores, agent-target lease, and Svelte mount.

## Result

No open work queue outside `browser/live.md`. Every other tested document
reproduces from the skill alone, under the library-or-code rule.

## Attribution

This report covers a skill extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
