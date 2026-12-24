"""Talon action for silently OCR'ing the primary monitor to the clipboard."""

import shutil
import subprocess
from pathlib import Path

from talon import Module

mod = Module()


@mod.action_class
class Actions:
    def screen_to_text():
        """Capture the primary monitor, OCR it, and copy the text to the clipboard."""
        script = Path(__file__).with_name("screen_to_text") / "ScreenToText.ps1"
        if not script.is_file():
            raise FileNotFoundError(f"Screen-to-text script not found: {script}")

        powershell = shutil.which("pwsh") or shutil.which("powershell")
        if not powershell:
            raise RuntimeError("PowerShell was not found on PATH.")

        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        command = [
            powershell,
            "-NoProfile",
            "-STA",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
        ]

        # No console window and no foreground focus change.
        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
            close_fds=True,
        )
