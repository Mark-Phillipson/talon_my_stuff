"""Voice-first browser for database-backed VoiceLauncher snippets.

The browser is a native Talon egui window. It starts at languages, drills down
through categories to commands, and hides after a command is inserted.
"""
from datetime import datetime
import json
from pathlib import Path
import egui
from talon import Context, Module, actions, cron, screen, ui
from talon.egui import Window

try:
    from . import database_snippets as snippets
except ImportError:
    # Talon installations may load this folder directly rather than as a package.
    import database_snippets as snippets

mod = Module()
mod.list("snippet_browser_item", desc="The currently displayed snippet browser entries")
ctx = Context()

MAX_COMMANDS = 25
MAX_COPY_BUTTONS = 10
_command_results_truncated = False

_window = None
_target_window = None
_level = "languages"
_language = None
_category = None
_items = []


def _log(event, **details):
    """Write timestamped snippet-browser lifecycle diagnostics to talon.log."""
    suffix = " ".join(f"{key}={value!r}" for key, value in details.items())
    timestamp = datetime.now().astimezone().isoformat(timespec="milliseconds")
    print(f"[snippet-browser] {timestamp} {event}" + (f" {suffix}" if suffix else ""))


def _window_geometry_path():
    """Return a user-local path for the browser's saved window geometry."""
    return Path(actions.path.talon_user()) / "snippet_browser_window.json"


def _load_window_geometry():
    """Load saved window geometry, returning None when no valid settings exist."""
    try:
        geometry = json.loads(_window_geometry_path().read_text(encoding="utf-8"))
        keys = ("left", "top", "width", "height")
        if not all(key in geometry for key in keys):
            return None
        return {key: int(round(float(geometry[key]))) for key in keys}
    except FileNotFoundError:
        return None
    except Exception as error:
        _log("geometry-load-failed", error=repr(error))
        return None


def _save_window_geometry(window):
    """Persist the live OS window rectangle outside the repository."""
    try:
        # talon.egui.Window.rect is its initial rectangle. Read the live
        # rectangle from Talon's window manager after the user moves/resizes it.
        live_window = next(
            (
                candidate
                for candidate in ui.windows()
                if candidate.title == "Voice Admin Snippet Browser"
            ),
            None,
        )
        rect = live_window.rect if live_window else window.rect
        geometry = {
            "left": int(round(rect.left)),
            "top": int(round(rect.top)),
            "width": int(round(rect.width)),
            "height": int(round(rect.height)),
        }
        path = _window_geometry_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(geometry, indent=2) + "\n", encoding="utf-8")
        _log("geometry-saved", live_window_found=live_window is not None, **geometry)
    except Exception as error:
        _log("geometry-save-failed", error=repr(error))


def _apply_saved_window_geometry():
    """Apply persisted geometry to the native window after it has been shown."""
    try:
        saved = _load_window_geometry()
        if not saved:
            return

        display = screen.main()
        width = max(320, min(saved["width"], int(display.width) - 40))
        height = max(360, min(saved["height"], int(display.height) - 40))
        x = max(display.x, min(saved["left"], display.x + display.width - width))
        y = max(display.y, min(saved["top"], display.y + display.height - height))
        _log(
            "geometry-apply-request",
            saved_left=saved["left"],
            saved_top=saved["top"],
            requested_left=x,
            requested_top=y,
            requested_width=width,
            requested_height=height,
            display_left=int(round(display.x)),
            display_top=int(round(display.y)),
            display_width=int(round(display.width)),
            display_height=int(round(display.height)),
        )

        live_window = next(
            (
                candidate
                for candidate in ui.windows()
                if candidate.title == "Voice Admin Snippet Browser"
            ),
            None,
        )
        if live_window is None:
            _log("geometry-apply-skipped", reason="native-window-not-found")
            return

        # The egui rectangle is only an initial rectangle. Move and resize the
        # actual Talon OS window once it exists so egui's remembered layout
        # cannot override the restored geometry.
        before = live_window.rect
        _log(
            "geometry-before-move",
            left=int(round(before.left)),
            top=int(round(before.top)),
            width=int(round(before.width)),
            height=int(round(before.height)),
        )
        # Window.move uses screen coordinates; keep the saved absolute position.
        live_window.move(x, y)
        # The native resize dimensions exclude the decorated window frame.
        # Saved geometry is read from the outer rectangle, so compensate for
        # the observed 2px horizontal and 32px vertical frame dimensions.
        live_window.resize(max(320, width - 2), max(360, height - 32))
        rect = live_window.rect
        _log(
            "geometry-applied",
            left=int(round(rect.left)),
            top=int(round(rect.top)),
            width=int(round(rect.width)),
            height=int(round(rect.height)),
        )
    except Exception as error:
        _log("geometry-apply-failed", error=repr(error))


