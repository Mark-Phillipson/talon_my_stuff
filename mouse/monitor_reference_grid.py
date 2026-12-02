from talon import Module, ui
from talon.canvas import Canvas

mod = Module()

_grid_canvases = {}
_MONITOR_ONE_X_OFFSET = -10
_MONITOR_ONE_Y_OFFSET = 30
_MONITOR_TWO_X_OFFSET = -4
_MONITOR_TWO_Y_OFFSET = 50
_MONITOR_THREE_Y_OFFSET = 50


def _letter_label(index: int) -> str:
    label = ""
    value = index + 1
    while value > 0:
        value -= 1
        label = chr(ord("A") + (value % 26)) + label
        value //= 26
    return label


def _evenly_spaced_positions(start: float, end: float, count: int):
    if count <= 0:
        return []
    if count == 1:
        return [round(start)]
    step = (end - start) / (count - 1)
    return [round(start + (step * index)) for index in range(count)]


def _draw_screen_grid(canvas, screen, x_positions, y_positions, x_labels):
    left = screen.x
    right = screen.x + screen.width
    top = screen.y
    bottom = screen.y + screen.height

    canvas.paint.style = canvas.paint.Style.STROKE
    canvas.paint.stroke_width = 1
    canvas.paint.color = "44FF77"
    for x in x_positions:
        if left <= x <= right:
            canvas.draw_line(x, top, x, bottom)
    for y in y_positions:
        if top <= y <= bottom:
            canvas.draw_line(left, y, right, y)

    canvas.paint.style = canvas.paint.Style.FILL
    canvas.paint.typeface = "Segoe UI"
    canvas.paint.textsize = 20
    for index, x in enumerate(x_positions):
        if not (left <= x <= right):
            continue
        if index >= len(x_labels):
            continue
        text = x_labels[index]
        canvas.paint.color = "000000"
        canvas.draw_text(text, x + 7, top + 23)
        canvas.paint.color = "FFFFFF"
        canvas.draw_text(text, x + 6, top + 22)

    canvas.paint.textsize = 18
    for index, y in enumerate(y_positions):
        if not (top <= y <= bottom):
            continue
        text = _letter_label(index)
        canvas.paint.color = "000000"
        canvas.draw_text(text, left + 9, y - 5)
        canvas.paint.color = "FFFFFF"
        canvas.draw_text(text, left + 8, y - 6)


def _hide_grids():
    global _grid_canvases
    for canvas, draw_callback in _grid_canvases.values():
        try:
            canvas.unregister("draw", draw_callback)
        except Exception:
            pass
        try:
            canvas.close()
        except Exception:
            pass
    _grid_canvases = {}


def _show_grids():
    _hide_grids()

    screens = sorted(ui.screens(), key=lambda screen: screen.x)
    monitor_data = [
        (
            [
                "",
                *[chr(ord("A") + letter_index) for letter_index in range(26)],
                *[str(number) for number in range(1, 8)],
            ],
            21,
        ),
        (
            [str(number) for number in range(8, 48)],
            21,
        ),
        (
            [str(number) for number in range(48, 74)],
            15,
        ),
    ]

    for index, screen in enumerate(screens):
        if index >= len(monitor_data):
            break
        x_labels, y_count = monitor_data[index]
        x_positions = _evenly_spaced_positions(screen.x + 5, screen.x + screen.width - 5, len(x_labels))
        if index == 0:
            x_positions = [x + _MONITOR_ONE_X_OFFSET for x in x_positions]
        if index == 1:
            x_positions = [x + _MONITOR_TWO_X_OFFSET for x in x_positions]
        y_positions = _evenly_spaced_positions(screen.y + 5, screen.y + screen.height - 15, y_count)
        if index == 0:
            y_positions = [y + _MONITOR_ONE_Y_OFFSET for y in y_positions]
        if index == 1:
            y_positions = [y + _MONITOR_TWO_Y_OFFSET for y in y_positions]
            y_positions = [y - (row_index * 2) for row_index, y in enumerate(y_positions)]
        if index == 2:
            y_positions = [y + _MONITOR_THREE_Y_OFFSET for y in y_positions]
        canvas = Canvas.from_screen(screen)
        canvas.blocks_mouse = False
        if hasattr(canvas, "focused"):
            try:
                canvas.focused = False
            except Exception:
                pass
        if hasattr(canvas, "draggable"):
            try:
                canvas.draggable = False
            except Exception:
                pass

        draw_callback = (
            lambda x_positions=x_positions, y_positions=y_positions, x_labels=x_labels, screen=screen: (
                lambda draw_canvas: _draw_screen_grid(draw_canvas, screen, x_positions, y_positions, x_labels)
            )
        )()
        canvas.register("draw", draw_callback)
        canvas.freeze()
        _grid_canvases[index] = (canvas, draw_callback)


@mod.action_class
class Actions:
    def monitor_reference_grid_show():
        """Show transparent coordinate reference grids on monitors one to three."""
        _show_grids()

    def monitor_reference_grid_hide():
        """Hide monitor coordinate reference grids."""
        _hide_grids()

    def monitor_reference_grid_toggle():
        """Toggle monitor coordinate reference grids."""
        if _grid_canvases:
            _hide_grids()
            return
        _show_grids()

    def monitor_reference_grid_refresh():
        """Refresh monitor coordinate reference grids."""
        _show_grids()
