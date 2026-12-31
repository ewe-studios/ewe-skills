# Guide: Oracles and Generative Testing

This guide compares Dave Farley's example-based acceptance tests with model-based, differential, property-based, and fuzzing tests.
It gives worked examples on one system.
It shows how all the styles share the same test harness.

**Read first:** [acceptance-test-infrastructure.md](acceptance-test-infrastructure.md).
That guide explains the four layers, protocol drivers, and stubs.

**Audience:** a developer who writes acceptance tests and wants more test power.
**Status:** study guide. The examples illustrate oracle techniques.
Use [scenario parity](../templates/checks/scenario-parity/check.md) for each agreed executable acceptance scenario.
The generative tests and raw oracle examples are supplementary tests.
If the feature adopts one as an agreed scenario, move its operations and assertions into named steps.

**Source note:** Dave's course covers example-based acceptance tests and the four-layer model.
It does not cover property-based testing, model-based testing, differential testing, or fuzzing.
The comparison and the examples below are the author's analysis.
The bookshop domain is the author's example. It follows the shape of Dave's examples.

---

## Glossary

| Term | Meaning |
| --- | --- |
| Oracle | The rule that decides whether an observed result is correct. |
| Example-based test | A test with one hand-written input and one expected result. Dave's acceptance tests are example-based. |
| Property-based test | A test that generates many inputs and checks that a property holds for each one. |
| Property | A rule that must hold for all valid inputs. |
| Metamorphic relation | A relation between two runs of the same system. Example: adding an item raises the total by that item's price. |
| Invariant | A condition that must hold in every reachable state. |
| Model-based test | A test that generates action sequences and compares the system to a model. |
| Differential test | A test that sends the same input to two implementations and compares the results. |
| Fuzzing | A test that sends many random or mutated inputs and looks for a crash, a hang, or a broken invariant. |
| Shrinking | The automatic reduction of a failing input to a smaller failing input. |
| Generator | The code that produces test inputs. |
| Seed | A value that makes a generated run repeatable. |
| Corpus | A stored collection of inputs for a fuzzer. |
| Sanitizer | A runtime check that detects memory errors or undefined behaviour. |

---

## 1. The oracle is the heart of every test

Every test needs an oracle.
The test styles differ in the input and in the oracle.

| Style | Input | Oracle | Signal |
| --- | --- | --- | --- |
| Example-based acceptance test | One hand-written scenario | The expected result in the spec | The spec is not met |
| Property-based | Generated values | A property or a relation | A counterexample |
| Model-based | Generated action sequences | The model's predicted state | The system differs from the model |
| Differential | The same input to two systems | Agreement | The results differ |
| Fuzzing | Random or mutated input | No crash, no hang, no broken invariant | A crash or a sanitizer hit |

Dave's oracle is explicit and human-written.
That is its strength.
A domain expert can read the expected result and agree with it.

Section 6 lists ten oracle types, each with a code example.

---

## 2. They answer different questions

| Question | Style |
| --- | --- |
| Does the system meet this user need? | Example-based acceptance test |
| Does this rule hold for all inputs? | Property-based test |
| Does this workflow behave correctly in every order? | Model-based test |
| Does the new implementation match the old one? | Differential test |
| Does the system survive hostile input? | Fuzzing |

Input coverage is not requirement coverage.
A million generated inputs do not show that the system meets a business need.
One acceptance test does not show that the system handles every value.

The styles reinforce each other.

---

## 3. They share the four-layer harness

The domain-specific language (DSL) and the protocol driver (PD) do not care which style drives them.

```mermaid
flowchart LR
    E["Example spec"] --> DSL["DSL"]
    P["Property test"] --> DSL
    M["Model-based test"] --> DSL
    DSL --> PD["Protocol driver"]
    PD --> SUT["System under test"]
    D["Differential test"] --> PD2["Protocol driver, two targets"]
    PD2 --> SUT
    F["Fuzzer"] -- "raw input" --> SUT
```