def _set_items(items):
    global _items
    _items = list(items)
    mapping = {}
    for label, value in _items:
        alias = snippets._spoken_form(label)
        aliases = [alias] if alias else []
        if str(value).strip().casefold() == "c#":
            aliases.append("see sharp")
        for spoken_alias in aliases:
            if spoken_alias and spoken_alias not in mapping:
                mapping[spoken_alias] = value
    if _level == "languages" and any(value == "Not Applicable" for value in mapping.values()):
        mapping["snip"] = "Not Applicable"
    ctx.lists["user.snippet_browser_item"] = mapping
    if _window:
        _window.refresh()


def _languages():
    rows = snippets._query(
        """
        SELECT DISTINCT l.Language
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1 AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY l.Language COLLATE NOCASE
        """,
        (snippets.CATEGORY_TYPE,),
    )
    return [(row[0], row[0]) for row in rows if row[0]]


def _categories(language):
    rows = snippets._query(
        """
        SELECT DISTINCT c.Category
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1 AND l.Language = ? AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY c.Category COLLATE NOCASE
        """,
        (language, snippets.CATEGORY_TYPE),
    )
    return [(row[0], row[0]) for row in rows if row[0]]


def _commands(language, category):
    global _command_results_truncated
    rows = snippets._query(
        """
        SELECT DISTINCT ci.Display_Value
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1 AND l.Language = ? AND c.Category = ?
          AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY ci.Display_Value COLLATE NOCASE
        LIMIT ?
        """,
        (language, category, snippets.CATEGORY_TYPE, MAX_COMMANDS + 1),
    )
    _command_results_truncated = len(rows) > MAX_COMMANDS
    return [(row[0], row[0]) for row in rows[:MAX_COMMANDS] if row[0]]


def _show_languages():
    global _level, _language, _category, _command_results_truncated
    _level, _language, _category = "languages", None, None
    _command_results_truncated = False
    _set_items(_languages())


def _select(value):
    global _level, _language, _category
    if _level == "languages":
        _language = value
        _level = "categories"
        _set_items(_categories(_language))
    elif _level == "categories":
        _category = value
        _level = "commands"
        _set_items(_commands(_language, _category))
    elif _level == "commands":
        _log("snippet-selection", language=_language, category=_category, value=value)
        inserted = actions.user.insert_snippet_for(_language, _category, value)
        _log("snippet-insertion-returned", inserted=inserted)
        if inserted:
            hide_snippet_browser(reason="snippet-inserted")


def _copy_snippet(language, category, value):
    """Run the copy action outside the egui rendering callback."""
    _log("copy-start", language=language, category=category, value=value)
    try:
        actions.user.copy_snippet_for(language, category, value)
        _log("copy-returned", language=language, category=category, value=value)
    except Exception as error:
        _log("copy-failed", language=language, category=category, value=value, error=repr(error))
        raise


def _schedule_copy_snippet(language, category, value):
    """Defer clipboard and notification work until after the current UI frame."""
    _log("copy-scheduled", language=language, category=category, value=value)
    cron.after("100ms", lambda: _copy_snippet(language, category, value))


