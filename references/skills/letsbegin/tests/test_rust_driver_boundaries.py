"""Check Rust step boundaries and the evidence for actions and assertions."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_scenario_parity import CHECK, GHERKIN, RUST


class RustDriverBoundaryTests(unittest.TestCase):
    def check(self, source, expected, message="", offending_line=None):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            feature = Path(directory) / "feature.md"
            content = GHERKIN + "\n```rust\n" + source + "\n```\n"
            feature.write_text(content)
            result = subprocess.run([sys.executable, "-B", str(CHECK), str(feature)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            if message:
                self.assertIn(message, result.stdout)
            if offending_line:
                line = next(i for i, value in enumerate(content.splitlines(), 1) if offending_line in value)
                self.assertIn(f"feature.md:{line}", result.stdout)

    def test_cached_alias_lookup_only_supplies_test_data(self):
        source = RUST.replace("    result: Option", "    aliases: CachedAlias<SysRng>,\n    result: Option")
        source = source.replace("Self { protocol_driver,", "Self { protocol_driver, aliases: CachedAlias::with_generator(GENERATOR.clone()),")
        source = source.replace("struct OwnershipSpec<D> { protocol_driver: D }",
                                "struct OwnershipSpec<D> { shared: OwnershipDsl<D> }")
        source = source.replace("'a, ", "").replace("&'a mut D", "D")
        source = source.replace("let mut dsl = OwnershipDsl::new(&mut self.protocol_driver);", "")
        source = source.replace("dsl.", "self.shared.")
        lookup = 'self.aliases.email("other", "example.test")'
        action = 'self.result = Some(self.protocol_driver.establish_owner("second"));'
        self.check(source.replace('"second"', '&' + lookup), 0)
        self.check(source.replace(action, 'self.aliases.identity("other");'), 1, "missing protocol action")
        self.check(source.replace(action, lookup + ";"), 1, "missing protocol action")
        self.check(source.replace(action, lookup + ";").replace("aliases: CachedAlias<SysRng>,", "aliases: Other,"),
                   1, "unresolved operation in step")
        self.check(source.replace(action, 'self.aliases.send();'), 1, "unresolved operation in step")

    def test_host_operations_in_steps(self):
        for operation in ("query_selector", "focus", "reveal", "scroll_into_view", "press_key", "measure", "key", "tap", "bounds", "raw_bounds", "rawBounds", "get_computed_style", "keyboard_press"):
            with self.subTest(operation=operation):
                call = f"self.protocol_driver.{operation}();"
                source = RUST.replace('self.result = Some(self.protocol_driver.establish_owner("second"));', call)
                self.check(source, 1, "move host mechanics into the protocol driver", call)

    def test_host_operation_in_reachable_helper(self):
        source = RUST.replace('self.result = Some(self.protocol_driver.establish_owner("second"));', 'self.prepare();\n        self.result = Some(self.protocol_driver.establish_owner("second"));')
        source = source.replace("    fn then_the_platform", "    #[track_caller]\n    fn prepare(&self) { self.protocol_driver.focus(); }\n    fn then_the_platform")
        self.check(source, 1, "host operation in step when_another_person_claims_ownership", "self.protocol_driver.focus();")

    def test_host_operation_allowed_in_driver(self):
        source = RUST.replace("self.system.establish_owner(owner)", "self.system.focus(); self.system.establish_owner(owner)")
        self.check(source, 0)

    def test_read_only_when_is_not_action(self):
        for method in ("current_slide", "get_current_slide"):
            with self.subTest(method=method):
                source = RUST.replace("read_owner", method)
                source = source.replace('self.result = Some(self.protocol_driver.establish_owner("second"));', f"self.protocol_driver.{method}();")
                self.check(source, 1, "missing protocol action")

    def test_expected_value_compared_with_itself(self):
        source = RUST.replace("assert_eq!(self.result, Some(Err(OwnerError::OwnerExists)));", "assert_eq!(self.result, self.result);")
        self.check(source, 1, "self-comparison in step", "assert_eq!(self.result, self.result);")

    def test_track_caller_and_typed_observations(self):
        source = RUST.replace("    fn then_the_platform", "    #[track_caller]\n    fn then_the_platform")
        self.check(source, 0)


if __name__ == "__main__":
    unittest.main()
