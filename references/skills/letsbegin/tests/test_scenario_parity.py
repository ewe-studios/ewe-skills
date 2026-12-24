"""Regression checks for executable scenario parity."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHECK = Path(__file__).resolve().parents[1] / "templates/checks/scenario-parity/check.py"
GHERKIN = """```gherkin
Scenario: Establish owner rejects second owner
  Given I established ownership
  When another person claims ownership
  Then the platform keeps the first owner
```
"""
RUST_DRIVER = """
trait OwnerProtocol {
    fn establish_owner(&mut self, owner: &str) -> Result<OwnershipEstablished, OwnerError>;
    fn read_owner(&self) -> &str;
}
struct EntityOwnerProtocolDriver { system: OwnerService }
impl OwnerProtocol for EntityOwnerProtocolDriver {
    fn establish_owner(&mut self, owner: &str) -> Result<OwnershipEstablished, OwnerError> {
        self.system.establish_owner(owner)
    }
    fn read_owner(&self) -> &str {
        self.system.read_owner()
    }
}
"""
RUST_STEPS = """
struct OwnershipDsl<'a, D> {
    protocol_driver: &'a mut D,
    result: Option<Result<OwnershipEstablished, OwnerError>>,
}
impl<'a, D: OwnerProtocol> OwnershipDsl<'a, D> {
    fn new(protocol_driver: &'a mut D) -> Self {
        Self { protocol_driver, result: None }
    }
    fn given_i_established_ownership(&mut self) {
        self.protocol_driver.establish_owner("first").expect("owner established");
    }
    fn when_another_person_claims_ownership(&mut self) {
        self.result = Some(self.protocol_driver.establish_owner("second"));
    }
    fn then_the_platform_keeps_the_first_owner(&mut self) {
        assert_eq!(self.result, Some(Err(OwnerError::OwnerExists)));
        assert_eq!(self.protocol_driver.read_owner(), "first");
    }
}
"""
RUST_CALLS = """
        dsl.given_i_established_ownership();
        dsl.when_another_person_claims_ownership();
        dsl.then_the_platform_keeps_the_first_owner();
"""
RUST = RUST_DRIVER + RUST_STEPS + """
struct OwnershipSpec<D> { protocol_driver: D }
#[specification(tests = ownership_spec_tests)]
impl<D: OwnerProtocol> OwnershipSpec<D> {
    #[scenario]
    pub fn establish_owner_rejects_second_owner(&mut self) {
        let mut dsl = OwnershipDsl::new(&mut self.protocol_driver);
""" + RUST_CALLS + """
    }
}
"""
PYTHON_STEPS = """
class OwnerProtocol(Protocol):
    def establish_owner(self, owner: str): ...
    def read_owner(self) -> str: ...


class EntityOwnerProtocolDriver(OwnerProtocol):
    def establish_owner(self, owner: str):
        return self.system.establish_owner(owner)

    def read_owner(self) -> str:
        return self.system.read_owner()


class OwnershipDsl:
    def __init__(self, protocol_driver: OwnerProtocol):
        self.protocol_driver = protocol_driver
        self.result = None

    def given_i_established_ownership(self):
        assert self.protocol_driver.establish_owner("first")

    def when_another_person_claims_ownership(self):
        self.result = self.protocol_driver.establish_owner("second")

    def then_the_platform_keeps_the_first_owner(self):
        assert self.result == OwnerExists
        assert self.protocol_driver.read_owner() == "first"
"""
PYTHON_CALLS = """
        dsl.given_i_established_ownership()
        dsl.when_another_person_claims_ownership()
        dsl.then_the_platform_keeps_the_first_owner()
"""
PYTHON_SPEC = PYTHON_STEPS + """
class OwnershipSpec:
    def scenarios(self):
        return [self.establish_owner_rejects_second_owner]

    def establish_owner_rejects_second_owner(self, dsl: OwnershipDsl):
""" + PYTHON_CALLS + """

SPEC = OwnershipSpec()
DRIVERS = [pytest.param(lambda: OwnershipDsl(EntityOwnerProtocolDriver()), id="entity")]

