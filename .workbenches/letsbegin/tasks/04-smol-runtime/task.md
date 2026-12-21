---
id: task-04
status: completed
depends-on: [task-03]
checks: [scenario-parity]
---

# Run generated Rust tests with smol

The [approved plan](../../plans/acceptance-structure.md#add-smol-support) covers both repositories.
The macro worker checks generated cases with the smol test runner.
The checker worker verifies the same marker in Lets Begin.
The guide worker records the test dependencies and supported syntax.
The reviewer checks both changes before delivery.

| Case | Expected result |
| --- | --- |
| Plain driver, synchronous fixture and asynchronous fixture | Each generated smol test runs. |
| Asynchronous fixture | Setup, preparation, the scenario and shutdown run in order. |
| Missing or duplicate runtime marker | The check fails. |
| Runtime marker on a synchronous scenario | The check fails. |
| Existing Valtron examples | The examples still pass. |

Keep the smol dependency in the test package. Publish no release.

## Verification

The [implementation](https://github.com/ewe-studios/ewe_specs/pull/12) uses smol-potat 1.1.2 and smol 2.0.2 as development dependencies.
All generated cases pass on macOS. The [progress record](../../progress.md#smol-support) gives the test counts.
