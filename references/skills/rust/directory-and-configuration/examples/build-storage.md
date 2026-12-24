# Cargo storage across worktrees

Configure one shared build target for each computer in its user Cargo configuration.
The same computer can run multiple operating systems or projects. Check the effective target in the build environment.

Use the shared Cargo target and registry cache configured on this computer.
Wait for ordinary Cargo locks. Keep the active Cargo home for routine work.
If a test demonstrates that it cannot share the target, use a temporary target inside the assigned worktree for that test.
Remove the temporary target after the test. This exception needs no extra approval.

## Read the effective target

```sh
cargo metadata --locked --no-deps --format-version 1
```

Read the `target_directory` field. Use it for output paths in scripts.
The active Cargo home holds the cache, credentials, and installed tools.
Keep the other entries when you configure a shared target.

```toml
[build]
target-dir = "<shared absolute path on this computer>"
```

Use the configured storage for source exports and compatible test fixtures.
Hosted runners and other computers use their own configuration.
Avoid `cargo clean` for routine work because it removes artifacts from the shared target.
