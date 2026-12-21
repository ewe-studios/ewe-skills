# Keep application controls in the protocol driver

[Issue 48](https://github.com/ewe-studios/ewe-skills/issues/48) covers the gap between named steps and the host driver.
The owner requests this explanation in every stack and caller locations in the Rust guide.

## Documentation

The diagram shows how each layer uses the next layer.

```mermaid
flowchart TD
    S[Scenario] --> L[Named steps and expected results]
    L --> P[Protocol with typed actions and observations]
    P --> D[Driver with host operations]
    D --> A[Application]
    H[Host registration] --> F[Fixture setup and cleanup]
    F --> D
```

Show how to request a carousel action and check the selected slide and indicator.
Keep selectors, focus, scrolling, key dispatch, waits, rendering details and measurement collection in drivers.
Use requirements for expectations. Do not copy a renderer formula into a step or driver.
Show equivalent examples for Rust, Python and TypeScript.
Require the worker and reviewer to trace a complete action and observation through all layers.

## Rust failure locations

Use `#[track_caller]` on synchronous assertion helpers, intermediate assertion wrappers and synchronous outcome steps.
Keep scenarios unannotated so a failure points at the step call.
Never apply this attribute to an asynchronous function on stable Rust.
Await observations before the synchronous assertion chain. Check the actual reported source line.

## Proposed automated checks

Check the bodies of reachable steps and helpers in Rust, Python and TypeScript.
Reject direct host operations such as selector lookup, focus, scrolling, keyboard injection and raw measurement in those steps.
Allow the same operations inside concrete drivers. Permit domain capabilities and typed observations.
Report the source file, line, scenario, step and suggested move.
Test one valid and one invalid example per stack, including delegated operations.
Keep a human review for domain meaning, expected values and calculations that reproduce production algorithms.
These changes require no visual assets.

The owner approves the automated checks on 21 December 2026.
Include regression tests for a read-only slide query in a When step and an expected value compared with itself.