@pytest.mark.parametrize("make_driver", DRIVERS)
@pytest.mark.parametrize("scenario", SPEC.scenarios(), ids=lambda s: s.__name__)
def test_ownership(make_driver, scenario):
    scenario(make_driver())
"""
PYTHON = PYTHON_STEPS + """
def test_establish_owner_rejects_second_owner(dsl: OwnershipDsl):
""" + "\n".join(line[4:] for line in PYTHON_CALLS.splitlines()) + "\n"


class ScenarioParityTests(unittest.TestCase):
    def check(self, language, code, expected, gherkin=GHERKIN):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            workbench = Path(directory)
            story = workbench / "stories" / "01-owner"
            feature = story / "features" / "01-ownership.md"
            feature.parent.mkdir(parents=True)
            feature.write_text(gherkin + f"\n```{language}\n{code}\n```\n", encoding="utf-8")
            for boundary in (feature, story, workbench):
                with self.subTest(language=language, boundary=boundary.name):
                    result = subprocess.run(
                        [sys.executable, "-B", str(CHECK), str(boundary)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                    if expected:
                        self.assertIn(feature.name, result.stdout + result.stderr)

    def test_valid_rust_shared_steps(self):
        self.check("rust", RUST, 0)

    def test_valid_rust_local_steps(self):
        local = RUST.replace(
            'self.protocol_driver.establish_owner("first").expect("owner established");',
            """fn establish<D: OwnerProtocol>(driver: &mut D) {
                driver.establish_owner("first").expect("owner established");
            }
            establish(self.protocol_driver);""",
        )
        self.check("rust", local, 0)

    def test_local_struct_literal_borrow(self):
        self.check("rust", RUST.replace(
            "OwnershipDsl::new(&mut self.protocol_driver)",
            "OwnershipDsl { protocol_driver: &mut self.protocol_driver, result: None }",
        ), 0)

    def test_local_dsl_delegates_shared_steps(self):
        shared = RUST.replace(
            "struct OwnershipSpec<D> { protocol_driver: D }",
            "struct OwnershipSpec<'a, F: Fixture> { shared: OwnershipDsl<'a, F::ProtocolDriver> }",
        ).replace("impl<D: OwnerProtocol> OwnershipSpec<D>", "impl<'a, F: Fixture> OwnershipSpec<'a, F> where F::ProtocolDriver: OwnerProtocol")
        shared = shared.replace("#[specification(tests = ownership_spec_tests)]",
                                "#[specification(tests = ownership_spec_tests, fixture)]")
        shared = shared.replace(
            "let mut dsl = OwnershipDsl::new(&mut self.protocol_driver);",
            "let mut dsl = MailboxDsl::new(&mut self.shared);",
        )
        local = """
