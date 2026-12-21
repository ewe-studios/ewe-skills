#![allow(dead_code)]

use ewe_specs::{AliasGenerator, AsyncFixture, CachedAlias, Fixture};
use foundation_compact::rng::SysRng;
use std::{error::Error, future::poll_fn, task::Poll};

static GENERATOR: AliasGenerator<SysRng> = AliasGenerator::with_rng(SysRng);

pub mod valtron {
    pub use foundation_core::valtron::valtron_test as test;
}

#[derive(Debug, PartialEq, Eq)]
pub enum OwnerError {
    OwnerExists,
}

pub trait OwnerProtocol {
    fn establish_owner(&mut self, email: &str, secret: &str) -> Result<(), OwnerError>;
    async fn submit_owner(&mut self, email: &str, secret: &str) -> Result<(), OwnerError>;
    fn read_owner(&self) -> Option<String>;
    async fn read_setup_mail(&self) -> Vec<String>;
}

// The example application. A real test driver calls the production service.
#[derive(Default)]
struct OwnerApplication {
    owner: Option<String>,
    setup_mail: Vec<String>,
}

impl OwnerApplication {
    fn establish_owner(&mut self, email: &str, secret: &str) -> Result<(), OwnerError> {
        assert!(!secret.is_empty());
        if self.owner.is_some() {
            return Err(OwnerError::OwnerExists);
        }
        self.owner = Some(email.to_owned());
        self.setup_mail.push(email.to_owned());
        Ok(())
    }
}

pub struct MemoryOwnerDriver {
    application: OwnerApplication,
    connected: bool,
}

impl MemoryOwnerDriver {
    pub fn new() -> Self {
        Self {
            application: OwnerApplication::default(),
            connected: true,
        }
    }

    fn disconnected() -> Self {
        Self {
            application: OwnerApplication::default(),
            connected: false,
        }
    }

    fn connect(&mut self) {
        assert!(!self.connected);
        self.connected = true;
    }

    fn disconnect(self) {
        assert!(self.connected);
    }

    async fn wait_for_reply(&self) {
        // Model an asynchronous response with one pending poll.
        let mut pending = true;
        poll_fn(|cx| {
            if pending {
                pending = false;
                cx.waker().wake_by_ref();
                Poll::Pending
            } else {
                Poll::Ready(())
            }
        })
        .await;
    }
}

impl OwnerProtocol for MemoryOwnerDriver {
    fn establish_owner(&mut self, email: &str, secret: &str) -> Result<(), OwnerError> {
        assert!(self.connected);
        self.application.establish_owner(email, secret)
    }

    async fn submit_owner(&mut self, email: &str, secret: &str) -> Result<(), OwnerError> {
        self.wait_for_reply().await;
        self.establish_owner(email, secret)
    }

    fn read_owner(&self) -> Option<String> {
        assert!(self.connected);
        self.application.owner.clone()
    }

    async fn read_setup_mail(&self) -> Vec<String> {
        self.wait_for_reply().await;
        assert!(self.connected);
        self.application.setup_mail.clone()
    }
}

// A fixture can lend its original driver to the same DSL.
impl<D: OwnerProtocol> OwnerProtocol for &mut D {
    fn establish_owner(&mut self, email: &str, secret: &str) -> Result<(), OwnerError> {
        (**self).establish_owner(email, secret)
    }

    async fn submit_owner(&mut self, email: &str, secret: &str) -> Result<(), OwnerError> {
        (**self).submit_owner(email, secret).await
    }

    fn read_owner(&self) -> Option<String> {
        (**self).read_owner()
    }

    async fn read_setup_mail(&self) -> Vec<String> {
        (**self).read_setup_mail().await
    }
}

// Shared domain-specific language (DSL). It owns expected values and assertions.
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

    pub async fn when_another_person_submits_an_owner_claim(&mut self) {
        self.result = Some(
            self.protocol_driver
                .submit_owner(
                    &self.aliases.email("second-owner", "example.test"),
                    &self.aliases.secret("second-owner"),
                )
                .await,
        );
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

    pub async fn setup_mail(&self) -> Vec<String> {
        self.protocol_driver.read_setup_mail().await
    }
}

// Local mailbox state. The wrapper borrows the existing ownership DSL.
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

pub struct OwnerFixture {
    driver: MemoryOwnerDriver,
}

impl Fixture for OwnerFixture {
    type ProtocolDriver = MemoryOwnerDriver;

    fn setup() -> Self {
        Self {
            driver: MemoryOwnerDriver::disconnected(),
        }
    }

    fn prepare(&mut self) -> Result<(), Box<dyn Error + Send + Sync>> {
        self.driver.connect();
        Ok(())
    }

    fn protocol_driver(&mut self) -> &mut Self::ProtocolDriver {
        &mut self.driver
    }

    fn shutdown(self) {
        self.driver.disconnect();
    }
}

pub struct AsyncOwnerFixture {
    driver: MemoryOwnerDriver,
}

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
