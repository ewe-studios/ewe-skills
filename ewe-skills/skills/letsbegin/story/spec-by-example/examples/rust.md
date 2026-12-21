# Rust examples

Write scenarios as methods on a specification. A protocol driver operates the application.
A domain-specific language (DSL) defines named steps and checks the expected results.
One specification can share steps across several scenarios.

The examples use an in-memory ownership service. Each case gets a new service and fresh aliases.
The [shared implementation](rust/tests/common/mod.rs) contains the service, driver, steps and fixtures.
Use the same structure with a real application and its protocol driver.

## Run the examples

Use Rust 1.98 or later. The [example package](rust/Cargo.toml) uses these published dependencies.

```toml
[dev-dependencies]
ewe_specs = "=0.4.2"
foundation_core = "=0.0.28"
```

Recommend Valtron by default. Use Tokio only when the owner explicitly requests it.
If the project has no confirmed runtime, ask once and record the owner's choice.
Follow [runtime selection](../../../Coordinator.md#choose-the-asynchronous-runtime) before you generate asynchronous tests.
The owner selects Valtron for these examples.
Give the Valtron test attribute the path that the specification macro recognizes.

```rust
mod valtron {
    pub use foundation_core::valtron::valtron_test as test;
}
```

From the repository root, run the six generated tests.

```sh
cargo test --locked --manifest-path ewe-skills/skills/letsbegin/story/spec-by-example/examples/rust/Cargo.toml
```

The package runs two independent cases for each of the three specification modes.
The cases reject a second owner and verify that only the first owner receives setup mail.

Check the same executable sources against their agreed examples.

```sh
check=ewe-skills/skills/letsbegin/templates/checks/scenario-parity/check.py
examples=ewe-skills/skills/letsbegin/story/spec-by-example/examples/rust
python3 "$check" "$examples/plain.md"
python3 "$check" "$examples/fixture.md"
python3 "$check" "$examples/async_fixture.md"
```

Each check reports zero problems.

## Share the ownership steps

The shared `OwnershipDsl<D>` holds a protocol driver and test values.
Its constructor creates the owner aliases. Its methods call the driver and assert the outcomes.
See [the shared protocol, concrete driver and steps](rust/tests/common/mod.rs).

```rust
pub struct OwnershipDsl<D> {
    protocol_driver: D,
    first_owner: String,
    second_owner: String,
    secret: String,
    result: Option<Result<(), OwnerError>>,
}
```

The DSL performs the operation and checks the returned error and observed owner.

```rust
impl<D: OwnerProtocol> OwnershipDsl<D> {
    pub fn when_another_person_claims_ownership(&mut self) {
        self.result = Some(
            self.protocol_driver
                .establish_owner(&self.second_owner, &self.secret),
        );
    }

    pub fn then_the_platform_keeps_the_first_owner(&self) {
        assert_eq!(self.result, Some(Err(OwnerError::OwnerExists)));
        assert_eq!(
            self.protocol_driver.read_owner(),
            Some(self.first_owner.clone())
        );
    }
}
```

Use the standard [Alias capability](../capabilities/alias.md) for test values.
Use `ewe_specs::Alias` without a context, as these examples do.
When the fixture has a context, use `foundation_context::ContextualAlias` and supply that context to the DSL constructor.

## Add a local mailbox DSL

The email scenario needs the ownership steps and a mailbox observation.
The mailbox DSL borrows the existing ownership DSL and keeps the mailbox result in its own field.

```rust
pub struct MailboxDsl<'a, D> {
    ownership: &'a mut OwnershipDsl<D>,
    recipients: Option<Vec<String>>,
}

impl<'a, D: OwnerProtocol> MailboxDsl<'a, D> {
    pub fn new(ownership: &'a mut OwnershipDsl<D>) -> Self {
        Self {
            ownership,
            recipients: None,
        }
    }

    pub fn given_i_established_ownership(&mut self) {
        self.ownership.given_i_established_ownership();
    }

    pub fn when_another_person_claims_ownership(&mut self) {
        self.ownership.when_another_person_claims_ownership();
    }

    pub async fn when_i_read_the_setup_mail(&mut self) {
        self.recipients = Some(self.ownership.setup_mail().await);
    }

    pub fn then_only_the_first_owner_receives_setup_mail(&self) {
        assert_eq!(
            self.recipients,
            Some(vec![self.ownership.first_owner.clone()])
        );
    }
}
```

Create a local binding before the first named step. The constructor only stores the borrow and initializes local state.
It creates no driver and performs no application operation.
The mailbox state exists for that scenario.

The local type and its step definitions can also live inside a scenario.
Keep setup, driver operations and assertions in fixture or step definitions.
Use the scoped DSL binding for the named steps. The scenario body calls only these steps after the binding.

## Mode 1. Own the protocol driver

Use plain mode when the driver needs no fixture lifecycle.
The specification owns the shared DSL and the DSL owns the driver.

```rust
use ewe_specs::{scenario, specification};

struct OwnershipSpec<D> {
    ownership: OwnershipDsl<D>,
}

#[specification(tests = plain_cases)]
impl<D: OwnerProtocol> OwnershipSpec<D> {
    fn new(driver: D) -> Self {
        Self {
            ownership: OwnershipDsl::new(driver),
        }
    }

    #[scenario]
    fn establish_owner_rejects_second_owner(&mut self) {
        self.ownership.given_i_established_ownership();
        self.ownership.when_another_person_claims_ownership();
        self.ownership.then_the_platform_keeps_the_first_owner();
    }

    #[scenario]
    #[valtron::test]
    async fn setup_mail_reaches_only_the_first_owner(&mut self) {
        let mut mailbox = MailboxDsl::new(&mut self.ownership);
        mailbox.given_i_established_ownership();
        mailbox.when_another_person_claims_ownership();
        mailbox.when_i_read_the_setup_mail().await;
        mailbox.then_only_the_first_owner_receives_setup_mail();
    }
}

plain_cases!(memory, MemoryOwnerDriver, MemoryOwnerDriver::new());
```

The generated macro creates two tests in the `memory` module.
Each test calls the constructor with a new driver.
This also permits registration against another driver that implements the same protocol.

A plain specification has at most one type parameter for the driver.
For a concrete specification with no type parameter, registration takes two arguments, the test module and driver expression.

Read the [plain source](rust/tests/plain.rs), [registration](rust/tests/plain_host.rs) and [feature](rust/plain.md).

## Mode 2. Borrow from a synchronous fixture

Use a fixture when the test needs setup, preparation and shutdown.
The fixture owns the driver. The specification borrows it.

The `ewe_specs::Fixture` trait has these lifecycle methods.

```rust
pub trait Fixture {
    type ProtocolDriver;

    fn setup() -> Self;
    fn prepare(&mut self) -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
        Ok(())
    }
    fn protocol_driver(&mut self) -> &mut Self::ProtocolDriver;
    fn shutdown(self);
}
```

The example implements `OwnerProtocol` for `&mut D` by forwarding operations to the driver.
This lets the same ownership DSL accept an owned driver or a borrowed driver.

```rust
struct OwnershipSpec<'a, F: Fixture> {
    ownership: OwnershipDsl<&'a mut F::ProtocolDriver>,
}

#[specification(tests = fixture_cases, fixture)]
impl<'a, F> OwnershipSpec<'a, F>
where
    F: Fixture,
    F::ProtocolDriver: OwnerProtocol,
{
    fn new(fixture: &'a mut F) -> Self {
        Self {
            ownership: OwnershipDsl::new(fixture.protocol_driver()),
        }
    }

    #[scenario]
    fn establish_owner_rejects_second_owner(&mut self) {
        self.ownership.given_i_established_ownership();
        self.ownership.when_another_person_claims_ownership();
        self.ownership.then_the_platform_keeps_the_first_owner();
    }

    #[scenario]
    #[valtron::test]
    async fn setup_mail_reaches_only_the_first_owner(&mut self) {
        let mut mailbox = MailboxDsl::new(&mut self.ownership);
        mailbox.given_i_established_ownership();
        mailbox.when_another_person_claims_ownership();
        mailbox.when_i_read_the_setup_mail().await;
        mailbox.then_only_the_first_owner_receives_setup_mail();
    }
}

fixture_cases!(memory, OwnerFixture);
```

Synchronous fixture mode permits both synchronous and asynchronous scenarios.
The generated test creates and prepares the fixture before each case.
It calls shutdown when the case completes or panics, or when preparation fails or panics.

Read the [synchronous fixture source](rust/tests/fixture.rs), [registration](rust/tests/fixture_host.rs) and [feature](rust/fixture.md).

## Mode 3. Borrow from an asynchronous fixture

Use `async_fixture` with `AsyncFixture` when the lifecycle needs an asynchronous operation.
This fixture awaits a simulated service response during preparation and shutdown.
The driver yields once with a pending poll and wakes the task. It uses no timer.

```rust
impl AsyncFixture for AsyncOwnerFixture {
    type ProtocolDriver = MemoryOwnerDriver;

    async fn setup() -> Self {
        Self {
            driver: MemoryOwnerDriver::disconnected(),
        }
    }

    async fn prepare(&mut self) -> Result<(), Box<dyn Error + Send + Sync>> {
        self.driver.wait_for_reply().await;
        self.driver.connect();
        Ok(())
    }

    fn protocol_driver(&mut self) -> &mut Self::ProtocolDriver {
        &mut self.driver
    }

    async fn shutdown(self) {
        self.driver.wait_for_reply().await;
        self.driver.disconnect();
    }
}
```

The asynchronous fixture requires every scenario to be asynchronous.
Keep the specification constructor synchronous.

```rust
struct OwnershipSpec<'a, F: AsyncFixture> {
    ownership: OwnershipDsl<&'a mut F::ProtocolDriver>,
}

#[specification(tests = async_fixture_cases, async_fixture)]
impl<'a, F> OwnershipSpec<'a, F>
where
    F: AsyncFixture,
    F::ProtocolDriver: OwnerProtocol,
{
    fn new(fixture: &'a mut F) -> Self {
        Self {
            ownership: OwnershipDsl::new(fixture.protocol_driver()),
        }
    }

    #[scenario]
    #[valtron::test]
    async fn establish_owner_rejects_second_owner(&mut self) {
        self.ownership.given_i_established_ownership();
        self.ownership
            .when_another_person_submits_an_owner_claim()
            .await;
        self.ownership.then_the_platform_keeps_the_first_owner();
    }

    #[scenario]
    #[valtron::test]
    async fn setup_mail_reaches_only_the_first_owner(&mut self) {
        let mut mailbox = MailboxDsl::new(&mut self.ownership);
        mailbox.given_i_established_ownership();
        mailbox.when_another_person_claims_ownership();
        mailbox.when_i_read_the_setup_mail().await;
        mailbox.then_only_the_first_owner_receives_setup_mail();
    }
}

async_fixture_cases!(memory, AsyncOwnerFixture);
```

The generated test awaits setup, preparation, the scenario and shutdown on the same Valtron runtime.
It awaits shutdown after preparation errors and after panics in preparation or the scenario.
Setup returns the fixture. Preparation returns a result. Put fallible preparation in `prepare`.

Read the [asynchronous fixture source](rust/tests/async_fixture.rs), [registration](rust/tests/async_fixture_host.rs) and [feature](rust/async_fixture.md).

## Scenario and runtime rules

- Use an inherent implementation with `#[specification(tests = case_macro)]`.
- Use either `fixture` or `async_fixture` if the specification borrows a fixture.
- Give each `#[scenario]` method only a `&self` or `&mut self` receiver.
- Give an asynchronous scenario exactly one supported runtime test attribute. Use `#[valtron::test]`.
- Await asynchronous steps and driver operations. Call synchronous steps directly.
- The macro moves the runtime attribute to the generated test. The scenario stays callable as a method.
- Assert outcomes inside the steps. The generated test calls the scenario and discards its return value.

The macro also generates `run()` on the specification.
If any scenario is asynchronous, call `run().await` instead.
This method calls each scenario in declaration order on the existing instance.
It does not create or release fixtures. Use independent generated tests for the examples on this page.

The examples use the real [specification macro](https://docs.rs/ewe_specs_macros/0.4.2/ewe_specs_macros/attr.specification.html) and [fixture traits](https://docs.rs/ewe_specs/0.4.2/ewe_specs/).
