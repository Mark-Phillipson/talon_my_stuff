"""Map-specific resource point capture and HUD labels for Company of Heroes 3.

Coordinates are stored normalized (0..1) against the tactical-map rectangle.
Each map is stored as a separate JSON file in games/coh3_maps.
"""
import importlib.util
import json
import re
from pathlib import Path

from talon import Context, Module, actions, imgui, ui
from talon.canvas import Canvas
from talon.types import Rect

mod = Module()
ctx = Context()

mod.list("coh3_map", desc="Available Company of Heroes 3 maps")
mod.list("coh3_point", desc="Configured spoken phrases for map points")
mod.list("coh3_category", desc="COH3 map point categories")

MAP_DIR = Path(__file__).parent / "coh3_maps"
CATEGORIES = ("munitions", "fuel", "manpower", "victory", "green_cover")
CATEGORY_PREFIX = {
    "munitions": "M",
    "fuel": "F",
    "manpower": "P",
    "victory": "V",
    "green_cover": "G",
}
KEYBOARD_NAME = "coh3_map_points"

_current_map = None
_current_path = None
_current_data = None
_map_label_canvas = None
_command_annotations_visible = True


def _slug(value):
    value = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    if not value:
        raise ValueError("Map name must contain letters or numbers")
    return value


def _number_to_words(value: str):
    digits = {
        "0": "zero",
        "1": "one",
        "2": "two",
        "3": "three",
        "4": "four",
        "5": "five",
        "6": "six",
        "7": "seven",
        "8": "eight",
        "9": "nine",
    }
    return " ".join(digits[d] for d in value if d in digits)


def _normalize_spoken_phrase(spoken: str, point_id: str = ""):
    if not isinstance(spoken, str):
        raise ValueError(f"Spoken phrase for {point_id or 'point'} must be a string")
    phrase = spoken.strip().lower()
    if not phrase:
        raise ValueError(f"Spoken phrase for {point_id or 'point'} is required")
    phrase = phrase.replace("_", " ")
    if re.fullmatch(r"[a-z]+\d+", phrase):
        prefix, suffix = re.match(r"([a-z]+)(\d+)", phrase).groups()
        return f"{prefix} {_number_to_words(suffix)}"
    # Talon's dynamic lists expect spoken number words, not digit tokens.
    # Convert numbers anywhere in a phrase, e.g. "munitions 1" -> "munitions one".
    phrase = re.sub(r"\d+", lambda match: _number_to_words(match.group()), phrase)
    return phrase


def _normalize_spoken_phrases(spoken, point_id: str = ""):
    """Return a de-duplicated list of accepted spoken variants."""
    if isinstance(spoken, str):
        spoken = [spoken]
    if not isinstance(spoken, list) or not spoken:
        raise ValueError(
            f"Spoken phrases for {point_id or 'point'} must be a non-empty array"
        )
    phrases = []
    for phrase in spoken:
        normalized = _normalize_spoken_phrase(phrase, point_id)
        if normalized not in phrases:
            phrases.append(normalized)
    return phrases


def _map_files():
    MAP_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(MAP_DIR.glob("*.json"))


def _read_map(path):
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    _validate_map(data)
    return data


def _validate_map(data):
    if not isinstance(data, dict):
        raise ValueError("Map configuration must be a JSON object")
    if not data.get("mapName"):
        raise ValueError("Map configuration requires mapName")
    if data.get("gameMode") not in ("annihilation", "victoryPoint"):
        raise ValueError("gameMode must be annihilation or victoryPoint")
    points = data.get("points")
    if not isinstance(points, dict):
        raise ValueError("Map configuration requires a points object")
    for category in CATEGORIES:
        # Older saved profiles predate newer point categories. Add empty lists
        # in memory so recording those categories works without recreating maps.
        entries = points.setdefault(category, [])
        if not isinstance(entries, list):
            raise ValueError(f"{category} must be a list")
        for point in entries:
            if not isinstance(point, dict):
                raise ValueError(f"Each {category} point must be an object")
            if not point.get("id") or not point.get("spoken"):
                raise ValueError(f"Each {category} point requires id and spoken")
            # Older profiles used a single string; transparently migrate it
            # in memory to the current array-based representation.
            point["spoken"] = _normalize_spoken_phrases(
                point["spoken"], point.get("id")
            )
            if not isinstance(point.get("x"), (int, float)) or not 0 <= point["x"] <= 1:
                raise ValueError(f"{point['id']} x must be between 0 and 1")
            if not isinstance(point.get("y"), (int, float)) or not 0 <= point["y"] <= 1:
                raise ValueError(f"{point['id']} y must be between 0 and 1")


