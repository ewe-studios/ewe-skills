"""Keep one private coordination reminder for each main session with workers."""

from __future__ import annotations

import json
from pathlib import Path
import re
import secrets
import shlex
import shutil
import subprocess
import time

import registry
import scheduler

BACKENDS = ("auto", "native", "system", "cron", "launchd", "windows")
MAIN_HOOKS = ("SessionStart", "UserPromptSubmit", "PostToolUse")
CHECKLIST = (
    "Private coordination check. Am I coordinating and discussing architecture with the owner? "
    "Run independent assignments in parallel. Which agents have pending work? "
    "Remember to check every agent. Do not leave any agent idle while approved work is ready. "
    "Assign ready work to each idle agent now. "
    "Check progress and resolve blockers. Assign only approved work. "
    "If no approved work remains, collect handovers and release finished workers. "
    "Wait for required owner input before restarting blocked work. "
    "Am I doing worker tasks myself? Delegate them unless the owner specifically asks me to perform them. "
    "Which available model meets each assignment's quality requirements at the lowest practical cost? "
    "Check skills and reasoning needs. Consider DeepSeek-Flash for simple work only if available and suitable. "
    "Use the available model when only one exists."
)


def _directory(root: Path) -> Path:
    metadata = Path(registry.git(root, "rev-parse", "--absolute-git-dir"))
    return registry.path(metadata, "letsagent-reminders")


def _state(root: Path, data: dict) -> Path:
    return registry.path(_directory(root), registry.checked_name(data["workbench"]) + ".json")


def _save(path: Path, state: dict) -> None:
    encoded = json.dumps(state, indent=2) + "\n"
    if not path.exists() or path.read_text(encoding="utf-8") != encoded:
        registry._write(path, encoded)


def _needed(data: dict) -> bool:
    return (data["status"] in ("active", "stopping")
            and not data["main_agent"].get("session_ended")
            and any(agent["role"] != registry.WRITER and agent["status"] != "completed"
                    for agent in data["agents"].values()))


def _owner(data: dict) -> list[str]:
    main = data["main_agent"]
    return [main["harness"], main["session_id"]]


def _native_command(state: dict, session: str | None = None) -> str:
    return ("python3 -B .agentbench/tools/letsagent.py reminder --workbench "
            f'{state["workbench"]} --session {shlex.quote(session or state["owner"][1])}')


def _request(state: dict) -> str:
    tool = ("Use CronList and CronCreate" if state["owner"][0] == "claude"
            else "Use the current session's recurring timer and list tools")
    return (f"{tool}. Check for this key first. Create only one cancellable job in this session. "
            "Schedule */5 * * * *. Use this private prompt: "
            f"Run python3 -B .agentbench/tools/letsagent.py reminder-tick --key {state['key']} "
            "and follow only the returned checklist. "
            f"Verify the identifier in the job list. Run {_native_command(state)} confirm --job-id ID. "
            f"If no timer is available, run {_native_command(state)} enable --scheduler system.")


def _cancel(root: Path, state: dict) -> str:
    """Keep a failed removal on disk for the next attempt."""
    if not state.get("key"):
        return ""
    state.update(pending=False, cancelling=True)
    if state["backend"] == "native":
        if state.get("job_id"):
            job = shlex.quote(state["job_id"])
            tool = "CronDelete" if state["owner"][0] == "claude" else "the timer cancellation tool"
            return (f"Cancellation pending. In the original session, use {tool} for job {job} only. "
                    f"Verify removal or expiry in the job list. Run {_native_command(state)} removed --job-id {job}.")
    else:
        scheduler.remove(root, state["backend"], state["key"])
        if scheduler.present(root, state["backend"], state["key"]):
            raise ValueError("The coordination job still exists. Retry removal.")
    for field in ("key", "backend", "job_id", "last_tick", "pending", "cancelling", "submitted", "codex"):
        state.pop(field, None)
    return ""


def _codex_binary(root: Path) -> str | None:
    candidate = shutil.which("codex")
    if not candidate or not Path(candidate).is_absolute():
        return None
    executable = Path(candidate).resolve()
    if executable == root or root in executable.parents:
        return None
    return str(executable)


def _activate(root: Path, path: Path, state: dict) -> str:
    if not state.get("key"):
        backend = state["mode"]
        if backend == "auto":
            backend = "native" if state["owner"][0] == "claude" else "system"
        if backend == "system":
            backend = scheduler.choose()
        state.update(key=secrets.token_hex(16), backend=backend)
        if backend != "native" and state["owner"][0] == "codex":
            state["codex"] = _codex_binary(root)
        # Record the key before a scheduler can start the job.
        _save(path, state)
    if state["backend"] == "native":
        return "" if state.get("job_id") else _request(state)
    args = root, state["backend"], state["key"]
    if not scheduler.present(*args):
        scheduler.ensure(*args)
        if not scheduler.present(*args):
            raise ValueError("Cannot verify the coordination job.")
    if not state.get("pending"):
        return ""
    return "Live delivery failed. The next main-agent hook must deliver the pending coordination check."


