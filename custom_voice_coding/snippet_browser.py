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
_matching_item_count = 0
_search_text = egui.Mutable("")
_focus_search = False
_copy_shortcut_held_key = None
_all_items = []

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


def _set_items(items, reset_search=True):
    global _items, _all_items, _focus_search
    _all_items = list(items)
    if reset_search:
        _search_text.set("")
        # Focus the filter whenever navigation enters a searchable level.
        _focus_search = _level in ("categories", "commands")
    _apply_item_filter()


def _apply_item_filter():
    global _items, _command_results_truncated, _matching_item_count
    query = _search_text.get().strip().casefold()
    matching_items = [
        item for item in _all_items
        if not query or query in str(item[0]).casefold()
    ]
    _matching_item_count = len(matching_items)
    _command_results_truncated = _level == "commands" and _matching_item_count > MAX_COMMANDS
    _items = matching_items[:MAX_COMMANDS] if _level == "commands" else matching_items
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
        WHERE l.Active = 1 AND l.Language COLLATE NOCASE = ? AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY c.Category COLLATE NOCASE
        """,
        (language, snippets.CATEGORY_TYPE),
    )
    return [(row[0], row[0]) for row in rows if row[0]]


def _commands(language, category):
    global _command_results_truncated
    _log("commands-query-start", language=language, category=category)
    rows = snippets._query(
        """
        SELECT DISTINCT ci.Display_Value
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1 AND l.Language COLLATE NOCASE = ? AND c.Category COLLATE NOCASE = ?
          AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY ci.Display_Value COLLATE NOCASE
        """,
        (language, category, snippets.CATEGORY_TYPE),
    )
    results = [(row[0], row[0]) for row in rows if row[0]]
    _log(
        "commands-query-complete",
        language=language,
        category=category,
        result_count=len(results),
        database_path=str(snippets.DATABASE_PATH),
    )
    return results


def _show_languages():
    global _level, _language, _category, _command_results_truncated
    _level, _language, _category = "languages", None, None
    _command_results_truncated = False
    _set_items(_languages())


def _show_categories(language):
    """Open the category level directly when the language is already known."""
    global _level, _language, _category, _command_results_truncated
    _level, _language, _category = "categories", language, None
    _command_results_truncated = False
    _set_items(_categories(language))

def _show_commands(language, category):
    """Open the snippet level directly for a known language and category."""
    global _level, _language, _category
    _level, _language, _category = "commands", language, category
    _set_items(_commands(language, category))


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


async def _copy_shortcut_index(ui):
    """Return the visible Copy-button index pressed with Alt+number, if any."""
    global _copy_shortcut_held_key
    if _level != "commands" or not _items:
        return None

    keys = (
        egui.Key.Num1,
        egui.Key.Num2,
        egui.Key.Num3,
        egui.Key.Num4,
        egui.Key.Num5,
        egui.Key.Num6,
        egui.Key.Num7,
        egui.Key.Num8,
        egui.Key.Num9,
        egui.Key.Num0,
    )

    # Talon's egui input accessors return a PyValueContext, which must be
    # accessed with async with inside the asynchronous render callback.
    async with ui.input_mut() as input_state:
        # Temporarily record incoming egui events so we can compare physical
        # Alt+number input with the equivalent Talon-generated keystroke.
        events = input_state.events()
        if events:
            _log(
                "keyboard-diagnostic",
                focused=input_state.focused,
                modifiers=repr(input_state.modifiers),
                keys_down=[repr(key) for key in input_state.keys_down()],
                events=[
                    {
                        "kind": event.kind(),
                        "key": repr(event.key()),
                        "physical_key": repr(event.physical_key()),
                        "pressed": event.pressed(),
                        "repeat": event.repeat(),
                        "modifiers": (
                            {
                                "alt": event.modifiers().alt,
                                "formatted": egui.Context().format_modifiers(event.modifiers()),
                            }
                            if event.modifiers() is not None
                            else None
                        ),
                    }
                    for event in events
                ],
            )

        if not input_state.focused or not input_state.modifiers.matches_logically(egui.Modifiers.ALT):
            if _copy_shortcut_held_key is not None and not input_state.key_down(_copy_shortcut_held_key):
                _copy_shortcut_held_key = None
            return None

        # consume_key includes key-repeat events. Ignore repeats until the
        # user releases the previously handled number key.
        if _copy_shortcut_held_key is not None:
            if input_state.key_down(_copy_shortcut_held_key):
                return None
            _copy_shortcut_held_key = None

        for index, key in enumerate(keys[:min(len(_items), MAX_COPY_BUTTONS)]):
            if input_state.consume_key(egui.Modifiers.ALT, key):
                _copy_shortcut_held_key = key
                return index

    return None


async def _render(ui):
    global _level, _focus_search

    copy_shortcut_index = await _copy_shortcut_index(ui)
    if copy_shortcut_index is not None:
        _, value = _items[copy_shortcut_index]
        _schedule_copy_snippet(_language, _category, value)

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
                label_frame.label(egui.RichText(f"Language: {_language}").color(egui.Color32.white()).size(20).strong())
        else:
            async with egui.Frame.none().fill(
                egui.Color32.from_rgb(90, 75, 155)
            ).inner_margin(8).show() as language_frame:
                language_frame.label(egui.RichText(f"Language: {_language}").color(egui.Color32.white()).size(20).strong())
            ui.label(" / ")
            async with egui.Frame.none().fill(
                egui.Color32.from_rgb(155, 85, 25)
            ).inner_margin(8).show() as category_frame:
                category_frame.label(egui.RichText(f"Category: {_category}").color(egui.Color32.white()).size(20).strong())
    ui.add_space(10)
    ui.separator()
    ui.add_space(8)

    async with ui.horizontal():
        ui.add_space(16)
        if _level != "languages" and ui.add(
            egui.Button(egui.RichText("Back").color(egui.Color32.white()).size(18).strong()).min_size(egui.vec2(105, 44))
        ).clicked():
            if _level == "commands":
                _level = "categories"
                _set_items(_categories(_language))
            else:
                _show_languages()
        if _level != "languages" and ui.add(
            egui.Button(egui.RichText("Languages").color(egui.Color32.white()).size(18).strong()).min_size(egui.vec2(120, 44))
        ).clicked():
            _show_languages()
        if ui.add(egui.Button(egui.RichText("Close").color(egui.Color32.white()).size(18).strong()).min_size(egui.vec2(100, 44))).clicked():
            _log("close-button-clicked", level=_level, item_count=len(_items))
            hide_snippet_browser(reason="close-button")

    ui.add_space(8)
    ui.separator()
    ui.add_space(8)

    if _level in ("categories", "commands"):
        async with ui.horizontal():
            ui.add_space(16)
            ui.label("Filter")
            filter_hint = (
                "Filter categories by name..."
                if _level == "categories"
                else "Filter snippets by name..."
            )
            search_response = ui.add(
                egui.TextEdit.singleline(_search_text)
                .hint_text(filter_hint)
                .font_id(egui.FontId.proportional(18.0))
                .min_size(egui.vec2(320, 42))
                .desired_width(320)
                .id_salt("snippet_browser_search")
            )
            if _focus_search:
                search_response.request_focus()
                _focus_search = False
            if search_response.changed():
                _apply_item_filter()
        async with ui.horizontal():
            ui.add_space(16)
            item_type = "categories" if _level == "categories" else "snippets"
            ui.label(f"{len(_items)} matching {item_type}")

    if not _items:
        async with ui.horizontal():
            ui.add_space(16)
            if _level == "categories" and _search_text.get().strip():
                ui.label("No matching categories were found.")
            else:
                ui.label("No entries were found at this level.")
    else:
        # Let the list use the available window space while reserving room
        # for the footer. The list scrolls independently when its content is taller.
        list_height = max(160, ui.available_height() - 180)
        async with egui.ScrollArea.vertical().auto_shrink(False).max_height(list_height).show() as scroll_ui:
            for index, (label, value) in enumerate(_items):
                async with scroll_ui.horizontal():
                    scroll_ui.add_space(16)
                    if _level == "commands":
                        # Put Copy before the display-value button, matching
                        # the spoken command order. Keep the columns aligned
                        # when a row is outside the first ten copy buttons.
                        if index < MAX_COPY_BUTTONS:
                            copy_key = "0" if index == 9 else str(index + 1)
                            if scroll_ui.add(
                                egui.Button(egui.RichText(f"Copy (Alt+{copy_key})").color(egui.Color32.white()).size(18).strong()).fill(egui.Color32.from_rgb(45, 95, 135)).min_size(egui.vec2(132, 46))
                            ).clicked():
                                _schedule_copy_snippet(_language, _category, value)
                        else:
                            scroll_ui.add_space(140)
                        if scroll_ui.add(
                            egui.Button(egui.RichText(label).color(egui.Color32.white()).size(18).strong()).fill(egui.Color32.from_rgb(40, 110, 75)).min_size(egui.vec2(280, 46))
                        ).clicked():
                            _select(value)
                    else:
                        # Language choices and category choices use distinct colours.
                        entry_colour = (
                            egui.Color32.from_rgb(90, 75, 155)
                            if _level == "languages"
                            else egui.Color32.from_rgb(155, 85, 25)
                        )
                        if scroll_ui.add(
                            egui.Button(egui.RichText(label).color(egui.Color32.white()).size(18).strong()).fill(entry_colour).min_size(egui.vec2(380, 46))
                        ).clicked():
                            _select(value)
                scroll_ui.add_space(6)

    if _level == "commands":
        ui.add_space(4)
        async with ui.horizontal():
            ui.add_space(16)
            if _command_results_truncated:
                ui.label(
                    f"Showing the first {MAX_COMMANDS} of {_matching_item_count} matching snippets. "
                    "The filter searches the full category."
                )
            else:
                ui.label(f"Showing {_matching_item_count} matching snippets.")
        async with ui.horizontal():
            ui.add_space(16)
            ui.label(
                f"Copy buttons are shown beside the first {MAX_COPY_BUTTONS} items. "
                "Use Alt+1 to Alt+9, then Alt+0 for the tenth item."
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
            ui.label(
                f"Showing {len(_items)} of {_matching_item_count} matching snippets in {_category}."
            )
        else:
            ui.label(f"{_matching_item_count} matching snippets found in {_category}.")
    ui.add_space(4)
    async with ui.horizontal():
        ui.add_space(16)
        ui.label("Buttons: purple = language, orange = category, green = snippet, blue = Copy.")
    ui.add_space(4)
    async with ui.horizontal():
        ui.add_space(16)
        ui.label("Copy: click a Copy button or use its Alt+number shortcut (Alt+0 is the tenth).")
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
    window.decorated = False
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

    # Window.rect returns a Skia Rect. Update its coordinates, then assign it
    # back through the documented property setter before showing the window.
    # Talon's bundled Skia wrapper does not expose the native MakeXYWH helper.
    configured_rect = window.rect
    configured_rect.left = float(x)
    configured_rect.top = float(y)
    configured_rect.width = float(width)
    configured_rect.height = float(height)
    window.rect = configured_rect
    configured_rect = window.rect
    _log(
        "geometry-configured",
        left=int(round(configured_rect.left)),
        top=int(round(configured_rect.top)),
        width=int(round(configured_rect.width)),
        height=int(round(configured_rect.height)),
    )
    return window

def _open_snippet_browser(language=None, category=None):
    """Open a fresh browser window at languages, categories, or snippets."""

    global _target_window, _window
    try:
        try:
            _target_window = ui.active_window()
        except Exception:
            _target_window = None
        if language is None:
            _show_languages()
        elif category is None:
            _show_categories(language)
        else:
            _show_commands(language, category)
        # Always create a fresh, fully configured window. This avoids
        # retaining a stale egui Window after a Talon module reload.
        _log(
            "show-start",
            previous_window_found=_target_window is not None,
            language=language,
            category=category,
        )
        _window = _create_window()
        _log("window-created", window_id=id(_window))
        _window.show()
        _log("window-show-returned", window_id=id(_window))
        _window.focus()
        _log("window-focus-returned", window_id=id(_window))
    except Exception as error:
        _log("show-failed", error=repr(error), language=language, category=category)
        actions.app.notify(f"Could not open snippet browser: {error}")


@mod.action_class
class Actions:
    def show_snippet_browser():
        """Open the snippet browser at the language list."""
        _open_snippet_browser()

    def show_snippet_categories(language: str):
        """Open the snippet browser directly at categories for a language."""
        _open_snippet_browser(language)

    def show_snippet_values(language: str, category: str):
        """Open the snippet browser directly at snippets for a language/category."""
        _open_snippet_browser(language, category)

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
