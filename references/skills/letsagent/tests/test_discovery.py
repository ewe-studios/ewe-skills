"""Exercise read-only startup in disposable Git projects."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from session_fixture import linked_checkout

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import discovery
import registry


class Discovery(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(dir=SKILL / "tests", prefix="lookup ")
        self.addCleanup(fixture.cleanup)
        self.base = Path(fixture.name)
        self.primary = self.base / "primary"
        self.primary.mkdir()
        self.checkout = linked_checkout(self.primary, "gallery")
        self.record = self.checkout / ".agentbench/gallery/agents.json"
        self.expected = dict(workbench="gallery", branch="gallery", worktree=".worktrees/gallery",
                             session_path=".agentbench/gallery", workbench_path=".workbenches/gallery")

    def git(self, root, *args):
        return registry.git(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "-c", "commit.gpgsign=false", *args)

    def discover(self, name=None, begin=False, root=None):
        return discovery.discover(root or self.primary, argparse.Namespace(workbench=name, begin=begin))

    def start(self, target=None, name="gallery"):
        tree = target or self.checkout
        bench = tree / ".workbenches" / name
        bench.mkdir(parents=True)
        (bench / "WORKBENCH.md").write_text(f"# {name}\n")
        subprocess.run([sys.executable, "-B", SKILL / "scripts/letsagent.py", "begin",
                        "--workbench", name, "--session", "owner-" + name, "--harness", "codex"],
                       cwd=tree, check=True, capture_output=True)

    def test_discover__single_worktree__locates_session_without_writes(self):
        self.start()
        before = self.record.read_bytes()
        (self.primary / "pending").write_text("keep")
        self.git(self.primary, "add", "pending")
        index = self.primary / ".git/index"
        original = index.read_bytes()
        result = self.discover()
        self.assertEqual(result, dict(self.expected, action="resume"))
        self.assertEqual(before, self.record.read_bytes())
        self.assertEqual(original, index.read_bytes())
        self.assertFalse((self.primary / ".agentbench").exists())

    def test_discover__subdirectory__uses_git_from_subdirectory(self):
        self.start()
        nested = self.primary / "sub/dir"
        nested.mkdir(parents=True)
        script = self.checkout / ".agentbench/tools/letsagent.py"
        output = subprocess.check_output([sys.executable, "-B", script, "discover"], cwd=nested)
        self.assertEqual(json.loads(output), dict(self.expected, action="resume"))

    def test_discover__new_workbench__requires_explicit_begin(self):
        with self.assertRaisesRegex(ValueError, "workbench"):
            self.discover(begin=True)
        with self.assertRaisesRegex(ValueError, "workbench"):
            self.discover()
        with self.assertRaisesRegex(ValueError, "session"):
            self.discover("gallery")
        self.assertEqual(self.discover("gallery", True)["action"], "begin")
        with self.assertRaisesRegex(ValueError, "No verified session"):
            self.discover("new")
        self.assertEqual(self.discover("new", True)["action"], "create")
        self.assertFalse((self.primary / ".worktrees/new").exists())
        self.start()
        with self.assertRaisesRegex(ValueError, "resume"):
            self.discover("gallery", True)

    def test_discover__legacy_name__reports_rename_and_preserves_assignment(self):
        self.start(name="photos")
        result = self.discover("photos")
        self.assertEqual(result["action"], "rename")
        self.assertEqual(result["actual_worktree"], ".worktrees/gallery")
        self.assertEqual(result["actual_branch"], "gallery")
        self.assertEqual(result["worktree"], ".worktrees/photos")
        self.assertTrue(self.checkout.is_dir())

    def test_discover__parallel_workbenches__discover_independently_without_global_pointer(self):
        self.start()
        other = self.checkout.parent / "other"
        self.git(self.primary, "worktree", "add", "-qb", "other", str(other))
        self.start(other, "other")
        stray = self.primary / ".agentbench/current.json"
        stray.parent.mkdir(parents=True)
        stray.write_text("invalid json that discovery must ignore")
        with self.assertRaisesRegex(ValueError, "gallery.*other"):
            self.discover()
        first = self.discover("gallery")
        second = self.discover("other")
        self.assertEqual(first, dict(self.expected, action="resume"))
        self.assertEqual(second, dict(workbench="other", branch="other", worktree=".worktrees/other",
                                      workbench_path=".workbenches/other", session_path=".agentbench/other",
                                      action="resume"))
        self.assertEqual(self.discover("third", True)["action"], "create")

    def test_discover__mismatched_agentbench_and_workbench_names__rejects(self):
        self.start(name="photos")
        (self.checkout / ".workbenches/photos/WORKBENCH.md").unlink()
        bench = self.checkout / ".workbenches/gallery"
        bench.mkdir(parents=True)
        (bench / "WORKBENCH.md").write_text("# gallery\n")
        with self.assertRaisesRegex(ValueError, r"matching \.agentbench/photos and \.workbenches/photos"):
            self.discover()
        with self.assertRaisesRegex(ValueError, r"matching \.agentbench/photos and \.workbenches/photos"):
            self.discover("photos")
        with self.assertRaisesRegex(ValueError, "active assignment"):
            self.discover("gallery")
        (self.primary / ".git/letsagent-routes.json").unlink()
        with self.assertRaisesRegex(ValueError, r"saved session in \.agentbench/gallery matching \.workbenches/gallery"):
            self.discover("gallery")

    def test_cli__publish_pointer_removed(self):
        result = subprocess.run(
            [sys.executable, "-B", SKILL / "scripts/letsagent.py", "publish-pointer",
             "--workbench", "gallery", "--session", "owner-gallery"],
            cwd=self.primary, capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid choice", result.stderr)

    def test_discover__conflicting_sessions__reports_both_worktrees(self):
        self.start()
        other = self.checkout.parent / "other"
        self.git(self.primary, "worktree", "add", "-qb", "other", str(other))
        record = other / ".agentbench/gallery/agents.json"
        record.parent.mkdir(parents=True)
        data = json.loads(self.record.read_text())
        data["main_agent"].update(branch="other", worktree_path=".worktrees/other")
        record.write_text(json.dumps(data))
        (record.parent / "main-agent.md").touch()
        bench = other / ".workbenches/gallery/WORKBENCH.md"
        bench.parent.mkdir(parents=True)
        bench.touch()
        with self.assertRaisesRegex(ValueError, "gallery.*other"):
            self.discover("gallery")

    def test_discover__unsafe_inputs__rejects_before_setup(self):
        with self.assertRaisesRegex(ValueError, "master"):
            self.discover(root=self.checkout)
        for name in ("master", "foo.lock", "foo..bar", "../up"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.discover(name, True)

    def test_discover__fresh_clone__verifies_remote_records(self):
        self.start()
        self.git(self.checkout, "add", "-f", ".workbenches", ".agentbench/gallery")
        self.git(self.checkout, "commit", "-qm", "Save records")
        clone = self.base / "clone"
        self.git(self.base, "clone", "-q", str(self.primary), str(clone))
        result = self.discover("gallery", root=clone)
        self.assertEqual(result, dict(self.expected, action="recover",
                                      remote_head=self.git(self.checkout, "rev-parse", "HEAD")))
        self.assertFalse((clone / ".worktrees").exists())
        with self.assertRaises(ValueError):
            self.discover("gallery", True, root=clone)
        self.record.write_text("{}")
        self.git(self.checkout, "commit", "-qam", "Invalidate registry")
        self.git(clone, "fetch", "origin")
        with self.assertRaisesRegex(ValueError, "remote registry"):
            self.discover("gallery", root=clone)
        self.git(self.checkout, "revert", "--no-edit", "HEAD")
        (self.checkout / ".workbenches/gallery/WORKBENCH.md").unlink()
        self.git(self.checkout, "commit", "-qam", "Remove matching workbench record")
        self.git(clone, "fetch", "origin")
        with self.assertRaisesRegex(ValueError, "records"):
            self.discover("gallery", root=clone)

    def test_discover__wrong_owner_or_duplicate_route__prevents_setup(self):
        self.start()
        routes = self.primary / ".git/letsagent-routes.json"
        original = json.loads(routes.read_text())
        owner = original["gallery"]
        for changes in ({"session": "wrong"}, {"git_dir": "elsewhere"}, {"root": str(self.primary)}):
            routes.write_text(json.dumps({"gallery": {**owner, **changes}}))
            with self.assertRaisesRegex(ValueError, "active owner"):
                self.discover()
        routes.write_text(json.dumps({**original, "another": dict(owner, closed=True)}))
        self.assertEqual(self.discover()["action"], "resume")
        routes.write_text(json.dumps({**original, "another": owner}))
        with self.assertRaisesRegex(ValueError, "active assignment"):
            self.discover()

    def test_discover__another_owner__prevents_begin_even_without_route(self):
        self.start(name="other")
        routes = self.primary / ".git/letsagent-routes.json"
        for pinned in (True, False):
            if not pinned:
                routes.unlink()
            with self.assertRaisesRegex(ValueError, "active assignment"):
                self.discover("gallery", True)

    def test_discover__authorized_move__recognizes_same_git_directory(self):
        self.start(name="photos")
        moved = self.checkout.parent / "photos"
        self.git(self.checkout, "branch", "-m", "photos")
        self.git(self.primary, "worktree", "move", str(self.checkout), str(moved))
        self.assertEqual(self.discover("photos")["action"], "resume")

    def test_discover__bad_paths_and_branches__preserves_checkout(self):
        (self.checkout.parent / "new").mkdir()
        with self.assertRaisesRegex(ValueError, "occupied"):
            self.discover("new", True)
        self.git(self.checkout, "branch", "-m", "different")
        with self.assertRaisesRegex(ValueError, "conflicting checkout"):
            self.discover("gallery", True)
        self.git(self.checkout, "switch", "--detach")
        with self.assertRaisesRegex(ValueError, "repository and branch"):
            self.discover("gallery", True)
        self.checkout.rename(self.checkout.parent / "moved")
        with self.assertRaisesRegex(ValueError, "missing or linked"):
            self.discover("gallery")

    def test_discover__copied_worker_records__ignores_other_owner(self):
        self.start()
        self.git(self.checkout, "add", "-f", ".workbenches", ".agentbench/gallery")
        self.git(self.checkout, "commit", "-qm", "Prepare worker")
        self.git(self.checkout, "worktree", "add", "-qb", "worker", str(self.checkout.parent / "worker"))
        self.assertEqual(self.discover()["worktree"], ".worktrees/gallery")
        self.record.with_name("main-agent.md").unlink()
        with self.assertRaisesRegex(ValueError, "records"):
            self.discover()
