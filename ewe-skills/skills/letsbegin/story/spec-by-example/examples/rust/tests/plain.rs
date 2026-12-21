use common::{MailboxDsl, OwnerProtocol, OwnershipDsl, valtron};
use ewe_specs::{scenario, specification};

mod common;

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

mod plain_host;
