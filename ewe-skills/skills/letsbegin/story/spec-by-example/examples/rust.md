# Rust examples

Write scenarios as methods on a specification. A protocol driver operates the application.
A domain-specific language (DSL) defines named steps and checks the expected results.
One specification can share steps across several scenarios.

The examples use an in-memory ownership service. Each case gets a new service and fresh aliases.
The [shared implementation](rust/tests/common/mod.rs) contains the service, driver, steps and fixtures.
Use the same structure with a real application and its protocol driver.

## Run the examples

Use Rust 1.98 or later. The [example package](rust/Cargo.toml) pins the framework revision that supports caller-supplied generators.

```toml
[dev-dependencies]
ewe_specs = { git = "https://github.com/ewe-studios/ewe_specs", rev = "0cd3f0946ca9e38843f946db8c6a9ca319c4a40f" }
foundation_compact = "=0.2.7"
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
Create one `CachedAlias` for each scenario. The first lookup creates an identity for the requested role.
The two roles use separate addresses and secrets. All later lookups reuse the corresponding identity.
The mailbox steps borrow the shared steps and check the original address.
See [the shared protocol, concrete driver and steps](rust/tests/common/mod.rs).

```rust
use ewe_specs::{AliasGenerator, CachedAlias};
use foundation_compact::rng::SysRng;

static GENERATOR: AliasGenerator<SysRng> = AliasGenerator::with_rng(SysRng);

pub struct OwnershipDsl<D> {
    protocol_driver: D,
    aliases: CachedAlias<SysRng>,
    result: Option<Result<(), OwnerError>>,
}

impl<D: OwnerProtocol> OwnershipDsl<D> {
    pub fn new(protocol_driver: D) -> Self {
        Self {
            protocol_driver,
            aliases: CachedAlias::with_generator(GENERATOR.clone()),
            result: None,
        }
    }

    #[track_caller]
    pub fn given_i_established_ownership(&mut self) {
        self.protocol_driver
            .establish_owner(
                &self.aliases.email("owner", "example.test"),
                &self.aliases.secret("owner"),
            )
            .expect("establish the first owner");
    }

    pub fn when_another_person_claims_ownership(&mut self) {
        self.result = Some(self.protocol_driver.establish_owner(
            &self.aliases.email("second-owner", "example.test"),
            &self.aliases.secret("second-owner"),
        ));
    }

    #[track_caller]
    pub fn then_the_platform_keeps_the_first_owner(&self) {
        self.assert_second_owner_rejected();
        self.assert_first_owner();
    }

    #[track_caller]
    fn assert_second_owner_rejected(&self) {
        assert_eq!(self.result, Some(Err(OwnerError::OwnerExists)));
    }

    #[track_caller]
    fn assert_first_owner(&self) {
        assert_eq!(
            self.protocol_driver.read_owner(),
            Some(self.aliases.email("owner", "example.test"))
        );
    }
}
```

Each case uses a separate in-memory application and a fresh cache.
Only the generator is static. Each cache uses a clone of the shared generator.
The example supplies `foundation_compact::rng::SysRng` without enabling `get_random_rng`.
For seeded replay or optional system randomness, read [Choose a random source](../capabilities/alias.md#choose-a-random-source).
Always construct the cache with `CachedAlias::with_generator`. Only the cache returns an `Alias`.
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

    #[track_caller]
    pub fn given_i_established_ownership(&mut self) {
        self.ownership.given_i_established_ownership();
    }

    pub fn when_another_person_claims_ownership(&mut self) {
        self.ownership.when_another_person_claims_ownership();
    }

    pub async fn when_i_read_the_setup_mail(&mut self) {
        self.recipients = Some(self.ownership.setup_mail().await);
    }

    #[track_caller]
    pub fn then_only_the_first_owner_receives_setup_mail(&self) {
        self.assert_expected_recipients();
    }

    #[track_caller]
    fn assert_expected_recipients(&self) {
        assert_eq!(
            self.recipients,
            Some(vec![self.ownership.aliases.email("owner", "example.test")])
        );
    }
}
```

Create a local binding before the first named step. The constructor only stores the borrow and initializes local state.
It creates no driver and performs no application operation.
The mailbox state exists for that scenario.

The local type and its step definitions can also live inside a scenario.
The fixture owns setup. The driver owns host operations. Named steps assert business results.
Use the scoped DSL binding for the named steps. The scenario body calls only these steps after the binding.

## Keep failures at the scenario step call

Use `#[track_caller]` on synchronous outcome steps, assertion helpers and intermediate assertion wrappers.
Mark synchronous precondition checks in the same way.
Omit `#[track_caller]` on the scenario itself. This keeps the reported location at the scenario's call to the step.
Each helper in the assertion chain must carry the attribute.

The mailbox scenario awaits the typed observation and then calls a synchronous outcome step.
The outcome step calls the tracked helper `assert_expected_recipients`.
The helper compares actual recipients with the first owner's expected address.
A mismatch reports the line of the scenario's call to `then_only_the_first_owner_receives_setup_mail`.

```rust
#[scenario]
#[valtron::test]
async fn setup_mail_reaches_only_the_first_owner(&mut self) {
    let mut mailbox = MailboxDsl::new(&mut self.ownership);
    mailbox.given_i_established_ownership();
    mailbox.when_another_person_claims_ownership();
    mailbox.when_i_read_the_setup_mail().await;
    mailbox.then_only_the_first_owner_receives_setup_mail();
}
```

