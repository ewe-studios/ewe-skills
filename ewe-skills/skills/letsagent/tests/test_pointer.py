"""Exercise pointer requests with real Git and a local GitHub command."""

from __future__ import annotations

import argparse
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
import delivery
import pointer
import routing


SERVICE = '''#!/usr/bin/env python3
import json, pathlib, subprocess, sys
args = sys.argv
path = pathlib.Path(__file__).parent
requests = path / "requests"
assert args[1] == "pr" and args[args.index("--repo")+1] == "github.com/example/project"
if args[2] == "create":
    head = args[args.index("--head")+1]
    assert args[args.index("--base")+1] == "master"
    if (path / "fail").exists():
        sys.exit("service unavailable")
    assert not requests.exists()
    requests.write_text(head)
elif args[2] == "list":
    if not requests.exists():
        print("[]")
        sys.exit()
    head = requests.read_text()
    def rev(name):
        return subprocess.check_output(["git", "rev-parse", "origin/" + name], text=True).strip()
    row = dict(headRefName=head, baseRefName="master", headRefOid=rev(head),
              baseRefOid=rev("master"), isCrossRepository=False, url="https://example.invalid/1")
    if (path / "conflict").exists():
        row["baseRefName"] = "other"
    print(json.dumps([row]))
else:
    sys.exit(2)
'''


class PointerTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(dir=SKILL)
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.primary = self.folder / "repo"
        self.primary.mkdir()
        self.root = linked_checkout(self.primary, "gallery")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        remote = self.folder / "remote"
        self.git("init", "--bare", str(remote))
        env = patch.dict(os.environ, PATH=str(self.folder) + os.pathsep + os.environ["PATH"],
                         GIT_ALLOW_PROTOCOL="file")
        env.start()
        self.addCleanup(env.stop)
        self.git("config", f"url.{remote}.insteadOf", "git@github.com:example/project.git")
        self.git("remote", "add", "origin", "git@github.com:example/project.git")
        self.git("push", "-q", "origin", "master")
        self.record = self.root / ".agentbench/gallery"
        self.record.mkdir(parents=True)
        data = dict(version=1, revision=0, workbench="gallery", status="active", agents={},
                    main_agent=dict(name="main-agent", session_id="mine", harness="codex",
                                    branch="gallery", worktree_path=".worktrees/gallery"))
        (self.record / "agents.json").write_text(json.dumps(data))
        routing.pin(self.root, data)
        self.work = self.root / ".workbenches/gallery/WORKBENCH.md"
        self.work.parent.mkdir(parents=True)
        self.work.write_text("Gallery")
        self.checkpoint("Start")
        service = self.folder / "gh"
        service.write_text(SERVICE)
        service.chmod(0o755)
        self.requests = self.folder / "requests"
        self.args = argparse.Namespace(session="mine", workbench="gallery")

    def git(self, *args: str) -> str:
        return delivery.git(self.root, *args)

    def checkpoint(self, note: str) -> None:
        (self.record / "main-agent.md").write_text(note)
        self.git("add", ".agentbench/gallery", ".workbenches")
        self.git("commit", "-qm", note)
        self.git("push", "origin", "gallery")

    def publish(self) -> dict:
        return pointer.publish(self.root, self.args)

    def test_publish__begin_resume_and_merge__isolates_pointer(self) -> None:
        (self.root / "other").write_text("Private")
        self.git("add", "other")
        before = self.git("ls-files", "--stage")
        result = self.publish()
        self.assertEqual(result["status"], "created")
        self.assertEqual(result["url"], "https://example.invalid/1")
        head = "origin/" + self.requests.read_text()
        self.assertEqual(self.git("diff", "--name-only", "master", head), ".agentbench/current.json")
        self.assertEqual(self.git("ls-files", "--stage"), before)
        self.assertFalse((self.primary / ".agentbench").exists())
        self.assertEqual(self.publish()["status"], "unchanged")
        self.checkpoint("Resume")
        self.assertEqual(self.publish()["status"], "updated")
        value = json.loads(self.git("show", head + ":.agentbench/current.json"))
        self.assertEqual(value, dict(workbench="gallery", branch="gallery", worktree=".worktrees/gallery",
                                     session_path=".agentbench/gallery", workbench_path=".workbenches/gallery",
                                     checkpoint=self.git("rev-parse", "HEAD")))
        self.git("push", "origin", head + ":refs/heads/master")
        self.requests.unlink()
        self.assertEqual(self.publish()["status"], "current")
        self.checkpoint("Resume again")
        self.assertEqual(self.publish()["status"], "created")
        self.assertNotEqual(head, "origin/" + self.requests.read_text())

    def test_publish__interrupted_creation__retries_once(self) -> None:
        failure = self.folder / "fail"
        failure.touch()
        with self.assertRaisesRegex(ValueError, "service unavailable"):
            self.publish()
        failure.unlink()
        with ThreadPoolExecutor(2) as workers:
            results = list(workers.map(lambda _: self.publish()["status"], range(2)))
        self.assertCountEqual(results, ["created", "unchanged"])
        (self.folder / "conflict").touch()
        with self.assertRaisesRegex(ValueError, "request"):
            self.publish()

    def test_publish__master_moves__rejects_conflicting_pointer_only(self) -> None:
        self.publish()
        request = self.requests.read_text()
        (self.primary / "other").write_text("Unrelated change")
        delivery.git(self.primary, "add", "other")
        delivery.git(self.primary, "commit", "-qm", "Update other work")
        delivery.git(self.primary, "push", "origin", "master")
        self.checkpoint("Resume")
        self.assertEqual(self.publish()["status"], "updated")
        self.assertEqual(self.requests.read_text(), request)
        (self.primary / ".agentbench").mkdir()
        (self.primary / pointer.FILE).write_text(json.dumps({"workbench": "other"}))
        delivery.git(self.primary, "add", pointer.FILE)
        delivery.git(self.primary, "commit", "-qm", "Merge another pointer")
        delivery.git(self.primary, "push", "origin", "master")
        before = self.git("ls-remote", "--heads", "origin")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.publish()
        self.assertEqual(self.git("ls-remote", "--heads", "origin"), before)
        self.assertEqual(self.requests.read_text(), request)

    def test_publish__unverified_records__rejects_request(self) -> None:
        with self.assertRaisesRegex(ValueError, "main session"):
            pointer.publish(self.root, argparse.Namespace(session="wrong", workbench="gallery"))
        self.work.unlink()
        with self.assertRaisesRegex(ValueError, "pending"):
            self.publish()
        self.checkpoint("Missing record")
        with self.assertRaisesRegex(ValueError, "WORKBENCH"):
            self.publish()
        self.assertFalse(self.requests.exists())

    def test_publish__pending_pointer__keeps_it_out_of_delivery(self) -> None:
        path = self.root / ".agentbench/current.json"
        path.write_text("local")
        self.git("add", ".agentbench/current.json")
        (self.record / "main-agent.md").write_text("Another note")
        self.args.action = "commit"
        self.args.message = "Publish records"
        self.args.files = []
        delivery.dispatch(self.root, self.args)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), ".agentbench/current.json")
        self.assertEqual(self.git("ls-tree", "HEAD", ".agentbench/current.json"), "")

    def test_publish__installed_command__master_discovers_the_merged_session(self) -> None:
        checkout = self.primary / ".worktrees/studio"
        self.git("worktree", "add", "-q", "-b", "studio", str(checkout), "master")
        work = checkout / ".workbenches/studio"
        work.mkdir(parents=True)
        (work / "WORKBENCH.md").write_text("Studio")
        script = SKILL / "scripts/letsagent.py"

        def agent(command: str, *options: str) -> dict:
            result = subprocess.run([sys.executable, "-B", script, command, "--workbench",
                                     "studio", "--session", "studio-owner", *options],
                                    cwd=checkout, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        agent("begin", "--harness", "codex", "--scheduler", "native")
        script = checkout / ".agentbench/tools/letsagent.py"
        agent("checkpoint", "--note", "Resume the studio workbench.")
        commit = agent("commit", "-m", "Save the studio")
        self.assertEqual(agent("verify")["commit"], commit["commit"])
        result = agent("publish-pointer")
        self.assertEqual(result["checkpoint"], commit["commit"])
        self.assertEqual(result["status"], "created")
        head = "origin/" + self.requests.read_text()
        delivery.git(self.primary, "merge", "--ff-only", head)
        delivery.git(self.primary, "push", "origin", "master")
        found = json.loads(subprocess.check_output([sys.executable, "-B", script, "discover"],
                                                   cwd=self.primary, text=True))
        self.assertEqual(found["action"], "resume")
        self.assertEqual(found["worktree"], ".worktrees/studio")
        self.assertFalse(found["pointer_stale"])
