"""Exercise installed commands in temporary linked worktrees, including stale checkouts."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
ENTRY = SKILL / "scripts/letsagent.py"


class Routing(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="routing project's ")
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name) / "primary"
        self.project.mkdir()
        self.git(self.project, "init", "-b", "master")
        self.git(self.project, "config", "user.name", "Test")
        self.git(self.project, "config", "user.email", "test@example.invalid")
        self.git(self.project, "config", "commit.gpgsign", "false")
        self.git(self.project, "commit", "--allow-empty", "-m", "Base")
        self.main = self.tree("gallery")
        self.tool = self.main / ".agentbench/tools/letsagent.py"
        self.registry = self.main / ".agentbench/demo/agents.json"

    def tree(self, name, start="master"):
        path = self.project / ".worktrees" / name
        self.git(self.project, "worktree", "add", "-b", name, path, start)
        return path

    def git(self, cwd, *args):
        return subprocess.check_output(["git", *args], cwd=cwd, text=True, stderr=subprocess.STDOUT).strip()

    def run_cli(self, cwd, command, *options, session="owner", root=None, fail=False, entry=ENTRY):
        argv = [sys.executable, "-B", entry]
        if root:
            argv.extend(["--root", root])
        argv.append(command)
        if command != "install":
            argv.extend(["--workbench", "demo", "--session", session])
        if command in ("begin", "resume", "overtake"):
            argv.extend(["--harness", "codex"])
        result = subprocess.run([*argv, *options], cwd=cwd, capture_output=True, text=True,
                                env={**os.environ, "CODEX_THREAD_ID": session})
        self.assertEqual(result.returncode, int(fail), result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr if fail else json.loads(result.stdout)

    def command(self, event):
        settings = json.loads((self.main / ".codex/hooks.json").read_bytes())
        groups = settings["hooks"][event]
        return next(item["command"] for group in groups for item in group["hooks"]
                    if item["command"].endswith("hook --harness codex"))

    def hook(self, cwd, event, fail=False, **fields):
        payload = dict(hook_event_name=event, session_id="owner", cwd=str(cwd), **fields)
        outcome = subprocess.run(self.command(event), cwd=cwd, shell=True, text=True, capture_output=True,
                                 input=json.dumps(payload))
        self.assertEqual(outcome.returncode, int(fail), outcome.stderr + outcome.stdout)
        return outcome.stderr if fail else json.loads(outcome.stdout)

    def test_reject_primary_master_mismatched_branch_and_detached_head(self):
        for command in ("begin", "resume", "install", "overtake"):
            self.run_cli(self.project, command, fail=True)
        self.git(self.project, "switch", "-c", "primary")
        self.run_cli(self.project, "begin", fail=True)
        self.run_cli(self.main, "begin", root=self.project, fail=True)
        self.git(self.main, "switch", "master")
        self.run_cli(self.main, "begin", fail=True)
        self.git(self.main, "switch", "-c", "mismatch")
        self.run_cli(self.main, "begin", fail=True)
        self.git(self.main, "switch", "--detach")
        self.run_cli(self.main, "begin", fail=True)
        for path in (self.main, self.project):
            for folder in (".agentbench", ".codex", ".claude"):
                self.assertFalse((path / folder).exists())
        self.assertFalse((self.project / ".git/letsagent-hook.py").exists())

    def test_real_dispatcher_in_sibling_without_tools_and_with_stale_copy(self):
        nested = self.main / "subdirectory"
        nested.mkdir()
        self.run_cli(nested, "begin")
        sibling = self.tree("browser")
        child = sibling / "inner"
        child.mkdir()
        result = self.hook(child, "SubagentStart", agent_id="one")
        self.assertIn(str(self.tool.parent), result["hookSpecificOutput"]["additionalContext"])
        agent = next(iter(json.loads(self.registry.read_bytes())["agents"].values()))
        self.assertEqual(agent["worktree_path"], ".worktrees/browser")
        self.assertFalse((sibling / ".agentbench").exists())
        record = self.registry.parent / agent["record"]
        self.assertIn("Worktree: .worktrees/browser", record.read_text())
        self.run_cli(child, "checkpoint", "--name", agent["name"], "--note", "First report", entry=self.tool)
        self.assertIn("First report", record.read_text())
        stale = sibling / ".agentbench/tools/letsagent.py"
        stale.parent.mkdir(parents=True)
        stale.write_text("raise RuntimeError('Stale copy')")
        self.hook(child, "PostToolUse", agent_id="one", tool_name="Edit")
        self.assertFalse((sibling / ".agentbench/demo").exists())
        self.assertFalse((self.project / ".agentbench").exists())
        self.assertNotIn(str(self.project), self.registry.read_text())

    def test_wrong_worker_checkout_and_conflicting_owner_do_not_write(self):
        self.run_cli(self.main, "begin")
        sibling = self.tree("browser")
        self.run_cli(self.main, "register", "--name", "worker", "--agent-id", "one", "--worktree", ".")
        original = self.registry.read_bytes()
        self.run_cli(sibling, "checkpoint", "--name", "worker", "--note", "wrong", fail=True)
        self.run_cli(sibling, "checkpoint", "--note", "wrong", fail=True)
        self.hook(sibling, "PostToolUse", agent_id="one", fail=True)
        self.run_cli(sibling, "begin", session="second", fail=True)
        self.assertEqual(original, self.registry.read_bytes())
        self.assertFalse((sibling / ".agentbench").exists())

    def test_upgrade_preserves_neighbors_and_replaces_only_the_old_command(self):
        old = ('python3 -B "$(git rev-parse --show-toplevel)/.agentbench/tools/letsagent.py" '
               'hook --harness codex')
        local = {"type": "command", "command": "echo keep"}
        handlers = [local, {"type": "command", "command": old, "timeout": 18}]
        config = self.main / ".codex/hooks.json"
        config.parent.mkdir()
        config.write_text(json.dumps({"hooks": {"Stop": [{"hooks": handlers}]}}))
        self.run_cli(self.main, "install")
        once = config.read_bytes()
        self.run_cli(self.main, "install")
        self.assertEqual(config.read_bytes(), once)
        upgraded = json.loads(once)["hooks"]["Stop"][0]["hooks"]
        self.assertEqual(upgraded[0], local)
        self.assertEqual(upgraded[1]["timeout"], 18)
        self.assertIn("letsagent-hook.py", upgraded[1]["command"])
        self.assertNotIn(old, str(upgraded))

    def test_concurrent_updates_reach_one_registry(self):
        self.run_cli(self.main, "begin")
        sibling = self.tree("browser")
        self.run_cli(self.main, "register", "--name", "worker", "--agent-id", "one",
                     "--worktree", ".worktrees/browser")
        def report(note):
            return self.run_cli(sibling, "checkpoint", "--name", "worker", "--note", note, entry=self.tool)
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(report, ("First note", "Other note")))
        record = (self.registry.parent / "workers/worker.md").read_text()
        self.assertIn("First note", record)
        self.assertIn("Other note", record)
        self.assertFalse((sibling / ".agentbench").exists())

    def test_branch_switch_blocks_writes_and_publication(self):
        self.run_cli(self.main, "begin")
        before = self.registry.read_bytes()
        self.git(self.main, "switch", "-c", "another")
        self.run_cli(self.main, "checkpoint", "--note", "wrong", fail=True)
        self.run_cli(self.main, "commit", "-m", "wrong", fail=True)
        self.run_cli(self.main, "verify-remote", fail=True)
        self.run_cli(self.main, "cleanup", "--apply", "--idle", fail=True)
        self.hook(self.main, "UserPromptSubmit", fail=True)
        self.assertEqual(before, self.registry.read_bytes())
        self.assertEqual(self.git(self.main, "log", "-1", "--format=%s"), "Base")

    def test_resume__authorized_move__updates_route_and_preserves_history(self) -> None:
        self.run_cli(self.main, "begin")
        self.run_cli(self.main, "checkpoint", "--note", "Keep this handover.")
        self.git(self.main, "add", ".")
        self.git(self.main, "commit", "-m", "Save assignment")
        routes = self.project / ".git/letsagent-routes.json"
        original = routes.read_bytes()
        moved = self.main.with_name("demo")
        self.git(self.main, "branch", "-m", "demo")
        self.git(self.project, "worktree", "move", self.main, moved)
        self.run_cli(moved, "resume", fail=True)
        self.main.mkdir()
        self.run_cli(moved, "resume", "--takeover", fail=True)
        self.main.rmdir()
        self.assertEqual(routes.read_bytes(), original)
        self.assertEqual(self.git(moved, "status", "--porcelain"), "")

        result = self.run_cli(moved, "resume", "--takeover", session="new")
        self.assertEqual(result["main_agent"]["worktree_history"], [".worktrees/gallery"])
        self.assertEqual(result["main_agent"]["worktree_path"], ".worktrees/demo")
        route = json.loads(routes.read_bytes())["demo"]
        self.assertEqual(route["root"], str(moved))
        self.assertEqual(route["git_dir"], json.loads(original)["demo"]["git_dir"])
        self.assertEqual(route["branch"], "demo")
        self.assertEqual(route["session"], "new")
        self.run_cli(moved, "checkpoint", "--note", "After move.", session="new")
        record = (moved / ".agentbench/demo/main-agent.md").read_text()
        self.assertIn("Worktree: .worktrees/demo", record)
        self.assertIn("Keep this handover.", record)
        self.assertIn("After move.", record)

    def test_resume__copied_active_checkout__rejects_takeover(self) -> None:
        self.run_cli(self.main, "begin")
        self.git(self.main, "add", ".")
        self.git(self.main, "commit", "-m", "Save assignment")
        self.git(self.project, "worktree", "remove", self.main)
        copy = self.tree("demo", "gallery")
        self.run_cli(copy, "resume", "--takeover", fail=True)
        self.assertEqual(self.git(copy, "status", "--porcelain"), "")

    def test_closed_record_rebuilds_route_after_original_tree_removal(self):
        self.run_cli(self.main, "begin")
        self.run_cli(self.main, "close", "--verified")
        remote = self.project.parent / "remote.git"
        self.git(self.project, "init", "--bare", remote)
        self.git(self.project, "remote", "add", "origin", remote)
        self.run_cli(self.main, "commit", "-m", "Close", ".codex/hooks.json", ".claude/settings.json", ".agent/hooks.json")
        command = self.command("SessionStart")
        self.git(self.project, "worktree", "remove", self.main)
        replacement = self.tree("replacement", "gallery")
        self.run_cli(replacement, "resume", session="new")
        self.run_cli(replacement, "checkpoint", "--note", "New work", session="new")
        self.assertTrue((replacement / ".agentbench/demo/main-agent.md").exists())
        clone = self.project.parent / "clone"
        self.git(self.project, "clone", "-b", "gallery", remote, clone)
        skipped = subprocess.check_output(command, cwd=clone, shell=True, input="{}", text=True)
        self.assertEqual(json.loads(skipped), {})
        self.assertFalse((clone / ".git/letsagent-hook.py").exists())

    def test_protected_ignores_detached_and_missing_unrelated_workbenches(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        import routing

        self.run_cli(self.main, "begin")
        other = self.tree("other")
        other_worker = self.tree("other-worker")
        subprocess.run(
            [sys.executable, "-B", str(ENTRY), "begin", "--workbench", "other",
             "--session", "other-owner", "--harness", "codex"],
            cwd=other, check=True, capture_output=True, text=True,
        )
        subprocess.run(
            [sys.executable, "-B", str(ENTRY), "register", "--workbench", "other",
             "--session", "other-owner", "--name", "helper",
             "--worktree", ".worktrees/other-worker"],
            cwd=other, check=True, capture_output=True, text=True,
        )
        self.git(other, "switch", "--detach")
        routes_path = self.project / ".git/letsagent-routes.json"
        routes = json.loads(routes_path.read_text(encoding="utf-8"))
        missing = self.project / ".worktrees/gone"
        routes["gone"] = {
            "root": str(missing), "git_dir": str(self.project / ".git/worktrees/gone"),
            "branch": "gone", "harness": "codex", "session": "gone-owner", "closed": False,
        }
        routes_path.write_text(json.dumps(routes, indent=2) + "\n", encoding="utf-8")

        protected = routing.protected(self.main, "demo")
        self.assertIn(self.main, protected)
        self.assertIn(other, protected)
        self.assertIn(other_worker, protected)
        self.assertIn(missing, protected)
        result = self.run_cli(self.main, "cleanup")
        self.assertFalse(result["applied"])
