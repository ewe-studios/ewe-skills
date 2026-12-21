---
id: task-06
status: completed
depends-on: [task-03]
---

# Keep one identity per role in a scenario

Follow the [approved alias plan](../../plans/acceptance-structure.md#prevent-alias-collisions-across-test-processes).

| Owner | Work | Verification |
| --- | --- | --- |
| Framework worker | Implement AliasGenerator in [ewe_specs](https://github.com/ewe-studios/ewe_specs/pull/12). | Verify concurrent calls, child processes, repeated roles, clones and seeded replay. |
| Guide worker | Share one CachedAlias across the ownership and mailbox steps. | Run six Valtron cases and the scenario checker tests. |
| Coordinator | Compare the documented calls with the framework and released dependency. | Record test results and check both remote changes. |

Keep the scenario independent of the process and random source.
Use different credentials for the two roles. Preserve one identity for each role.

[`ewe_specs` 0.5.0](https://crates.io/crates/ewe_specs/0.5.0) requires `CachedAlias::with_generator` in both configurations.
The [alias guide](../../../../ewe-skills/skills/letsbegin/story/spec-by-example/capabilities/alias.md) covers the default platform source and seeded replay.
The guide also tests static sharing and the optional system source.
See the [verification results](../../progress.md#alias-generation-on-21-december-2026).
