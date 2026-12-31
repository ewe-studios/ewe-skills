# Database plan for <feature>

Obtain explicit owner confirmation of the documented feature before technical exploration.
Copy this template to `plans/db/01-feature.md` only when the feature uses a database.
Replace `01-feature` with the numbered feature name. Link to `../../features/01-feature.md`.
Link `../data-models/01-feature.md` when applicable. Replace the examples with the agreed design.

## Storage decision

Discuss one store at a time. Compare the access patterns, consistency requirements and trade-offs.
Record the owner's confirmation of the storage model, specific engine, version and query dialect for each store before writing queries.
Include the reason, date and confirmation evidence. Stop when any required choice remains open.
For temporary databases, explain lifetime, cleanup and recovery.

## Storage and serialization

Name the store, keys, indexes, transaction boundaries, retention rules and access controls for each model.
For temporary data, describe when the system discards it.
Map each field to its stored and transmitted forms. Identify fields that must stay private.
Specify the encoding and how readers handle unknown fields, invalid values and partial writes.

In this example, the caller omits the state. The store applies the default.

```json
{"reservation_key":"hold-1","account_key":"member-7"}
```

```json
{"reservation_key":"hold-1","account_key":"member-7","state":"held"}
```

## Schema evolution

Identify the current version and proposed changes. Explain how old and new readers handle each version.
Describe migration order, defaults for existing records, verification, recovery after failure and rollback.
Specify tests for round trips, invalid input and compatibility.

## Executable definitions and queries

Provide complete data definition language (DDL) and data manipulation language (DML) statements for every applicable operation, including reads.
Use the confirmed engine's native syntax. Include each migration, constraint, index, transaction and verification query.
For each operation, name the scenario, source path, parameter types, permissions, result, ordering, errors and rollback behaviour.
Explain omitted operations. Replace the example with executable statements for the selected stores.

| Storage model | Native definitions | Native operations |
| --- | --- | --- |
| Relational | Tables, keys, constraints and indexes | Parameterized reads, joins and writes |
| Document | Collections, validators and indexes | Filters, projections, updates and aggregation pipelines |
| Graph | Node and edge types, direction, uniqueness and indexes | Traversals, matches and mutations |
| Other | Native resource definitions, keys and access rules | Exact commands or client calls for access and updates |

### Example dependencies

This example uses relational storage with SQLite 3.54.1 and its Structured Query Language (SQL) dialect.
Replace this illustrative choice with the owner's decision. Paths start at the example story directory for features and repository root for code.

| Order | Owning feature | Source | Responsibility |
| --- | --- | --- | --- |
| 1 | `features/01-account.md` | `migrations/001_account.sql` | Owns the existing Account and unique account_key |
| 2 | `features/02-reserve.md` | `migrations/002_reservation.sql` | Owns Reservation and reservation_key |
| 3 | `features/02-reserve.md` | `src/booking/reservations.sql` | Reads and writes reservations after migration 002 |

Reservation.account_key points to Account.account_key. Each reservation requires one account. Each account permits zero or more reservations.
Use the existing account definition in production. Run this fixture only in an empty test database.
Use SQLite autocommit mode for this fixture. Confirm the account insert commits before starting migration 002.

```sql
CREATE TABLE account (account_key TEXT PRIMARY KEY NOT NULL CHECK (length(account_key) > 0));
INSERT INTO account (account_key) VALUES ('member-7');
```

### Migration and operations

Enable foreign keys on every connection before transactions. Apply migration 002 once after migration 001.
No existing reservation needs a backfill. Roll back the transaction on any error.

```sql
PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;
CREATE TABLE reservation (
    reservation_key TEXT PRIMARY KEY NOT NULL CHECK (length(reservation_key) > 0),
    account_key TEXT NOT NULL REFERENCES account(account_key) ON DELETE RESTRICT,
    state TEXT NOT NULL DEFAULT 'held' CHECK (state IN ('held', 'cancelled'))
);
CREATE INDEX reservation_by_account ON reservation(account_key, reservation_key);
COMMIT;
```

Bind both keys as nonempty text. Use the authenticated account key for every operation.
For this test, bind `:account_key` to `member-7` and `:reservation_key` to `hold-1`.
Create a reservation and list the member's reservations in key order. Expect one held reservation.

```sql
BEGIN IMMEDIATE;
INSERT INTO reservation (reservation_key, account_key) VALUES (:reservation_key, :account_key);
COMMIT;
SELECT r.reservation_key, r.state
FROM account AS a JOIN reservation AS r ON r.account_key = a.account_key
WHERE a.account_key = :account_key ORDER BY r.reservation_key;
```

Cancel twice by running the next block twice. Expect one change, then zero changes. Both reads return cancelled.
Keep cancelled records for history. The feature never deletes reservations.

```sql
BEGIN IMMEDIATE;
UPDATE reservation SET state = 'cancelled'
WHERE reservation_key = :reservation_key AND account_key = :account_key AND state = 'held';
SELECT changes();
SELECT state FROM reservation WHERE reservation_key = :reservation_key AND account_key = :account_key;
COMMIT;
```

An absent or unauthorized reservation returns no row. Report the same missing reservation error in both cases.
Reject duplicate keys, unknown accounts and invalid states. Run `ROLLBACK` on a failed transaction and verify unchanged rows.
Expect no foreign key violations and one cancelled row after the successful example.

```sql
PRAGMA foreign_key_check;
SELECT reservation_key, account_key, state FROM reservation ORDER BY reservation_key;
```

For deployment rollback, restore the prior application and retain the additive table. Verify that existing accounts remain readable.

### Pending proposals outside this migration

Record future connections separately. Mark unconfirmed ownership, paths, keys, direction, cardinality and ordering as pending.
For example, a proposed reminder feature could read Reservation.reservation_key after feature 02 ships.
Each reminder could reference one reservation. A reservation could have zero or more reminders.
The reminder owner and source path remain pending. Add no future schema, queries or migration steps.

## Owner approval

Record the reviewed revision, decision, date and evidence of explicit owner approval.
Obtain approval of the database design, migrations and queries before writing the technical plan.
Repeat the review after changes. Lock this file with the feature, technical plan, applicable model file and acceptance tests.
