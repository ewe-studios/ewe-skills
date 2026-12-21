# Alias

An alias holds one stable test identity. A role names that identity inside a scenario.
The domain-specific language (DSL) maps each role to its identity.
A fixed literal belongs in a scenario only when the exact value is under test.

## The contract

| Type | Responsibility |
| --- | --- |
| `Alias` | Derive a name, email, correct test secret and incorrect test secret from one identity. |
| `AliasGenerator` | Supply random bytes and a local sequence when the cache needs a new identity. |
| `CachedAlias` | Request one identity per role and reuse it throughout the scenario. |

Use one cache per scenario. Clones share the role map.
Two independent scenarios need separate caches. Give each case separate writable resources.

## Rust without a context

The [executable Rust example](../examples/rust.md#share-the-ownership-steps) shares one generator across cases.
Each scenario creates its own cache.

### Migrate from 0.4.2 to 0.5.0

The old process-local counter can generate `owner-0` in two separate processes.
Update the test dependency to `ewe_specs = "0.5.0"`. Remove any Git source or local override.
Replace direct alias construction with `aliases.identity("owner")`.
Replace the empty cache constructor with `CachedAlias::with_generator(GENERATOR.clone())`.
Keep `aliases.alias("owner")` when the caller needs only the name.

## Choose a random source

Supply a random source by default.
Use an implementation of `rand_core::TryRng` from version 0.10.
For example, the platform can supply its own source without enabling `getrandom` in `ewe_specs`.
These examples use [`ewe_specs` 0.5.0](https://crates.io/crates/ewe_specs/0.5.0) and `foundation_compact` 0.2.7.

```toml
[dev-dependencies]
ewe_specs = "0.5.0"
foundation_compact = "=0.2.7"
```

```rust
use ewe_specs::{AliasGenerator, CachedAlias};
use foundation_compact::rng::SysRng;

static GENERATOR: AliasGenerator<SysRng> = AliasGenerator::with_rng(SysRng);

let aliases = CachedAlias::with_generator(GENERATOR.clone());
let owner = aliases.identity("owner");
let address = owner.email("example.test");
let secret = owner.secret();
assert_eq!(aliases.alias("owner"), owner.name());
assert_eq!(aliases.clone().email("owner", "example.test"), address);
assert_ne!(aliases.secret("second-owner"), secret);
```

Only the cache returns an `Alias`. Call `identity(role)` for that value or `alias(role)` for its name.
Direct construction and direct allocation through the generator are unavailable in both configurations.

For repeatable tests, supply a seeded random number generator.
A regular function can pass a runtime seed to the platform's `SmallRng`.

```rust
use ewe_specs::{AliasGenerator, CachedAlias};
use foundation_compact::rng::{SeedableRng, SmallRng};

fn scenario_aliases(seed: u64) -> CachedAlias<SmallRng> {
    let generator = AliasGenerator::with_rng(SmallRng::seed_from_u64(seed));
    CachedAlias::with_generator(generator)
}

let original = scenario_aliases(42);
let replay = scenario_aliases(42);
assert_eq!(original.identity("owner"), replay.identity("owner"));
```

Each generator owns its counter. Clones share the sequence.
Only a new role advances the generator in a cache.
The same algorithm, seed and allocation order repeat the same identities.
Isolate repeated runs that use the same seed.

To use system randomness through `getrandom`, replace the dependency entry with `ewe_specs = { version = "0.5.0", features = ["get_random_rng"] }`.
This feature adds a system random source. Keep the same cache constructor.
Each fresh identity uses 128 random bits and a local counter.
Independent random sources make collisions extremely unlikely across processes. They cannot guarantee uniqueness.
Keep source selection in test setup. Scenarios and drivers need no process identifiers.

## Cached alias

This example uses the optional `get_random_rng` feature.
Use `CachedAlias` when the DSL asks for the same role name more than once.
It returns the same value for the same name. Use one cache for each test case.
Clone the cache to use it in several places. Clones share the same map.
Do not share a cache between test cases.

```rust
use ewe_specs::{AliasGenerator, CachedAlias};

static GENERATOR: AliasGenerator = AliasGenerator::new();

let aliases = CachedAlias::with_generator(GENERATOR.clone());
let other = aliases.clone();
let owner = aliases.alias("owner");
let address = aliases.email("owner", "example.test");
let secret = aliases.secret("owner");

assert_eq!(owner, aliases.alias("owner"));
assert_eq!(owner, other.alias("owner"));
assert_eq!(address, other.email("owner", "example.test"));
assert_eq!(secret, other.secret("owner"));
assert_ne!(owner, aliases.alias("other"));
```

## Share the generator across cases

Only the generator is static. Clones advance the same sequence.
A `const` supplies a value at each use and cannot guarantee shared state.
Each case creates its own cache. Clone a cache only for steps that intentionally share its identities.

```rust
use ewe_specs::{AliasGenerator, CachedAlias};
use foundation_compact::rng::SysRng;

static GENERATOR: AliasGenerator<SysRng> = AliasGenerator::with_rng(SysRng);

let first = CachedAlias::with_generator(GENERATOR.clone());
let second = CachedAlias::with_generator(GENERATOR.clone());
assert_ne!(first.identity("owner"), second.identity("owner"));
```

## Alias with a context

`foundation_context` gives a second alias type for tests that own a `Ctx`.
The type is `ContextualAlias`. The test never constructs it. The `Ctx` holds the values.

```rust
use foundation_context::Ctx;

let ctx = Ctx::host();
let owner = ctx.alias("owner");
let second = ctx.alias("second-owner");
let fresh = ctx.unique("owner");

assert_eq!(owner.value(), ctx.alias("owner").value());
assert_ne!(owner.value(), second.value());
assert_ne!(owner.value(), fresh.value());
```

| Member | Result |
| --- | --- |
| `ctx.alias(key)` | The stable alias for the key. It creates the alias on the first call. |
| `ctx.unique(key)` | A new alias on every call. |
| `.value()` | The alias text, for example `owner-00-9f3a2c117d4e1b02`. |
| `.email(domain)` | An address, for example `owner-00-9f3a2c117d4e1b02@example.test`. |
| `.secret()` | The correct secret for this alias. |
| `.wrong_secret()` | An incorrect secret for this alias. |

The value has three parts: the key, a per-key counter, and a random number.
The context random number generator (RNG) supplies the random number.
The counter starts at 0 for each key.
`alias` and `unique` share the counter.

One `Ctx` is one run. A seeded `Ctx` repeats the values.
Use `Ctx::host()` for a live run. Use `Ctx::with_seed` for deterministic simulation testing (DST).

### Independent fixtures in one run

A fixture supplies data and resources for a test case.
Pass its context to the DSL. Use one fresh alias for each independent value.
Two fixtures that call `ctx.alias("name")` on the same context receive the same value.
Use `ctx.unique("name")` once in each fixture's DSL when the fixtures share a context.

For example, a greeting scenario asks for a nonempty name.
The DSL stores the alias and passes its text to the keyboard driver.
It checks the observed field and the greeting against that same text.

```rust
use foundation_context::Ctx;

async fn check_greetings(
    ctx: &Ctx,
    mut submit_and_read: impl AsyncFnMut(&str) -> String,
) {
    let first = ctx.unique("name");
    let second = ctx.unique("name");
    assert_ne!(first.value(), second.value());
    for name in [first, second] {
        let observed = submit_and_read(name.value()).await;
        assert_eq!(observed, format!("hello stranger, {}", name.value()));
    }
}
```

Keep the empty input literal when the case checks empty input.
Keep named control identifiers stable across cases.
Run the cases together and repeat them against the same application.
Check that each case observes its own data. A stale value from another fixture must fail the assertion.

### Which alias type

| Test shape | Type |
| --- | --- |
| The test has no `Ctx`. | `ewe_specs::CachedAlias` for all roles. |
| The test owns a `Ctx`. | `foundation_context::ContextualAlias`. |

Do not copy either type into the project.

## Python

Python has no `ewe_specs` crate. Define the alias once in the test support module.

```python
from itertools import count

_ALIASES = count(1)


class Alias:
    """A unique value for this run."""

    def __init__(self, name: str) -> None:
        self._value = f"{name}-{next(_ALIASES):04d}"

    def email(self, domain: str) -> str:
        return f"{self._value}@{domain}"

    def secret(self) -> str:
        return f"{self._value}-secret"

    def wrong_secret(self) -> str:
        return f"{self._value}-wrong"
```

The DSL creates one alias for each role:

```python
alias = Alias("owner")
address = alias.email("example.test")
secret = alias.secret()
```

## Rules

1. Choose the Rust alias type from the table above. Define it once in Python. Do not copy it into each feature.
2. Create the alias in the DSL. Do not let the scenario choose the concrete value.
3. Keep shared data isolated even when a repeated seed produces the same identity.
4. State the isolation entity in the feature `## Scope` section: a new tenant, a new account, or a new platform.
5. Use `ctx.alias` for a stable value and `ctx.unique` for a fresh value when the test owns a `Ctx`.
