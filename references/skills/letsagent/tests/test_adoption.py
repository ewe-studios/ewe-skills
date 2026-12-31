"""Adopt existing conversations using temporary projects and isolated product identities."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from session_fixture import linked_checkout

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import adoption
import letsagent


class AdoptionTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="adoption test ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "target project"
        self.root.mkdir()
        self.env = dict(os.environ, GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="Tests", GIT_COMMITTER_NAME="Tests",
                        GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")
        for key in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "ANTIGRAVITY_CONVERSATION_ID"):
            self.env.pop(key, None)
        self.tool = SKILL / "scripts/letsagent.py"
        self.root = linked_checkout(self.root, "gallery")
        self.note = "Owner selects local storage. Approval unknown. Next, check the gallery."
        self.source = "current"
        self.lead = json.dumps(dict(name="lead", agent_id="one", assignment="Review storage"))
        self.worker = json.dumps(dict(name="browser", parent="lead", agent_id="two", assignment="Test offline"))

    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, env=self.env, capture_output=True, check=True)

    def tool_call(self, *args: str, ok: bool = True, session: str = "current",
                  product: str = "codex") -> dict | str:
        variables = {
            "codex": "CODEX_THREAD_ID",
            "claude": "CLAUDE_CODE_SESSION_ID",
            "antigravity": "ANTIGRAVITY_CONVERSATION_ID",
        }
        variable = variables[product]
        result = subprocess.run([sys.executable, "-B", self.tool, *args], cwd=self.root,
                                env={**self.env, variable: session}, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr + result.stdout)
        return json.loads(result.stdout) if ok else result.stderr

    def adopt(self, *args: str, **kwargs) -> dict | str:
        return self.tool_call("overtake", "--workbench", "gallery", "--harness",
                              kwargs.get("product", "codex"), *args, **kwargs)

    def snapshot(self) -> dict:
        return {path.relative_to(self.root): path.read_bytes()
                for path in self.root.rglob("*") if path.is_file() and ".git" not in path.relative_to(self.root).parts}

    def test_current_session_reuses_existing_records_and_retries_without_duplicates(self) -> None:
        workbench = self.root / ".workbenches/gallery"
        workbench.mkdir(parents=True)
        (workbench / "GOAL.md").write_text("Keep this text.")
        data = self.adopt("--note", self.note, "--worker", self.lead, "--worker", self.worker)
        self.assertEqual(data["main_agent"]["session_id"], self.source)
        self.assertEqual(data["agents"]["browser"]["parent"], "lead")
        self.assertEqual(data["agents"]["browser"]["agent_id"], "two")
        self.assertEqual((workbench / "GOAL.md").read_text(), "Keep this text.")
        self.assertIn("workbench: gallery", (workbench / "WORKBENCH.md").read_text())
        self.assertIn(self.note, (self.root / ".agentbench/gallery/main-agent.md").read_text())
        initial = self.snapshot()
        self.adopt("--session", self.source, "--note", "Ignored retry.")
        self.assertEqual(self.snapshot(), initial)

    def test_current_and_selected_claude_session_use_installed_templates(self) -> None:
        self.tool_call("install")
        self.tool = self.root / ".agentbench/tools/letsagent.py"
        self.env["CLAUDE_PROJECT_DIR"] = str(self.root)
        self.adopt("--session", self.source, "--note", self.note, product="claude")
        bench = self.root / ".workbenches/gallery"
        self.assertEqual((bench / "GOAL.md").read_bytes(), (SKILL.parent / "letsbegin/templates/GOAL.md").read_bytes())
        self.assertEqual(self.adopt(product="claude")["main_agent"]["harness"], "claude")

    def test_missing_or_invalid_identity_and_invalid_workers_cannot_install(self) -> None:
        self.adopt("--session", self.source, "--note", self.note, session="", ok=False)
        self.adopt("--session", "../other", "--note", self.note, ok=False)
        self.adopt("--note", self.note, "--worker", self.worker, ok=False)
        self.adopt("--note", self.note, "--worker", self.lead, "--worker", self.lead, ok=False)
        self.adopt(ok=False)
        self.env["CLAUDE_PROJECT_DIR"] = str(self.base)
        self.adopt("--note", self.note, product="claude", ok=False)
        self.assertEqual(self.snapshot(), {})

    def test_different_checkout_or_another_owner_cannot_change_hooks(self) -> None:
        other = self.base / "other"
        self.git("init", "-q", "-b", "other", str(other))
        self.tool_call("--root", str(other), "overtake", "--workbench", "gallery", "--harness", "codex",
                       "--note", self.note, ok=False)
        self.assertFalse((other / ".agentbench").exists())
        self.adopt("--note", self.note)
        (self.root / ".claude/settings.json").unlink()
        snapshot = self.snapshot()
        self.adopt("--note", self.note, session="second", ok=False)
        self.adopt("--note", self.note, product="claude", ok=False)
        self.tool_call("overtake", "--workbench", "new", "--harness", "codex", "--note", self.note, ok=False)
        self.assertEqual(self.snapshot(), snapshot)

    def test_orphan_worker_record_blocks_installation_and_preserves_original(self) -> None:
        workers = self.root / ".agentbench/gallery/workers"
        workers.mkdir(parents=True)
        (workers / "lead.md").write_text("Recover this assignment.")
        before = self.snapshot()
        error = self.adopt("--note", self.note, "--worker", self.lead, ok=False)
        self.assertIn("orphaned", error)
        self.assertEqual(self.snapshot(), before)

    def test_unavailable_target_reports_exact_recovery_without_writes(self) -> None:
        cases = (
            ("codex", "codex resume target"),
            ("claude", "claude --resume target"),
            ("antigravity", "Reopen conversation target in Antigravity"),
        )
        for product, expected in cases:
            error = self.adopt("--session", "target", product=product, ok=False)
            self.assertIn(expected, error)
        self.assertEqual(self.snapshot(), {})

    def test_antigravity_adoption_and_default_session_env(self) -> None:
        data = self.adopt("--note", self.note, product="antigravity")
        self.assertEqual(data["main_agent"]["harness"], "antigravity")
        self.assertEqual(data["main_agent"]["session_id"], self.source)
        status = self.tool_call("status", "--workbench", "gallery", product="antigravity")
        self.assertEqual(status["main_agent"]["harness"], "antigravity")

    def test_verified_target_only_receives_minimal_request(self) -> None:
        target = "9411dc80-0653-4817-8041-2a514ca9cee8"
        args = letsagent.commands().parse_args(["overtake", "--session", target, "--workbench", "gallery",
                                                 "--harness", "codex", "--note", "private details"])
        with patch.object(adoption.reminders, "_codex_binary", return_value="fake"), \
                patch.object(adoption, "_read_thread") as read, patch.object(adoption.subprocess, "run") as send:
            read.return_value = dict(id=target, cwd=str(self.base))
            with self.assertRaises(adoption.AdoptionError):
                adoption._handoff(self.root, args)
            send.assert_not_called()
            read.return_value["cwd"] = str(self.root)
            send.return_value.returncode = 0
            self.assertEqual(adoption._handoff(self.root, args)["status"], "submitted")
            self.assertEqual(send.call_args.args[0],
                             ["fake", "queue", "--thread", target, "--message", f"letsagent overtake gallery {target}"])
            self.assertEqual(self.snapshot(), {})

    def test_concurrent_adoption_creates_one_checkpoint(self) -> None:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda note: self.adopt("--note", note), ["Option A", "Option B"]))
        self.assertEqual(results[0]["revision"], results[1]["revision"])
        self.assertEqual((self.root / ".agentbench/gallery/main-agent.md").read_text().count("Option "), 1)

    def test_local_retry_publishes_once_and_clone_recovers_in_other_product(self) -> None:
        self.adopt("--note", self.note, "--worker", self.lead, "--worker", self.worker)
        self.tool_call("checkpoint", "--workbench", "gallery", "--name", "browser", "--status", "completed",
                       "--note", "Confirmed", "--evidence", "Offline browser passes")
        command = ("commit", "--workbench", "gallery", "--session", self.source, "-m", "Adopt gallery")
        self.tool_call(*command, ok=False)
        state = self.snapshot()
        self.adopt("--note", self.note)
        self.assertEqual(self.snapshot(), state)
        remote = self.base / "remote.git"
        self.git("init", "--bare", "-q", "-b", "gallery", str(remote))
        self.git("remote", "add", "origin", str(remote))
        retry = self.tool_call(*command)
        self.assertTrue(retry["verified"])
        self.assertEqual(retry["files"], [])
        clone = self.base / "fresh"
        self.git("clone", "-q", str(remote), str(clone))
        clone = linked_checkout(clone, "gallery", cloned=True)
        self.root = clone
        self.tool = clone / ".agentbench/tools/letsagent.py"
        data = self.tool_call("resume", "--workbench", "gallery", "--harness", "claude", "--takeover",
                              product="claude", session="next")
        self.assertEqual(data["resume"], ["lead"])
        self.assertEqual(data["agents"]["browser"]["status"], "completed")
        self.assertIn(self.note, (clone / ".agentbench/gallery/main-agent.md").read_text())
