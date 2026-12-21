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