async def _render(ui):
    global _level

    # Add a little breathing room above the coloured breadcrumb label.
    ui.add_space(3)

    # Keep the renderer's root layout vertical. Apply the left inset to
    # individual rows so the scroll area can still claim the window height.
    async with ui.horizontal():
        ui.add_space(16)
        if _level == "languages":
            ui.label("Choose a main category")
        elif _level == "categories":
            async with egui.Frame.none().fill(
                egui.Color32.from_rgb(90, 75, 155)
            ).inner_margin(8).show() as label_frame:
                label_frame.label(f"Language: {_language}")
        else:
            async with egui.Frame.none().fill(
                egui.Color32.from_rgb(90, 75, 155)
            ).inner_margin(8).show() as language_frame:
                language_frame.label(_language)
            ui.label(" / ")
            async with egui.Frame.none().fill(
                egui.Color32.from_rgb(190, 105, 35)
            ).inner_margin(8).show() as category_frame:
                category_frame.label(_category)
    ui.add_space(10)
    ui.separator()
    ui.add_space(8)

    async with ui.horizontal():
        ui.add_space(16)
        if _level != "languages" and ui.add(
            egui.Button("Back").min_size(egui.vec2(105, 44))
        ).clicked():
            if _level == "commands":
                _level = "categories"
                _set_items(_categories(_language))
            else:
                _show_languages()
        if _level != "languages" and ui.add(
            egui.Button("Languages").min_size(egui.vec2(120, 44))
        ).clicked():
            _show_languages()
        if ui.add(egui.Button("Close").min_size(egui.vec2(100, 44))).clicked():
            _log("close-button-clicked", level=_level, item_count=len(_items))
            hide_snippet_browser(reason="close-button")

    ui.add_space(8)
    ui.separator()
    ui.add_space(8)
    if not _items:
        async with ui.horizontal():
            ui.add_space(16)
            ui.label("No entries were found at this level.")
    else:
        async with egui.ScrollArea.vertical().auto_shrink(False).max_height(680).show() as scroll_ui:
            for index, (label, value) in enumerate(_items):
                async with scroll_ui.horizontal():
                    scroll_ui.add_space(16)
                    if _level == "commands":
                        # Put Copy before the display-value button, matching
                        # the spoken command order. Keep the columns aligned
                        # when a row is outside the first ten copy buttons.
                        if index < MAX_COPY_BUTTONS:
                            if scroll_ui.add(
                                egui.Button("Copy").fill(egui.Color32.from_rgb(55, 105, 145)).min_size(egui.vec2(100, 46))
                            ).clicked():
                                _schedule_copy_snippet(_language, _category, value)
                        else:
                            scroll_ui.add_space(108)
                        if scroll_ui.add(
                            egui.Button(label).fill(egui.Color32.from_rgb(55, 125, 85)).min_size(egui.vec2(280, 46))
                        ).clicked():
                            _select(value)
                    else:
                        # Language choices and category choices use distinct colours.
                        entry_colour = (
                            egui.Color32.from_rgb(90, 75, 155)
                            if _level == "languages"
                            else egui.Color32.from_rgb(190, 105, 35)
                        )
                        if scroll_ui.add(
                            egui.Button(label).fill(entry_colour).min_size(egui.vec2(380, 46))
                        ).clicked():
                            _select(value)
                scroll_ui.add_space(6)

    if _level == "commands":
        ui.add_space(4)
        async with ui.horizontal():
            ui.add_space(16)
            if _command_results_truncated:
                ui.label(
                    f"Showing the first {MAX_COMMANDS} snippets. "
                    "Use Voice Admin to search or filter the full list."
                )
            else:
                ui.label(f"Showing {len(_items)} snippets.")
        async with ui.horizontal():
            ui.add_space(16)
            ui.label(
                f"Copy buttons are shown beside the first {MAX_COPY_BUTTONS} items. "
                "For other items, say 'copy snippet' followed by the name."
            )

    ui.add_space(8)
    ui.separator()
    ui.add_space(8)
    async with ui.horizontal():
        ui.add_space(16)
        if _level == "languages":
            ui.label(f"{len(_items)} languages found.")
        elif _level == "categories":
            ui.label(f"{len(_items)} categories found for {_language}.")
        elif _command_results_truncated:
            ui.label(f"Showing {len(_items)} of more than {MAX_COMMANDS} snippets in {_category}.")
        else:
            ui.label(f"{len(_items)} snippets found in {_category}.")
    ui.add_space(4)
    async with ui.horizontal():
        ui.add_space(16)
        ui.label("Buttons: purple = language, orange = category, green = snippet, blue = Copy.")
    ui.add_space(4)
    async with ui.horizontal():
        ui.add_space(16)
        ui.label("Copy: click Copy beside an item, or say 'copy snippet' followed by its name.")
    ui.add_space(4)
    async with ui.horizontal():
        ui.add_space(16)
        ui.label("Navigation: 'snippets back', 'snippets languages', 'snippets close'.")


