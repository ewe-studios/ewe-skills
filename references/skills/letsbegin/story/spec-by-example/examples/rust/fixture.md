---
acceptance-source: ewe-skills/skills/letsbegin/story/spec-by-example/examples/rust/tests/fixture.rs
acceptance-package: ownership-example
acceptance-target: fixture
---

# A synchronous fixture

## Scope

Each case creates a new in-memory ownership service.
The owner aliases belong to this case.

```gherkin
Feature: Establish ownership of a new service

  Scenario: Establish owner rejects second owner
    Given I established ownership
    When another person claims ownership
    Then the platform keeps the first owner

  Scenario: Setup mail reaches only the first owner
    Given I established ownership
    When another person claims ownership
    And I read the setup mail
    Then only the first owner receives setup mail
```

## Executable specification

| Scenario | Test |
| --- | --- |
| Establish owner rejects second owner | `fixture_host::memory::establish_owner_rejects_second_owner` |
| Setup mail reaches only the first owner | `fixture_host::memory::setup_mail_reaches_only_the_first_owner` |
