# `ewe_platform` Rust workspace and testing standards

This guide details the workspace rules enforced across all Rust crates in `ewe_platform`.

## Telemetry with `tracing`

Every crate emits structured telemetry through `tracing`:

- Use `tracing::{info!, debug!, warn!, error!, instrument}` across libraries and services.
- Annotate key public functions, task loops, and I/O boundaries with `#[tracing::instrument]`.
- Never use `println!`, `eprintln!`, or `dbg!` in library or service code.
  Use standard output only for intentional command-line interface (CLI) output.

## Injected side effects via `foundation_context` and Valtron `Ctx`

Deterministic simulation testing (DST) requires zero hidden global side effects:

- Put wall clocks, monotonic clocks, timers, randomness, identifier generation, key generation, network transport, storage, and inference behind traits.
- Carry implementations in one typed context bundle via `foundation_context` and Valtron's `Ctx` (`ctx.get::<Env>()`).
- Construct real implementations only at the host entry point.
- Return a typed error when a required context entry is missing; never fall back silently to `SystemTime::now()` or `thread_rng()`.
- Build on `foundation_compact`'s time and entropy backends instead of adding a parallel abstraction.

## External `tests/` directory only

- Place every test in the crate's `tests/` directory and register it in `tests/**/mod.rs`.
- Never add `#[cfg(test)] mod tests` inside a `src/` file.
- Whenever you modify a source file that still contains inline tests, move those tests to `tests/` in the same change.
- Test through public application programming interfaces (APIs); expose the narrowest required seam instead of inlining private tests.

## Limits as configuration

- Place size caps, timeouts, buffer sizes, and batch sizes on configuration structs (for example `ClientConfig` or `FrameLimits`).
- Provide builder methods and documented defaults based on established server baselines (such as nginx or Go `net/http`).
- Never hard-code operational limits as `const` values inside logic paths.

## Criterion benchmarks

- Place microbenchmarks under `benches/` using Criterion (`cargo bench -p <crate>`).
- Run benchmarks in `--release` mode on an idle host and compare before-and-after medians on identical workloads.
- Pair microbenchmarks with end-to-end host measurements when validating user-visible latency or idle central processing unit (CPU) budgets.

## Mac Cargo storage rules

Protect local solid-state disk (SSD) space and prevent parallel Cargo lock contention on macOS:

- Edit and build inside `~/Dev/ewe_platform` or its worktrees; never edit or build in `/Volumes/MacMaster/Dev/ewe_platform`.
- Link `<worktree>/target` to `/Volumes/MacSSD/worktrees/<name>/target`.
- Set `CARGO_HOME` to `/Volumes/MacSSD/worktrees/<name>/cache`, with `registry` and `git` linked to `/Volumes/MacSSD/rust/cache/`.
- Never share one `CARGO_HOME` across parallel builds.
- Never set `CARGO_TARGET_DIR`, `CARGO_BUILD_TARGET_DIR`, or `--target-dir`.
- Run `scripts/build-storage.sh prune` after removing a worktree and keep the cache root below 80 gigabytes (GB).

## Multi-operating system (OS) testing with `foundation_ci`

- Every crate runs its real tests on Linux, macOS, and Windows in `foundation_ci` (`ci/packages.toml`).
  A `cargo check` or cross-compile does not replace running tests.
- Run Linux and Windows builds and tests on Dark Tower by default; run macOS and Apple device work on the Mac.
- Mark Linux-only features in `linux-only-features` in `ci/packages.toml`.
- If a crate cannot run tests on macOS or Windows, set `macos-tests = "none"` or `windows-tests = "none"` with a clear reason or open GitHub issue number.
- Remove the opt-out in the same change that fixes the underlying issue.

## Commit hygiene and zero artificial intelligence (AI) attribution

- Write commit messages, pull request titles, descriptions, code comments, and documentation in ASD-STE100 Simplified Technical English (STE).
- Include zero AI or Codex attribution (`Co-Authored-By: Codex`, `Codex-Session:`, or generated-by footers) in commits or pull requests.
- Record every discovered bug as a GitHub issue with a `severity: critical`, `severity: high`, `severity: medium`, or `severity: low` label.
- Commit and push each verified task immediately to its assigned branch.
