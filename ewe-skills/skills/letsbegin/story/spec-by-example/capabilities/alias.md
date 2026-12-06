# Alias

An `Alias` gives a test value that is unique in the run.
Every specification uses it.

## Why it is standard

Each test creates its own data. The test does not share writable data with another test.
The `Alias` makes each value unique. Two tests never collide.
The same test passes twice against the same system. Tests pass in parallel.
No test cleans up after itself.

The scenario names the role of a value. The DSL maps the role to an alias.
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

## Rust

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

1. Use the provided `Alias` in Rust. Define it once in Python. Do not copy it into each feature.
2. Create the alias in the DSL. Do not let the scenario choose the concrete value.
3. Do not clean up after a test. The next run uses a fresh alias.
4. State the isolation entity in the feature `## Scope` section: a new tenant, a new account, or a new platform.
