---
id: task-05
status: completed
depends-on: [task-03]
checks: [scenario-parity]
---

# Check steps and drivers

The [approved plan](../../plans/driver-boundaries.md) covers the guide, checks and review.
Review the path from a named step to the driver and back to the observed value.
Check a valid action, a raw operation in a helper, a read-only action and a self-comparison.
Test each language. Verify Rust failure locations under a synchronous wrapper.
Run the generated cases and the complete checker suite.

## Verification on macOS

All 86 regression tests pass. The three Rust feature checks pass.
The [verification record](../../progress.md#driver-responsibilities-and-rust-failure-locations) gives the test details and limitations.
