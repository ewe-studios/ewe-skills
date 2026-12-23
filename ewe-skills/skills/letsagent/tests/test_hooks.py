"""Exercise real project settings and the installed command in temporary repositories."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from session_fixture import git_directory, linked_checkout

SKILL = Path(__file__).resolve().parents[1]
ENTRY = SKILL / "scripts/letsagent.py"
GUIDES = ("main-agent.md", "worker-agent.md", "state-writer.md")


class Hooks(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="project path ")
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.root = linked_checkout(self.root)
        self.config = {"codex": self.root / ".codex/hooks.json",
                       "claude": self.root / ".claude/settings.json"}
        bench = self.root / ".workbenches/demo"
        bench.mkdir(parents=True)
        for name in ("GOAL", "WORKBENCH", "progress", "learnings"):
            (bench / f"{name}.md").write_text("Test")
        self.directory = self.root / ".agentbench/demo"

    def run_command(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", ENTRY, *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr + result.stdout)
        if success:
            return json.loads(result.stdout)

    def begin(self, product):
        self.run_command("begin", "--workbench", "demo", "--session", "current",
                         "--harness", product)

    def event(self, product, name, session="current", **values):
        groups = json.loads(self.config[product].read_text())["hooks"][name]
        commands = [h["command"] for group in groups for h in group["hooks"]
                    if h.get("command", "").endswith(f'hook --harness {product}')]
        self.assertEqual(len(commands), 1)
        cmd = commands[0]
        payload = dict(values, hook_event_name=name, session_id=session, cwd=str(self.root))
        result = subprocess.run(cmd, cwd=self.root / ".workbenches", shell=True,
                                input=json.dumps(payload), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def registry(self):
        return json.loads((self.directory / "agents.json").read_text())

    def assert_role_guides(self, source=SKILL):
        for filename in GUIDES:
            with self.subTest(guide=filename):
                original = source / "agents" / filename
                installed = self.root / ".agentbench/tools/agents" / filename
                self.assertEqual(installed.read_bytes(), original.read_bytes())

    def test_role_guides_have_one_source_in_the_skill(self):
        repository = SKILL.parents[2]
        for filename in GUIDES:
            with self.subTest(guide=filename):
                source = SKILL / "agents" / filename
                self.assertTrue(source.is_file())
                self.assertFalse(source.is_symlink())
                self.assertFalse((repository / "agents" / filename).is_file())

    def test_managed_upgrade_refreshes_all_role_guides(self):
        previous = self.root / "previous"
        for directory in ("scripts", "templates"):
            shutil.copytree(SKILL / directory, previous / directory)
        shutil.copytree(SKILL.parent / "letsbegin/templates", previous.parent / "letsbegin/templates")
        (previous / "agents").mkdir()
        for filename in GUIDES:
            (previous / "agents" / filename).write_text(f"Previous guide for {filename}.\n")
        subprocess.run([sys.executable, "-B", previous / "scripts/letsagent.py", "install"],
                       cwd=self.root, check=True, capture_output=True)
        self.assert_role_guides(previous)
        self.run_command("install")
        self.assert_role_guides()
        self.run_command("install")
        self.assert_role_guides()

    def test_installer_preserves_local_role_edits_and_original_fingerprints(self):
        self.run_command("install")
        tools = self.root / ".agentbench/tools"
        marker = tools / ".letsagent.json"
        fingerprints = marker.read_bytes()
        for filename in GUIDES:
            with self.subTest(guide=filename):
                installed = tools / "agents" / filename
                original = installed.read_bytes()
                edited = original + b"\nKeep local instructions.\n"
                installed.write_bytes(edited)
                self.run_command("install", success=False)
                self.assertEqual(installed.read_bytes(), edited)
                self.assertEqual(marker.read_bytes(), fingerprints)
                installed.write_bytes(original)

    def test_preserves_project_settings_and_reinstalls(self):
        other = {"hooks": [{"type": "command", "command": "echo existing"}]}
        for path in self.config.values():
            path.parent.mkdir()
            path.write_text(json.dumps({"custom": True, "hooks": {"Stop": [other]}}))
        self.begin("codex")
        self.assert_role_guides()
        self.assertFalse((self.root / ".agentbench/tools/pointer.py").exists())
        snapshot = [p.read_bytes() for p in self.config.values()]
        self.begin("codex")
        self.assertEqual(snapshot, [p.read_bytes() for p in self.config.values()])
        for path in self.config.values():
            settings = json.loads(path.read_text())
            self.assertTrue(settings["custom"])
            self.assertEqual(settings["hooks"]["Stop"][0], other)
            self.assertEqual(len(settings["hooks"]["Stop"]), 2)
        self.assert_role_guides()

    def test_rejects_bad_second_config_before_writing(self):
        path = self.config["claude"]
        path.parent.mkdir()
        for bad in ("{", '{"hooks":{"Stop":[{}]}}', '{"hooks":null}', '{"a":0,"a":1}'):
            path.write_text(bad)
            self.run_command("install", success=False)
            self.assertEqual(path.read_text(), bad)
            self.assertFalse(self.config["codex"].exists())
            self.assertFalse((self.root / ".agent/hooks.json").exists())
            self.assertFalse((self.root / ".agentbench/tools").exists())

    def test_rejects_symbolic_link(self):
        self.config["codex"].parent.symlink_to(git_directory(self.root))
        self.run_command("install", success=False)
        self.assertFalse((git_directory(self.root) / "hooks.json").exists())

    def test_claude_worker_has_bounded_reminder_and_no_automatic_completion(self):
        self.begin("claude")
        worker = dict(agent_id="worker-1", agent_type="general-purpose")
        for _ in range(2):
            start = self.event("claude", "SubagentStart", **worker)
            self.assertIn("worker-agent.md", start["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(len(self.registry()["agents"]), 1)
        self.assertEqual(self.registry()["coordination"]["sequence"], 1)
        self.event("claude", "PostToolUse", tool_name="Write", **worker)
        stop = self.event("claude", "SubagentStop", **worker)
        self.assertEqual(stop["decision"], "block")
        self.assertEqual(self.event("claude", "SubagentStop", stop_hook_active=True, **worker), {})
        self.assertNotEqual(next(iter(self.registry()["agents"].values()))["status"], "completed")

    def test_codex_discussion_and_maintenance(self):
        self.begin("codex")
        before = self.registry()
        self.assertIn("main-agent.md", str(self.event("codex", "SessionStart", session="other")))
        self.assertEqual(self.event("codex", "UserPromptSubmit", session="other", prompt="hello"), {})
        self.assertEqual(before, self.registry())
        self.assertIn("main-agent.md", str(self.event("codex", "SessionStart")))
        self.event("codex", "UserPromptSubmit", prompt="Use the new requirement")
        self.assertEqual(self.event("codex", "Stop")["decision"], "block")
        self.run_command("checkpoint", "--workbench", "demo", "--session", "current",
                         "--note", "Use the new requirement.")
        tool = {"command": "python3 .agentbench/tools/letsagent.py checkpoint --note test"}
        self.assertEqual(self.event("codex", "PostToolUse", tool_name="shell", tool_input=tool), {})
        self.assertEqual(self.event("codex", "Stop"), {})
        self.assertIn("Use the new requirement", (self.directory / "main-agent.md").read_text())
        self.assertNotIn("last_prompt", self.registry())
        self.event("codex", "PreCompact")
        self.event("codex", "PostCompact")
        self.event("codex", "SessionEnd")
        self.assertEqual(self.registry()["main_agent"]["status"], "paused")

    def test_state_writer_cannot_start_another_writer(self):
        self.begin("claude")
        self.run_command("register", "--workbench", "demo", "--session", "current",
                         "--name", "writer", "--role", "state-writer", "--agent-id", "sw")
        start = self.event("claude", "SubagentStart", agent_id="sw")
        self.assertIn("state-writer.md", str(start))
        self.assertEqual(self.event("claude", "PostToolUse", agent_id="sw", tool_name="Write"), {})
        self.assertEqual(self.event("claude", "SubagentStop", agent_id="sw"), {})

    def test_install_without_native_environment(self):
        self.run_command("install")
        for product in self.config:
            output = self.event(product, "UserPromptSubmit", session="native-session",
                                prompt="letsagent begin demo")
            self.assertIn("native-session", output["hookSpecificOutput"]["additionalContext"])
        self.assertFalse(self.directory.exists())

    def test_no_change_round_trip(self):
        self.begin("codex")
        before = self.registry()
        self.event("codex", "UserPromptSubmit", prompt="What is the status?")
        self.run_command("checkpoint", "--workbench", "demo", "--session", "current", "--current")
        self.assertEqual(self.event("codex", "Stop"), {})
        self.assertEqual(self.registry(), before)

    def test_worker_reservation_marks_main_pending(self):
        self.begin("codex")
        self.run_command("register", "--workbench", "demo", "--session", "current",
                         "--name", "gallery", "--assignment", "Check the gallery")
        self.event("codex", "SubagentStart", agent_id="gallery-native")
        self.assertTrue(self.registry()["main_agent"]["pending"])
        self.assertEqual(self.registry()["agents"]["gallery"]["agent_id"], "gallery-native")
        self.assertIn("Check the gallery", (self.directory / "workers/gallery.md").read_text())

    def test_writer_reservation_does_not_capture_specialized_workers(self):
        self.begin("claude")
        self.run_command("register", "--workbench", "demo", "--session", "current",
                         "--name", "writer", "--role", "state-writer")
        response = self.event("claude", "SubagentStart", agent_id="a", agent_type="Explore")
        self.assertIn("worker-agent.md", str(response))
        self.assertIsNone(self.registry()["agents"]["writer"]["agent_id"])
        response = self.event("claude", "SubagentStart", agent_id="b", agent_type="state-writer")
        self.assertIn("state-writer.md", str(response))
        self.assertEqual(self.registry()["agents"]["writer"]["agent_id"], "b")

    def test_stale_event_does_not_bind_new_reservation(self):
        self.begin("codex")
        self.event("codex", "SubagentStart", agent_id="obsolete")
        self.run_command("resume", "--workbench", "demo", "--session", "other",
                         "--harness", "codex", "--takeover")
        self.run_command("register", "--workbench", "demo", "--session", "other",
                         "--name", "new-worker")
        before = self.registry()
        self.assertEqual(self.event("codex", "SubagentStart", session="other", agent_id="obsolete"), {})
        self.assertEqual(self.registry(), before)

    def test_local_tool_changes_survive_update(self):
        self.run_command("install")
        script = self.root / ".agentbench/tools/hooks.py"
        script.write_text("# My local change")
        self.run_command("install", success=False)
        self.assertEqual(script.read_text(), "# My local change")

    def test_sole_writer_receives_parent_command_without_recursive_reminders(self):
        self.begin("claude")
        self.run_command("register", "--workbench", "demo", "--session", "current",
                         "--name", "supervisor", "--agent-id", "supervisor-1")
        self.run_command("register", "--workbench", "demo", "--session", "current",
                         "--name", "scribe", "--role", "state-writer", "--parent", "supervisor")
        worker = dict(agent_id="scribe-1", agent_type="general-purpose")
        response = self.event("claude", "SubagentStart", **worker)
        text = response["hookSpecificOutput"]["additionalContext"]
        self.assertIn("--name supervisor --writer scribe --revision 0", text)
        self.assertIn("Never start another writer", text)
        self.assertEqual(self.event("claude", "PostToolUse", tool_name="Edit", **worker), {})
        self.run_command("checkpoint", "--workbench", "demo", "--session", "current",
                         "--name", "supervisor", "--writer", "scribe", "--revision", "0",
                         "--note", "Next, check the gallery.")
        self.assertEqual(self.event("claude", "SubagentStop", **worker), {})
        self.assertEqual(self.event("claude", "SubagentStop", agent_id="supervisor-1"), {})
        self.assertIn("Next, check the gallery.", (self.directory / "workers/supervisor.md").read_text())

    def agy_event(self, name, session="current", **values):
        entry = json.loads((self.root / ".agent/hooks.json").read_text())["letsagent"][name]
        if entry and "hooks" in entry[0]:
            commands = [h["command"] for group in entry for h in group["hooks"]
                        if h.get("command", "").endswith("hook --harness antigravity")]
        else:
            commands = [h["command"] for h in entry
                        if h.get("command", "").endswith("hook --harness antigravity")]
        self.assertEqual(len(commands), 1)
        payload = dict(values, hookEventName=name, conversationId=session, cwd=str(self.root))
        result = subprocess.run(commands[0], cwd=self.root / ".workbenches", shell=True,
                                input=json.dumps(payload), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def test_overtake_aliases_do_not_change_the_owner_or_pending_state(self):
        self.begin("codex")
        before = self.registry()
        for prompt in ("letsagent overtake demo", "letsbegin overtake demo", "/ewe-skills:lets-begin overtake demo"):
            result = self.event("codex", "UserPromptSubmit", prompt=prompt)
            self.assertIn("verified target conversation", str(result))
        self.assertEqual(self.registry(), before)

    def test_antigravity_events_and_protojson_responses(self):
        self.begin("antigravity")
        before = self.registry()
        unknown_start = self.agy_event("SessionStart", session="other")
        self.assertIn("main-agent.md", unknown_start["injectSteps"][0]["systemMessage"]["systemMessage"])
        self.assertEqual(self.agy_event("PreInvocation", session="other", lastUserInput="hello", invocationNum=0), {})
        bound_hint = self.agy_event("PreInvocation", session="other",
                                    lastUserInput="letsagent begin demo", invocationNum=0)
        self.assertIn("other", bound_hint["injectSteps"][0]["systemMessage"]["systemMessage"])
        self.assertEqual(before, self.registry())

        start = self.agy_event("SessionStart")
        self.assertIn("main-agent.md", start["injectSteps"][0]["systemMessage"]["systemMessage"])
        self.assertEqual(self.agy_event("PreInvocation", lastUserInput="Follow-up step", invocationNum=1), {})
        self.assertEqual(self.agy_event("Stop", continuationActive=False), {})

        prompt = self.agy_event("PreInvocation", lastUserInput="Use the new requirement", invocationNum=0)
        self.assertIn("checkpoint", prompt["injectSteps"][0]["systemMessage"]["systemMessage"])
        stop = self.agy_event("Stop", continuationActive=False)
        self.assertEqual(stop["decision"], "continue")
        self.assertIn("checkpoint", stop["reason"])
        self.assertEqual(self.agy_event("Stop", continuationActive=True), {})
        self.assertEqual(self.agy_event("PreToolUse", toolName="Write"), {})

        self.run_command("checkpoint", "--workbench", "demo", "--session", "current",
                         "--note", "Use the new requirement.")
        tool = {"command": "python3 .agentbench/tools/letsagent.py checkpoint --note test"}
        self.assertEqual(self.agy_event("PostToolUse", toolName="run_command", toolInput=tool), {})
        self.assertEqual(self.agy_event("Stop", continuationActive=False), {})
        self.assertEqual(self.agy_event("PostToolUse", toolName="write_file", toolInput={"file_path": "app.py"}), {})
        self.assertEqual(self.agy_event("Stop", continuationActive=False)["decision"], "continue")
        overtake = self.agy_event("PreInvocation", lastUserInput="letsagent overtake demo", invocationNum=0)
        self.assertIn("verified target conversation", overtake["injectSteps"][0]["systemMessage"]["systemMessage"])
