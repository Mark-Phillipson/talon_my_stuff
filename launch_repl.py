"""Launch the Talon REPL in a separate command window."""

import subprocess
import time
from pathlib import Path

from talon import Module, actions


mod = Module()

TALON_REPL_BATCH = (
    Path.home()
    / "AppData"
    / "Roaming"
    / "talon"
    / "venv"
    / "3.13"
    / "Scripts"
    / "repl.bat"
)
INITIAL_REPL_COMMAND = 'import time;time.sleep(5);sim("tab close")'


@mod.action_class
class Actions:
    def launch_talon_repl():
        """Launch the Talon REPL in a separate command window."""
        if not TALON_REPL_BATCH.is_file():
            raise FileNotFoundError(f"Talon REPL batch file not found: {TALON_REPL_BATCH}")

        subprocess.Popen(
            f'cmd.exe /c ""{TALON_REPL_BATCH}" --window"',
            cwd=str(TALON_REPL_BATCH.parent),
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
        time.sleep(1)
        actions.insert(INITIAL_REPL_COMMAND)
