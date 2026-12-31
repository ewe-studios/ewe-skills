# Follow `ewe_platform` Rust workspace practices

Use `rust-ewe-platform` before changing any Rust crate, test suite, benchmark, or continuous integration (CI) entry in `ewe_platform`.
Provide the target crate, worktree path, target operating systems (OSes), and verification goal.

> Use `rust-ewe-platform` to migrate inline tests to `tests/`, inject the clock through `foundation_context`, and add a Criterion benchmark.

## Apply workspace standards

1. Add `tracing` logs and `#[tracing::instrument]` spans on key public functions and boundary loops.
2. Inject clocks, randomness, storage, and transport through `foundation_context` or Valtron `Ctx`.
3. Place all tests in the crate's `tests/` directory and keep operational limits on configuration structs.
4. Verify Mac Cargo storage symlinks and never pass `--target-dir` or set `CARGO_TARGET_DIR`.
5. Run Criterion benchmarks on release builds and verify crate tests in `foundation_ci` across Linux, macOS, and Windows.
6. Commit and push verified units with ASD-STE100 Simplified Technical English (STE) messages and zero artificial intelligence (AI) attribution.

See [Rust Clean Code](../SKILL.md) for general Rust coding standards and [Rust Valtron](../valtron/SKILL.md) for asynchronous streams.

See the [skill instructions](SKILL.md) and [workspace and testing](references/workspace-and-testing.md).
