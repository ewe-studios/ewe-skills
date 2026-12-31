"""Check domain actions and observations at the driver boundary."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_scenario_parity import CHECK

GHERKIN = """```gherkin
Scenario: Carousel advances one slide
  Given the carousel is ready
  When I advance the carousel
  Then the second slide is selected
```
"""
PYTHON = """
class SlideObservation:
    index: int
    bounds: int
    def __init__(self, index: int, bounds: int):
        self.index = index
        self.bounds = bounds

class CarouselProtocol(Protocol):
    def ready(self): ...
    def advance(self): ...
    def current_slide(self) -> SlideObservation: ...
    def focus_business_account(self): ...
    def query_selector(self): ...
    def focus(self): ...
    def reveal(self): ...
    def press_key(self): ...
    def bounding_box(self): ...
    def key(self): ...
    def tap(self): ...
    def bounds(self): ...
    def raw_bounds(self): ...
    def get_current_slide(self): ...
    def read_invoice(self): ...

class CarouselDriver(CarouselProtocol):
    def ready(self):
        return self.host.ready()
    def advance(self):
        self.host.query_selector("next").focus()
        self.host.press_key("Right")
    def current_slide(self):
        return SlideObservation(self.host.current_slide(), self.host.bounding_box())
    def focus_business_account(self):
        self.host.focus()
    def query_selector(self):
        self.host.query_selector("next")
    def focus(self):
        self.host.focus()
    def reveal(self):
        self.host.reveal()
    def press_key(self):
        self.host.press_key("Right")
    def bounding_box(self):
        return self.host.bounding_box()

    def key(self):
        self.host.key()
    def tap(self):
        self.host.tap()
    def bounds(self):
        return self.host.bounds()
    def raw_bounds(self):
        return self.host.raw_bounds()
    def get_current_slide(self):
        return self.host.current_slide()
    def read_invoice(self):
        return self.host.read_invoice()

class CarouselDsl:
    def __init__(self, driver: CarouselProtocol):
        self.driver = driver

    def given_the_carousel_is_ready(self):
        assert self.driver.ready()

    def when_i_advance_the_carousel(self):
        self.advance()

    def advance(self):
        self.driver.advance()

    def then_the_second_slide_is_selected(self):
        expected = 2
        assert self.driver.current_slide().index == expected

def test_carousel_advances_one_slide(dsl: CarouselDsl):
    dsl.given_the_carousel_is_ready()
    dsl.when_i_advance_the_carousel()
    dsl.then_the_second_slide_is_selected()