struct MailboxDsl<'a, 'b, D> { shared: &'a mut OwnershipDsl<'b, D> }
impl<'a, 'b, D: OwnerProtocol> MailboxDsl<'a, 'b, D> {
    fn new(shared: &'a mut OwnershipDsl<'b, D>) -> Self { Self { shared } }
    fn given_i_established_ownership(&mut self) { self.shared.given_i_established_ownership(); }
    fn when_another_person_claims_ownership(&mut self) { self.shared.when_another_person_claims_ownership(); }
    fn then_the_platform_keeps_the_first_owner(&mut self) { self.shared.then_the_platform_keeps_the_first_owner(); }
}
"""
        self.check("rust", shared + local, 0)
        self.check("rust", (shared + local).replace(
            "MailboxDsl::new(&mut self.shared)", "MailboxDsl { shared: &mut self.shared }"
        ), 0)
        async_fixture = (shared + local).replace(
            "ownership_spec_tests, fixture", "ownership_spec_tests, async_fixture",
        )
        self.check("rust", async_fixture, 1)
        async_fixture = async_fixture.replace(
            "pub fn establish_owner_rejects", "#[valtron::test]\n    pub async fn establish_owner_rejects",
        )
        self.check("rust", async_fixture, 0)
        self.check("rust", async_fixture.replace("valtron::test", "smol_potat::test"), 0)
        smol_sync_fixture = (shared + local).replace(
            "pub fn establish_owner_rejects", "#[smol_potat::test]\n    pub async fn establish_owner_rejects",
        )
        self.check("rust", smol_sync_fixture, 0)

    def test_invalid_rust_scenario_signatures(self):
        original = "fn establish_owner_rejects_second_owner(&mut self)"
        for signature in (
            "fn establish_owner_rejects_second_owner(&mut self, dsl: &mut OwnershipDsl<D>)",
            "fn establish_owner_rejects_second_owner()",
            "fn establish_owner_rejects_second_owner(self)",
        ):
            with self.subTest(signature=signature):
                self.check("rust", RUST.replace(original, signature), 1)

    def test_unsafe_local_dsl_setup(self):
        for expression in (
            "OwnershipDsl::new(&mut self.protocol_driver.clone())",
            "OwnershipDsl::new(&mut EntityOwnerProtocolDriver::new())",
            "OwnershipDsl { protocol_driver: &mut self.protocol_driver, result: Some(self.protocol_driver.establish_owner(\"other\")) }",
        ):
            with self.subTest(expression=expression):
                self.check("rust", RUST.replace("OwnershipDsl::new(&mut self.protocol_driver)", expression), 1)

    def test_valid_python_direct_test(self):
        self.check("python", PYTHON, 0)

    def test_valid_python_parametrized_spec(self):
        self.check("python", PYTHON_SPEC, 0)

    def test_rust_direct_driver(self):
        body = '        self.protocol_driver.establish_owner("first");\n'
        self.check("rust", RUST.replace(RUST_CALLS, body), 1)

    def test_python_direct_driver(self):
        code = PYTHON.replace("dsl.when_another_person_claims_ownership()", 'protocol_driver.establish_owner("second")')
        self.check("python", code, 1)

    def test_valid_rust_spec_methods(self):
        source = RUST_DRIVER + """
