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
    def git_commit_push_temporary_screenshot(message: str):
        """Commit and push TemporaryScreenshot.png using the dictated commit message."""
        message = (message or "").strip()
        if not message:
            raise ValueError("Please dictate a commit message.")

        repo_root = Path(__file__).resolve().parent.parent
        screenshot = repo_root / "TemporaryScreenshot.png"
        if not screenshot.is_file():
            raise FileNotFoundError(f"TemporaryScreenshot.png was not found in {repo_root}")

        branch_result = _run_git(repo_root, "branch", "--show-current")
        branch = branch_result.stdout.strip()
        if not branch:
            raise RuntimeError("Could not determine the current Git branch.")

        _run_git(repo_root, "add", "--", "TemporaryScreenshot.png")

        # Avoid creating an empty commit when the screenshot has not changed.
        changed = _run_git(
            repo_root, "diff", "--cached", "--quiet", "--", "TemporaryScreenshot.png",
            check=False,
        )
        if changed.returncode == 0:
            app.notify("TemporaryScreenshot.png has no staged changes to commit.")
            return
        if changed.returncode != 1:
            raise RuntimeError(changed.stderr or "Could not check staged screenshot changes.")

        def commit_and_push():
            try:
                _run_git(
                    repo_root, "commit", "-m", message, "--", "TemporaryScreenshot.png"
                )
                _run_git(repo_root, "push", "origin", branch)
                app.notify(f"Temporary screenshot committed and pushed to {branch}.")
            except Exception as error:
                app.notify(f"Screenshot commit/push failed: {error}")

        # Git/network operations can take several seconds. Keep them off
        # Talon's speech callback thread so voice processing remains responsive.
        threading.Thread(
            target=commit_and_push,
            name="talon-git-screenshot-push",
            daemon=True,
        ).start()