def _create_window():
    """Create a movable, resizable window using saved geometry when available."""
    window = Window()
    window.title = "Voice Admin Snippet Browser"
    window.resizable = True
    window.draggable = True
    window.decorated = True
    window.set_content(_render)

    display = screen.main()
    saved = _load_window_geometry()
    if saved:
        # Keep the saved rectangle within the current primary display. This
        # also recovers gracefully if the monitor layout or resolution changes.
        width = max(320, min(saved["width"], int(display.width) - 40))
        height = max(360, min(saved["height"], int(display.height) - 40))
        x = max(display.x, min(saved["left"], display.x + display.width - width))
        y = max(display.y, min(saved["top"], display.y + display.height - height))
        _log("geometry-restored", left=x, top=y, width=width, height=height)
    else:
        # Start near the right edge with a margin, rather than calculating a
        # position that can extend beyond the display on smaller monitors.
        width = min(560, max(460, int(display.width * 0.34)))
        width = min(width, int(display.width) - 40)
        height = min(int(display.height * 0.84), int(display.height) - 64)
        x = display.x + display.width - width - 32
        y = display.y + 32
        _log("geometry-defaulted", left=x, top=y, width=width, height=height)

    # Mutate the existing Skia Rect rather than assigning Window.rect.
    # The property setter invokes constructors missing from some Talon builds.
    rect = window.rect
    rect.left = x
    rect.top = y
    rect.width = width
    rect.height = height
    window.resize(width, height)
    return window

@mod.action_class
class Actions:
    def show_snippet_browser():
        """Open the snippet browser at the language list."""
        try:
            global _target_window
            try:
                _target_window = ui.active_window()
            except Exception:
                _target_window = None
            _show_languages()
            # Always create a fresh, fully configured window. This avoids
            # retaining a stale egui Window after a Talon module reload.
            global _window
            _log("show-start", previous_window_found=_target_window is not None)
            _window = _create_window()
            _log("window-created", window_id=id(_window))
            _window.show()
            _log("window-show-returned", window_id=id(_window))
            # Apply saved geometry after the native window has been created.
            cron.after("100ms", _apply_saved_window_geometry)
            _window.focus()
            _log("window-focus-returned", window_id=id(_window))
        except Exception as error:
            _log("show-failed", error=repr(error))
            actions.app.notify(f"Could not open snippet browser: {error}")

    def hide_snippet_browser():
        """Hide the snippet browser without losing its current position."""
        hide_snippet_browser()

    def restore_snippet_target():
        """Restore the application window that was active before browsing snippets."""
        global _target_window
        target = _target_window
        _target_window = None
        if target:
            try:
                target.focus()
                actions.sleep("100ms")
            except Exception as error:
                actions.app.notify(f"Could not restore the previous application: {error}")

    def snippet_browser_back():
        """Move up one level in the snippet browser."""
        global _level
        if _level == "commands":
            _level = "categories"
            _set_items(_categories(_language))
        elif _level == "categories":
            _show_languages()

    def snippet_browser_languages():
        """Return directly to the language list."""
        _show_languages()

    def snippet_browser_select(value: str):
        """Select the currently displayed language, category, or command."""
        _select(value)

    def snippet_browser_copy(value: str):
        """Copy the selected command when the browser is showing commands."""
        if _level != "commands":
            actions.app.notify("Choose a snippet category before copying a command.")
            return
        actions.user.copy_snippet_for(_language, _category, value)


def hide_snippet_browser(reason="voice-command"):
    global _target_window
    window = _window
    _log(
        "hide-start",
        reason=reason,
        window_id=id(window) if window else None,
        target_window_found=_target_window is not None,
        level=_level,
        item_count=len(_items),
    )
    if window:
        try:
            _save_window_geometry(window)
            window.hide()
            _log("window-hide-returned", reason=reason, window_id=id(window))
        except Exception as error:
            _log("window-hide-failed", reason=reason, window_id=id(window), error=repr(error))
            raise
    _target_window = None
    _log("hide-complete", reason=reason)
