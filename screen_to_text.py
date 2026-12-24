"""Talon action for silently OCR'ing the currently active window."""

import ctypes
import shutil
import subprocess
from pathlib import Path

from talon import Module

mod = Module()


@mod.action_class
class Actions:
    def screen_to_text():
        """Capture the active window, OCR it, and copy the text to the clipboard."""
        script = Path(__file__).with_name("screen_to_text") / "ScreenToText.ps1"
        if not script.is_file():
            raise FileNotFoundError(f"Screen-to-text script not found: {script}")

        powershell = shutil.which("pwsh") or shutil.which("powershell")
        if not powershell:
            raise RuntimeError("PowerShell was not found on PATH.")

        # Capture the target HWND before starting PowerShell. The hidden process
        # must not decide which window to capture after it has started.
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetForegroundWindow.restype = ctypes.c_void_p
        window_handle = user32.GetForegroundWindow()
        if not window_handle:
            raise RuntimeError("Could not determine the active window.")

        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        command = [
            powershell,
            "-NoProfile",
            "-STA",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
            "-WindowHandle",
            str(int(window_handle)),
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
