"""Exercise separate source resolution and protocol driver evidence."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_scenario_parity import CHECK, GHERKIN, RUST, RUST_DRIVER, PYTHON, PYTHON_STEPS


TITLE = "Establish owner rejects second owner"
SCENARIO = "establish_owner_rejects_second_owner"


class SourceEvidenceTests(unittest.TestCase):
    def run_case(self, language, sources, mapping, expected, diagnostic=""):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root = Path(directory)
            story = root / ".workbenches" / "owner" / "stories" / "01-ownership"
            feature = story / "features" / "01-owner.md"
            feature.parent.mkdir(parents=True)
            for name, content in sources.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            entry = "tests/owner/mod.rs" if language == "rust" else "tests/test_owner.py"
            feature.write_text(
                f"---\nacceptance-source: {entry}\nacceptance-package: ownership\n"
                f"acceptance-target: owner\n---\n{GHERKIN}\n"
                "## Executable specification\n\n| Scenario | Test |\n| --- | --- |\n"
                + mapping,
                encoding="utf-8",
            )
            for boundary in (feature, story, root / ".workbenches" / "owner"):
                with self.subTest(boundary=boundary.name):
                    result = subprocess.run(
                        [sys.executable, "-B", str(CHECK), str(boundary)],
                        cwd=root, text=True, capture_output=True, check=False,
                    )
                    self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                    if diagnostic:
                        self.assertIn(diagnostic, result.stdout)

    def rust_sources(self):
        return {
            "tests/owner/mod.rs": "mod driver; mod spec; mod desktop; mod web;\n",
            "tests/owner/driver.rs": RUST_DRIVER,
            "tests/owner/spec.rs": RUST.replace(RUST_DRIVER, ""),
            "tests/owner/desktop.rs": "ownership_spec_tests!(desktop, EntityOwnerProtocolDriver, EntityOwnerProtocolDriver::new());",
            "tests/owner/web.rs": "ownership_spec_tests!(web, EntityOwnerProtocolDriver, EntityOwnerProtocolDriver::new());",
        }

    def rust_mapping(self):
        return "".join(f"| {TITLE} | `{host}::{host}::{SCENARIO}` |\n" for host in ("desktop", "web"))

    def test_two_external_rust_hosts(self):
        self.run_case("rust", self.rust_sources(), self.rust_mapping(), 0)

    def test_external_rust_host_without_macro(self):
        sources = self.rust_sources()
        sources["tests/owner/web.rs"] = "// ownership_spec_tests!(web, EntityOwnerProtocolDriver);"
        self.run_case("rust", sources, self.rust_mapping(), 1, "missing scenario registration")

    def test_external_rust_host_without_driver(self):
        sources = self.rust_sources()
        sources["tests/owner/web.rs"] = "ownership_spec_tests!(web, MissingDriver, MissingDriver::new());"
        self.run_case("rust", sources, self.rust_mapping(), 1, "missing host driver implementation")

    def test_external_rust_host_omitted(self):
        self.run_case("rust", self.rust_sources(), self.rust_mapping().splitlines()[0] + "\n", 1, "incomplete mapped host set")

    def test_external_rust_missing_module(self):
        sources = self.rust_sources()
        del sources["tests/owner/driver.rs"]
        self.run_case("rust", sources, self.rust_mapping(), 1, "missing or ambiguous module")

    def python_sources(self):
        return {
            "tests/test_owner.py": "from .steps import OwnershipDsl\n" + PYTHON.replace(PYTHON_STEPS, ""),
            "tests/steps.py": PYTHON_STEPS,
        }

    def python_mapping(self):
        return f"| {TITLE} | `test_{SCENARIO}` |\n"

    def test_external_python_import(self):
        self.run_case("python", self.python_sources(), self.python_mapping(), 0)

    def test_external_python_missing_import(self):
        sources = self.python_sources()
        del sources["tests/steps.py"]
        self.run_case("python", sources, self.python_mapping(), 1, "missing or ambiguous import")

    def test_external_python_missing_driver_method(self):
        sources = self.python_sources()
        sources["tests/steps.py"] = PYTHON_STEPS.replace("return self.system.read_owner()", "pass")
        self.run_case("python", sources, self.python_mapping(), 1, "missing driver implementation")

    def test_direct_driver_diagnostic_uses_call_line(self):
        for language, code, declared, raw in (
            ("rust", RUST, "dsl.when_another_person_claims_ownership();",
             'self.protocol_driver.establish_owner("second");'),
            ("python", PYTHON, "dsl.when_another_person_claims_ownership()",
             'protocol_driver.establish_owner("second")'),
        ):
            with self.subTest(language=language), tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
                feature = Path(directory) / "direct-driver.md"
                content = GHERKIN + f"\n```{language}\n" + code.replace(declared, raw) + "\n```\n"
                feature.write_text(content, encoding="utf-8")
                line = next(number for number, text in enumerate(content.splitlines(), 1)
                            if text.strip() == raw)
                result = subprocess.run(
                    [sys.executable, "-B", str(CHECK), str(feature)],
                    text=True, capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f"{feature}:{line}: scenario", result.stdout)
                self.assertIn("use the declared named steps", result.stdout)


if __name__ == "__main__":
    unittest.main()