"""
TYPESCRIPT = """
interface SlideObservation { index: number; bounds: number; }
interface CarouselProtocol {
    ready(): boolean;
    advance(): void;
    currentSlide(): SlideObservation;
    focusBusinessAccount(): void;
    querySelector(): void;
    focus(): void;
    reveal(): void;
    pressKey(): void;
    boundingBox(): number;
    key(): void;
    tap(): void;
    bounds(): number;
    rawBounds(): number;
    getCurrentSlide(): number;
    readInvoice(): string;
}
class CarouselDriver implements CarouselProtocol {
    ready() { return this.host.ready(); }
    advance() {
        this.host.querySelector("next").focus();
        this.host.pressKey("Right");
    }
    currentSlide() { return { index: this.host.currentSlide(), bounds: this.host.boundingBox() }; }
    focusBusinessAccount() { this.host.focus(); }
    querySelector() { this.host.querySelector("next"); }
    focus() { this.host.focus(); }
    reveal() { this.host.reveal(); }
    pressKey() { this.host.pressKey("Right"); }
    boundingBox() { return this.host.boundingBox(); }
    key() { this.host.key(); }
    tap() { this.host.tap(); }
    bounds() { return this.host.bounds(); }
    rawBounds() { return this.host.rawBounds(); }
    getCurrentSlide() { return this.host.currentSlide(); }
    readInvoice() { return this.host.readInvoice(); }
}
class CarouselDsl {
    constructor(private driver: CarouselProtocol) {}
    givenTheCarouselIsReady() { assert(this.driver.ready()); }
    whenIAdvanceTheCarousel() { this.advance(); }
    advance() { this.driver.advance(); }
    thenTheSecondSlideIsSelected() {
        const expected = 2;
        expect(this.driver.currentSlide().index).toBe(expected);
    }
}
let dsl: CarouselDsl;
test("Carousel advances one slide", () => {
    dsl.givenTheCarouselIsReady();
    dsl.whenIAdvanceTheCarousel();
    dsl.thenTheSecondSlideIsSelected();
});
"""


class DriverBoundaryTests(unittest.TestCase):
    def check(self, language, code, expected=0, diagnostic="", gherkin=GHERKIN):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            feature = root / "stories/01-carousel/features/01-advance.md"
            feature.parent.mkdir(parents=True)
            feature.write_text(gherkin + f"\n```{language}\n{code}\n```\n")
            for boundary in (feature, feature.parent.parent, root):
                result = subprocess.run(
                    [sys.executable, "-B", str(CHECK), str(boundary)],
                    capture_output=True, text=True, check=False,
                )
                with self.subTest(language=language, boundary=boundary.name):
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                    if diagnostic:
                        self.assertIn(diagnostic, result.stdout)
                        self.assertIn("scenario Carousel advances one slide", result.stdout)
                        self.assertRegex(result.stdout, r"01-advance\.md:\d+:")

    def test_domain_operations_and_driver_host_mechanics(self):
        self.check("python", PYTHON)
        self.check("typescript", TYPESCRIPT)

    def test_business_focus_capability_is_allowed(self):
        self.check("python", PYTHON.replace("self.driver.advance()", "self.driver.focus_business_account()"))
        self.check("typescript", TYPESCRIPT.replace("this.driver.advance()", "this.driver.focusBusinessAccount()"))

    def test_delegated_host_mechanics_are_rejected(self):
        for python, typescript in (
            ("query_selector", "querySelector"),
            ("focus", "focus"),
            ("reveal", "reveal"),
            ("press_key", "pressKey"),
            ("bounding_box", "boundingBox"),
            ("key", "key"), ("tap", "tap"), ("bounds", "bounds"), ("raw_bounds", "rawBounds"),
        ):
            self.check("python", PYTHON.replace("self.driver.advance()", f"self.driver.{python}()"), 1, "move host mechanics into the protocol driver")
            self.check("typescript", TYPESCRIPT.replace("this.driver.advance()", f"this.driver.{typescript}()"), 1, "move host mechanics into the protocol driver")

    def test_observation_alone_is_not_action(self):
        self.check("python", PYTHON.replace("self.driver.advance()", "self.driver.current_slide()"), 1, "When")
        self.check("typescript", TYPESCRIPT.replace("this.driver.advance()", "this.driver.currentSlide()"), 1, "When")

    def test_typed_bounds_data_field_is_allowed(self):
        self.check("python", PYTHON.replace("self.driver.current_slide().index == expected", "self.driver.current_slide().bounds == expected"))
        self.check("typescript", TYPESCRIPT.replace("this.driver.currentSlide().index).toBe", "this.driver.currentSlide().bounds).toBe"))

    def test_get_query_does_not_count_as_action(self):
        self.check("python", PYTHON.replace("self.driver.advance()", "self.driver.get_current_slide()"), 1, "When")
        self.check("typescript", TYPESCRIPT.replace("this.driver.advance()", "this.driver.getCurrentSlide()"), 1, "When")

    def test_explicit_read_invoice_action(self):
        self.check("python", PYTHON.replace("self.driver.advance()", "self.invoice = self.driver.read_invoice()"), 1, "When")
        self.check("typescript", TYPESCRIPT.replace("this.driver.advance()", "const invoice = this.driver.readInvoice()"), 1, "When")
        gherkin = GHERKIN.replace("When I advance the carousel", "When I read invoice")
        python = PYTHON.replace("self.driver.advance()", "self.driver.read_invoice()").replace(
            "when_i_advance_the_carousel", "when_i_read_invoice",
        )
        typescript = TYPESCRIPT.replace("this.driver.advance()", "this.driver.readInvoice()").replace(
            "whenIAdvanceTheCarousel", "whenIReadInvoice",
        )
        self.check("python", python, 1, "When", gherkin=gherkin)
        self.check("typescript", typescript, 1, "When", gherkin=gherkin)
        python = python.replace("self.driver.read_invoice()", "self.invoice = self.driver.read_invoice()")
        typescript = typescript.replace("this.driver.readInvoice()", "const invoice = this.driver.readInvoice()")
        self.check("python", python, gherkin=gherkin)
        self.check("typescript", typescript, gherkin=gherkin)

        # A helper return must be consumed by its caller.
        python = python.replace("self.invoice = self.driver.read_invoice()", "return self.driver.read_invoice()")
        typescript = typescript.replace("const invoice = this.driver.readInvoice()", "return this.driver.readInvoice()")
        self.check("python", python, 1, "When", gherkin=gherkin)
        self.check("typescript", typescript, 1, "When", gherkin=gherkin)
        self.check("python", python.replace("self.advance()", "self.invoice = self.advance()"), gherkin=gherkin)
        self.check("typescript", typescript.replace("this.advance()", "const invoice = this.advance()"), gherkin=gherkin)

    def test_tautological_assertion_fails(self):
        self.check("python", PYTHON.replace("assert self.driver.current_slide().index == expected", "assert expected == expected"), 1, "tautological assertion")
        self.check("typescript", TYPESCRIPT.replace("expect(this.driver.currentSlide().index).toBe(expected)", "expect(expected).toBe(expected)"), 1, "tautological assertion")

    def test_observed_value_compared_with_itself_fails(self):
        self.check("python", PYTHON.replace("assert self.driver.current_slide().index == expected", "actual = self.driver.current_slide()\n        assert actual == actual"), 1, "tautological assertion")
        self.check("typescript", TYPESCRIPT.replace("expect(this.driver.currentSlide().index).toBe(expected)", "const actual = this.driver.currentSlide(); expect(actual).toBe(actual)"), 1, "tautological assertion")


if __name__ == "__main__":
    unittest.main()
