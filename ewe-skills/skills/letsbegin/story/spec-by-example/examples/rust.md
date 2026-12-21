# Rust example

Use this shape for the executable specification in Rust.

There are two modes:

1. A plain protocol driver. The specification owns the DSL, which holds the protocol driver.
2. A fixture. The fixture owns the protocol driver and adds setup and shutdown.

## Dependency

Add `ewe_specs` to `Cargo.toml`.

```toml
[dependencies]
ewe_specs = "0.5.0"
```

`Alias` needs `ewe_specs` 0.5.0 or later.

## The interface

```rust
pub trait OwnerService {
    fn establish_owner(
        &mut self,
        address: OwnerAddress,
        secret: SetupSecret,
    ) -> Result<OwnershipEstablished, OwnerError>;

    fn verify_address(
        &mut self,
        token: SetupToken,
    ) -> Result<AddressVerified, OwnerError>;

    fn read_owner(&self) -> OwnerView;
}

pub trait OwnerProtocol: OwnerService {
    fn is_signed_in(&self, actor: Actor) -> bool;
    fn sent_mail(&self) -> Vec<SetupMail>;
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Actor {
    Lee,
    Jo,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SetupMail {
    pub recipient: String,
}
```

## A concrete protocol driver

This driver forwards operations to the application service.
Include a driver implementation for each host in the executable sources.
The example uses the application's `OwnerApplication` type.

```rust
pub struct EntityOwnerProtocolDriver {
    application: OwnerApplication,
}

impl EntityOwnerProtocolDriver {
    pub fn new() -> Self {
        Self { application: OwnerApplication::new() }
    }
}

impl OwnerService for EntityOwnerProtocolDriver {
    fn establish_owner(
        &mut self,
        address: OwnerAddress,
        secret: SetupSecret,
    ) -> Result<OwnershipEstablished, OwnerError> {
        self.application.establish_owner(address, secret)
    }

    fn verify_address(
        &mut self,
        token: SetupToken,
    ) -> Result<AddressVerified, OwnerError> {
        self.application.verify_address(token)
    }

    fn read_owner(&self) -> OwnerView {
        self.application.read_owner()
    }
}

impl OwnerProtocol for EntityOwnerProtocolDriver {
    fn is_signed_in(&self, actor: Actor) -> bool {
        self.application.is_signed_in(actor)
    }

    fn sent_mail(&self) -> Vec<SetupMail> {
        self.application.sent_mail()
    }
}
```

## Test values

Use the standard [Alias capability](../capabilities/alias.md) for test values.
Two alias types are available: `ewe_specs::Alias` and `foundation_context::ContextualAlias`.
Do not copy either type into the project.

## Choose the alias source

A spec can use either alias type, in either mode.

| Spec shape | Alias source | Call |
| --- | --- | --- |
| Plain protocol driver | `ewe_specs::Alias` | `OwnershipDsl::new(driver)` |
| Plain protocol driver | `foundation_context::ContextualAlias` | `OwnershipDsl::with_ctx(driver, &ctx)` |
| Fixture | `ewe_specs::Alias` | `OwnershipDsl::new(fixture.protocol_driver())` |
| Fixture | `foundation_context::ContextualAlias` | `OwnershipDsl::with_ctx(fixture.protocol_driver(), &ctx)` |

A plain specification that uses a context creates the DSL in its constructor.
Pass the context to `OwnershipDsl::with_ctx` there.

Use `Ctx::with_seed` instead of `Ctx::host` to replay a run.
The fixture section shows the `FixtureCtx` trait.

## Mode 1: A plain protocol driver

### The specification

Write each scenario as a normal method. Annotate it with `#[scenario]`.
Annotate the impl with `#[specification]`.
The struct holds any `D`. The impl adds the bound it needs.