struct OwnershipSpec<D> { protocol_driver: D }
#[specification(tests = ownership_spec_tests)]
impl<D: OwnerProtocol> OwnershipSpec<D> {
    #[scenario]
    pub fn establish_owner_rejects_second_owner(&mut self) {
        self.given_i_established_ownership();
        self.when_another_person_claims_ownership();
        self.then_the_platform_keeps_the_first_owner();
    }
    fn given_i_established_ownership(&mut self) {
        self.protocol_driver.establish_owner("first").expect("owner");
    }
    fn when_another_person_claims_ownership(&mut self) {
        self.protocol_driver.establish_owner("second").expect_err("second owner");
    }
    fn then_the_platform_keeps_the_first_owner(&mut self) {
        assert_eq!(self.protocol_driver.read_owner(), "first");
    }
}
"""
        self.check("rust", source, 0)

    def test_raw_operation_after_steps(self):
        rust = RUST.replace("dsl.then_the_platform_keeps_the_first_owner();",
                            "dsl.then_the_platform_keeps_the_first_owner(); assert!(true);")
        python = PYTHON.replace("dsl.then_the_platform_keeps_the_first_owner()",
                                "dsl.then_the_platform_keeps_the_first_owner()\n    assert True")
        self.check("rust", rust, 1)
        self.check("python", python, 1)

    def test_undeclared_driver(self):
        self.check("rust", RUST.replace(RUST_DRIVER, ""), 1)
        python = PYTHON.replace("class OwnerProtocol(Protocol):", "class Other:")
        self.check("python", python, 1)

    def test_missing_driver_implementation(self):
        rust = RUST.replace("self.system.establish_owner(owner)", "todo!()")
        python = PYTHON.replace("return self.system.establish_owner(owner)", "pass")
        self.check("rust", rust, 1)
        self.check("python", python, 1)

    def test_string_is_not_evidence(self):
        rust = RUST.replace("dsl.when_another_person_claims_ownership();",
                            'let description = "dsl.when_another_person_claims_ownership();";')
        python = PYTHON.replace("dsl.when_another_person_claims_ownership()",
                                '"dsl.when_another_person_claims_ownership()"')
        self.check("rust", rust, 1)
        self.check("python", python, 1)

    def test_scenario_driver_setup(self):
        rust = RUST.replace("OwnershipDsl::new(&mut self.protocol_driver)", "OwnershipDsl::new(&mut EntityOwnerProtocolDriver::new())")
        python = PYTHON.replace("    dsl.given_i_established_ownership()",
                                "    dsl = OwnershipDsl(protocol_driver)\n    dsl.given_i_established_ownership()")
        self.check("rust", rust, 1)
        self.check("python", python, 1)

    def test_unrelated_assignment(self):
        rust = RUST.replace("dsl.given_i_established_ownership();",
                            "let count = 1; dsl.given_i_established_ownership();")
        python = PYTHON.replace("dsl.given_i_established_ownership()",
                                "count = 1\n    dsl.given_i_established_ownership()")
        self.check("rust", rust, 1)
        self.check("python", python, 1)

    def test_missing_step(self):
        for language, code in (("rust", RUST), ("python", PYTHON)):
            self.check(language, code.replace("dsl.given_i_established_ownership()", ""), 1)

    def test_reordered_steps(self):
        for language, code in (("rust", RUST), ("python", PYTHON)):
            reordered = code.replace("dsl.given_i_established_ownership()", "TEMP")
            reordered = reordered.replace("dsl.when_another_person_claims_ownership()", "dsl.given_i_established_ownership()")
            reordered = reordered.replace("TEMP", "dsl.when_another_person_claims_ownership()")
            self.check(language, reordered, 1)

    def test_missing_definition(self):
        for language, code in (("rust", RUST), ("python", PYTHON)):
            self.check(language, code.replace("fn when_another", "fn unused_when_another").replace(
                "def when_another", "def unused_when_another"), 1)

    def test_missing_assertion(self):
        rust = RUST.replace("assert_eq!(self.result, Some(Err(OwnerError::OwnerExists)));", "")
        rust = rust.replace('assert_eq!(self.protocol_driver.read_owner(), "first");', "")
        python = PYTHON.replace("assert self.result == OwnerExists", "pass")
        python = python.replace('assert self.protocol_driver.read_owner() == "first"', "")
        self.check("rust", rust, 1)
        self.check("python", python, 1)

    def test_comment_only_scenario(self):
        self.check("rust", RUST.replace(RUST_CALLS, "        // dsl.given_i_established_ownership();\n"), 1)
        python = PYTHON_STEPS + "\ndef test_establish_owner_rejects_second_owner(dsl: OwnershipDsl):\n    # dsl.given_i_established_ownership()\n    pass\n"
        self.check("python", python, 1)

    def test_unmatched_name(self):
        for language, code in (("rust", RUST), ("python", PYTHON)):
            self.check(language, code.replace("establish_owner_rejects_second_owner", "unrelated_case"), 1)

    def test_extra_scenario(self):
        for language, code in (("rust", RUST), ("python", PYTHON)):
            self.check(language, code, 1, GHERKIN + "\n```gherkin\nScenario: Read another record\n```\n")

    def test_extra_test(self):
        for language, code in (("rust", RUST), ("python", PYTHON)):
            extra = code.replace("establish_owner_rejects_second_owner", "unrelated_case")
            self.check(language, code + extra, 1)

    def test_ambiguous_names(self):
        for language, code in (("rust", RUST), ("python", PYTHON)):
            extra = code.replace("establish_owner_rejects_second_owner", "second_owner_establish_rejects_owner")
            self.check(language, code + extra, 1)

    def test_repeated_phases(self):
        gherkin = GHERKIN.replace("  When another", "  Given I established ownership\n  When another")
        self.check("rust", RUST.replace(
            "dsl.given_i_established_ownership();",
            "dsl.given_i_established_ownership(); dsl.given_i_established_ownership();",
        ), 0, gherkin)
        self.check("python", PYTHON.replace(
            "dsl.given_i_established_ownership()",
            "dsl.given_i_established_ownership()\n    dsl.given_i_established_ownership()",
        ), 0, gherkin)

    def test_async_scenario_steps(self):
        rust = RUST.replace("pub fn establish_owner_rejects", "#[valtron::test]\n    pub async fn establish_owner_rejects")
        rust = rust.replace("fn when_another", "async fn when_another")
        rust = rust.replace("dsl.when_another_person_claims_ownership();",
                            "dsl.when_another_person_claims_ownership().await;")
        python = PYTHON.replace("def test_establish_owner_rejects", "async def test_establish_owner_rejects")
        python = python.replace("def when_another", "async def when_another")
        python = python.replace("dsl.when_another_person_claims_ownership()",
                                "await dsl.when_another_person_claims_ownership()")
        self.check("rust", rust, 0)
        self.check("python", python, 0)

    def test_rust_runtime_requirements(self):
        async_spec = RUST.replace("pub fn establish_owner_rejects", "pub async fn establish_owner_rejects")
        self.check("rust", async_spec, 1)
        self.check("rust", RUST.replace("#[scenario]", "#[scenario]\n    #[valtron::test]"), 1)
        self.check("rust", async_spec.replace("#[scenario]", "#[scenario]\n    #[valtron::test]\n    #[valtron::test]"), 1)

    def test_smol_runtime_requirements(self):
        asynchronous = RUST.replace("pub fn establish_owner_rejects", "pub async fn establish_owner_rejects")
        for attributes in (
            "",
            "#[smol::test]",
            "#[smol_potat::test]\n    #[smol_potat::test]",
            "#[smol_potat::test]\n    #[valtron::test]",
        ):
            with self.subTest(attributes=attributes):
                self.check("rust", asynchronous.replace("#[scenario]", "#[scenario]\n    " + attributes), 1)
        self.check("rust", RUST.replace("#[scenario]", "#[scenario]\n    #[smol_potat::test]"), 1)
        self.check("rust", asynchronous.replace("#[scenario]", "#[scenario]\n    #[smol_potat::test]"), 0)

    def test_checker_recognizes_supported_runtime_marker_syntax(self):
        # These strings check macro syntax without starting any runtime.
        async_spec = RUST.replace("pub fn establish_owner_rejects", "pub async fn establish_owner_rejects")
        for marker in (
            "valtron::test", "tokio::test", "async_std::test", "actix_rt::test",
            "actix_web::test", "monoio::test", "glommio::test", "smol_potat::test",
            'valtron::test()', 'tokio::test(flavor = "current_thread")',
        ):
            with self.subTest(marker=marker):
                self.check("rust", async_spec.replace("#[scenario]", f"#[scenario]\n    #[{marker}]"), 0)
        for marker in ("smol::test", "unsupported::test"):
            with self.subTest(marker=marker):
                self.check("rust", async_spec.replace("#[scenario]", f"#[scenario]\n    #[{marker}]"), 1)

    def test_sync_scenario_cannot_await(self):
        rust = RUST.replace("fn when_another", "async fn when_another")
        rust = rust.replace("dsl.when_another_person_claims_ownership();",
                            "dsl.when_another_person_claims_ownership().await;")
        self.check("rust", rust, 1)

    def test_local_constructor_cannot_operate_driver(self):
        rust = RUST.replace(
            "Self { protocol_driver, result: None }",
            'protocol_driver.establish_owner("first").expect("owner"); Self { protocol_driver, result: None }',
        )
        self.check("rust", rust, 1)

    def test_inline_local_dsl_scope(self):
        local = RUST.replace(RUST_STEPS, "").replace(
            RUST_CALLS, RUST_CALLS + RUST_STEPS,
        )
        self.check("rust", local, 0)

    def test_unawaited_async_step_fails(self):
        self.check("rust", RUST.replace("fn when_another", "async fn when_another"), 1)
        self.check("python", PYTHON.replace("def when_another", "async def when_another"), 1)

    def test_constant_assertion_fails(self):
        rust = RUST.replace(
            'assert_eq!(self.protocol_driver.read_owner(), "first");', 'assert!(true);'
        )
        python = PYTHON.replace('assert self.protocol_driver.read_owner() == "first"', "assert True")
        self.check("rust", rust, 1)
        self.check("python", python, 1)

    def test_empty_input(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            result = subprocess.run([sys.executable, "-B", str(CHECK), directory], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
