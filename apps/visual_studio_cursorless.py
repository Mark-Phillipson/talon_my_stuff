"""Connects cursorless-talon to the Cursorless Visual Studio extension.

Requires the community repository (command client) and cursorless-talon. Spoken forms, the
alphabet, and hat colour/shape names all come from your existing Cursorless setup.
"""

import os

from talon import Context, Module, actions, cron, ui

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

VISUAL_STUDIO_TAGS = ["user.cursorless", "user.command_client"]
ctx.tags = VISUAL_STUDIO_TAGS


def get_visual_studio_file_extension():
    """Get the active document extension using Talon's file and filename APIs.

    Visual Studio's document tab is not always exposed through win.file_ext(),
    so fall back to win.filename(), which can still provide the active filename.
    """
    extension = (actions.win.file_ext() or "").strip().lower()
    if extension and not extension.startswith("."):
        extension = "." + extension

    if extension:
        return extension

    filename = (actions.win.filename() or "").strip()
    return os.path.splitext(filename)[1].lower()


def get_visual_studio_code_language():
    extension = get_visual_studio_file_extension()
    return {
        ".cs": "csharp",
        ".cshtml": "html",
        ".razor": "html",
        ".html": "html",
        ".xml": "xml",
        ".js": "javascript",
        ".jsx": "javascriptreact",
        ".ts": "typescript",
        ".tsx": "typescriptreact",
        ".css": "css",
        ".scss": "scss",
        ".sql": "sql",
        ".json": "json",
        ".py": "python",
        ".md": "markdown",
    }.get(extension, "")


@ctx.action_class("win")
class WinActions:
    def filename():
        # Match the title convention used by talonhub/community's Visual Studio
        # integration: "[documentName] - [solutionName] - [ideName]".
        title = actions.win.title() or ""
        supported_extensions = {
            ".cs", ".cshtml", ".razor", ".html", ".xml", ".js", ".jsx",
            ".ts", ".tsx", ".css", ".scss", ".sql", ".json", ".py", ".md",
        }
        # Visual Studio 2026 can use a title such as:
        # "Alphabet - Alphabet.razor.cs - Microsoft Visual Studio".
        # Find the document segment rather than assuming it is the first one.
        for segment in title.split(" - "):
            document = segment.strip()
            # Visual Studio appends "*" to the active document when it has
            # unsaved changes; it is not part of the filename or extension.
            document = document.rstrip("*").rstrip()
            extension = os.path.splitext(document)[1].lower()
            if extension in supported_extensions:
                return document
        return ""


@ctx.action_class("code")
class CodeActions:
    def language():
        # The community snippet list is filtered by code.language. Visual Studio does
        # not expose that Talon context automatically, so derive it from the active file.
        return get_visual_studio_code_language()


def log_visual_studio_language_context(stage):
    app = ui.active_app()
    extension = get_visual_studio_file_extension()
    title = actions.win.title() or ""
    filename = actions.win.filename() or ""
    language = get_visual_studio_code_language()
    print(
        "[VS Cursorless snippets] "
        f"{stage}: app={getattr(app, 'exe', None)!r}, "
        f"title={title!r}, filename={filename!r}, extension={extension!r}, "
        f"code.language={language!r}, context_tags={ctx.tags!r}"
    )


def refresh_visual_studio_language_context():
    # Only refresh while Visual Studio is still the focused application.
    app = ui.active_app()
    if not app or not app.exe or not app.exe.lower().endswith("devenv.exe"):
        return

    # Re-evaluate the language-dependent community snippet contexts after the
    # active document and its file extension have had time to settle.
    ctx.tags = []
    ctx.tags = VISUAL_STUDIO_TAGS
    log_visual_studio_language_context("after delayed context refresh")


def on_window_focus(*_):
    # Visual Studio can report focus before its active document is ready.
    cron.after("500ms", refresh_visual_studio_language_context)


ui.register("win_focus", on_window_focus)


@ctx.action_class("user")
class UserActions:
    def command_server_directory() -> str:
        # Must match the directory created by the Visual Studio extension.
        return "visual-studio-command-server"

    def move_cursor_to_next_snippet_stop():
        # Let Visual Studio's active native snippet session move to the next placeholder.
        actions.key("tab")