```rust
use ewe_specs::{Alias, scenario, specification};

/// Shared steps. Each function does one thing.
pub struct OwnershipDsl<D> {
    protocol_driver: D,
    first_owner: String,
    second_owner: String,
    secret: String,
    result: Option<Result<OwnershipEstablished, OwnerError>>,
}

impl<D: OwnerProtocol> OwnershipDsl<D> {
    pub fn new(protocol_driver: D) -> Self {
        let alias = Alias::new("owner");
        Self {
            protocol_driver,
            first_owner: alias.email("example.test"),
            second_owner: alias.email("second.example.test"),
            secret: alias.secret(),
            result: None,
        }
    }

    fn given_i_established_ownership(&mut self) {
        self.protocol_driver
            .establish_owner(
                OwnerAddress::new(&self.first_owner),
                SetupSecret::new(&self.secret),
            )
            .expect("the first owner is established");
    }

    fn when_another_person_claims_ownership(&mut self) {
        self.result = Some(self.protocol_driver.establish_owner(
            OwnerAddress::new(&self.second_owner),
            SetupSecret::new(&self.secret),
        ));
    }

    fn then_the_platform_keeps_the_first_owner(&mut self) {
        assert_eq!(self.result, Some(Err(OwnerError::OwnerExists)));
        assert_eq!(self.protocol_driver.read_owner().email, self.first_owner);
    }
}

pub struct OwnershipSpec<D> {
    dsl: OwnershipDsl<D>,
}

#[specification(tests = ownership_spec_tests)]
impl<D> OwnershipSpec<D>
where
    D: OwnerProtocol,
{
    pub fn new(protocol_driver: D) -> Self {
        Self { dsl: OwnershipDsl::new(protocol_driver) }
    }

    #[scenario]
    pub fn establish_owner_rejects_second_owner(&mut self) {
        self.dsl.given_i_established_ownership();
        self.dsl.when_another_person_claims_ownership();
        self.dsl.then_the_platform_keeps_the_first_owner();
    }
}
```

Add each remaining scenario with its own agreed steps.

### What the macro generates

`ewe_specs` generates this code.

```rust
impl<D> OwnershipSpec<D>
where
    D: OwnerProtocol,
{
    pub fn run(&mut self) {
        self.establish_owner_rejects_second_owner();
    }
}

macro_rules! ownership_spec_tests {
    ($module:ident, $protocol_driver:ty, $make:expr) => {
        mod $module {
            use super::*;

            #[test]
            fn establish_owner_rejects_second_owner() {
                let mut spec = OwnershipSpec::<$protocol_driver>::new($make);
                spec.establish_owner_rejects_second_owner();
            }
        }
    };
}
```

### Use it

```rust
ownership_spec_tests!(entity, EntityOwnerProtocolDriver, EntityOwnerProtocolDriver::new());
ownership_spec_tests!(http, HttpOwnerProtocolDriver, HttpOwnerProtocolDriver::new(BASE_URL));
ownership_spec_tests!(rpc, RpcOwnerProtocolDriver, RpcOwnerProtocolDriver::new(CHANNEL));
ownership_spec_tests!(page, PageOwnerProtocolDriver, PageOwnerProtocolDriver::new(PAGE));
```

`cargo test` runs four cases for the single scenario.
Each case creates a fresh protocol driver.

## Mode 2: A fixture

A fixture owns the protocol driver. It adds `setup` and `shutdown`.
The `Fixture` trait has no bound. It does not know `OwnerService`.
The spec adds the bound it needs.

### The fixture trait

`ewe_specs` provides `Fixture`. This is its definition:

```rust
pub trait Fixture {
    type ProtocolDriver;

    fn setup() -> Self;
    fn protocol_driver(&mut self) -> &mut Self::ProtocolDriver;
    fn shutdown(self);
}
```

### An example fixture

```rust
use ewe_specs::Fixture;
use foundation_context::Ctx;

pub struct HttpFixture {
    ctx: Ctx,
    protocol_driver: HttpOwnerProtocolDriver,
}

impl Fixture for HttpFixture {
    type ProtocolDriver = HttpOwnerProtocolDriver;

    fn setup() -> Self {
        let ctx = Ctx::host();
        let protocol_driver = HttpOwnerProtocolDriver::new(BASE_URL);
        Self { ctx, protocol_driver }
    }

    fn protocol_driver(&mut self) -> &mut Self::ProtocolDriver {
        &mut self.protocol_driver
    }

    fn shutdown(self) {
        self.ctx.shutdown();
    }
}
```

`shutdown` releases real external resources only: a server, a connection, a
process. It never resets shared data. Tests isolate by alias, not by teardown.

The spec reads the context through a trait. Add the trait next to the fixture.

```rust
/// Gives the spec access to the fixture context.
pub trait FixtureCtx {
    fn ctx(&self) -> &Ctx;
}

impl FixtureCtx for HttpFixture {
    fn ctx(&self) -> &Ctx {
        &self.ctx
    }
}
```

Mode 2 builds the DSL with the fixture context.