def _save_current():
    if _current_data is None:
        raise ValueError("Load or create a map first")
    _validate_map(_current_data)
    if _current_path is None:
        # Session-only automatic detection is intentionally not persisted.
        return
    with _current_path.open("w", encoding="utf-8") as file:
        json.dump(_current_data, file, indent=2, ensure_ascii=False)
        file.write("\n")


def _point_entries():
    if not _current_data:
        return []
    return [
        point
        for category in CATEGORIES
        for point in _current_data["points"].get(category, [])
    ]


def _clear_map_labels():
    global _map_label_canvas
    if _map_label_canvas is not None:
        try:
            _map_label_canvas.unregister("draw", _paint_map_labels)
        except Exception:
            pass
        try:
            _map_label_canvas.close()
        except Exception:
            pass
        _map_label_canvas = None


def _paint_command_annotations(canvas, bounds):
    """Draw a compact, non-blocking command cheat sheet around the map edges."""
    if not _command_annotations_visible:
        return

    canvas.paint.typeface = "Segoe UI"
    canvas.paint.textsize = 13
    canvas.paint.style = canvas.paint.Style.FILL
    padding = 7
    line_height = 18
    gap = 8
    panels = [
        (bounds["left"] + gap, bounds["top"] + gap, [
            "LOAD: load map <map>",
            "EXAMPLE: load map crossroads",
            "SHOW: show commands",
            "HIDE: hide commands",
        ]),
        (bounds["right"] - 650 - gap, bounds["top"] + gap, [
            "CAPTURE: capture <point>",
            "EXAMPLE: capture mike three",
            "GROUP: capture <point> with group <number>",
            "EXAMPLE: capture fox two with group one",
        ]),
        (bounds["left"] + gap, bounds["bottom"] - (5 * line_height + 2 * padding) - gap, [
            "RECORD: record map point <category> spoken as <name>",
            "EXAMPLE: record map point green cover spoken as green cover one",
            "MOVE TO / HOLD: <point> (e.g. green cover one)",
            "CAPTURE ALL: capture all <resource> with group <number>",
            "EXAMPLE: capture all fuel with group one",
        ]),
        (bounds["right"] - 650 - gap, bounds["bottom"] - (4 * line_height + 2 * padding) - gap, [
            "MOVE: move map point <point>",
            "EXAMPLE: move map point mike three",
            "DELETE: delete map point <spoken name>",
            "EXAMPLE: delete map point fox two",
        ]),
    ]

    for x, y, lines in panels:
        width = max(canvas.paint.measure_text(line)[1].width for line in lines) + 2 * padding
        height = len(lines) * line_height + 2 * padding
        canvas.paint.color = "000000"
        canvas.draw_rect(Rect(x, y, width, height))
        canvas.paint.color = "FFFFFF"
        for index, line in enumerate(lines):
            canvas.draw_text(line, x + padding, y + padding + (index + 1) * line_height - 3)


