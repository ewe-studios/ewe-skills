# Python example

Use this shape for the executable specification in Python.

## The interfaces

```python
from __future__ import annotations

from typing import Protocol


class OwnerService(Protocol):
    def establish_owner(
        self,
        address: OwnerAddress,
        secret: SetupSecret,
    ) -> OwnershipEstablished: ...

    def verify_address(self, token: SetupToken) -> AddressVerified: ...

    def read_owner(self) -> OwnerView: ...


class OwnerProtocol(OwnerService, Protocol):
    def is_signed_in(self, actor: Actor) -> bool: ...

    def sent_mail(self) -> list[SetupMail]: ...
```

## A concrete protocol driver

This driver forwards operations to the application service.
Include the implementation for each driver that the test uses.

```python
class EntityOwnerProtocolDriver(OwnerProtocol):
    def __init__(self):
        self.application = OwnerApplication()

    def establish_owner(
        self, address: OwnerAddress, secret: SetupSecret
    ) -> OwnershipEstablished:
        return self.application.establish_owner(address, secret)

    def verify_address(self, token: SetupToken) -> AddressVerified:
        return self.application.verify_address(token)

    def read_owner(self) -> OwnerView:
        return self.application.read_owner()

    def is_signed_in(self, actor: Actor) -> bool:
        return self.application.is_signed_in(actor)

    def sent_mail(self) -> list[SetupMail]:
        return self.application.sent_mail()
```

## Test data

```python
from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class SetupMail:
    recipient: str


class Actor(Enum):
    LEE = "lee"
    JO = "jo"
```

## Standard Alias

Use the standard [Alias capability](../capabilities/alias.md) for test values.
Define it once in the test support module.

## The DSL

The DSL imports `Alias` from the test support module.

```python
class OwnershipDsl:
    def __init__(self, protocol_driver: OwnerProtocol) -> None:
        self.protocol_driver = protocol_driver
        alias = Alias("owner")
        self.first_owner = alias.email("example.test")
        self.second_owner = alias.email("second.example.test")
        self.secret = alias.secret()
        self.result = None

    def given_i_established_ownership(self) -> None:
        self.protocol_driver.establish_owner(
            OwnerAddress(self.first_owner),
            SetupSecret(self.secret),
        )

    def when_another_person_claims_ownership(self) -> None:
        try:
            self.protocol_driver.establish_owner(
                OwnerAddress(self.second_owner),
                SetupSecret(self.secret),
            )
        except OwnerExists as error:
            self.result = error

    def then_the_platform_keeps_the_first_owner(self) -> None:
        assert isinstance(self.result, OwnerExists)
        assert self.protocol_driver.read_owner().email == self.first_owner
```

## The specification

A pytest fixture creates the domain-specific language (DSL) and its protocol driver.
Each scenario calls only the named steps.

```python
DRIVERS = [
    pytest.param(lambda: EntityOwnerProtocolDriver(), id="entity"),
    pytest.param(lambda: HttpOwnerProtocolDriver(BASE_URL), id="http"),
    pytest.param(lambda: RpcOwnerProtocolDriver(CHANNEL), id="rpc"),
    pytest.param(lambda: PageOwnerProtocolDriver(PAGE), id="page"),
]


@pytest.fixture(params=DRIVERS)
def dsl(request) -> OwnershipDsl:
    return OwnershipDsl(request.param())


def test_establish_owner_rejects_second_owner(dsl: OwnershipDsl) -> None:
    dsl.given_i_established_ownership()
    dsl.when_another_person_claims_ownership()
    dsl.then_the_platform_keeps_the_first_owner()
```

Add each remaining scenario as a separate test with its own agreed steps.
pytest runs each test once for each protocol driver.
Each case creates a fresh protocol driver.

## Carousel protocol boundary

Follow the [protocol boundary contract](../SKILL.md#separate-action-observation-and-expectation).
Use a domain action and a typed observation for the selected slide and indicator.

```python
@dataclass(frozen=True)
class CarouselObservation:
    selected_slide: int
    selected_indicator: int


class CarouselProtocol(Protocol):
    def open_carousel(self) -> None: ...
    def move_to_next_slide(self) -> None: ...
    def observe_carousel(self) -> CarouselObservation: ...


class CarouselDsl:
    def __init__(self, driver: CarouselProtocol):
        self.driver = driver

    def given_carousel_is_open(self):
        self.driver.open_carousel()
        assert self.driver.observe_carousel().selected_slide == 1

    def when_i_move_to_the_next_slide(self):
        self.driver.move_to_next_slide()

    def then_i_see_the_second_slide_and_indicator(self):
        actual = self.driver.observe_carousel()
        assert actual.selected_slide == 2
        assert actual.selected_indicator == 2


def test_move_to_the_next_slide(carousel_dsl: CarouselDsl):
    carousel_dsl.given_carousel_is_open()
    carousel_dsl.when_i_move_to_the_next_slide()
    carousel_dsl.then_i_see_the_second_slide_and_indicator()
```

The browser driver owns the selectors and host interaction.
These example selectors belong to the browser adapter.
A host fixture supplies the browser page and constructs the DSL before the scenario.

```python
class BrowserCarouselDriver(CarouselProtocol):
    def __init__(self, page):
        self.page = page

    def open_carousel(self):
        self.page.get_by_test_id("open-carousel").click()
        self.page.get_by_test_id("carousel-track").wait_for()

    def move_to_next_slide(self):
        track = self.page.get_by_test_id("carousel-track")
        track.scroll_into_view_if_needed()
        track.focus()
        track.press("ArrowRight")

    def observe_carousel(self) -> CarouselObservation:
        track = self.page.get_by_test_id("carousel-track")
        indicator = self.page.locator("[aria-current='true']")
        return CarouselObservation(
            selected_slide=int(track.get_attribute("data-selected-slide")),
            selected_indicator=int(indicator.get_attribute("data-slide")),
        )


@pytest.fixture
def carousel_dsl(page) -> CarouselDsl:
    return CarouselDsl(BrowserCarouselDriver(page))
```

The fixture owns the page lifecycle. The driver reports failed reads and host operations.
Use the host's readiness mechanism before reading asynchronous updates.

This alternative protocol exposes the control interface to the DSL:

```python
class RawCarouselControls(Protocol):
    def focus(self, selector: str) -> None: ...
    def press_key(self, key: str) -> None: ...
    def scroll(self, pixels: int) -> None: ...
    def raw_bounds(self, selector: str) -> tuple[float, float, float, float]: ...
```

Move these host operations inside the concrete driver.
If an agreed example specifies a card width or gap, return that measured value as typed evidence.
Keep the agreed expected number and the assertion in the DSL.
Do not calculate expectations from rendering implementation details.