```rust
impl<D: OwnerProtocol> OwnershipDsl<D> {
    pub fn with_ctx(protocol_driver: D, ctx: &Ctx) -> Self {
        let owner = ctx.alias("owner");
        let second = ctx.alias("second-owner");
        Self {
            protocol_driver,
            first_owner: owner.email("example.test"),
            second_owner: second.email("example.test"),
            secret: owner.secret(),
            result: None,
        }
    }
}
```

To use `ewe_specs::Alias` in the fixture, call `OwnershipDsl::new` instead.

### Borrow the driver

Implement the protocol traits for a mutable reference to a driver.
The implementation forwards each operation to the original driver.

```rust
impl<D: OwnerService> OwnerService for &mut D {
    fn establish_owner(
        &mut self,
        address: OwnerAddress,
        secret: SetupSecret,
    ) -> Result<OwnershipEstablished, OwnerError> {
        (**self).establish_owner(address, secret)
    }

    fn verify_address(
        &mut self,
        token: SetupToken,
    ) -> Result<AddressVerified, OwnerError> {
        (**self).verify_address(token)
    }

    fn read_owner(&self) -> OwnerView {
        (**self).read_owner()
    }
}

impl<D: OwnerProtocol> OwnerProtocol for &mut D {
    fn is_signed_in(&self, actor: Actor) -> bool {
        (**self).is_signed_in(actor)
    }

    fn sent_mail(&self) -> Vec<SetupMail> {
        (**self).sent_mail()
    }
}
```

### The specification

The specification borrows the fixture's protocol driver in its constructor.
The mutable reference uses the forwarding implementations above.

```rust
use ewe_specs::{specification, scenario, Fixture};

pub struct OwnershipSpec<'a, F: Fixture + FixtureCtx> {
    dsl: OwnershipDsl<&'a mut F::ProtocolDriver>,
}

#[specification(tests = fixture_ownership_spec_tests, fixture)]
impl<'a, F> OwnershipSpec<'a, F>
where
    F: Fixture + FixtureCtx,
    F::ProtocolDriver: OwnerProtocol,
{
    pub fn new(fixture: &'a mut F) -> Self {
        let ctx = fixture.ctx().clone();
        Self { dsl: OwnershipDsl::with_ctx(fixture.protocol_driver(), &ctx) }
    }

    #[scenario]
    pub fn establish_owner_rejects_second_owner(&mut self) {
        self.dsl.given_i_established_ownership();
        self.dsl.when_another_person_claims_ownership();
        self.dsl.then_the_platform_keeps_the_first_owner();
    }
}
```

Add each remaining scenario with its own agreed steps.

### What the macro generates

`ewe_specs` generates this code.

```rust
impl<'a, F> OwnershipSpec<'a, F>
where
    F: Fixture + FixtureCtx,
    F::ProtocolDriver: OwnerProtocol,
{
    pub fn run(&mut self) {
        self.establish_owner_rejects_second_owner();
    }
}

macro_rules! fixture_ownership_spec_tests {
    ($module:ident, $fixture:ty) => {
        mod $module {
            use super::*;
            use std::panic::{catch_unwind, resume_unwind, AssertUnwindSafe};

            #[test]
            fn establish_owner_rejects_second_owner() {
                let mut fixture = <$fixture as Fixture>::setup();

                let outcome = {
                    let mut spec = OwnershipSpec::new(&mut fixture);
                    catch_unwind(AssertUnwindSafe(|| {
                        spec.establish_owner_rejects_second_owner();
                    }))
                };

                fixture.shutdown();

                if let Err(payload) = outcome {
                    resume_unwind(payload);
                }
            }
        }
    };
}
```

### Use it

```rust
fixture_ownership_spec_tests!(entity, EntityFixture);
fixture_ownership_spec_tests!(http, HttpFixture);
fixture_ownership_spec_tests!(rpc, RpcFixture);
fixture_ownership_spec_tests!(page, PageFixture);
```

`cargo test` runs four cases for the single scenario.
Each case calls `setup` before the scenario and `shutdown` after it.
`shutdown` also runs when the scenario fails.

## Notes

- `ewe_specs` provides `#[specification]`, `#[scenario]`, `Fixture`, `Alias`, and the generated test macro.
- The [Alias capability](../capabilities/alias.md) gives test values that are unique in the run.
- The `Fixture` trait has no bound. Any type can implement it.
- The spec adds `F::ProtocolDriver: OwnerProtocol`. The fixture stays reusable.
- Mode 1 owns the protocol driver. Mode 2 borrows the fixture's protocol driver.
- `catch_unwind` runs `shutdown` on failure. `resume_unwind` keeps the failure visible.
- The scenario methods are normal Rust. The editor type-checks them.
