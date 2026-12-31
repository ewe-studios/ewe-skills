# Configure a Rust package

Use [Rust Directory and Configuration](SKILL.md) when adding a package or diagnosing a build that differs across platforms.
A toolchain includes the compiler and supporting tools. A target identifies the platform that runs the result.

## What to provide

Supply the workspace root, package name, target platforms and any required compiler version.
For a build failure, include the failing step and the first diagnostic.

## Example request

> Organize the parser for native and browser builds. Keep parsing shared and isolate local file access. Show which targets you can check.

## What to expect

1. The agent checks the workspace manifest, toolchain settings and existing module layout.
2. It separates shared code from modules that need the native system or a browser.
3. It checks Cargo settings and the project's build storage rules.
4. It reports the resulting layout and verification for each available target.

A linker combines compiled files into the final program. Linker choices depend on the target and installed tools.
The guide cannot establish that a browser build works without a browser check.

See [Cargo settings](examples/cargo-config.md), [shared storage](examples/build-storage.md) and [module layout](../implementation/examples/cross-target-layout.md).
