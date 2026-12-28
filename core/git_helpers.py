"""Git helpers exposed as global Talon actions."""

import subprocess
import threading
from pathlib import Path

from talon import Module, app

mod = Module()


def _run_git(repo_root: Path, *arguments: str, check: bool = True):
    return subprocess.run(
        ["git", *arguments],
        cwd=repo_root,
        check=check,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


@mod.action_class
class Actions:
    def git_commit_push_latest_changes(message: str):
        """Commit and push all uncommitted repository changes using the dictated message."""
        message = (message or "").strip()
        if not message:
            raise ValueError("Please dictate a commit message.")

        repo_root = Path(__file__).resolve().parent.parent

        branch_result = _run_git(repo_root, "branch", "--show-current")
        branch = branch_result.stdout.strip()
        if not branch:
            raise RuntimeError("Could not determine the current Git branch.")

        # Stage all additions, modifications and deletions in the repository.
        _run_git(repo_root, "add", "-A")

        # Avoid creating an empty commit when there are no staged changes.
        changed = _run_git(repo_root, "diff", "--cached", "--quiet", check=False)
        if changed.returncode == 0:
            app.notify("There are no uncommitted changes to push.")
            return
        if changed.returncode != 1:
            raise RuntimeError(changed.stderr or "Could not check staged changes.")

        def commit_and_push():
            try:
                _run_git(repo_root, "commit", "-m", message)
                _run_git(repo_root, "push", "origin", branch)
                app.notify(f"Latest changes committed and pushed to {branch}.")
            except Exception as error:
                app.notify(f"Commit/push failed: {error}")

        # Keep Git/network operations off Talon's speech callback thread.
        threading.Thread(
            target=commit_and_push,
            name="talon-git-latest-changes-push",
            daemon=True,
        ).start()
