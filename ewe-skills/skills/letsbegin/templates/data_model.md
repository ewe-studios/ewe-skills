# Data models for <feature>

Obtain explicit owner confirmation of the documented feature before technical exploration.
Copy this template to `plans/data-models/01-feature.md` only when the feature uses models.
Replace `01-feature` with the numbered feature name. Link to `../../features/01-feature.md`. After approval, link this file from `plans/technicals/01-feature/core.md`.
Replace the examples with agreed facts. Explain any section that does not apply.

## Model inventory

List every model the feature uses, including shared models. Identify the feature laws and scenarios that require each one.

| Model | Purpose | Owner and source of truth | Related law or scenario |
| --- | --- | --- | --- |
| Account | Groups a member's reservations | Account holder | A member sees only their reservations |
| Reservation | Holds one place | Member who holds the reservation | A member cancels a reservation |

## Model definition for <name>

Repeat this section for every model. State its identity, uniqueness rules and lifetime.
Name the operations that create, read, change and remove it.

| Field | Meaning | Type and allowed values | Required | Default if absent | Validation or failure |
| --- | --- | --- | --- | --- | --- |
| reservation_key | Reservation identity | Nonempty string | Yes | None | Reject duplicates |
| account_key | Member account | Nonempty string | Yes | None | Reject an unknown account |
| state | Booking status | Choice of held or cancelled | No on creation | held | Reject null or unknown values |

Specify units, formats, precision and permission rules. Distinguish missing values from explicit null values.
Give a valid example and a rejected example. State the error and what remains unchanged.

## Relationships and model diagram

Show each relationship and its cardinality at both ends. State which model owns the reference.
Explain creation, deletion and consistency rules across models.

```mermaid
erDiagram
    Account ||--o{ Reservation : holds
```

Each reservation references one account. An account can have zero or more reservations.
Reject account deletion while a reservation references it.

## State transitions

Show the initial state, triggers, conditions and final states for each model with a lifecycle.
Explain which operations fail, which can repeat and what each failure preserves.

```mermaid
stateDiagram-v2
    [*] --> Held
    Held --> Cancelled : Member cancels
    Cancelled --> Cancelled : Member cancels again
```

Only the account owner can cancel. A second cancellation keeps the same state.
An unauthorized request leaves the reservation unchanged.

## Compatibility requirements

Describe what must remain valid when the model changes.
For example, a member can still cancel an existing reservation after a change to the booking rules.
List any changes that require the owner to clarify existing behaviour.

## Owner approval

Record the reviewed revision, decision, date and evidence of explicit owner approval.
Obtain owner approval of all model definitions and diagrams before writing the technical plan.
Repeat the review after changes. Lock this file with the feature, technical plan, applicable database plan and acceptance tests.
