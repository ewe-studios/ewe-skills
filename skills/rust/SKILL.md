---
name: rust
description: "Comprehensive Rust development practices covering implementation, testing, configuration, and async patterns"
approved: Yes
created: 2026-02-23
license: "MIT"
metadata:
  author: "Main Agent"
  version: "1.0"
  last_updated: "2026-02-23"
  tags: [rust, clean-code, best-practices, testing, async, configuration]
tools: []
files:
  - implementation/SKILL.md: "Clean implementation patterns with proper documentation and error handling"
  - testing/SKILL.md: "Testing excellence with real code validation and property-based testing"
  - tokio/SKILL.md: "Async/await and Tokio patterns for non-blocking I/O"
  - gpui/SKILL.md: "Pure GPUI desktop interface architecture, layout, state, and performance"
  - ewe-ui/SKILL.md: "Cross-platform Ewe UI with foundation_ui, foundation_ui_native, and foundation_theme"
  - ewe-platform/SKILL.md: "ewe_platform Rust workspace telemetry, context injection, tests, and CI practices"
  - directory-and-configuration/SKILL.md: "Project setup, toolchain installation, and configuration"
---

# Rust Clean Code

## Repeatable checks

If an example becomes a repeatable check, add it to the workbench `checks/` directory.
The check contract is in [section 7 of the coordinator guide](../../references/skills/letsbegin/Coordinator.md#7-the-check-contract) and [the check template](../../references/skills/letsbegin/templates/check.md).
Do not embed a one-off script in this skill.

## Mandatory telemetry with tracing

Every crate must use `tracing::{info!, error!, debug!, warn!, instrument}` for structured logs, traces, and metrics.
Add `#[tracing::instrument]` on key public functions, task loops, and boundary calls.
This instrumentation lets operators collect logs, traces, and metrics whenever telemetry is enabled.
Do not use `println!`, `eprintln!`, `dbg!`, or ad-hoc logging in library or service code.
Use `println!` or `eprintln!` only for intentional command-line interface (CLI) output.
See [Rust Clean Implementation](../rust-implementation/SKILL.md) for dependency and macro rules.

## Verify the commit before push

1. Create the candidate commit from the intended staged changes. This applies to partial staging and files shared with other workers.
2. Check out that commit in a clean source directory or export its tree. Include every submodule at its recorded commit. Respect the project's worktree and Cargo storage rules.
3. In that source, run the format check and `cargo check --all-targets` for the affected packages. Select the affected platforms and feature sets.
4. Run focused tests that exercise the changed behavior. Record the candidate commit hash, commands, platforms, feature sets, and results.
5. If source or submodule pins change, make a new candidate and repeat the checks.
6. Push the verified candidate. Confirm that the intended remote branch points to that commit.

## ⚡ Fast Check Workflow

**CRITICAL:** When doing Rust checks and you're not sure about something, use quick `cargo check` with `tee` to collect warnings rapidly. **5-6 minutes should be enough** for the initial pass. If after 5-6 minutes you see nothing, increase to 10 minutes on the next run. If it finishes with no issues — great. If you see issues early, collect enough in 5 minutes then go fix them. This increases iteration speed and reduces wasted wait time.

Also:

1. Implement Debug and Display for structs, so they can be printed in logs always.
2. Use derive_more for custom errors and its supplied capabilities
3. Preferrably unless specified not to, use foundation_errstack for ewe_platform projects.
4. Unless the user indicates, no clippy, cargo checks, build errors are pre-existing, fix it (some dead_code suppression is allowed, confirm with users) but everything else should be fixed and not suppresed.
5. Use the shared Cargo target and registry cache configured on this computer.
   Wait for normal Cargo locks.
   See [Build storage](../../references/skills/rust/directory-and-configuration/examples/build-storage.md) for the incompatible test exception.

---
## Overview

This skill consolidates comprehensive Rust development practices into a modular structure. Each sub-skill focuses on a specific aspect of Rust development, providing detailed guidance, examples, and best practices.

Whether you're setting up a new project, implementing features, writing tests, or working with async code, this skill provides the foundational knowledge and patterns needed for clean, idiomatic Rust development.

All sub-skills are approved and ready for use. Each can be read independently based on your current task.

## Which Sub-Skill Should I Read?

**Choose based on your current task:**

**Project Setup & Configuration:**
1. **Setting up new project** → [`directory-and-configuration/SKILL.md`](../rust-directory-and-configuration/SKILL.md)
2. **Installing Rust toolchain** → [`directory-and-configuration/SKILL.md`](../rust-directory-and-configuration/SKILL.md)

**Writing Code:**
3. **Implementing features** → [`implementation/SKILL.md`](../rust-implementation/SKILL.md)
4. **Documenting code** → [`implementation/SKILL.md`](../rust-implementation/SKILL.md)
5. **Error handling** → [`implementation/SKILL.md`](../rust-implementation/SKILL.md)

**Testing:**
6. **Writing/reviewing tests** → [`testing/SKILL.md`](../rust-testing/SKILL.md)
7. **Property-based testing** → [`testing/SKILL.md`](../rust-testing/SKILL.md)

**Async Programming:**
8. **Working with async/await** → [`tokio/SKILL.md`](../rust-tokio/SKILL.md)
9. **Using Tokio runtime** → [`tokio/SKILL.md`](../rust-tokio/SKILL.md)
10. **Non-blocking I/O** → [`tokio/SKILL.md`](../rust-tokio/SKILL.md)

**Desktop User Interface (GPUI) and Ewe UI:**
11. **Building or optimizing pure GPUI views** → [`gpui/SKILL.md`](../rust-gpui/SKILL.md)
12. **Building cross-platform Ewe UI (`foundation_ui` / `foundation_theme`)** → [`ewe-ui/SKILL.md`](../rust-ewe-ui/SKILL.md)
13. **Applying `ewe_platform` workspace rules (`tracing`, `tests/`, CI)** → [`ewe-platform/SKILL.md`](../rust-ewe-platform/SKILL.md)

## Sub-Skills Reference

### 1. Directory and Configuration
**Path**: [`directory-and-configuration/SKILL.md`](../rust-directory-and-configuration/SKILL.md)

Install Rust toolchain, configure projects, and set up proper directory structure. Covers:
- Complete Rust toolchain installation
- Step-by-step project setup
- Cargo.toml and .cargo/config.toml configuration

### 2. Clean Implementation
**Path**: [`implementation/SKILL.md`](../rust-implementation/SKILL.md)

Write clean, well-documented Rust code with proper error handling and no_std/std support. Covers:
- WHY/WHAT/HOW documentation patterns
- Error handling with derive_more
- Security best practices
- Iterator and trait implementation patterns
- no_std compatibility

### 3. Testing Excellence
**Path**: [`testing/SKILL.md`](../rust-testing/SKILL.md)

Write proper, clear tests that validate both valid and invalid inputs with explicit assertions. Covers:
- Unit tests, integration tests, benchmarks
- Validating both valid AND invalid inputs
- Feature-gated test modules
- Property-based testing with proptest
- Docker and testcontainers for integration testing

### 4. Async Code with Tokio
**Path**: [`tokio/SKILL.md`](../rust-tokio/SKILL.md)

Write robust async/await code using tokio with proper non-blocking patterns. Covers:
- Using tokio as async runtime
- Non-blocking I/O patterns
- Task spawning and coordination
- Avoiding blocking the event loop
- Async testing with proper isolation

### 5. Rust GPUI
**Path**: [`gpui/SKILL.md`](../rust-gpui/SKILL.md)

Build and optimize pure GPUI desktop interfaces in Rust. Covers:
- GPUI frame phases, offscreen unmounting, and `AnimationElement` traps
- Text shaping, local culling invalidation, and profiling loops
- Flexbox layout, single scroll ownership, virtualization, and stable `ElementId`
- Contexts, `RenderOnce` versus `Entity<T>`, re-entrancy safety, and concurrency

### 6. Rust Ewe UI
**Path**: [`ewe-ui/SKILL.md`](../rust-ewe-ui/SKILL.md)

Build cross-platform Ewe interfaces with `foundation_ui`, `foundation_ui_native`, and `foundation_theme`. Covers:
- `#![no_std]` headless components and theme boundaries
- Build-time `CompiledNativeTheme` (`phf::Map`, `KnownProp`, `CalcOp`, `ThemeEvalContext`)
- `NativePickerBackend` and named rendering targets
- Desktop, WebAssembly, iOS, and Android host rules plus `< 1.00%` / `SSIM >= 0.990` visual parity

### 7. Rust `ewe_platform` Workspace Practices
**Path**: [`ewe-platform/SKILL.md`](../rust-ewe-platform/SKILL.md)

Apply `ewe_platform` Rust workspace standards across crates. Covers:
- Mandatory `tracing` telemetry and injected side effects via `foundation_context` / Valtron `Ctx`
- External `tests/` layout, configuration-driven limits, and Criterion benchmarks
- Mac Cargo storage, `foundation_ci` multi-OS testing, and zero AI attribution

## How to Use This Skill

1. **Identify your task** - Use the table above to determine which sub-skill applies
2. **Read the specific sub-skill** - Each sub-skill is complete and standalone
3. **Follow cross-references** - Sub-skills reference each other when topics overlap
4. **Check examples** - Each sub-skill has its own `examples/` directory with detailed guides

**Important**: This parent skill provides navigation only. The actual implementation guidance, examples, and patterns are in the individual sub-skills.

## Related Skills

- [Deterministic Simulation Testing (Tokio/Rust)](../rust-tokio-dst/SKILL.md) - Distributed systems and Tokio patterns (builds on the async sub-skill)

---

**Usage Type**: EDUCATIONAL

This is a navigation skill. Load the specific sub-skills for actual implementation guidance.

## ⚡ Rust Check Reminder

When running Rust checks: use `cargo check 2>&1 | tee /tmp/cargo-check.log` with a **5-6 minute timeout** for quick scans. Only extend to 10 minutes if the first pass shows nothing. Fix issues as soon as they appear — don't wait for a full check to complete.