Figure 1: Every style reuses the DSL, the PD, or the service face of the system under test (SUT).

- An example spec calls the DSL.
- A property test calls the same DSL with generated values.
- A model-based test uses the DSL calls as its action vocabulary.
- A differential test points two PDs at two SUTs.
- A fuzzer sends raw input to the service face.

The acceptance test and the property test use the same `create_basket`, `add_book`, and `confirm_total` calls.
You do not build a second test infrastructure.

---

## 4. The strongest link: a failure becomes a new spec

```mermaid
flowchart LR
    G["Generator<br/>(random inputs)"] --> S["SUT"]
    S --> O{"Oracle"}
    O -- "pass" --> G
    O -- "fail" --> R["Shrink"]
    R --> M["Minimal failing case"]
    M --> A["New acceptance test<br/>(executable spec)"]
```

Figure 2: A generative test finds a failure. Shrinking reduces it. The minimal case becomes a spec.

1. A property test or a fuzzer finds a failure.
2. The tool shrinks the input to the smallest failing case.
3. You read the minimal case.
4. You write an acceptance test for it.
5. You add that test to the acceptance suite.
6. You fix the SUT.
7. You keep the property test, so it keeps searching.

The generative tool is a discovery tool.
The acceptance test is the regression lock and the shared artifact.
This loop is not in Dave's course.
It follows from his idea that a test is a spec.

---

## 5. The practical split, with examples

| Stage | Style | Concrete example |
| --- | --- | --- |
| Unit, every commit | Property | Adding a book raises the basket total by that book's price. |
| Acceptance, every candidate | Example spec | Given an empty basket, when I add "Continuous Delivery" at 42.00, then the total is 42.00. |
| Nightly, long run | Fuzzing | Send random bytes to the checkout endpoint. Expect a 4xx answer and no 5xx. |
| Migration or rewrite | Differential | Send the same generated baskets to the old and new pricing services. Compare the totals. |
| Stateful API or protocol | Model-based | Run random sequences of add, remove, and clear. Compare the basket to the model. |
| Deterministic simulation | Property plus seed | Record the seed, replay the run, shrink the failure. |

The sections below give the code for each row.

### 5.1 The system

The examples use a bookshop.
The DSL has these calls:

- `create_basket()` returns a basket handle.
- `add_book(basket, title, price)` adds one book.
- `clear_basket(basket)` removes all books.
- `confirm_total(basket, amount)` fails the test if the total is different.

Prices are in cents.

For an agreed acceptance scenario, the DSL holds the basket handle.
Its Given step creates the empty basket. Its When step adds the book.
Its Then step checks the total.
The acceptance test calls those named steps:

```python
def test_total_of_a_single_book(dsl):
    dsl.given_i_have_an_empty_basket()
    dsl.when_i_add_continuous_delivery()
    dsl.then_the_total_is_4200_cents()
```

This test has one input and one expected result.
It is easy to read and easy to agree with.

### 5.2 Property test on the same DSL

The property test uses the same `dsl` fixture as the acceptance test.
The fixture builds the DSL with a real PD.
The property does not need a new harness.

```python
from hypothesis import given, strategies as st

titles = st.text(min_size=1, max_size=30)
prices = st.integers(min_value=1, max_value=100_000)


@given(st.lists(st.tuples(titles, prices), min_size=1, max_size=8))
def test_adding_a_book_raises_the_total_by_its_price(dsl, books):
    basket = dsl.create_basket()
    total = dsl.confirm_total_value(basket)

    for title, price in books:
        dsl.add_book(basket, title=title, price=price)
        new_total = dsl.confirm_total_value(basket)
        assert new_total == total + price
        total = new_total
```

The oracle is the relation `new_total == total + price`.
It does not repeat the pricing formula.

