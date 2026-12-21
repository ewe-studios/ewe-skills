# TypeScript example

Use the TypeScript compiler to check the executable specification.
See [scenario parity](../../../templates/checks/scenario-parity/check.md) for the compiler setup.

## The protocol driver

The application service owns the behavior.
The driver forwards actions and observations to that service.

```typescript
interface OwnerProtocol {
    establishOwner(owner: string): Promise<boolean>;
    readOwner(): Promise<string>;
}

class EntityOwnerProtocolDriver implements OwnerProtocol {
    constructor(private application: OwnerApplication) {}

    async establishOwner(owner: string): Promise<boolean> {
        return this.application.establishOwner(owner);
    }

    async readOwner(): Promise<string> {
        return this.application.readOwner();
    }
}
```

## The steps

The domain-specific language (DSL) owns the expected outcome and test state.

```typescript
class OwnershipDsl {
    private result = true;

    constructor(private driver: OwnerProtocol) {}

    async givenIEstablishedOwnership() {
        expect(await this.driver.establishOwner("first")).toBe(true);
    }

    async whenAnotherPersonClaimsOwnership() {
        this.result = await this.driver.establishOwner("second");
    }

    async thenThePlatformKeepsTheFirstOwner() {
        expect(this.result).toBe(false);
        expect(await this.driver.readOwner()).toBe("first");
    }
}
```

## The scenario

Create the application, driver and DSL in the test fixture.
The scenario callback contains only the named step calls.

```typescript
import { beforeEach, expect, test } from "vitest";

let dsl: OwnershipDsl;

beforeEach(() => {
    dsl = new OwnershipDsl(
        new EntityOwnerProtocolDriver(new OwnerApplication())
    );
});

test("Establish owner rejects second owner", async () => {
    await dsl.givenIEstablishedOwnership();
    await dsl.whenAnotherPersonClaimsOwnership();
    await dsl.thenThePlatformKeepsTheFirstOwner();
});
```

If the feature links an external file, map the scenario to `establish_owner_rejects_second_owner`.
Supply the application driver's implementation and the step definitions through relative source imports.
Run the actual tests separately from the source check.
