---
name: rust-ewe-platform
description: Follow ewe_platform Rust workspace engineering rules. Covers tracing telemetry, injected side effects, tests directory layout, config-driven limits, Criterion benchmarks, Mac Cargo storage, multi-OS CI, and zero AI attribution.
metadata:
  law: Always interact in ASD-STE-100 Simplified Technical English (STE)
---

# Rust `ewe_platform` workspace practices

Use this skill for every Rust crate, build, benchmark, test, and commit inside `ewe_platform`.
Pair this skill with [Rust Clean Code](../rust/SKILL.md) for general Rust patterns and [Rust Valtron](../rust-valtron/SKILL.md) for asynchronous stream boundaries.

## Mandatory engineering laws

1. **Instrument every crate with `tracing`.**
   Use `tracing::{info!, debug!, warn!, error!, instrument}` for structured logs, traces, and metrics.
   Add `#[tracing::instrument]` on key public functions, task loops, and boundary calls.
   Never use `println!`, `eprintln!`, or `dbg!` in library or service code; reserve standard output for intentional command-line interface (CLI) output.
2. **Inject all side effects through context.**
   Place clocks, timers, randomness, identifier generation, key generation, network transport, storage, and model inference behind traits.
   Read them from one typed context bundle in `foundation_context` or Valtron `Ctx` (`ctx.get::<Env>()`).
   Never call `SystemTime::now()`, `thread_rng()`, or `getrandom` in core logic; return a typed error when the bundle is missing.
3. **Put every test in `tests/`, never inline.**
   Register all tests under the crate's `tests/` directory (`tests/**/mod.rs`).
   Never add `#[cfg(test)] mod tests` to a source file; move inline tests into `tests/` whenever you touch a file that has them.
4. **Make every limit configurable.**
   Define size caps, timeouts, buffer sizes, and batch sizes as fields on configuration structs with builders and documented defaults.
   Never hard-code operational limits as `const` values in code paths.
5. **Stream I/O bodies and use generated types.**
   Consume HyperText Transfer Protocol (HTTP), remote procedure call (RPC), and container bodies as streams; never buffer whole bodies in memory.
   Use generated request and response types; fix the generator if a type is missing or wrong.
6. **Keep one latest stable version per dependency.**
   Declare shared dependencies once in root `Cargo.toml` `[workspace.dependencies]` and reference them with `{ workspace = true }`.

## Benchmarking, Mac Cargo storage, and CI

- **Benchmark hot paths with Criterion.**
  Add Criterion benchmarks for performance-critical code paths and compare release-build medians before and after changes.
- **Follow Mac Cargo storage rules.**
  Work in `~/Dev/ewe_platform` (never edit or build in `/Volumes/MacMaster/Dev/ewe_platform`).
  Link `<worktree>/target` to `/Volumes/MacSSD/worktrees/<name>/target` and set `CARGO_HOME` to `/Volumes/MacSSD/worktrees/<name>/cache`.
  Never set `CARGO_TARGET_DIR`, `CARGO_BUILD_TARGET_DIR`, or `--target-dir`.
- **Test every crate across Linux, macOS, and Windows.**
  Register crates in `ci/packages.toml` for `foundation_ci`.
  Use Dark Tower for Linux and Windows builds and tests; use the Mac for macOS and Apple device work.
  Document an explicit reason or open GitHub issue for any operating system (OS) test opt-out.
- **Zero artificial intelligence (AI) attribution in commits and pull requests.**
  Never include `Co-Authored-By: Codex`, `Codex-Session:`, or generated-by footers in commits, pull request titles, or descriptions.
  Write all documentation, comments, commit messages, and pull requests in ASD-STE100 Simplified Technical English (STE).

## Reference guide

- [Workspace and testing](../../references/skills/rust/ewe-platform/references/workspace-and-testing.md): Detailed rules for `tracing`, `foundation_context`, `tests/` migration, configuration limits, Criterion, Mac Cargo storage, `foundation_ci`, and Git hygiene.
