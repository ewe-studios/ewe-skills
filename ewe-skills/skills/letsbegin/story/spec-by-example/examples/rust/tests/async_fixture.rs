use common::{MailboxDsl, OwnerProtocol, OwnershipDsl, valtron};
use ewe_specs::{AsyncFixture, scenario, specification};

mod common;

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

mod async_fixture_host;
