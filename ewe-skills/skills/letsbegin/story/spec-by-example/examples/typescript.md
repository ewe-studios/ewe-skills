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

## Carousel protocol boundary

Follow the [protocol boundary contract](../SKILL.md#separate-action-observation-and-expectation).
The protocol declares the domain capabilities and a typed observation.

```typescript
interface CarouselObservation {
    selectedSlide: number;
    selectedIndicator: number;
}

interface CarouselProtocol {
    openCarousel(): Promise<void>;
    moveToNextSlide(): Promise<void>;
    observeCarousel(): Promise<CarouselObservation>;
}

class CarouselDsl {
    constructor(private driver: CarouselProtocol) {}

    async givenCarouselIsOpen() {
        await this.driver.openCarousel();
        const actual = await this.driver.observeCarousel();
        expect(actual.selectedSlide).toBe(1);
    }

    async whenIMoveToTheNextSlide() {
        await this.driver.moveToNextSlide();
    }

    async thenISeeTheSecondSlideAndIndicator() {
        const actual = await this.driver.observeCarousel();
        expect(actual.selectedSlide).toBe(2);
        expect(actual.selectedIndicator).toBe(2);
    }
}
```

The concrete browser driver owns all selectors and host controls.
These example selectors belong to the browser adapter.
The fixture supplies its browser page.

```typescript
class BrowserCarouselDriver implements CarouselProtocol {
    constructor(private page: Page) {}

    async openCarousel() {
        await this.page.getByTestId("open-carousel").click();
        await this.page.getByTestId("carousel-track").waitFor();
    }

    async moveToNextSlide() {
        const track = this.page.getByTestId("carousel-track");
        await track.scrollIntoViewIfNeeded();
        await track.focus();
        await track.press("ArrowRight");
    }

    async observeCarousel(): Promise<CarouselObservation> {
        const track = this.page.getByTestId("carousel-track");
        const indicator = this.page.locator("[aria-current='true']");
        const slide = await track.getAttribute("data-selected-slide");
        const index = await indicator.getAttribute("data-slide");
        if (slide === null || index === null) {
            throw new Error("Read carousel selection");
        }
        return {
            selectedSlide: Number(slide),
            selectedIndicator: Number(index),
        };
    }
}
```

Create the driver and DSL in fixture setup.
Use the host readiness mechanism to complete an asynchronous update before you read it.
In this sketch, the browser fixture supplies a page and owns its lifecycle.

```typescript
let browser: BrowserFixture;
let carousel: CarouselDsl;

beforeEach(async () => {
    browser = await BrowserFixture.open();
    carousel = new CarouselDsl(new BrowserCarouselDriver(browser.page));
});

afterEach(async () => {
    await browser.close();
});

test("Move to the next slide", async () => {
    await carousel.givenCarouselIsOpen();
    await carousel.whenIMoveToTheNextSlide();
    await carousel.thenISeeTheSecondSlideAndIndicator();
});
```

This alternative exposes raw host controls to each step:

```typescript
interface RawCarouselControls {
    focus(selector: string): Promise<void>;
    pressKey(key: string): Promise<void>;
    scroll(pixels: number): Promise<void>;
    rawBounds(selector: string): Promise<[number, number, number, number]>;
}
```

Keep those operations inside drivers. Semantic step names alone do not enforce this boundary.
For an agreed geometric result, the driver returns typed measurements.
The DSL compares them with the agreed values or geometric relationships.
Keep renderer implementation formulas out of the expected result.
