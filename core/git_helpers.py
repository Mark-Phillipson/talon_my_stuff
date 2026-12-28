"""Git helpers exposed as global Talon actions."""

from pathlib import Path

from talon import Module, actions

mod = Module()


@mod.action_class
class Actions:
    def git_commit_push_latest_changes(message: str):
        """Type a Git commit-and-push command into the focused integrated terminal."""
        message = (message or "").strip()
        if not message:
            raise ValueError("Please dictate a commit message.")

        repo_root = Path(__file__).resolve().parent.parent

        # Quote PowerShell single-quoted strings safely, including dictated apostrophes.
        quoted_root = "'" + str(repo_root).replace("'", "''") + "'"
        quoted_message = "'" + message.replace("'", "''") + "'"

        command = (
            f"Set-Location {quoted_root}; "
            "git add -A; "
            "if (git diff --cached --quiet) { "
            "Write-Host 'No uncommitted changes to commit.' "
            "} else { "
            f"git commit -m {quoted_message}; "
            "if ($LASTEXITCODE -eq 0) { git push } "
            "}"
        )

        # Deliberately do not press Enter or open a terminal.
        actions.insert(command)
