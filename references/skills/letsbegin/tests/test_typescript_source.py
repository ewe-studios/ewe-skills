"""Executable scenario parity checks for TypeScript."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECK = Path(__file__).resolve().parents[1] / "templates/checks/scenario-parity/check.py"
GHERKIN = """```gherkin
Scenario: Establish owner rejects second owner
  Given I established ownership
  When another person claims ownership
  Then the platform keeps the first owner
```
"""
DRIVER = """
interface OwnerProtocol {
    establishOwner(owner: string): Promise<boolean>;
    readOwner(): Promise<string>;
}
class MemoryOwnerDriver implements OwnerProtocol {
    owner = "";
    async establishOwner(owner: string) {
        if (this.owner) return false;
        this.owner = owner;
        return true;
    }
    async readOwner() { return this.owner; }
}
"""
STEPS = """
class OwnershipDsl {
    result = true;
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
let dsl: OwnershipDsl;
beforeEach(() => { dsl = new OwnershipDsl(new MemoryOwnerDriver()); });
"""
CALLS = """
    await dsl.givenIEstablishedOwnership();
    await dsl.whenAnotherPersonClaimsOwnership();
    await dsl.thenThePlatformKeepsTheFirstOwner();
"""
TEST = 'test("Establish owner rejects second owner", async () => {' + CALLS + '});'


class TypeScriptScenarioTests(unittest.TestCase):
    def check(self, source, expected, gherkin=GHERKIN):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            feature = root / "stories" / "01-owner" / "features" / "01-owner.md"
            feature.parent.mkdir(parents=True)
            feature.write_text(gherkin + f"\n```typescript\n{source}\n```\n")
            for boundary in (feature, feature.parent.parent, root):
                with self.subTest(boundary=boundary.name):
                    result = subprocess.run(
                        [sys.executable, "-B", str(CHECK), str(boundary)],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                    if expected:
                        self.assertIn(feature.name, result.stdout)

    def test_valid_async_fixture(self):
        self.check(DRIVER + STEPS + TEST, 0)

    def test_valid_synchronous_local_steps(self):
        source = DRIVER.replace("async ", "").replace("Promise<boolean>", "boolean").replace("Promise<string>", "string")
        source += """
const driver: OwnerProtocol = new MemoryOwnerDriver();
test("Establish owner rejects second owner", () => {
    function givenIEstablishedOwnership() {
        expect(driver.establishOwner("first")).toBe(true);
    }
    function whenAnotherPersonClaimsOwnership() {
        expect(driver.establishOwner("second")).toBe(false);
    }
    function thenThePlatformKeepsTheFirstOwner() {
        expect(driver.readOwner()).toBe("first");
    }
    givenIEstablishedOwnership();
    whenAnotherPersonClaimsOwnership();
    thenThePlatformKeepsTheFirstOwner();
});
"""
        self.check(source, 0)

    def test_scenario_rejects_raw_operations(self):
        for raw in (
            'await dsl.driver.establishOwner("second");',
            'expect(true).toBe(true);',
            'const value = 1;',
            'const driver = new MemoryOwnerDriver();',
            'await dsl.givenIEstablishedOwnership(await dsl.driver.readOwner());',
            'if (true) { await dsl.givenIEstablishedOwnership(); }',
            'dsl = new OwnershipDsl(new MemoryOwnerDriver());',
        ):
            with self.subTest(raw=raw):
                self.check(DRIVER + STEPS + TEST.replace(CALLS, raw + CALLS), 1)

    def test_empty_or_misleading_steps(self):
        for replacement in ('', "// await dsl.whenAnotherPersonClaimsOwnership();", '"await dsl.whenAnotherPersonClaimsOwnership()";'):
            with self.subTest(replacement=replacement):
                self.check(DRIVER + STEPS + TEST.replace("await dsl.whenAnotherPersonClaimsOwnership();", replacement), 1)

    def test_comment_and_string_cannot_add_evidence(self):
        source = DRIVER + STEPS.replace(
            'this.result = await this.driver.establishOwner("second");',
            '// this.driver.establishOwner("second");\n "this.driver.establishOwner(second)";',
        ) + TEST
        self.check(source, 1)
        self.check(DRIVER + STEPS + TEST.replace(CALLS, "// driver.foo();\n" + CALLS), 0)

    def test_rejects_missing_or_wrong_driver_implementation(self):
        self.check(DRIVER.split("class MemoryOwnerDriver")[0] + STEPS + TEST, 1)
        self.check(DRIVER.replace("async readOwner() { return this.owner; }", "async readOwner() {}") + STEPS + TEST, 1)
        self.check(DRIVER + STEPS.replace('this.driver.establishOwner("second")', 'this.driver.unknown("second")') + TEST, 1)

    def test_rejects_missing_or_false_observation(self):
        for step in ('', 'expect(true).toBe(true);', 'const result = true; expect(result).toBe(true);', '// expect(this.result).toBe(false);'):
            modified = STEPS.replace('expect(this.result).toBe(false);\n        expect(await this.driver.readOwner()).toBe("first");', step)
            self.check(DRIVER + modified + TEST, 1)

    def test_reordered_and_missing_steps(self):
        self.check(DRIVER + STEPS + TEST.replace(CALLS, '\n'.join(reversed(CALLS.strip().splitlines()))), 1)

    def test_external_source_imports(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            # An empty Git marker indicates the fixture repository root.
            (root / ".git").mkdir()
            feature = root / ".workbenches" / "owner" / "stories" / "01-owner" / "features" / "01-owner.md"
            feature.parent.mkdir(parents=True)
            feature.write_text(GHERKIN + """
acceptance-source: owner.test.ts

| Scenario | Test |
| --- | --- |
| Establish owner rejects second owner | `establish_owner_rejects_second_owner` |
""")
            (root / "driver.ts").write_text(DRIVER)
            (root / "steps.ts").write_text("import { OwnerProtocol, MemoryOwnerDriver } from './driver';\n" + STEPS)
            (root / "owner.test.ts").write_text("import './steps';\n" + TEST)
            result = subprocess.run([sys.executable, "-B", str(CHECK), str(feature)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            (root / "driver.ts").unlink()
            result = subprocess.run([sys.executable, "-B", str(CHECK), str(feature)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_unmatched_registration(self):
        self.check(DRIVER + STEPS + TEST.replace("Establish owner rejects second owner", "Something else"), 1)
