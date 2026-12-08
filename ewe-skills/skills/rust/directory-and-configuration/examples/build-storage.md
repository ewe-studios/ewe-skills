# Cargo storage across worktrees

Use the configured shared target and registry cache in every local worktree.
Cargo locks the shared directories. Wait for the locks.
A clean source export and its test fixtures use the same configured storage.

The target holds compiled artifacts, including dependencies and build script output.
The active Cargo home holds the registry cache, configuration, credentials, and installed tools.
Keep the active Cargo home for routine builds. Cargo normally uses `~/.cargo`.

## Verify the configured target

Run this command in a worktree. Read the `target_directory` field.

```sh
cargo metadata --locked --no-deps --format-version 1
```

Compare it in each relevant worktree or source export.
Do not set `CARGO_TARGET_DIR`, `CARGO_BUILD_TARGET_DIR`, or `--target-dir` to bypass a lock.
Do not change `CARGO_HOME` for routine builds.
If a required build has a storage exception that the project rules do not resolve, ask the owner.

## ewe_platform on macOS

On the project Mac, add the target to the existing build settings in `~/.cargo/config.toml`.
Keep the other settings.

```toml
[build]
target-dir = "/Volumes/Outside/cargo-target"
```

Shells, editors, agents, and local build containers use the same target.
Use the existing project entry point for a local Linux container. It mounts the host target.
Hosted continuous integration (CI) runners use their own configured target and cache.

## Maintain shared storage

Cargo reuses artifacts when their build inputs match.
Avoid `cargo clean` during routine work. It removes artifacts from the shared target.
Coordinate a shared cache or target cleanup with the owner.
