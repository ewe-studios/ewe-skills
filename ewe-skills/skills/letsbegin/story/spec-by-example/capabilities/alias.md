# Alias

An `Alias` gives a test value that is unique in the run.
Every specification uses it.

## Why it is standard

Each test creates its own data. The test does not share writable data with another test.
The `Alias` makes each value unique. Two tests never collide.
The same test passes twice against the same system. Tests pass in parallel.
No test cleans up after itself.

The scenario names the role of a value. The domain-specific language (DSL) maps the role to an alias.
A fixed literal is correct only when the literal is the behaviour: a boundary, a format rule, or the exact case.

## The contract

| Member | Result | Example |
| --- | --- | --- |
| `new(name)` | A name with a unique suffix. | `owner-0` |
| `email(domain)` | An email address from the unique name. | `owner-0@example.test` |
| `secret()` | The correct secret for the alias. | `owner-0-secret` |
| `wrong_secret()` | An incorrect secret for the alias. | `owner-0-wrong` |

One call to `new` gives one value. A second call gives a different value.
The suffix is unique inside the process. For separate worker processes, add the process identifier to the role name.

## Rust without a context

`ewe_specs` provides `Alias`. Import it with `use ewe_specs::Alias;`.
Do not copy the type into the project.

```rust
use ewe_specs::Alias;

let alias = Alias::new("owner");
let address = alias.email("example.test");
let secret = alias.secret();
let wrong_secret = alias.wrong_secret();
```

## Cached alias

Use `CachedAlias` when the DSL asks for the same role name more than once.
It returns the same value for the same name. Use one cache for each test case.
Clone the cache to use it in several places. Clones share the same map.
Do not share a cache between test cases.

```rust
use ewe_specs::CachedAlias;

let aliases = CachedAlias::new();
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
| The test has no `Ctx`. | `ewe_specs::Alias`. |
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
3. Do not clean up after a test. The next run uses a fresh alias.
4. State the isolation entity in the feature `## Scope` section: a new tenant, a new account, or a new platform.
5. Use `ctx.alias` for a stable value and `ctx.unique` for a fresh value when the test owns a `Ctx`.
