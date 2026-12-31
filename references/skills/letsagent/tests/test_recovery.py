"""Recover a supervised assignment tree through the installed commands and Git."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from session_fixture import linked_checkout

SKILL = Path(__file__).resolve().parents[1]


class RecoveryTests(unittest.TestCase):
    def command(self, *args):
        result = subprocess.run(args, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return result.stdout

    def agent(self, command, *args):
        return json.loads(self.command(sys.executable, self.script, command, "--workbench",
                                       "demo", "--session", self.session, *args))

    def event(self, product, event, session=None, **extra):
        settings = ".codex/hooks.json" if product == "codex" else ".claude/settings.json"
        groups = json.loads((self.root / settings).read_text())["hooks"][event]
        commands = [h["command"] for group in groups for h in group["hooks"]
                    if h.get("command", "").endswith(f'hook --harness {product}')]
        self.assertEqual(len(commands), 1)
        handler = commands[0]
        payload = dict(session_id=session or self.session, hook_event_name=event,
                       cwd=str(self.root), **extra)
        if product == "codex":
            payload["turn_id"] = "turn-001"
        result = subprocess.run(handler, shell=True, cwd=self.root,
                                input=json.dumps(payload), text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def recover(self, source, target):
        with tempfile.TemporaryDirectory(dir=SKILL / "tests") as directory:
            base = Path(directory)
            self.root = base / "project"
            self.root.mkdir()
            remote = base / "remote"
            self.root = linked_checkout(self.root, "project")
            self.command("git", "config", "user.name", "Test")
            self.command("git", "config", "user.email", "test@example.invalid")
            self.command("git", "config", "commit.gpgsign", "false")
            self.command("git", "init", "--bare", "-b", "project", remote)
            self.command("git", "remote", "add", "origin", remote)
            work = self.root / ".workbenches/demo"
            work.mkdir(parents=True)
            for name in ("GOAL", "WORKBENCH", "learnings", "progress"):
                (work / f"{name}.md").write_text("Verify gallery.")
            self.session = "original"
            self.script = SKILL / "scripts/letsagent.py"
            self.agent("begin", "--harness", source)
            self.script = self.root / ".agentbench/tools/letsagent.py"
            self.assertIn("main-agent.md", str(self.event(source, "SessionStart", source="startup")))
            self.event(source, "UserPromptSubmit", prompt="Keep the current gallery.")
            self.assertEqual(self.event(source, "Stop")["decision"], "block")
            self.agent("register", "--name", "lead")
            start = self.event(source, "SubagentStart", agent_id="one", agent_type="worker")
            self.assertIn("workers/lead.md", str(start))
            for worker in ("mac", "linux"):
                self.agent("register", "--name", worker, "--parent", "lead")
                start = self.event(source, "SubagentStart", agent_id=worker, agent_type="worker")
                self.assertIn(f"workers/{worker}.md", str(start))
                self.event(source, "PostToolUse", agent_id=worker, tool_name="Write",
                           tool_input={"file_path": "gallery"})
                stop = self.event(source, "SubagentStop", agent_id=worker, agent_type="worker")
                self.assertEqual(stop["decision"], "block")
            self.agent("checkpoint", "--note", "Keep the current gallery.")
            self.agent("checkpoint", "--name", "mac", "--note", "All pass.",
                       "--status", "completed", "--evidence", "131 checks pass.")
            self.agent("checkpoint", "--name", "linux", "--note", "Check browser.",
                       "--status", "blocked")
            self.assertEqual(self.event(source, "Stop"), {})
            self.assertEqual(self.event(source, "SubagentStop", agent_id="linux"), {})
            self.assertEqual(self.command("git", "ls-files"), "")
            (self.root / "gallery").write_text("Saved work")
            self.agent("commit", "-m", "Save the gallery", "gallery",
                       ".claude/settings.json", ".codex/hooks.json", ".agent/hooks.json")
            self.agent("verify-remote")
            self.command("git", "clone", "--no-local", remote, base / "replacement")
            self.root = linked_checkout(base / "replacement", "project", cloned=True)
            self.script = self.root / ".agentbench/tools/letsagent.py"
            self.session = "replacement"
            self.assertEqual((self.root / "gallery").read_text(), "Saved work")
            self.assertTrue((self.root / ".workbenches/demo/GOAL.md").exists())
            response = self.agent("resume", "--harness", target, "--takeover")
            self.assertEqual(set(response["resume"]), {"lead", "linux"})
            bench = self.root / ".agentbench/demo"
            self.assertIn("Check browser.", (bench / "workers/linux.md").read_text())
            self.assertIn("Keep the current gallery.", (bench / "main-agent.md").read_text())
            snapshot = (bench / "agents.json").read_bytes()
            stale = self.event(source, "SessionStart", session="original", source="resume")
            self.assertNotIn(".agentbench/demo", str(stale))
            self.assertEqual(self.event(source, "SessionEnd", session="original"), {})
            self.assertEqual(self.event(source, "SubagentStop", session="original", agent_id="linux"), {})
            self.assertEqual(snapshot, (bench / "agents.json").read_bytes())
            self.assertIn("main-agent.md", str(self.event(target, "SessionStart", source="resume")))
            state = json.loads((bench / "agents.json").read_text())
            self.assertEqual(state["main_agent"]["harness"], target)
            self.assertEqual(state["agents"]["mac"]["status"], "completed")
            for name in ("mac", "linux"):
                self.assertEqual(state["agents"][name]["parent"], "lead")

            self.agent("register", "--name", "lead", "--agent-id", "lead-2")
            self.agent("register", "--name", "linux", "--parent", "lead")
            rebound = self.event(target, "SubagentStart", agent_id="linux-2", agent_type="worker")
            self.assertIn("workers/linux.md", str(rebound))
            self.event(target, "PostToolUse", agent_id="linux-2", tool_name="Write")
            self.assertIn("linux", self.agent("close", "--force")["remaining"])
            for name in ("linux", "lead"):
                self.agent("checkpoint", "--name", name, "--status", "paused", "--note", "Pause.")
            closed = self.agent("close", "--force")
            self.assertEqual(closed["status"], "destroyed")
            self.assertEqual(closed["workbench_status"], "closed")
            self.assertIn("status: closed\n", (self.root / ".workbenches/demo/WORKBENCH.md").read_text())
            self.command("git", "config", "user.name", "Test")
            self.command("git", "config", "user.email", "test@example.invalid")
            self.command("git", "config", "commit.gpgsign", "false")
            self.agent("commit", "-m", "Save remaining assignments")
            self.agent("verify-remote")

    def test_claude_to_codex(self):
        self.recover("claude", "codex")

    def agy_event(self, event, session=None, **extra):
        entry = json.loads((self.root / ".agent/hooks.json").read_text())["letsagent"][event]
        if entry and "hooks" in entry[0]:
            commands = [h["command"] for group in entry for h in group["hooks"]
                        if h.get("command", "").endswith("hook --harness antigravity")]
        else:
            commands = [h["command"] for h in entry
                        if h.get("command", "").endswith("hook --harness antigravity")]
        self.assertEqual(len(commands), 1)
        payload = dict(conversationId=session or self.session, hookEventName=event,
                       cwd=str(self.root), **extra)
        result = subprocess.run(commands[0], shell=True, cwd=self.root,
                                input=json.dumps(payload), text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_codex_to_claude(self):
        self.recover("codex", "claude")

    def test_takeover_between_codex_antigravity_and_claude(self):
        with tempfile.TemporaryDirectory(dir=SKILL / "tests") as directory:
            base = Path(directory)
            self.root = base / "project"
            self.root.mkdir()
            remote = base / "remote"
            self.root = linked_checkout(self.root, "project")
            self.command("git", "config", "user.name", "Test")
            self.command("git", "config", "user.email", "test@example.invalid")
            self.command("git", "config", "commit.gpgsign", "false")
            self.command("git", "init", "--bare", "-b", "project", remote)
            self.command("git", "remote", "add", "origin", remote)
            work = self.root / ".workbenches/demo"
            work.mkdir(parents=True)
            for name in ("GOAL", "WORKBENCH", "learnings", "progress"):
                (work / f"{name}.md").write_text("Verify gallery.")
            self.session = "codex-1"
            self.script = SKILL / "scripts/letsagent.py"
            self.agent("begin", "--harness", "codex")
            self.script = self.root / ".agentbench/tools/letsagent.py"
            self.agent("register", "--name", "lead", "--agent-id", "lead-1")
            self.agent("checkpoint", "--note", "Keep the current gallery.")
            self.agent("commit", "-m", "Save codex session",
                       ".claude/settings.json", ".codex/hooks.json", ".agent/hooks.json")

            self.command("git", "clone", "--no-local", remote, base / "agy-clone")
            self.root = linked_checkout(base / "agy-clone", "project", cloned=True)
            self.script = self.root / ".agentbench/tools/letsagent.py"
            self.session = "agy-1"
            resumed = self.agent("resume", "--harness", "antigravity", "--takeover")
            self.assertEqual(resumed["resume"], ["lead"])
            start = self.agy_event("SessionStart")
            self.assertIn("main-agent.md", start["injectSteps"][0]["systemMessage"]["systemMessage"])
            self.agy_event("PreInvocation", lastUserInput="Continue lead work", invocationNum=0)
            self.assertEqual(self.agy_event("Stop", continuationActive=False)["decision"], "continue")
            self.agent("checkpoint", "--note", "Antigravity took over.")
            self.assertEqual(self.agy_event("Stop", continuationActive=False), {})
            self.command("git", "config", "user.name", "Test")
            self.command("git", "config", "user.email", "test@example.invalid")
            self.command("git", "config", "commit.gpgsign", "false")
            self.agent("commit", "-m", "Save antigravity session")

            self.command("git", "clone", "--no-local", remote, base / "claude-clone")
            self.root = linked_checkout(base / "claude-clone", "project", cloned=True)
            self.script = self.root / ".agentbench/tools/letsagent.py"
            self.session = "claude-1"
            resumed = self.agent("resume", "--harness", "claude", "--takeover")
            self.assertEqual(resumed["resume"], ["lead"])
            state = json.loads((self.root / ".agentbench/demo/agents.json").read_text())
            self.assertEqual(state["main_agent"]["harness"], "claude")
            self.assertIn("Antigravity took over.",
                          (self.root / ".agentbench/demo/main-agent.md").read_text())