Hypothesis generates many lists of books.
If one list fails, Hypothesis shrinks it.
The final failure is usually a list of one or two books.

### 5.3 Weak oracle and strong oracle

A weak property repeats the implementation:

```python
# Weak: the oracle restates the pricing rule.
assert dsl.confirm_total_value(basket) == sum(price for _, price in books)
```

This test couples to the formula.
If the formula is wrong, the test agrees with it.
If the formula changes, the test must change too.

A metamorphic property is stronger:

```python
# Stronger: relations that do not restate the formula.
# 1. Adding a book raises the total by that book's price.
# 2. Reordering the books does not change the total.
# 3. Adding a zero-price book does not change the total.
```

These relations stay true when the pricing rule changes.
They test the system against itself, so they need no second implementation.

### 5.4 Rust equivalent

`proptest` is the usual Rust library.

```rust
use proptest::prelude::*;

proptest! {
    #[test]
    fn adding_a_book_raises_the_total_by_its_price(
        books in prop::collection::vec((".{1,30}", 1u64..100_000), 1..8),
    ) {
        let dsl = TestDsl::new(real_driver());
        let basket = dsl.create_basket();
        let mut total = dsl.confirm_total_value(basket).unwrap();

        for (title, price) in books {
            dsl.add_book(basket, &title, price).unwrap();
            let new_total = dsl.confirm_total_value(basket).unwrap();
            prop_assert_eq!(new_total, total + price);
            total = new_total;
        }
    }
}
```

### 5.5 Model-based test

The model is a set of books and a total.
The test generates action sequences.
After each action, it compares the SUT to the model.

```python
from hypothesis.stateful import RuleBasedStateMachine, rule, invariant
from hypothesis import strategies as st


class BasketModel(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.dsl = build_test_dsl()
        self.basket = self.dsl.create_basket()
        self.books = []

    @rule(title=st.text(min_size=1, max_size=30), price=st.integers(1, 100_000))
    def add(self, title, price):
        self.dsl.add_book(self.basket, title=title, price=price)
        self.books.append((title, price))

    @rule()
    def clear(self):
        self.dsl.clear_basket(self.basket)
        self.books.clear()

    @invariant()
    def total_matches_model(self):
        expected = sum(price for _, price in self.books)
        assert self.dsl.confirm_total_value(self.basket) == expected


TestBasket = BasketModel.TestCase
```

The model is the oracle.
Keep the model simple and independent.
If the model has the same bug as the SUT, the test passes when it should fail.

### 5.6 Differential test

Send the same generated baskets to two implementations.

```python
@given(baskets())
def test_new_pricing_matches_old_pricing(baskets):
    for basket in baskets:
        old_total = old_pricing.total(basket)
        new_total = new_pricing.total(basket)
        assert new_total == old_total
```

Use this for a migration, a rewrite, or a second backend.

Caution: two copies of the same logic share the same bug.
Keep a few example specs as anchors.
Use a third oracle where you can.

### 5.7 Fuzzing

A fuzzer sends random or mutated input.
The oracle is usually "no crash, no hang".

```python
from hypothesis import given, strategies as st


@given(st.binary(max_size=4096))
def test_checkout_rejects_malformed_bodies_without_crashing(raw):
    response = post_raw("/checkout", raw)
    assert response.status_code < 500
```

This finds input validation bugs.
It does not find business-rule bugs unless you write a property for them.

For coverage-guided fuzzing, use these tools:

| Language | Tool |
| --- | --- |
| Rust | `cargo-fuzz` (libFuzzer) |
| Python | Atheris |
| C and C++ | libFuzzer, AFL++ |

A Rust fuzz target:

```rust
#![no_main]
use libfuzzer_sys::fuzz_target;

fuzz_target!(|data: &[u8]| {
    let _ = parse_checkout(data);
});
```

The fuzzer looks for a panic.
Run it under a sanitizer.

---

## 6. Oracle types, with examples

