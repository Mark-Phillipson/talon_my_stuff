"""Connects cursorless-talon to the Cursorless Visual Studio extension.

Requires the community repository (command client) and cursorless-talon. Spoken forms, the
alphabet, and hat colour/shape names all come from your existing Cursorless setup.
"""

from talon import Context, Module, actions

mod = Module()
ctx = Context()

# Matched on the executable so that every Visual Studio version is covered.
mod.apps.visual_studio_cursorless = r"""
os: windows
and app.exe: devenv.exe
"""

ctx.matches = r"""
app: visual_studio_cursorless
"""

ctx.tags = ["user.cursorless", "user.command_client"]


@ctx.action_class("user")
class UserActions:
    def command_server_directory() -> str:
        # Must match the directory created by the Visual Studio extension.
        return "visual-studio-command-server"

    def trigger_command_server_command_execution():
        # Keep this in sync with the RunTalonCommand binding in Commands.vsct.
        actions.key("ctrl-alt-shift-v")
        # Some Visual Studio keyboard schemes expose the documented F17 binding
        # instead of, or alongside, the physical Ctrl+Alt+Shift+V binding.
        actions.sleep("50ms")
        actions.key("ctrl-shift-f17")