def _paint_map_labels(canvas):
    if not _current_data:
        return
    bounds = _current_data.get("tacticalMapBounds")
    if not bounds or not all(key in bounds for key in ("left", "top", "right", "bottom")):
        return
    left, top = bounds["left"], bounds["top"]
    width = bounds["right"] - left
    height = bounds["bottom"] - top
    if width <= 0 or height <= 0:
        return

    _paint_command_annotations(canvas, bounds)

    canvas.paint.typeface = "Segoe UI"
    canvas.paint.textsize = 18
    canvas.paint.style = canvas.paint.Style.FILL
    padding = 6
    gap = 9
    placed = []

    points = sorted(
        _point_entries(),
        key=lambda point: (
            round(top + point["y"] * height),
            round(left + point["x"] * width),
            point["id"],
        ),
    )
    anchors = [
        (
            round(left + point["x"] * width),
            round(top + point["y"] * height),
        )
        for point in points
    ]
    for point in points:
        x = round(left + point["x"] * width)
        y = round(top + point["y"] * height)

        # Draw a crosshair at the exact stored coordinate used for capture.
        # The label is deliberately offset; this marker is the true target.
        canvas.paint.style = canvas.paint.Style.STROKE
        canvas.paint.stroke_width = 2
        canvas.paint.color = "000000"
        canvas.draw_line(x - 9, y, x + 9, y)
        canvas.draw_line(x, y - 9, x, y + 9)
        canvas.paint.color = "00FFFF"
        canvas.draw_line(x - 7, y, x + 7, y)
        canvas.draw_line(x, y - 7, x, y + 7)
        canvas.paint.style = canvas.paint.Style.FILL

        text = point["id"]
        text_rect = canvas.paint.measure_text(text)[1]
        box_w = text_rect.width + padding * 2
        box_h = text_rect.height + padding * 2

        # Try positions around the marker in a stable order. This keeps the
        # label close to its point while avoiding labels already on screen.
        candidates = [
            (x - box_w - gap, y - box_h - gap),
            (x + gap, y - box_h - gap),
            (x - box_w - gap, y + gap),
            (x + gap, y + gap),
            (x - box_w - gap, y - box_h // 2),
            (x + gap, y - box_h // 2),
            (x - box_w // 2, y - box_h - gap),
            (x - box_w // 2, y + gap),
        ]

        def overlaps(a, b):
            return not (
                a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]
                or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1]
            )

        valid = []
        for label_x, label_y in candidates:
            label_x = max(2, min(label_x, bounds["right"] - box_w - 2))
            label_y = max(2, min(label_y, bounds["bottom"] - box_h - 2))
            rect = (label_x, label_y, box_w, box_h)
            if any(overlaps(rect, existing) for existing in placed):
                continue
            if any(
                abs(label_x + box_w / 2 - ax) < box_w / 2 + 8
                and abs(label_y + box_h / 2 - ay) < box_h / 2 + 8
                for ax, ay in anchors if (ax, ay) != (x, y)
            ):
                continue
            valid.append((label_x, label_y))
        if valid:
            label_x, label_y = valid[0]
        else:
            # Dense clusters may have no collision-free slot. Choose the
            # candidate that overlaps the fewest existing labels.
            scored = []
            for candidate_x, candidate_y in candidates:
                candidate_x = max(2, min(candidate_x, bounds["right"] - box_w - 2))
                candidate_y = max(2, min(candidate_y, bounds["bottom"] - box_h - 2))
                candidate_rect = (candidate_x, candidate_y, box_w, box_h)
                collision_count = sum(
                    overlaps(candidate_rect, existing) for existing in placed
                )
                scored.append((collision_count, candidate_x, candidate_y))
            _, label_x, label_y = min(scored)

        label_colors = {
            "M": "2864DC",  # munitions: blue
            "F": "E6A800",  # fuel: amber
            "P": "8B4CC4",  # manpower: purple
            "V": "D83B3B",  # victory: red
            "G": "278A45",  # green cover: green
        }
        canvas.paint.color = label_colors.get(text[:1], "000000")
        canvas.draw_rect(Rect(label_x, label_y, box_w, box_h))
        canvas.paint.color = "FFFFFF"
        canvas.draw_text(text, label_x + padding, label_y + box_h - padding)
        placed.append((label_x, label_y, box_w, box_h))


def _refresh_labels():
    global _map_label_canvas
    # Hide any labels left by the previously loaded map before rebuilding.
    _clear_map_labels()
    if not _current_data:
        return
    bounds = _current_data.get("tacticalMapBounds")
    if not bounds or not all(key in bounds for key in ("left", "top", "right", "bottom")):
        return
    left, top = bounds["left"], bounds["top"]
    width = bounds["right"] - left
    height = bounds["bottom"] - top
    if width <= 0 or height <= 0:
        return

    screen = ui.active_window().screen if ui.active_window() else ui.screens()[0]
    canvas = Canvas.from_screen(screen)
    canvas.blocks_mouse = False
    canvas.register("draw", _paint_map_labels)
    canvas.freeze()
    _map_label_canvas = canvas


def _update_talon_lists():
    """Publish the current map and point choices to Talon's voice grammar."""
    maps = {}
    for path in _map_files():
        try:
            data = _read_map(path)
            maps[data["mapName"]] = path.stem
        except (OSError, ValueError, json.JSONDecodeError):
            continue

    points = {}
    for point in _point_entries():
        # Accept both the configured custom phrase and the point's stable ID.
        # Talon list entries use spoken number words (for example, "mike three").
        for phrase in point["spoken"]:
            existing = points.get(phrase)
            if existing is not None and existing != point["id"]:
                print(
                    f"[COH3] Spoken phrase '{phrase}' is shared by "
                    f"{existing} and {point['id']}; keeping the first match"
                )
                continue
            points[phrase] = point["id"]
        point_id_match = re.fullmatch(r"([A-Z])(\d+)", point["id"])
        if point_id_match:
            letter, number = point_id_match.groups()
            spoken_prefix = {
                "M": "mike",
                "F": "fox",
                "P": "pitt",
                "V": "victor",
                "G": "green cover",
            }.get(letter)
            if spoken_prefix:
                alias = f"{spoken_prefix} {_number_to_words(number)}"
                existing = points.get(alias)
                if existing is None or existing == point["id"]:
                    points[alias] = point["id"]

    ctx.lists["user.coh3_map"] = maps
    ctx.lists["user.coh3_point"] = points
    ctx.lists["user.coh3_category"] = {
        "bullets": "munitions",
        "munitions": "munitions",
        "fuel": "fuel",
        "manpower": "manpower",
        "man": "manpower",
        "power": "manpower",
        "man power": "manpower",
        "victory": "victory",
        "green cover": "green_cover",
        "green covers": "green_cover",
        "cover": "green_cover",
    }


def _coh3_point_screen_position(point_id: str):
    if _current_data is None:
        raise ValueError("Create or load a map first")
    print(f"Getting screen position for point {point_id}")
    bounds = _current_data.get("tacticalMapBounds")
    if not bounds or not all(key in bounds for key in ("left", "top", "right", "bottom")):
        raise ValueError("Set tactical-map corners first")

    for category in CATEGORIES:
        for point in _current_data["points"].get(category, []):
            if point["id"] == point_id:
                left, top = bounds["left"], bounds["top"]
                width = bounds["right"] - left
                height = bounds["bottom"] - top
                return (
                    round(left + point["x"] * width),
                    round(top + point["y"] * height),
                )
    raise ValueError(f"Unknown map point: {point_id}")


@mod.action_class
class Actions:
    def coh3_create_map(map_name: str, game_mode: str):
        """Create and load a new COH3 map configuration."""
        global _current_map, _current_path, _current_data
        if game_mode not in ("annihilation", "victoryPoint"):
            raise ValueError("Use annihilation or victoryPoint")
        MAP_DIR.mkdir(parents=True, exist_ok=True)
        path = MAP_DIR / f"{_slug(map_name)}.json"
        if path.exists():
            raise ValueError(f"Map already exists: {map_name}")
        _current_map = map_name
        _current_path = path
        _current_data = {
            "mapName": map_name,
            "gameMode": game_mode,
            "tacticalMapBounds": None,
            "points": {category: [] for category in CATEGORIES},
        }
        _save_current()
        _update_talon_lists()
        actions.app.notify(f"COH3 map created: {map_name}")

    def coh3_load_map(map_slug: str):
        """Load a map configuration by its file slug."""
        global _current_map, _current_path, _current_data
        path = MAP_DIR / f"{_slug(map_slug)}.json"
        if not path.exists():
            raise ValueError(f"Map configuration not found: {map_slug}")
        data = _read_map(path)
        _current_map = data["mapName"]
        _current_path = path
        _current_data = data
        _update_talon_lists()
        _refresh_labels()
        # Show the command cheat sheet whenever a saved map is loaded, so
        # the point-editing commands are immediately available as a reminder.
        _command_annotations_visible = True
        _refresh_labels()
        actions.app.notify(f"COH3 map loaded: {_current_map}")

    def coh3_set_map_corner(corner: str):
        """Capture the current mouse position as a tactical-map corner."""
        if _current_data is None:
            raise ValueError("Create or load a map first")
        if corner not in ("topLeft", "bottomRight"):
            raise ValueError("Corner must be topLeft or bottomRight")
        x = actions.user.query_mouse_position_x()
        y = actions.user.query_mouse_position_y()
        bounds = _current_data.get("tacticalMapBounds") or {}
        if corner == "topLeft":
            bounds.update({"left": x, "top": y})
        else:
            bounds.update({"right": x, "bottom": y})
        _current_data["tacticalMapBounds"] = bounds
        if all(key in bounds for key in ("left", "top", "right", "bottom")):
            if bounds["right"] <= bounds["left"] or bounds["bottom"] <= bounds["top"]:
                raise ValueError("Bottom-right corner must be below and right of top-left")
        _save_current()
        _refresh_labels()
        actions.app.notify(f"COH3 tactical map {corner} saved")

    def coh3_record_point(category: str, spoken: str):
        """Capture the mouse position as a point using its custom spoken phrase."""
        if _current_data is None:
            raise ValueError("Create or load a map first")
        if category not in CATEGORIES:
            raise ValueError(f"Unknown point category: {category}")
        if category == "victory" and _current_data["gameMode"] == "annihilation":
            raise ValueError("Annihilation maps do not have victory points")
        spoken = _normalize_spoken_phrase(spoken, "captured point")
        if any(
            spoken in point["spoken"] for point in _point_entries()
        ):
            raise ValueError(f"That spoken phrase is already in use: {spoken}")
        bounds = _current_data.get("tacticalMapBounds")
        if not bounds or not all(key in bounds for key in ("left", "top", "right", "bottom")):
            actions.app.notify(
                "Set tactical-map corners first: say 'map corner top left' then 'map corner bottom right'"
            )
            return
        width = bounds["right"] - bounds["left"]
        height = bounds["bottom"] - bounds["top"]
        if width <= 0 or height <= 0:
            actions.app.notify("Tactical-map bounds are invalid; recapture top-left and bottom-right corners")
            return

        x = actions.user.query_mouse_position_x()
        y = actions.user.query_mouse_position_y()
        normalized_x = (x - bounds["left"]) / width
        normalized_y = (y - bounds["top"]) / height
        if not 0 <= normalized_x <= 1 or not 0 <= normalized_y <= 1:
            actions.app.notify("Mouse cursor is outside the calibrated tactical map")
            return

        entries = _current_data["points"][category]
        prefix = CATEGORY_PREFIX[category]
        numbers = [
            int(match.group(1))
            for point in _point_entries()
            if (match := re.fullmatch(prefix + r"(\d+)", point["id"]))
        ]
        point_id = f"{prefix}{max(numbers, default=0) + 1}"
        entries.append({
            "id": point_id,
            "spoken": [spoken],
            "x": round(normalized_x, 6),
            "y": round(normalized_y, 6),
        })
        _save_current()
        _update_talon_lists()
        _refresh_labels()
        actions.app.notify(f"Saved {point_id} as {spoken}")

    def coh3_move_map_point(point_id: str):
        """Move an existing map point to the current pointer position."""
        if _current_data is None or _current_path is None:
            raise ValueError("Load a saved map profile before editing points")
        bounds = _current_data.get("tacticalMapBounds")
        if not bounds or not all(key in bounds for key in ("left", "top", "right", "bottom")):
            raise ValueError("Set tactical-map corners before moving points")
        width = bounds["right"] - bounds["left"]
        height = bounds["bottom"] - bounds["top"]
        if width <= 0 or height <= 0:
            raise ValueError("Tactical-map bounds are invalid")

        x = actions.user.query_mouse_position_x()
        y = actions.user.query_mouse_position_y()
        normalized_x = (x - bounds["left"]) / width
        normalized_y = (y - bounds["top"]) / height
        if not 0 <= normalized_x <= 1 or not 0 <= normalized_y <= 1:
            raise ValueError("Pointer is outside the calibrated tactical map")

        for point in _point_entries():
            if point["id"] == point_id:
                point["x"] = round(normalized_x, 6)
                point["y"] = round(normalized_y, 6)
                _save_current()
                _refresh_labels()
                actions.app.notify(f"Moved {point_id} and saved map")
                return
        raise ValueError(f"Unknown map point: {point_id}")

    def coh3_delete_map_point_from_spoken(spoken: str):
        """Resolve a spoken point ID such as 'mike three' and delete that point."""
        phrase = _normalize_spoken_phrase(spoken)
        prefixes = {
            "M": "mike",
            "F": "fox",
            "P": "pitt",
            "V": "victor",
            "G": "green cover",
        }

        matches = set()
        for point in _point_entries():
            if phrase in _normalize_spoken_phrases(point["spoken"], point["id"]):
                matches.add(point["id"])
                continue

            point_id_match = re.fullmatch(r"([A-Z])(\d+)", point["id"])
            if point_id_match:
                letter, number = point_id_match.groups()
                prefix_word = prefixes.get(letter)
                if prefix_word and phrase == f"{prefix_word} {_number_to_words(number)}":
                    matches.add(point["id"])

        if not matches:
            raise ValueError(f"No map point matches the spoken phrase: {spoken}")
        if len(matches) > 1:
            raise ValueError(f"Spoken phrase is ambiguous: {spoken}")

        point_id = matches.pop()
        print(f"[COH3] Delete command resolved to point ID: {point_id}")
        actions.user.coh3_delete_map_point(point_id)

    def coh3_delete_map_point(point_id: str):
        """Delete an existing point from the loaded map profile."""
        if _current_data is None or _current_path is None:
            raise ValueError("Load a saved map profile before editing points")
        for category in CATEGORIES:
            entries = _current_data["points"].get(category, [])
            for index, point in enumerate(entries):
                if point["id"] == point_id:
                    del entries[index]
                    _save_current()
                    _update_talon_lists()
                    _refresh_labels()
                    actions.app.notify(f"Deleted {point_id} and saved map")
                    return
        raise ValueError(f"Unknown map point: {point_id}")

    def coh3_capture_point(point_id: str):
        """Shift-right-click a single capture point on the tactical map."""
        x, y = _coh3_point_screen_position(point_id)
        print(f"Capturing point {point_id} at screen position ({x}, {y})")
        actions.mouse_move(x, y)
        actions.sleep("20ms")
        actions.key("shift:down")
        actions.sleep("20ms")
        actions.mouse_click(1)
        actions.sleep("20ms")
        actions.key("shift:up")
        actions.app.notify(f"Shift right-clicked {point_id}")

    def coh3_move_to_point(point_id: str):
        """Right-click a map point to move units there (including green cover)."""
        x, y = _coh3_point_screen_position(point_id)
        actions.mouse_move(x, y)
        actions.sleep("20ms")
        actions.mouse_click(1)
        actions.app.notify(f"Move order sent to {point_id}")

    def coh3_open_tactical_map():
        """Open the tactical map with the most recently loaded map profile."""
        if _current_data is None:
            actions.user.coh3_load_map("crossroads")
        actions.key("m")
        actions.user.coh3_show_command_overlay()

    def coh3_capture_category(category: str):
        """Shift-right-click every point in a category on the tactical map."""
        if _current_data is None:
            raise ValueError("Create or load a map first")
        if category not in CATEGORIES:
            raise ValueError(f"Unknown point category: {category}")
        if category == "green_cover":
            raise ValueError("Green cover is a destination, not a capture objective")
        for point in _current_data["points"].get(category, []):
            actions.user.coh3_capture_point(point["id"])

    def coh3_auto_detect_map_points():
        """Detect resource points on the current tactical map for this session."""
        global _current_map, _current_path, _current_data
        # Load the experimental detector only when requested. It reuses the
        # screen-ocr package bundled with talon-gaze-ocr and Talon's native OCR.
        try:
            detector_path = Path(__file__).with_name("coh3_auto_map_detection.py")
            spec = importlib.util.spec_from_file_location(
                "coh3_auto_map_detection", detector_path
            )
            if spec is None or spec.loader is None:
                raise ImportError(f"Could not create a module loader for {detector_path}")
            detector = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(detector)
            result = detector.detect_resource_points()
        except Exception as error:
            message = (
                "COH3 automatic detection failed: "
                f"{type(error).__name__}: {error}"
            )
            actions.app.notify(message)
            raise RuntimeError(message) from error

        width, height = result["imageSize"]
        points = {category: [] for category in CATEGORIES}
        for detected in result["points"]:
            points[detected["category"]].append({
                "id": detected["id"],
                "spoken": _normalize_spoken_phrase(detected["spoken"]),
                "x": detected["x"],
                "y": detected["y"],
            })

        # Automatic detections are session-only; no per-map JSON is written.
        _current_map = "Automatic tactical-map detection"
        _current_path = None
        _current_data = {
            "mapName": _current_map,
            "gameMode": "victoryPoint",
            "tacticalMapBounds": {
                "left": 0, "top": 0, "right": width, "bottom": height,
            },
            "points": points,
        }
        _update_talon_lists()
        _refresh_labels()
        actions.app.notify("Automatic detection complete. Review the markers before using voice targeting.")
        for warning in result["warnings"]:
            print(f"COH3 automatic detection: {warning}")

    def coh3_analyse_map_with_ai(map_name: str):
        """Analyse the visible COH3 map once with OpenAI and save its points."""
        global _current_map, _current_path, _current_data
        if not map_name or not map_name.strip():
            raise ValueError("Provide a name for this map")
        MAP_DIR.mkdir(parents=True, exist_ok=True)
        path = MAP_DIR / f"{_slug(map_name)}.json"
        if path.exists():
            raise ValueError(
                f"Map profile already exists: {path.stem}. "
                "Load the existing map or choose a different name; existing profiles are never overwritten."
            )

        try:
            detector_path = Path(__file__).with_name("coh3_auto_map_detection.py")
            spec = importlib.util.spec_from_file_location(
                "coh3_auto_map_detection", detector_path
            )
            if spec is None or spec.loader is None:
                raise ImportError(f"Could not load {detector_path}")
            detector = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(detector)
            # Remove our own point-label overlay from the image sent for analysis.
            # Otherwise the vision model can mistake existing labels for map content.
            _clear_map_labels()
            try:
                image_base64, width, height = detector.capture_screen_png_base64()
            finally:
                _refresh_labels()
            prompt = (
                "Analyse this Company of Heroes 3 tactical-map screenshot. "
                "Return ONLY a JSON object with this exact shape: "
                '{"blueBase":{"x":0.0,"y":0.0},"points":['
                '{"symbol":"fuel_can|munition_bullets|manpower_circle_dot|victory_star",'
                '"x":0.0,"y":0.0}]} . '
                "Coordinates must be normalised to the ENTIRE supplied image: "
                "x and y between 0 and 1, measured from the top-left. "
                "Identify EVERY visible strategic resource point and victory "
                "point, including points near the edge of the playable map. "
                "The +number beside a resource is its income per game turn, NOT "
                "the resource type. Values such as +4 and +8 are valid yields; "
                "the same resource type may have different yields on different "
                "maps. Never use the yield number to classify a point. "
                "Classify each point ONLY by its visible symbol and return the "
                "symbol field, not a guessed category. Use fuel_can for the "
                "jerry-can, munition_bullets for the small cluster of bullets, "
                "manpower_circle_dot for the circle-with-a-dot, and victory_star "
                "for the distinct five-point star. Each physical icon must appear "
                "exactly once in the output, with exactly one symbol. Never report "
                "the same location under two different symbols. Do not infer a "
                "symbol from nearby income text, position, colour, or territory. "
                "Do not treat plain hollow circles, unit-position decorators, "
                "territory boundaries, buildings, resource amount text, or "
                "decorative map symbols as points. For each point, put x and y "
                "at the centre of its actual icon, not the nearby +number text. "
                "If a symbol is partly obscured, include it only if its category "
                "is still recognisable. Do not invent points or omit clearly "
                "recognisable ones. "
                "blueBase must be the approximate centre of the blue player "
                "territory. Do not include explanations or markdown."
            )
            response_text = actions.user.analyse_image_with_open_ai(
                image_base64, prompt
            )
            result = json.loads(response_text)
            base = result.get("blueBase")
            if not isinstance(base, dict):
                raise ValueError("AI response did not include blueBase coordinates")
            base_x, base_y = float(base["x"]), float(base["y"])
            if not (0 <= base_x <= 1 and 0 <= base_y <= 1):
                raise ValueError("AI returned invalid blue-base coordinates")

            grouped = {category: [] for category in CATEGORIES}
            symbol_categories = {
                "fuel_can": "fuel",
                "munition_bullets": "munitions",
                "manpower_circle_dot": "manpower",
                "victory_star": "victory",
            }
            legacy_categories = {
                "fuel": "fuel",
                "munitions": "munitions",
                "manpower": "manpower",
                "victory": "victory",
            }
            for item in result.get("points", []):
                symbol = str(item.get("symbol", "")).lower().strip()
                category = symbol_categories.get(symbol)
                if category is None:
                    # Keep older model responses readable while requiring
                    # explicit symbols in the current prompt.
                    category = legacy_categories.get(
                        str(item.get("category", "")).lower().strip()
                    )
                if category not in grouped:
                    continue
                x, y = float(item["x"]), float(item["y"])
                if not (0 <= x <= 1 and 0 <= y <= 1):
                    continue
                grouped[category].append((x, y))

            # A resource icon cannot occupy the same physical location as a
            # victory star. Suppress close resource duplicates of detected
            # stars; this also guards against the occasional star being
            # mistaken for a nearby resource marker by the vision model.
            victory_locations = grouped["victory"]
            for category in ("fuel", "munitions", "manpower"):
                grouped[category] = [
                    point for point in grouped[category]
                    if not any(
                        (point[0] - star[0]) ** 2 + (point[1] - star[1]) ** 2
                        < 0.012 ** 2
                        for star in victory_locations
                    )
                ]

            prefixes = CATEGORY_PREFIX
            saved_points = {category: [] for category in CATEGORIES}
            for category in CATEGORIES:
                ordered = sorted(
                    grouped[category],
                    key=lambda point: (
                        (point[0] - base_x) ** 2 + (point[1] - base_y) ** 2
                    )
                )
                for number, (x, y) in enumerate(ordered, 1):
                    point_id = f"{prefixes[category]}{number}"
                    saved_points[category].append({
                        "id": point_id,
                        "spoken": [
                            _normalize_spoken_phrase(f"{category} {number}", point_id),
                            _normalize_spoken_phrase(
                                f"{ {'munitions': 'mike', 'fuel': 'fox', 'manpower': 'pitt', 'victory': 'victor'}[category]} {number}",
                                point_id,
                            ),
                        ],
                        "x": round(x, 6),
                        "y": round(y, 6),
                    })

            data = {
                "mapName": map_name.strip(),
                "gameMode": "victoryPoint",
                "tacticalMapBounds": {
                    "left": 0, "top": 0, "right": width, "bottom": height,
                },
                "points": saved_points,
            }
            _validate_map(data)
            with path.open("w", encoding="utf-8") as file:
                json.dump(data, file, indent=2, ensure_ascii=False)
                file.write("\n")

            _current_map = data["mapName"]
            _current_path = path
            _current_data = data
            _update_talon_lists()
            _refresh_labels()
            count = sum(len(items) for items in saved_points.values())
            actions.app.notify(
                f"AI map analysis saved: {map_name.strip()} ({count} points). "
                "Review the markers before using voice targeting."
            )
            print(
                f"[COH3 AI map analysis] saved {count} points for "
                f"{map_name.strip()} using gpt-5.4-mini"
            )
        except Exception as error:
            message = f"COH3 AI map analysis failed: {type(error).__name__}: {error}"
            actions.app.notify(message)
            raise RuntimeError(message) from error

    def coh3_refresh_map_labels():
        """Refresh the labels for the currently loaded COH3 map."""
        _refresh_labels()

    def coh3_dismiss_overlay():
        """Hide map point markers and close the command overlay."""
        _clear_map_labels()
        gui = globals().get("gui_heroes_commands")
        if gui is not None and gui.showing:
            gui.hide()
        actions.app.notify("COH3 overlay dismissed")

    def coh3_hide_command_overlay():
        """Hide the edge-annotated Heroes Three command cheat sheet."""
        global _command_annotations_visible
        _command_annotations_visible = False
        _refresh_labels()

    def coh3_show_command_overlay():
        """Show the edge-annotated command cheat sheet without stealing focus."""
        global _command_annotations_visible
        _command_annotations_visible = True
        _refresh_labels()


# The command cheat sheet is drawn directly onto the screen canvas around
# the tactical-map edges; no blocking ImGui window is opened.


# Populate the map-name list as soon as this module loads.
_update_talon_lists()