An oracle can come from many sources.
This section lists ten types.
Each example uses the bookshop DSL.
Each type shows its strength and its weakness.

| # | Oracle | Source of truth | Best for |
| --- | --- | --- | --- |
| 1 | Exact | A known expected result | A clear business rule |
| 2 | Golden master | A stored approved output | Reports, serializers, documents |
| 3 | Invariant | A condition that must always hold | Stateful systems |
| 4 | Metamorphic | A relation between two runs | Black-box systems, complex formulas |
| 5 | Reference model | A simpler model | State machines, protocols |
| 6 | Differential | A second implementation | Migrations, multiple backends |
| 7 | Contract | A schema or a specification | API boundaries |
| 8 | Implicit | No crash, no hang | Robustness, untrusted input |
| 9 | Statistical | A distribution or a bound | Randomness, performance |
| 10 | Human | A person's judgment | Look and feel, exploration |

### 6.1 Exact oracle

The test states the expected result.

```python
def test_total_of_one_book(dsl):
    dsl.given_i_have_an_empty_basket()
    dsl.when_i_add_continuous_delivery()
    dsl.then_the_total_is_4200_cents()
```

**Strength:** clear, fast, and easy to agree with a domain expert.

**Weakness:** one input. Add more examples, or use a generative style.

### 6.2 Golden master oracle

The test compares the output to a stored, approved file.

```python
def test_receipt_matches_the_approved_file(dsl, snapshot):
    basket = dsl.create_basket()
    dsl.add_book(basket, title="Continuous Delivery", price=4200)
    dsl.add_book(basket, title="Accelerate", price=3000)
    snapshot.assert_match(dsl.render_receipt(basket), "receipt.txt")
```

**Strength:** good for large output with little logic.

**Weakness:** a stored file can hide a wrong rule. Review each diff. Never auto-approve.

### 6.3 Invariant oracle

The test checks a condition that must hold in every state.

```python
@given(st.lists(book(), min_size=0, max_size=8))
def test_the_total_is_never_negative(dsl, books):
    basket = dsl.create_basket()
    for title, price in books:
        dsl.add_book(basket, title=title, price=price)
        assert dsl.confirm_total_value(basket) >= 0
```

Useful invariants for the bookshop:

- The ledger balances: settled plus pending equals the total.
- Removing a book never raises the total.
- A completed order has at least one line.

**Strength:** holds in every state.

**Weakness:** an invariant can hold while the behaviour is wrong. Combine it with another oracle.

### 6.4 Metamorphic oracle

The test compares two runs of the same system.

```python
@given(st.lists(book(), min_size=1, max_size=8))
def test_reordering_books_does_not_change_the_total(dsl, books):
    forward = dsl.create_basket()
    for title, price in books:
        dsl.add_book(forward, title=title, price=price)

    backward = dsl.create_basket()
    for title, price in reversed(books):
        dsl.add_book(backward, title=title, price=price)

    assert dsl.confirm_total_value(forward) == dsl.confirm_total_value(backward)
```

More relations:

- Add a book, then remove it, and the total returns to the earlier value.
- Duplicate the whole basket, and the total doubles.
- Add a zero-price book, and the total does not change.

**Strength:** needs no expected value and no second implementation.

**Weakness:** a relation can hold while the answer is wrong. It tests consistency, not absolute correctness. Keep one exact example as an anchor.

### 6.5 Reference model oracle

The test compares the SUT to a simpler model.

```python
def test_total_matches_the_model(dsl):
    books = [("Continuous Delivery", 4200), ("Accelerate", 3000)]
    basket = dsl.create_basket()
    for title, price in books:
        dsl.add_book(basket, title=title, price=price)

    model_total = sum(price for _, price in books)
    assert dsl.confirm_total_value(basket) == model_total
```

Section 5.5 shows the full state-machine model for action sequences.

**Strength:** handles sequences and states.

