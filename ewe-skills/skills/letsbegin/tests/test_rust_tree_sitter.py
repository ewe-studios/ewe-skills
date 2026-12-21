"""Check syntax, source locations and Rust parser dependencies."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_scenario_parity import CHECK, GHERKIN, RUST


class RustTreeTests(unittest.TestCase):
    def check(self, source, problem="", offending="", isolated=False):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            feature = Path(directory) / "feature.md"
            content = GHERKIN + "\n```rust\n" + source + "\n```\n"
            feature.write_text(content, encoding="utf-8")
            options = ["-S"] if isolated else []
            result = subprocess.run(
                [sys.executable, "-B", *options, str(CHECK), str(feature)],
                text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, int(bool(problem)), result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn(problem, result.stdout)
            if offending:
                line = next(i for i, value in enumerate(content.splitlines(), 1) if offending in value)
                self.assertIn(f"feature.md:{line}:", result.stdout)

    def test_missing_dependency(self):
        self.check(RUST, "python3 -m pip install tree-sitter", isolated=True)

    def test_balanced_but_invalid_source(self):
        self.check("fn invalid() { let broken = ; }\n" + RUST, "invalid or incomplete Rust syntax", "let broken")

    def test_missing_delimiter(self):
        self.check(RUST + "\nfn incomplete() {", "invalid or incomplete Rust syntax", "fn incomplete")

    def test_literals_and_nested_generics(self):
        self.check('fn extra<const N: usize>(x: &[Vec<Vec<u8>>; N]) { let café = r#"mod missing; }"#; }\n' + RUST)

    def test_macro_operands(self):
        original = 'assert_eq!(self.protocol_driver.read_owner(), "first");'
        self.check(RUST.replace(original, 'assert_eq!("first", self.protocol_driver.read_owner(),);'))
        self.check(RUST.replace(original, 'assert_eq!(self.protocol_driver.read_owner(),);'),
                   "missing assertion operand", "read_owner(),);")
        self.check(RUST.replace(original, 'assert_eq!(self.result, (self.result),);'),
                   "self-comparison", "(self.result),);")

    def test_parenthesized_self_comparison(self):
        source = RUST.replace('assert_eq!(self.protocol_driver.read_owner(), "first");',
                              'assert!(((self.result == self.result)));')
        self.check(source, "self-comparison", "assert!(((")

    def test_assertion_cannot_hide_unresolved_control_flow(self):
        for predicate in ("{self.result == self.result}", "if true { true } else { self.result.is_ok() }"):
            with self.subTest(predicate=predicate):
                source = RUST.replace('assert_eq!(self.protocol_driver.read_owner(), "first");',
                                      f'assert!({predicate});')
                self.check(source, "unresolved control flow in step", predicate)

    def test_nested_host_call_in_vector(self):
        source = RUST.replace('assert_eq!(self.protocol_driver.read_owner(), "first");',
                              'assert_eq!(self.result, vec![self.protocol_driver.focus()]);')
        self.check(source, "host operation in step", "vec![")

    def test_invalid_assertion_expression(self):
        self.check(RUST.replace('assert_eq!(self.protocol_driver.read_owner(), "first");',
                                'assert_eq!(self.result, +);'),
                   "invalid or incomplete Rust syntax", "self.result, +")

    def test_shipped_rust_features(self):
        root = CHECK.parents[3] / "story/spec-by-example/examples/rust"
        for filename in ("plain.md", "fixture.md", "async_fixture.md"):
            with self.subTest(feature=filename):
                result = subprocess.run([sys.executable, "-B", str(CHECK), str(root / filename)],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