def _sync(root: Path, path: Path, data: dict, state: dict, event: str, main: bool) -> dict:
    report = {}
    try:
        if (state.get("cancelling") or state["owner"] != _owner(data)
                or not _needed(data) or not state.get("mode") or (main and event == "SessionEnd")):
            message = _cancel(root, state)
            if message:
                if state["owner"] != _owner(data):
                    command = _native_command(state, _owner(data)[1])
                    job = shlex.quote(state["job_id"])
                    message += (f" The old key cannot deliver. After verifying absence or expiry, "
                                f"the current main agent can run {command} removed --job-id {job}.")
                return dict(status="cancelling", message=message)
        if state["owner"] != _owner(data):
            state.update(owner=_owner(data))
        if not _needed(data) or not state.get("mode") or (main and event == "SessionEnd"):
            return dict(status="idle")
        message = _activate(root, path, state)
        if main and event in MAIN_HOOKS and state.get("pending"):
            state["pending"] = False
            message = "Delayed reminder. " + CHECKLIST
        if message:
            report["message"] = message
        requested = state["backend"] == "native" and not state.get("job_id")
        return dict(report, status="requested" if requested else "registered",
                    backend=state["backend"], key=state["key"], job_id=state.get("job_id"))
    except (OSError, ValueError) as error:
        return dict(status="unavailable", message=f"Coordination scheduler error. {error}")
    finally:
        _save(path, state)


def reconcile(root: Path, data: dict, *, event: str = "", main: bool = True,
              scheduler: str | None = None) -> dict:
    """Call with the registry lock held. Only explicit configuration enables jobs."""
    path = _state(root, data)
    if not path.exists() and not scheduler:
        return {}
    state = (json.loads(path.read_text(encoding="utf-8")) if path.exists()
             else dict(workbench=data["workbench"], owner=_owner(data)))
    if scheduler:
        if scheduler not in BACKENDS:
            raise ValueError("Unknown coordination scheduler.")
        if scheduler != state.get("mode") and state.get("key"):
            state["cancelling"] = True
        state["mode"] = scheduler
    return _sync(root, path, data, state, event, main)


def _queue(root: Path, thread: str, binary: str | None, key: str) -> bool:
    if not binary or not Path(binary).is_absolute() or root in Path(binary).resolve().parents:
        return False
    if not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", thread):
        return False
    try:
        prompt = ("Private coordination check. Run python3 -B .agentbench/tools/letsagent.py "
                  f"reminder-tick --key {key} --ack. Follow only a current checklist. "
                  "Ignore an expired or duplicate check. Do not restart work.")
        result = subprocess.run([binary, "queue", "--thread", thread, "--message", prompt],
                                cwd=root, capture_output=True, timeout=15)
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _tick(root: Path, path: Path, state: dict, ack: bool) -> dict:
    try:
        data = registry.load(root, state["workbench"])
    except FileNotFoundError:
        data = None
    if (not data or state["owner"] != _owner(data) or not _needed(data)
            or not state.get("mode") or state.get("cancelling")):
        try:
            return dict(status="expired", message=_cancel(root, state))
        finally:
            _save(path, state)
    if ack:
        if not state.pop("submitted", False):
            return dict(status="duplicate")
        _save(path, state)
        return dict(status="current", message=CHECKLIST)
    now = time.time()
    # Allow a minute of scheduling jitter but reject adjacent ticks across a clock boundary.
    if state.get("pending") or state.get("submitted") or now - state.get("last_tick", -300) < 240:
        return dict(status="duplicate")
    state["last_tick"] = now
    product, thread = state["owner"]
    if state["backend"] == "native":
        result = dict(status="current", message=CHECKLIST)
    elif product == "codex" and _queue(root, thread, state.get("codex"), state["key"]):
        state["submitted"] = True
        result = dict(status="submitted")
    else:
        state["pending"] = True
        result = dict(status="pending", message="Live delivery unavailable. Wait for the next main-agent hook.")
    _save(path, state)
    return result


def tick(root: Path, args) -> dict:
    if not re.fullmatch("[a-f0-9]{32}", args.key):
        raise ValueError("Invalid reminder key.")
    with registry.locked(root):
        directory = _directory(root)
        for entry in directory.glob("*.json"):
            path = registry.path(directory, entry.name)
            state = json.loads(path.read_text(encoding="utf-8"))
            if state.get("key") == args.key:
                return _tick(root, path, state, args.ack)
    return dict(status="expired")


def manage(root: Path, args) -> dict:
    with registry.locked(root):
        data = registry.load(root, args.workbench)
        path = _state(root, data)
        state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        if args.action == "removed":
            if (args.session not in (_owner(data)[1], state.get("owner", [None, None])[1]) or not state.get("cancelling")
                    or not args.job_id or state.get("job_id") != args.job_id):
                raise ValueError("Check the session and cancelled job identifier.")
            del state["job_id"]
            _cancel(root, state)
            _save(path, state)
        elif args.session != _owner(data)[1]:
            raise ValueError("Check the main session identifier.")
        elif args.action == "enable":
            return reconcile(root, data, scheduler=args.scheduler or "auto")
        elif args.action == "disable":
            if not state:
                return dict(status="idle")
            state["mode"] = None
            _save(path, state)
        elif args.action == "confirm":
            if (state.get("backend") != "native" or state.get("owner") != _owner(data)
                    or state.get("cancelling") or not _needed(data) or not (args.job_id or "").strip()
                    or state.get("job_id", args.job_id) != args.job_id):
                raise ValueError("Verify the current session's native timer identifier first.")
            state["job_id"] = args.job_id
            _save(path, state)
        return reconcile(root, data) or dict(status="idle")


def add_commands(subparsers) -> None:
    timer = subparsers.add_parser("reminder-tick")
    timer.add_argument("--key", required=True)
    timer.add_argument("--ack", action="store_true")
    timer.set_defaults(handler=tick)
    control = subparsers.add_parser("reminder")
    control.add_argument("--workbench", required=True)
    control.add_argument("--session", required=True)
    control.add_argument("action", choices=("status", "enable", "disable", "confirm", "removed"))
    control.add_argument("--job-id")
    control.add_argument("--scheduler", choices=BACKENDS)
    control.set_defaults(handler=manage)