**Weakness:** the model needs its own tests. A wrong model gives wrong results. Keep the model simpler than the SUT.

### 6.6 Differential oracle

The test sends the same input to two implementations.

```python
@given(baskets())
def test_new_and_old_pricing_agree(baskets, old_pricing, new_pricing):
    for basket in baskets:
        assert new_pricing.total(basket) == old_pricing.total(basket)
```

**Strength:** finds regressions in a rewrite or a migration.

**Weakness:** two copies of the same logic share the same bug. Both can be wrong.

### 6.7 Contract oracle

The test checks that a result obeys a schema or a specification.

```python
from pydantic import BaseModel, Field


class ReceiptLine(BaseModel):
    title: str
    price_cents: int = Field(ge=0)


class Receipt(BaseModel):
    basket_id: str
    lines: list[ReceiptLine]
    total_cents: int = Field(ge=0)


def test_receipt_matches_the_contract(dsl):
    basket = dsl.create_basket()
    dsl.add_book(basket, title="Continuous Delivery", price=4200)
    Receipt.model_validate(dsl.fetch_receipt(basket))
```

**Strength:** catches shape and boundary errors at an API.

**Weakness:** a valid contract does not mean correct values. Combine it with an exact or a metamorphic oracle.

### 6.8 Implicit oracle

The test looks only for a crash, a hang, or a server error.

```python
@given(st.binary(max_size=4096))
def test_checkout_never_returns_a_server_error(raw):
    assert post_raw("/checkout", raw).status_code < 500
```

**Strength:** cheap. It finds crashes, hangs, and resource leaks.

**Weakness:** it finds no business bug. A system can answer 200 with wrong data.

### 6.9 Statistical oracle

The test checks a distribution, a spread, or a time bound.

```python
def test_basket_ids_do_not_repeat(dsl):
    ids = [dsl.create_basket_id() for _ in range(10_000)]
    assert len(set(ids)) == len(ids)
```

A latency bound:

```python
def test_checkout_latency_stays_under_the_budget(dsl):
    samples = [measure_checkout(dsl) for _ in range(1_000)]
    p99 = sorted(samples)[int(0.99 * len(samples))]
    assert p99 < 250  # milliseconds
```

**Strength:** checks randomness and performance.

**Weakness:** needs many samples and generous bounds. It can be flaky. Seed it where you can.

### 6.10 Human oracle

A person reviews a report, a screen, or an exploratory session, and gives a judgment.

**Strength:** catches things that no test states, such as usability and appearance.

**Weakness:** slow, not repeatable, and outside the pipeline.

Dave's move: take the rule that the person checks and write it as an executable spec. Then the pipeline checks that rule on every run.

### Choosing an oracle

| If you… | Use |
| --- | --- |
| Know the exact answer | Exact oracle |
| Have large output and a simple rule | Golden master |
| Know a condition that must always hold | Invariant |
| Cannot state the answer | Metamorphic |
| Can write a simpler model | Reference model |
| Have a second implementation | Differential |
| Need to check a boundary shape | Contract |
| Send hostile input | Implicit |
| Care about spread or speed | Statistical |
| Need human judgment | Human, then write the rule as a spec |

---

## 7. What each test style needs to be trustworthy

| Style | It needs | It fails when |
| --- | --- | --- |
| Property | A property that is true of the problem | The property is wrong or too weak |
| Model-based | A model you trust more than the SUT | The model is wrong |
| Differential | An independent reference | Both sides share the bug |
| Fuzzing | A clear crash or invariant signal | There is no oracle |
| Example-based | An agreed expected result | The example is wrong |

Dave's rule for good tests is that they have only two reasons to fail: a translation mistake, and a real failure in the SUT.
The same rule extends to generative tests: a bad oracle or generator, and a real failure in the SUT.

A bad generator gives false failures.
A bad oracle gives false passes.
Frank failures are worse, because you stop trusting the suite.

---

