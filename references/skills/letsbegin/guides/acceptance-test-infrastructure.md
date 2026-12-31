# Guide: Acceptance Test Infrastructure

This guide answers common questions about the test infrastructure in Dave Farley's Acceptance Test Driven Development (ATDD) course.
It covers the four-layer model, protocol drivers, stubs, deployment topology, and deterministic aliasing.
The course material comes from the ATDD knowledge base.
This guide marks each part that goes past the course.

Agree the story, features, and scenarios before you choose an acceptance test design.
Follow the [technical discussion](../story/SKILL.md#discuss-the-technical-design) when a driver or fixture choice affects the plan.
Record the owner's decision in research. Keep the scenario focused on the observable outcome.
Use the [interface acceptance plan](interface-acceptance-plan.md) to record the agreed tests and evidence.
Get explicit owner approval of the plan before you build the acceptance test.

**Audience:** a developer who writes executable specifications.
**Status:** study guide. It is not a specification.

---

## Glossary

| Term | Meaning |
| --- | --- |
| Acceptance test | An executable specification of one user outcome, written in the language of the problem. |
| System under test (SUT) | The system that the test exercises. |
| Domain-specific language (DSL) | A small set of methods with problem-domain names. Test cases use this language. |
| Protocol driver (PD) | The only layer that talks to the SUT in its own technology. |
| Fixture | The test-owned object that creates the driver and manages its lifecycle. |
| Stub | A test substitute for an external system outside the SUT boundary. |
| Back-channel | A private control path between the test side and the SUT side of a remote stub. |
| Service face | The address of a stub that the SUT calls. |
| Control face | The private address of a stub that only the test calls. |
| Aliasing | Giving test data a unique value, so tests do not share state. |
| Functional isolation | Each test creates and owns its own data. |
| Temporal isolation | The same test run again sees fresh data. |
| Deterministic simulation testing (DST) | Testing a distributed system with simulated time, network, and storage, replayable from a seed. |
| Composition root | The place that builds objects and supplies their dependencies. |
| Correlation key | A unique value that links a response to the test action that caused it. |

---

## 1. The four layers in one page

| Layer | Job | What it knows |
| --- | --- | --- |
| Test case | States one outcome and calls the DSL only. | Nothing technical. |
| DSL | Resolves aliases and defaults, orders domain actions, and checks expectations. | The problem domain. |
| PD | Provides minimal typed operations and returns evidence. | The SUT technology. |
| SUT | Runs the behaviour under test. | Its own internals. |

```mermaid
flowchart LR
    TC["Test case<br/>(problem language)"] --> DSL["DSL<br/>(vocabulary, defaults, aliasing)"]
    DSL --> PD["Protocol driver<br/>(the only technical layer)"]
    PD --> SUT["System under test"]
```

Figure 1: The four layers keep the test case free of technical detail.

The fixture is the composition root around these layers. It creates one driver and owns its lifecycle.
The harness creates the fixture once. Add an asynchronous `prepare(&mut self)` only when existing-fixture setup needs it.
The scenario calls DSL methods only. The driver interface describes capabilities, not Gherkin steps.
The driver performs host operations and returns typed evidence. A narrow confirmation operation may receive the DSL's expected value and return a typed result.
Keep selectors, frame data, numeric targets, asset paths, and response gates below the DSL boundary.

Dave's goal for this structure: tests that are **concise, accurate, readable, and durable**.

---

## 2. Question: Must the SUT run in a container?

**No.** Dave names two topologies. He does not require either one.

> "For some systems, all your test infrastructure may run on a single machine, in the same process space. So stubs and PDs run in the same process as the DSL."

> "For other, more distributed systems, it is sometimes helpful to split the implementation of stubs, and provide a remote 'back-channel' between the part that plugs into the DSL and the part that plugs in to the SUT."

> "For these, on every team that I have done that so far, we used HTTP to send instructions and results between the two parts."

The rule is the layering. The topology is a choice.

| | In-process | Remote |
| --- | --- | --- |
| Where the stub runs | Same process as the DSL. | Next to the SUT. |
| How the DSL programs it | Direct method call. | Back-channel, for example HTTP. |
| How the SUT calls it | Direct method call. | Network address. |
| Cost | None. | Network and a second process. |
| Needs | The SUT builds in-process. | The SUT process and a reachable address. |

The spec stays the same in both cases.
If the spec must change when the topology changes, the boundary leaked.

---

## 3. In-process topology

Everything runs in one process: the test case, the DSL, the PD, the stub, and the SUT.

1. The PD constructor takes a reference to the SUT object.
2. A DSL call becomes a direct method call on that object.
3. The stub is also an object. The SUT calls it through a normal interface.
4. Before the action, the DSL programs the stub. For example: "for account alice, answer approved".

This is Dave's toy accounting example.
The SUT is a class in the same program.
The PD holds one field: the SUT reference.

**Good for:** a small SUT that builds in the same process.

**Limit:** the topology fails when the SUT runs in its own process, container, or host.
An object reference cannot cross that boundary.

---

## 4. Remote topology

The stub becomes two parts.
A back-channel joins them.

```mermaid
flowchart LR
    TC["Test case"] --> DSL["DSL"]
    DSL --> PD["Protocol driver"]
    PD --> SUT["System under test"]
    DSL --> S1["Stub: DSL side"]
    S1 -- "back-channel: instructions and results" --> S2["Stub: SUT side"]
    SUT -- "service call" --> S2
```

Figure 2: A remote stub has a test side, a SUT side, and a private back-channel.

The two parts:

1. **Stub, DSL side.** This object lives in the test process.
   It implements the stub interface, so the DSL calls it like any object.
   It holds the back-channel client.
2. **Stub, SUT side.** This process runs next to the SUT.
   It presents the external system's address to the SUT.
   It also holds the control address for the test.

The back-channel carries three message types:

| Message | Direction | Purpose |
| --- | --- | --- |
| Set | Test side to SUT side | Store the next answer for a key. |
| Command | Test side to SUT side | Make the stub call into the SUT. |
| Report | SUT side to test side | Send back what the SUT asked for. |

Dave's text says "instructions and results".
The table above is the author's elaboration of that model.

---

## 5. Programming the stub

### A stub has two faces

- **Service face.** The address that the SUT already calls.
  The stub answers here, as the external system would.
- **Control face.** An extra address that only the test uses.
  The test sets the next answer here.

```mermaid
flowchart TB
    T["Test / DSL"] -- "control face" --> ST["Stub"]
    SUT["System under test"] -- "service face" --> ST
```

Figure 3: The test uses the control face. The SUT uses the service face.

A live external system has only the service face.
Your stub has both.
This is why a test can program a stub and can never program the real system.

### Why the test states the response

The spec says what world the SUT must meet.
Take this rule: "when the identity check approves the account, the account opens."

To test the rule, the test must set the identity check to approve.
So the spec states the condition in business words.
Dave's version: "our test case defines the response we'd like our stub to give, before we invoke the behaviour via the DSL."

The test states the intent.
The DSL carries it down.
The test case never names a host, a port, or a path.

### The sequence

```mermaid
sequenceDiagram
    participant T as Test process
    participant D as Stub, DSL side
    participant S as Stub, SUT side
    participant U as SUT

    T->>D: accounts.kycApproves("alice")
    D->>S: set answer for key alice-7f3
    S-->>D: stored
    T->>U: open the account for alice (via the PD)
    U->>S: GET /kyc/alice-7f3
    S-->>U: approved
    S-->>D: report: SUT asked for alice-7f3
```

Figure 4: A remote stub receives its answer over the control channel before the action.

1. The DSL-side stub is an object in the test process.
2. It sends one message over the back-channel.
3. The SUT-side stub stores the answer under the key.
4. The test triggers the SUT action through the PD.
5. The SUT calls the service face with that key.
6. The stub returns the stored answer.
7. The stub reports the interaction back to the test.

The reverse path also works.
The DSL orders the SUT-side stub to send a message into the SUT.
Dave notes this mode. The stub then acts like any other PD.

### The key

The key is the identifier that the SUT already uses, such as an account ID.
The DSL aliasing makes it unique.
Each test then has its own entry.
Parallel runs cannot collide.

The key does two jobs:

1. It selects the right stored answer.
2. It links the SUT's response to this test's action.

---

## 6. One DSL interface, several PDs

### The DSL is a language, not an interface per scenario

The DSL is a set of methods. That set is the language.
Do not write one interface per scenario.

The interface Dave describes sits between the DSL and the PD:

> "I have even created an interface at this point, defining the contract for any PD, so we could plug different versions into our test."

And the hook that selects one:

> "implementing a function called `drivers()` that works with a custom test-runner to select the correct PD is all you need."

One DSL class. One driver interface. Several drivers: in-process, HTTP, gRPC, Selenium, and so on.

### Python

```python
from typing import Protocol


class AccountingDriver(Protocol):
    def create_authorised_account(self, name: str, password: str) -> None: ...
    def submit_invoice(self, account: str, invoice: str, amount: int) -> None: ...
    def confirm_pending(self, supervisor: str, invoice: str) -> None: ...


class AccountingDsl:
    def __init__(self, driver: AccountingDriver) -> None:
        self.driver = driver
```

### Rust

```rust
pub trait AccountingDriver {
    fn create_authorised_account(&self, name: &str, password: &str) -> Result<(), DriverError>;
    fn submit_invoice(&self, account: &str, invoice: &str, amount: u64) -> Result<(), DriverError>;
    fn confirm_pending(&self, supervisor: &str, invoice: &str) -> Result<(), DriverError>;
}

pub struct AccountingDsl<D: AccountingDriver> {
    driver: D,
}
```

Each PD step passes or fails.
Dave recommends this rule: "make each step, each method in a PD, pass or fail."
Then each acceptance test step is atomic. If control returns, the step happened.

A Rust `Result` fits this rule well. Return `Err` and fail the test.

### Why several drivers matter

Dave's example is the LMAX trading system.
One test proves three trading channels: web, mobile, and voice.
The DSL call is the same. Only the PD differs.

---

## 7. The PD link

Dave says the PD needs "a link of some kind that allows the PD to communicate with the SUT".

- **In-process:** a literal object reference. `Driver(sut)`. The PD calls methods on it.
- **Remote:** a handle. Dave: "much more likely to be a URL to some web service or page, or perhaps the details of a socket connection, or messaging system."

One rule applies to both: "establish these links outside of the part of your DSL test infrastructure that deals with the language of test specs."

The spec never sees the link.
The DSL never sees the link.
The composition root supplies it.

```python
def build_dsl(base_url: str) -> AccountingDsl:
    return AccountingDsl(HttpAccountingDriver(base_url))
```

The same code with gRPC:

```python
def build_dsl(target: str) -> AccountingDsl:
    return AccountingDsl(GrpcAccountingDriver(target))
```

The test cases and the DSL do not change.

---

## 8. Where the deployment knowledge lives

It lives in two places only:

1. **The PD.** It knows HTTP, gRPC, sockets, or object calls.
2. **The composition root.** It holds the base URL, the container name, and the choice of driver.

Change HTTP to gRPC:

1. Write a new PD, or change the transport inside the old PD.
2. Change the link in the composition root. A URL becomes a channel.
3. Change the stub's own channel if the stub used HTTP.
4. Do not touch the spec or the DSL.

The check: if the spec files change, the boundary leaked.

---

## 9. Deterministic simulation testing and aliasing

**This section is not from Dave's course.** It is the author's reasoning, recorded during the study session.

### The question

Deterministic simulation testing (DST) controls all randomness.
That includes generated values such as aliases.
A recorded seed replays the exact sequence of values and steps.

Does this contradict the advice to use unique values per run, so that you need no database reset?

**No.** The two ideas answer different questions:

- **Aliasing** asks: can two tests, or two runs, collide?
- **DST** asks: can I replay this exact run from a seed?

A seeded generator gives both.

### Keep two properties

1. **Unique within the run.** Scope the seed per test. For example, use the seed, the test name, and a counter.
2. **Repeatable from the seed.** Record the seed. Replay gives the same aliases and the same steps.

Do not use a random alias with no seed.
Do not use one fixed alias for every test.

### Drop and recreate the database

Dave warns against cleanup strategies such as transaction rollback and record deletion.
They are intrusive. They break encapsulation. They are slow. They make the simulation less like production.

A drop and recreate has the same problems.
It is also a large operation on a real database.

DST gives a better option.
Start a fresh in-memory store for each scenario.
That is the whole cost of "discard the SUT".
No drop. No recreate.

| Strategy | What it does | Cost | Problem |
| --- | --- | --- | --- |
| Fresh simulated instance | New simulated SUT per scenario. | Low. | Needs in-memory backends. |
| Aliasing | Unique keys per test. | Low. | None. |
| Drop and recreate database | Empty shared database. | High. | Intrusive and slow. |
| Transaction rollback | Undo after each test. | High. | Intrusive. Breaks encapsulation. |

### Keep aliasing even after a reset

Aliasing does two jobs that a reset cannot do:

1. **Correlation.** The unique key links the SUT's response to this test's action.
2. **Parallel safety.** Two workers in one run must not share a key.

So the rule is:

- Keep the alias deterministic, not random per run.
- Record the seed. Replay from the seed.
- Isolate with fresh simulated instances, not with a reset.

In DST, the simulated network and storage give each scenario its own world.
The alias scope can then be the scenario.
The key still must be unique inside that scenario.

---

## 10. Self-check

| Question | Short answer |
| --- | --- |
| Must the SUT run in a container? | No. Dave names in-process and remote. Topology is a choice. |
| Does the DSL need one interface per scenario? | No. One DSL class. One PD interface. Several PD implementations. |
| What is the PD's "reference to the SUT" when remote? | A link: a base URL, a socket, or a queue name. |
| In a live system, can the test set a response? | No. The stub has a control face. The live system does not. |
| Where does deployment knowledge live? | In the PD and the composition root. Never in the spec or DSL. |
| What changes when HTTP becomes gRPC? | The PD and the wiring. Not the spec or the DSL. |
| Does DST contradict per-run unique values? | No. A seeded generator gives unique values and a replay. |
| Is a database drop a good isolation strategy? | No. Use a fresh simulated instance instead. |

---

## 11. Common mistakes

- Put the SUT address or protocol in the spec or the DSL.
- Build a simulation of an external system instead of a programmable stub.
- Write one driver interface per scenario.
- Drop or roll back the database between tests.
- Generate random aliases with no recorded seed.
- Let the control face of a stub reach the SUT.
- Let the test case call SUT classes directly and skip the PD.

---

## 12. Source material

The course material in this guide comes from these ATDD knowledge base items:

| Item | Title |
| --- | --- |
| `atdd.lesson.302` | Test Isolation |
| `atdd.lesson.303` | Protocol Drivers & Stubs |
| `atdd.lesson.305` | The Four Layer Model |

The section on deterministic simulation testing is not from the course.
It is the author's reasoning, marked as such.

Quotations come from the lesson scripts above.
Everything else is explanation built on that material.
