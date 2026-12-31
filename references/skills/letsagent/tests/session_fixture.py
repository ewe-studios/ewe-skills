"""Build a session in a disposable Git repository inside the test directory."""

from pathlib import Path
import subprocess


def linked_checkout(primary: Path, name: str = "example", *, cloned: bool = False) -> Path:
    """Keep the original checkout separate from the active session branch."""
    def git(*args: str) -> None:
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=primary, check=True, capture_output=True)

    target = primary / ".worktrees" / name
    if cloned:
        git("switch", "-q", "-c", "master")
        git("worktree", "add", "-q", str(target), name)
    else:
        git("init", "-q", "-b", "master")
        git("commit", "--allow-empty", "-qm", "Prepare fixture")
        git("worktree", "add", "-qb", name, str(target))
    return target


def git_directory(checkout: Path) -> Path:
    output = subprocess.check_output(["git", "rev-parse", "--absolute-git-dir"], cwd=checkout, text=True)
    return Path(output.strip())