Stable Rust does not propagate `#[track_caller]` through an asynchronous function.
Never apply it to an asynchronous step or scenario.
Await observations first. Pass the observed state to a synchronous assertion chain.
Keep the generated test name and named step visible in the failure report.
Check the actual reported file and line when you verify the example.
See the Rust documentation for [caller locations](https://doc.rust-lang.org/std/panic/struct.Location.html#method.caller)
and the [asynchronous caller-location lint](https://doc.rust-lang.org/rustc/lints/listing/warn-by-default.html#ungated-async-fn-track-caller).

## Keep Carousel host controls in its driver

A protocol for a carousel exposes domain capabilities and typed observations.
The DSL checks the agreed selected slide and indicator.

This interface gives the DSL host control operations:

```rust
trait RawCarouselControls {
    fn focus(&mut self, selector: &str);
    fn press_key(&mut self, key: &str);
    fn scroll(&mut self, pixels: i32);
    fn raw_bounds(&self, selector: &str) -> (f32, f32, f32, f32);
}
```

A named step that calls these operations still contains host interaction details.
Move selector lookup, scrolling, focus, and input dispatch into the concrete driver.

Use a typed protocol instead.

```rust
struct CarouselObservation {
    selected_slide: u8,
    selected_indicator: u8,
}

trait CarouselProtocol {
    fn open_carousel(&mut self) -> CarouselObservation;
    fn move_to_next_slide(&mut self);
    async fn observe_carousel(&mut self) -> CarouselObservation;
}

struct CarouselDsl<D> {
    driver: D,
    observed: Option<CarouselObservation>,
}

impl<D: CarouselProtocol> CarouselDsl<D> {
    #[track_caller]
    fn given_carousel_is_open(&mut self) {
        let actual = self.driver.open_carousel();
        assert_eq!(actual.selected_slide, 1, "Initial slide");
    }

    async fn when_i_move_to_the_next_slide(&mut self) {
        self.driver.move_to_next_slide();
        self.observed = Some(self.driver.observe_carousel().await);
    }

    #[track_caller]
    fn then_i_see_the_second_slide_and_indicator(&self) {
        let actual = self.observed.as_ref().expect("read carousel");
        self.assert_selection(actual);
    }

    #[track_caller]
    fn assert_selection(&self, actual: &CarouselObservation) {
        assert_eq!(actual.selected_slide, 2, "Selected slide");
        assert_eq!(actual.selected_indicator, 2, "Selected indicator");
    }
}
```

A concrete driver translates those capabilities into host operations.
This sketch uses the project's desktop host adapter.

```rust
impl CarouselProtocol for DesktopCarouselDriver {
    fn open_carousel(&mut self) -> CarouselObservation {
        self.host.click_named("open-carousel");
        self.host.redraw();
        self.read_selection()
    }

    fn move_to_next_slide(&mut self) {
        self.host.reveal_named("carousel-track");
        self.host.focus_named("carousel-track");
        self.host.press_key("right");
    }

    async fn observe_carousel(&mut self) -> CarouselObservation {
        self.host.wait_for_render().await;
        self.read_selection()
    }
}

impl DesktopCarouselDriver {
    fn read_selection(&mut self) -> CarouselObservation {
        CarouselObservation {
            selected_slide: self.host.selected_slide_index("carousel-track"),
            selected_indicator: self.host.active_indicator_index("carousel-indicators"),
        }
    }
}
```

The host adapter reports failed operations or missing controls.
The driver completes host readiness and reads the selection.
The DSL owns the expected values and assertions.

```rust
#[scenario]
#[valtron::test]
async fn move_to_the_next_slide(&mut self) {
    self.carousel.given_carousel_is_open();
    self.carousel.when_i_move_to_the_next_slide().await;
    self.carousel.then_i_see_the_second_slide_and_indicator();
}
```

If a feature specifies geometry, return measured card widths, gaps or visible card counts in a typed observation.
The DSL checks the approved values or relationships.
Keep measurement collection, coordinate conversion and renderer details in the driver.
Do not calculate the expected geometry by copying the renderer algorithm.

Follow the [protocol boundary review](../SKILL.md#trace-the-boundary-during-review) for each executable scenario.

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
- Give an asynchronous scenario exactly one supported runtime test attribute. Use `#[valtron::test]` for these examples.
- For explicit smol selection, use `#[smol_potat::test]` with the [compatible `ewe_specs` revision](https://github.com/ewe-studios/ewe_specs/commit/e250ec8e8e8a6ad6fbfdb21906679b77597a391a).
- Add the test attribute with `cargo add --dev smol-potat@1.1.2`. Published `ewe_specs` 0.4.2 lacks support.
- `smol::test` is unsupported.
- Await asynchronous steps and driver operations. Call synchronous steps directly.
- The macro moves the runtime attribute to the generated test. The scenario stays callable as a method.
- Assert outcomes inside the steps. The generated test calls the scenario and discards its return value.

The macro also generates `run()` on the specification.
If any scenario is asynchronous, call `run().await` instead.
This method calls each scenario in declaration order on the existing instance.
It does not create or release fixtures. Use independent generated tests for the examples on this page.

The examples use the real [specification macro](https://github.com/ewe-studios/ewe_specs/blob/0cd3f0946ca9e38843f946db8c6a9ca319c4a40f/ewe_specs_macros/src/specification.rs) and [fixture traits](https://github.com/ewe-studios/ewe_specs/tree/0cd3f0946ca9e38843f946db8c6a9ca319c4a40f/src).
