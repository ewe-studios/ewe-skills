"""Exercise the writing and lifecycle hooks without changing the user's project settings."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


from session_fixture import linked_checkout

SKILL = Path(__file__).resolve().parents[1]
INSTALL = SKILL / "scripts/letsagent.py"
EVENT = "UserPromptSubmit"
REMINDER = (
    "Write every response in ASD-STE100 Simplified Technical English (STE). Rules: "
    "at most 20 words in a step sentence and 25 words in a description sentence; "
    "active voice; simple present tense; one idea in each sentence; common words, "
    "each word with one meaning; no idioms; spell out each abbreviation at its "
    "first use in each document. This applies to all text for the user: explanations, "
    "plans, reports, specification documents, code comments, commit messages and pull request text."
)
PAYLOAD = {"hookSpecificOutput": {"hookEventName": EVENT, "additionalContext": REMINDER}}
COMMAND = "printf '%s\\n' '" + json.dumps(PAYLOAD, separators=(",", ":")) + "'"
HANDLER = {"type": "command", "command": COMMAND}


class WritingHook(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="writing hook ")
        self.addCleanup(fixture.cleanup)
        self.fixture = Path(fixture.name)
        self.root = self.fixture / "target project"
        self.root.mkdir()
        self.root = linked_checkout(self.root)
        self.claude = self.root / ".claude/settings.json"
        self.codex = self.root / ".codex/hooks.json"
        self.antigravity = self.root / ".agent/hooks.json"
        self.paths = (self.claude, self.codex)

    def install(self, success=True, writing_only=False):
        command = [sys.executable, "-B", INSTALL]
        if writing_only:
            command.extend(["--root", self.root, "install", "--writing-only"])
        else:
            command.append("install")
        result = subprocess.run(
            command, cwd=self.fixture if writing_only else self.root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.fixture / ".codex").exists())
        self.assertFalse((self.fixture / ".claude").exists())
        self.assertFalse((self.fixture / ".agent").exists())
        if success:
            return json.loads(result.stdout)

    def lifecycle(self, path):
        product = "claude" if path == self.claude else "codex"
        command = ('hook="$(git rev-parse --git-common-dir)/letsagent-hook.py"; '
                   """[ -f "$hook" ] || { printf '{}\\n'; exit 0; }; """
                   f'python3 -B "$hook" hook --harness {product}')
        return {"type": "command", "command": command}

    def handlers(self, path):
        settings = json.loads(path.read_bytes())
        groups = settings["hooks"][EVENT]
        handlers = [handler for group in groups for handler in group["hooks"]]
        self.assertEqual([h for h in handlers if h.get("command") == COMMAND], [HANDLER])
        self.assertEqual(handlers.count(self.lifecycle(path)), 1)
        return handlers

    def test_explicit_writing_only_root_works_without_git_and_keeps_ancestors_clean(self):
        project = self.fixture / "standalone"
        project.mkdir()
        environment = dict(os.environ, GIT_CEILING_DIRECTORIES=str(self.fixture))
        check = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=project,
                               env=environment, capture_output=True)
        self.assertNotEqual(check.returncode, 0)
        for target in (project, self.root / "nested"):
            target.mkdir(exist_ok=True)
            result = subprocess.run(
                [sys.executable, "-B", INSTALL, "--root", target, "install", "--writing-only"],
                cwd=self.root, env=environment, text=True, capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            for settings in (".codex/hooks.json", ".claude/settings.json"):
                self.assertEqual(json.loads((target / settings).read_bytes()),
                                 {"hooks": {EVENT: [{"hooks": [HANDLER]}]}})
                self.assertFalse((target.parent / settings).exists())
                self.assertFalse((self.root / settings).exists())
            agy = json.loads((target / ".agent/hooks.json").read_bytes())
            self.assertEqual(list(agy), ["letsagent-writing"])
            self.assertFalse((target.parent / ".agent/hooks.json").exists())
            self.assertFalse((self.root / ".agent/hooks.json").exists())
            self.assertFalse((target / ".agentbench").exists())

    def test_writing_only_registers_only_one_reminder_without_session_files(self):
        self.install(writing_only=True)
        for path in self.paths:
            self.assertEqual(json.loads(path.read_bytes()), {"hooks": {EVENT: [{"hooks": [HANDLER]}]}})
        agy = json.loads(self.antigravity.read_bytes())
        self.assertEqual(list(agy), ["letsagent-writing"])
        before = [path.read_bytes() for path in (*self.paths, self.antigravity)]
        self.install(writing_only=True)
        self.assertEqual([path.read_bytes() for path in (*self.paths, self.antigravity)], before)
        self.assertFalse((self.root / ".agentbench").exists())

    def test_first_install_creates_both_files_and_shell_prints_exact_instructions(self):
        report = self.install()
        self.assertCountEqual(report["installed"],
                              [".claude/settings.json", ".codex/hooks.json", ".agent/hooks.json"])
        self.assertIn("/hooks", report["notice"])
        self.assertIn(".agent/hooks.json", report["notice"])
        for path in self.paths:
            with self.subTest(settings=path.name):
                handlers = self.handlers(path)
                self.assertEqual(len(handlers), 2)
                command = next(h["command"] for h in handlers if h == HANDLER)
                result = subprocess.run(
                    ["/bin/sh", "-c", command],
                    cwd=self.root, check=True, input=b"{}", capture_output=True,
                )
                self.assertEqual(result.stderr, b"")
                self.assertEqual(result.stdout, json.dumps(PAYLOAD, separators=(",", ":")).encode() + b"\n")
                self.assertEqual(json.loads(result.stdout), PAYLOAD)
        agy = json.loads(self.antigravity.read_bytes())
        self.assertCountEqual(agy.keys(), ["letsagent", "letsagent-writing"])
        writing_cmd = agy["letsagent-writing"]["PreInvocation"][0]["command"]
        expected_agy = {"injectSteps": [{"systemMessage": {"systemMessage": REMINDER}}]}
        for payload, expected in ((b'{"invocationNum":0}', expected_agy),
                                  (b"{}", expected_agy),
                                  (b'{"invocationNum":1}', {}),
                                  (b'{"invocationNum":3}', {})):
            result = subprocess.run(
                ["/bin/sh", "-c", writing_cmd],
                cwd=self.root, check=True, input=payload, capture_output=True,
            )
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout), expected)
        for flat in ("SessionStart", "PreInvocation", "Stop"):
            self.assertEqual(len(agy["letsagent"][flat]), 1)
            self.assertTrue(agy["letsagent"][flat][0]["command"].endswith("hook --harness antigravity"))
        for grouped in ("PreToolUse", "PostToolUse"):
            self.assertEqual(agy["letsagent"][grouped][0]["matcher"], "*")
            self.assertTrue(
                agy["letsagent"][grouped][0]["hooks"][0]["command"].endswith("hook --harness antigravity")
            )
        self.assertEqual(list((self.root / ".agentbench").iterdir()), [self.root / ".agentbench/tools"])

    def test_removes_only_duplicate_commands_in_prompt_groups(self):
        before = {"type": "command", "command": "echo before"}
        after = {"type": "command", "command": "echo after"}
        stop = [{"hooks": [HANDLER]}]
        settings = {"custom": {"enabled": True}, "hooks": {
            "Stop": stop,
            EVENT: [{"hooks": [before, HANDLER]}, {"hooks": [HANDLER]},
                    {"hooks": [HANDLER, after]}],
        }}
        self.claude.parent.mkdir()
        self.claude.write_text(json.dumps(settings), encoding="utf-8")
        self.install()
        handlers = self.handlers(self.claude)
        managed = (HANDLER, self.lifecycle(self.claude))
        self.assertEqual([item for item in handlers if item not in managed], [before, after])
        updated = json.loads(self.claude.read_bytes())
        self.assertEqual(updated["custom"], settings["custom"])
        self.assertEqual(updated["hooks"]["Stop"][0], stop[0])
        self.assertTrue(all(group["hooks"] for group in updated["hooks"][EVENT]))
        self.assertEqual(len(self.handlers(self.codex)), 2)

    def test_reinstall_preserves_existing_format_and_unrelated_settings(self):
        self.install()
        for path in self.paths:
            settings = json.loads(path.read_bytes())
            settings["custom"] = "Use the existing spacing."
            path.write_text(json.dumps(settings, indent=4), encoding="utf-8")
        before = [path.read_bytes() for path in self.paths]
        for writing_only in (True, False):
            self.install(writing_only=writing_only)
            self.assertEqual([path.read_bytes() for path in self.paths], before)

    def test_existing_command_keeps_timeout_and_status_message(self):
        existing = {**HANDLER, "timeout": 20, "statusMessage": "Apply the writing reminder."}
        original = json.dumps({"hooks": {EVENT: [{"hooks": [existing]}]}}, indent=4).encode()
        for path in self.paths:
            path.parent.mkdir()
            path.write_bytes(original)
        self.install()
        for path in self.paths:
            groups = json.loads(path.read_bytes())["hooks"][EVENT]
            reminders = [h for g in groups for h in g["hooks"] if h.get("command") == COMMAND]
            self.assertEqual(reminders, [existing])

    def test_repair_restricted_reminder_preserves_timeout(self):
        expected = {**HANDLER, "timeout": 30}
        restricted = {**expected, "async": True, "once": True, "if": "example"}
        self.claude.parent.mkdir()
        self.claude.write_bytes(json.dumps({"hooks": {EVENT: [{"hooks": [restricted]}]}}).encode())
        self.install()
        groups = json.loads(self.claude.read_bytes())["hooks"][EVENT]
        self.assertIn({"hooks": [expected]}, groups)

    def test_filtered_duplicate_does_not_limit_the_reminder_or_change_its_neighbor(self):
        other = {"type": "command", "command": "echo local", "timeout": 10}
        group = {"matcher": "example", "hooks": [HANDLER, other]}
        self.codex.parent.mkdir()
        self.codex.write_text(json.dumps({"hooks": {EVENT: [group]}}), encoding="utf-8")
        self.install()
        groups = json.loads(self.codex.read_bytes())["hooks"][EVENT]
        self.assertIn({"matcher": "example", "hooks": [other]}, groups)
        self.assertIn({"hooks": [HANDLER]}, groups)
        self.handlers(self.codex)

    def test_invalid_configuration_blocks_both_writes_in_either_order(self):
        for path in self.paths:
            path.parent.mkdir()
        invalid = (
            b"{", b"[]", b'{"hooks":null}', b'{"hooks":{},"hooks":{}}',
            b'{"hooks":{"UserPromptSubmit":{}}}', b'{"hooks":{"UserPromptSubmit":[{}]}}',
            b'{"hooks":{"UserPromptSubmit":[{"hooks":[null]}]}}',
        )
        for malformed, valid in (self.paths, self.paths[::-1]):
            for value in invalid:
                with self.subTest(path=malformed.name, invalid=value):
                    malformed.write_bytes(value)
                    valid.write_bytes(b'{"keep":true}')
                    for writing_only in (True, False):
                        self.install(success=False, writing_only=writing_only)
                        self.assertEqual(malformed.read_bytes(), value)
                        self.assertEqual(valid.read_bytes(), b'{"keep":true}')

    def test_linked_file_and_directory_cannot_redirect_settings(self):
        outside = self.fixture / "outside"
        outside.mkdir()
        for path in self.paths:
            target = outside / path.name
            target.write_bytes(b"{}")
            other = self.codex if path == self.claude else self.claude
            with self.subTest(path=path.name):
                path.parent.symlink_to(outside, target_is_directory=True)
                self.install(success=False)
                self.assertEqual(target.read_bytes(), b"{}")
                self.assertFalse(other.exists())
                path.parent.unlink()
                path.parent.mkdir()
                path.symlink_to(target)
                self.install(success=False)
                self.assertEqual(target.read_bytes(), b"{}")
                self.assertFalse(other.exists())
                path.unlink()
                path.parent.rmdir()

    def test_existing_letsagent_writing_and_local_handlers_keep_their_order(self):
        self.install()
        local = {"type": "command", "command": "echo keep"}
        for path in self.paths:
            settings = json.loads(path.read_bytes())
            settings["hooks"][EVENT] = [
                {"hooks": [self.lifecycle(path)]}, {"hooks": [HANDLER]}, {"hooks": [local]},
            ]
            path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        before = [path.read_bytes() for path in self.paths]
        self.install()
        self.assertEqual([path.read_bytes() for path in self.paths], before)

    def test_upgrade_projects_with_either_hook_preserves_both(self):
        for path in self.paths:
            path.parent.mkdir()
            existing = HANDLER if path == self.claude else self.lifecycle(path)
            settings = {"hooks": {EVENT: [{"hooks": [existing]}]}}
            path.write_bytes(json.dumps(settings).encode())
        self.install()
        before = [path.read_bytes() for path in self.paths]
        for path in self.paths:
            self.assertEqual(len(self.handlers(path)), 2)
        self.install()
        self.assertEqual([path.read_bytes() for path in self.paths], before)

    def check_install_order(self, writing_first):
        self.install(writing_only=writing_first)
        if writing_first:
            self.assertFalse((self.root / ".agentbench").exists())
        self.install(writing_only=not writing_first)
        self.assertTrue((self.root / ".agentbench/tools/letsagent.py").is_file())
        before = [path.read_bytes() for path in self.paths]
        self.install(writing_only=writing_first)
        self.install(writing_only=not writing_first)
        self.assertEqual([path.read_bytes() for path in self.paths], before)
        for path in self.paths:
            self.assertEqual(len(self.handlers(path)), 2)

    def test_writing_only_then_full_install(self):
        self.check_install_order(True)

    def test_full_then_writing_only_install(self):
        self.check_install_order(False)

    def test_antigravity_preserves_unrelated_hooks_and_is_idempotent(self):
        other = {"PreInvocation": [{"type": "command", "command": "echo keep"}]}
        self.antigravity.parent.mkdir()
        self.antigravity.write_text(json.dumps({"custom-hook": other}, indent=4), encoding="utf-8")
        self.install(writing_only=True)
        first = json.loads(self.antigravity.read_bytes())
        self.assertEqual(first["custom-hook"], other)
        self.assertIn("letsagent-writing", first)
        self.assertNotIn("letsagent", first)
        self.install()
        full = self.antigravity.read_bytes()
        data = json.loads(full)
        self.assertEqual(data["custom-hook"], other)
        self.assertIn("letsagent", data)
        self.assertIn("letsagent-writing", data)
        self.install()
        self.assertEqual(self.antigravity.read_bytes(), full)
        self.install(writing_only=True)
        self.assertEqual(self.antigravity.read_bytes(), full)