## 8. What generative tests cannot do

They cannot decide what "correct" means for the business.

A property test shows that a rule holds.
It cannot show that the rule is the right rule.
That needs the conversation: the three amigos, the examples, and the domain experts.

Dave's process supplies the meaning.
The generative tools explore the space.

---

## 9. Replay with deterministic simulation testing

Deterministic simulation testing (DST) controls time, the network, storage, and randomness.
It makes a generated failure repeatable.

Use this loop:

1. Record the seed of the failing run.
2. Replay the run with that seed.
3. Shrink the input.
4. Write the minimal case as an acceptance test.
5. Fix the SUT.
6. Keep the property test and the seed.

See [acceptance-test-infrastructure.md](acceptance-test-infrastructure.md) for aliasing and isolation in DST.

---

## 10. Self-check

| Question | Short answer |
| --- | --- |
| What is an oracle? | The rule that decides whether a result is correct. |
| Do generative tests replace acceptance tests? | No. They find inputs. Acceptance tests state the need. |
| Can a property test use Dave's DSL? | Yes. It calls the same DSL and checks a property. |
| Which oracle is stronger: the formula or a relation? | A relation, when the formula may change or is complex. |
| What does shrinking give you? | The smallest input that still fails. |
| Where does the minimal case go? | Into the acceptance suite as a new spec. |
| What does a fuzzer find? | Crashes, hangs, and broken invariants. |
| What does differential testing need? | An independent reference implementation. |
| What makes a generative test trustworthy? | A good generator and a good oracle. |

---

## 11. Common mistakes

- Letting the oracle repeat the implementation.
- Using a property that is true for every input, including wrong ones.
- Fuzzing with no oracle, then reading the log by hand.
- Treating a differential match as proof. Both sides can share the bug.
- Keeping the minimal case only in the property test. Move it to the acceptance suite.
- Recording no seed, so a DST failure cannot be replayed.
- Using generative tests instead of talking to the domain expert.

---

## 12. Where the material comes from

| Source | Content |
| --- | --- |
| `atdd.lesson.201` | Test First. Specs are the requirements and the definition of done. |
| `atdd.lesson.202` | Properties of good acceptance tests. Supplement with lower-level technical tests. |
| `atdd.lesson.301` | Building a DSL for testing. |
| `atdd.lesson.302` | Test isolation. |
| `atdd.lesson.303` | Protocol drivers and stubs. |
| `atdd.lesson.305` | The four-layer model. |
| `atdd.lesson.306` | Intermittent tests. Atomic steps and event confirmation. |

The comparison, the bookshop domain, and the code examples are the author's work.
They do not come from Dave's course.

---

## 13. Which oracles can pass a wrong answer

Several oracle types can pass while the system gives a wrong business answer.
The two clearest are metamorphic and implicit.

### Metamorphic

It compares two runs. It does not know the correct answer.

Example: the correct total is 90.
The system returns 100 for every basket.
The reorder test compares 100 with 100 and passes.
The relation holds while the business answer is wrong.

### Implicit

It checks only for a crash, a hang, or a server error.

Example: checkout returns HTTP 200 with the wrong total.
The test sees no 5xx and passes.
The business answer is wrong.

### The others

| Oracle | Why it can pass a wrong answer |
| --- | --- |
| Invariant | "Total is never negative" holds while the total is 100 instead of 90. |
| Contract | The schema is valid, but the values are wrong. |
| Statistical | The spread is correct, but each value is wrong. |
| Differential | Both implementations share the same bug. |
| Golden master | The stored file encodes a wrong rule. |
| Reference model | The model repeats the wrong rule. |
| Human | The person misses the error. |

### The rule

An oracle is only as good as its source of truth.
An oracle passes a wrong answer when its source of truth does not pin the correct business value.

Keep at least one exact acceptance test as the anchor for each business rule.
The generative and weak oracles explore around that anchor.
They do not replace it.
