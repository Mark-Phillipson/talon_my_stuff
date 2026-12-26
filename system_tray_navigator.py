"""Windows notification-area icon discovery and voice-selectable labels.

The native toolbar API is queried in Explorer's process. No mouse movement or
keyboard focus changes are used to display the labels or activate an icon.
"""
import atexit
import ctypes
import json
import locale
import os
import shutil
import subprocess
import time
import threading
from ctypes import wintypes

from talon import Module, cron, ui
from talon.canvas import Canvas
from talon.types import Rect


mod = Module()

WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
TB_BUTTONCOUNT = 0x0418
TB_GETBUTTON = 0x0417
TB_GETITEMRECT = 0x041D
PROCESS_VM_OPERATION = 0x0008
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_READWRITE = 0x04
SMTO_ABORTIFHUNG = 0x0002

_canvases = []
_current_items = []
_current_items_discovered_at = 0.0
_DISCOVERY_CACHE_SECONDS = 30
_operation_lock = threading.Lock()
_uia_process = None
_uia_process_lock = threading.Lock()
_uia_response_buffer = bytearray()
_MAX_BUTTONS_PER_TOOLBAR = 128
_LABEL_WIDTH = 44
_LABEL_HEIGHT = 32


class TBBUTTON(ctypes.Structure):
    _fields_ = [
        ("iBitmap", ctypes.c_int),
        ("idCommand", ctypes.c_int),
        ("fsState", ctypes.c_byte),
        ("fsStyle", ctypes.c_byte),
        ("bReserved", ctypes.c_byte * (6 if ctypes.sizeof(ctypes.c_void_p) == 8 else 2)),
        ("dwData", ctypes.c_void_p),
        ("iString", ctypes.c_void_p),
    ]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class TRAYDATA(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HANDLE),
    ]


def _windows_api():
    if os.name != "nt":
        raise OSError("The system tray navigator is available only on Windows.")
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.EnumChildWindows.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.LPARAM]
    user32.EnumChildWindows.restype = wintypes.BOOL
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.MapWindowPoints.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.POINTER(wintypes.POINT), wintypes.UINT]
    user32.MapWindowPoints.restype = ctypes.c_int
    user32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
    user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t

    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    kernel32.VirtualAllocEx.restype = ctypes.c_void_p
    kernel32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    kernel32.ReadProcessMemory.restype = wintypes.BOOL
    kernel32.VirtualFreeEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
    kernel32.VirtualFreeEx.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    return user32, kernel32


def _find_toolbars():
    user32, _ = _windows_api()
    found = []
    parents_found = []
    class_counts = {}
    toolbar_visibility = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        class_name = ctypes.create_unicode_buffer(128)
        user32.GetClassNameW(hwnd, class_name, len(class_name))
        name = class_name.value or "<unknown>"
        class_counts[name] = class_counts.get(name, 0) + 1
        if name == "ToolbarWindow32":
            visible = bool(user32.IsWindowVisible(hwnd))
            toolbar_visibility.append(visible)
            if visible:
                found.append(hwnd)
        return True

    for class_name in ("Shell_TrayWnd", "NotifyIconOverflowWindow"):
        parent = user32.FindWindowW(class_name, None)
        if parent:
            parents_found.append(class_name)
            user32.EnumChildWindows(parent, ctypes.cast(callback, ctypes.c_void_p), 0)

    unique = list(dict.fromkeys(found))
    print("System tray navigator: parents={}, child classes={}".format(
        parents_found, sorted(class_counts.items())
    ))
    print("System tray navigator: ToolbarWindow32 visibility={}".format(
        toolbar_visibility
    ))
    return unique


def _stop_uia_server():
    global _uia_process
    process = _uia_process
    _uia_process = None
    _uia_response_buffer.clear()
    if process is not None:
        try:
            process.stdin.write((json.dumps({"Action": "Stop"}) + "\n").encode(locale.getpreferredencoding(False)))
            process.stdin.flush()
            process.wait(timeout=1)
        except Exception:
            try:
                process.kill()
            except Exception:
                pass


def _uia_bytes_available():
    """Return the number of bytes waiting on the PowerShell stdout pipe."""
    if _uia_process is None or _uia_process.poll() is not None:
        return 0
    import msvcrt
    handle = msvcrt.get_osfhandle(_uia_process.stdout.fileno())
    available = wintypes.DWORD()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.PeekNamedPipe.argtypes = [
        wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.PeekNamedPipe.restype = wintypes.BOOL
    if not kernel32.PeekNamedPipe(
        handle, None, 0, None, ctypes.byref(available), None
    ):
        raise ctypes.WinError(ctypes.get_last_error())
    return available.value


def _poll_uia_response(callback):
    """Poll the pipe using Talon's cron scheduler; never block the speech thread."""
    try:
        available = _uia_bytes_available()
        if available:
            chunk = os.read(_uia_process.stdout.fileno(), min(available, 65536))
            _uia_response_buffer.extend(chunk)

        newline = _uia_response_buffer.find(b"\n")
        if newline >= 0:
            line = bytes(_uia_response_buffer[:newline])
            del _uia_response_buffer[:newline + 1]
            result = json.loads(line.decode(locale.getpreferredencoding(False)))
            callback(result, None)
            return

        if _uia_process is None or _uia_process.poll() is not None:
            error = "PowerShell UIA server stopped before returning a response."
            callback(None, error)
            return
        cron.after("50ms", lambda: _poll_uia_response(callback))
    except Exception as error:
        callback(None, str(error))


def _send_uia_request(action, index, callback):
    """Send one request and deliver its response asynchronously on Talon's cron thread."""
    global _uia_process
    script_path = os.path.join(os.path.dirname(__file__), "system_tray_uia_diagnostic.ps1")
    powershell = shutil.which("powershell.exe")
    if not powershell:
        candidate = os.path.join(
            os.environ.get("SystemRoot", r"C:\Windows"),
            "System32", "WindowsPowerShell", "v1.0", "powershell.exe",
        )
        if os.path.isfile(candidate):
            powershell = candidate
    if not powershell:
        callback(None, "Windows PowerShell (powershell.exe) was not found.")
        return

    try:
        with _uia_process_lock:
            if _uia_process is None or _uia_process.poll() is not None:
                _uia_process = subprocess.Popen(
                    [
                        powershell, "-NoProfile", "-NonInteractive",
                        "-ExecutionPolicy", "Bypass", "-File", script_path, "-Server",
                    ],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL, text=False, bufsize=0,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            _uia_response_buffer.clear()
            request = {"Action": action, "Index": index}
            payload = (json.dumps(request) + "\n").encode(locale.getpreferredencoding(False))
            _uia_process.stdin.write(payload)
            _uia_process.stdin.flush()
        cron.after("50ms", lambda: _poll_uia_response(callback))
    except Exception as error:
        _stop_uia_server()
        callback(None, str(error))


atexit.register(_stop_uia_server)


def _diagnose_uia():
    """Log the Windows UI Automation tree for the system tray."""
    if not _operation_lock.acquire(False):
        print("System tray navigator: another UI Automation operation is still running.")
        return

    def completed(result, error):
        _operation_lock.release()
        if error:
            print("System tray navigator UIA operation failed: {}".format(error))
            return
        print(
            "System tray navigator UIA: windows={}, elements={}, tray_items={}, truncated={}".format(
                result.get("WindowsFound"),
                result.get("ElementsVisited"),
                len(result.get("TrayItems", [])),
                result.get("Truncated"),
            )
        )
        for element in result.get("Elements", []):
            indent = "  " * int(element.get("Depth", 0))
            if "Error" in element:
                print("{}{} ERROR: {}".format(indent, element.get("Path"), element["Error"]))
                continue
            print(
                "{}{} type={} class={!r} name={!r} id={!r} offscreen={} bounds={} patterns={}".format(
                    indent, element.get("Path", ""), element.get("ControlType", ""),
                    element.get("ClassName", ""), element.get("Name", ""),
                    element.get("AutomationId", ""), element.get("IsOffscreen"),
                    element.get("Bounds"), element.get("Patterns"),
                )
            )
        if result.get("InvokeError"):
            print("System tray navigator UIA invoke error: {}".format(result["InvokeError"]))

    _send_uia_request("Diagnose", 0, completed)


def _read_remote(process, address, size):
    _, kernel32 = _windows_api()
    buffer = ctypes.create_string_buffer(size)
    bytes_read = ctypes.c_size_t()
    ok = kernel32.ReadProcessMemory(
        process, ctypes.c_void_p(address), buffer, size, ctypes.byref(bytes_read)
    )
    if not ok or bytes_read.value != size:
        return None
    return buffer.raw


def _remote_alloc(process, size):
    _, kernel32 = _windows_api()
    return kernel32.VirtualAllocEx(
        process, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE
    )


def _remote_free(process, address):
    _, kernel32 = _windows_api()
    if address:
        kernel32.VirtualFreeEx(process, address, 0, MEM_RELEASE)


def _toolbar_items(toolbar):
    user32, kernel32 = _windows_api()
    process_id = wintypes.DWORD()
    user32.GetWindowThreadProcessId(toolbar, ctypes.byref(process_id))
    process = kernel32.OpenProcess(
        PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE, False, process_id.value
    )
    if not process:
        print("System tray navigator: OpenProcess failed for toolbar PID {}".format(
            process_id.value
        ))
        return []

    button_address = _remote_alloc(process, ctypes.sizeof(TBBUTTON))
    rect_address = _remote_alloc(process, ctypes.sizeof(RECT))
    if not button_address or not rect_address:
        _remote_free(process, button_address)
        _remote_free(process, rect_address)
        kernel32.CloseHandle(process)
        return []

    results = []
    try:
        count = min(user32.SendMessageW(toolbar, TB_BUTTONCOUNT, 0, 0), _MAX_BUTTONS_PER_TOOLBAR)
        print("System tray navigator: toolbar HWND={}, button count={}".format(
            int(toolbar), count
        ))
        for index in range(count):
            if not user32.SendMessageW(toolbar, TB_GETBUTTON, index, button_address.value):
                continue
            raw_button = _read_remote(process, button_address, ctypes.sizeof(TBBUTTON))
            if not raw_button:
                continue
            button = TBBUTTON.from_buffer_copy(raw_button)
            if not button.dwData:
                continue
            raw_data = _read_remote(process, button.dwData, ctypes.sizeof(TRAYDATA))
            if not raw_data:
                continue
            tray_data = TRAYDATA.from_buffer_copy(raw_data)
            if not tray_data.hwnd or not tray_data.uCallbackMessage:
                continue

            if not user32.SendMessageW(toolbar, TB_GETITEMRECT, index, rect_address.value):
                continue
            raw_rect = _read_remote(process, rect_address, ctypes.sizeof(RECT))
            if not raw_rect:
                continue
            rect = RECT.from_buffer_copy(raw_rect)
            points = (wintypes.POINT * 2)(
                wintypes.POINT(rect.left, rect.top),
                wintypes.POINT(rect.right, rect.bottom),
            )
            user32.MapWindowPoints(toolbar, None, points, 2)
            bounds = (points[0].x, points[0].y, points[1].x, points[1].y)
            if bounds[2] <= bounds[0] or bounds[3] <= bounds[1]:
                continue

            owner_title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(tray_data.hwnd, owner_title, len(owner_title))
            results.append({
                "toolbar": toolbar,
                "owner": tray_data.hwnd,
                "uid": tray_data.uID,
                "callback": tray_data.uCallbackMessage,
                "rect": bounds,
                "name": owner_title.value,
            })
    finally:
        _remote_free(process, button_address)
        _remote_free(process, rect_address)
        kernel32.CloseHandle(process)
    return results


def _discover_items(result):
    discovered = []
    for tray_item in result.get("TrayItems", []):
        bounds = tray_item.get("Bounds") or {}
        try:
            rect = (
                int(bounds["X"]), int(bounds["Y"]),
                int(bounds["X"]) + int(bounds["Width"]),
                int(bounds["Y"]) + int(bounds["Height"]),
            )
        except (KeyError, TypeError, ValueError):
            continue
        discovered.append({
            "name": (tray_item.get("Name") or "").strip(),
            "class": tray_item.get("ClassName", ""),
            "rect": rect,
        })
    print("System tray navigator: discovered {} UIA tray buttons".format(len(discovered)))
    return number_tray_items(discovered)


def _hide_overlay():
    global _canvases
    for canvas, draw_callback in _canvases:
        try:
            canvas.unregister("draw", draw_callback)
        except Exception:
            pass
        try:
            canvas.close()
        except Exception:
            pass
    _canvases = []


def _draw_labels(items):
    _hide_overlay()
    if not items:
        return

    for screen in ui.screens():
        canvas = Canvas.from_screen(screen)
        canvas.blocks_mouse = False

        def draw(draw_canvas, screen=screen, items=items):
            draw_canvas.paint.style = draw_canvas.paint.Style.FILL
            draw_canvas.paint.typeface = "Segoe UI"

            visible_labels = []
            for item in items:
                x, y, width, height = label_position(
                    item["rect"], _LABEL_WIDTH, _LABEL_HEIGHT
                )
                if y < screen.y:
                    y = item["rect"][3] + 3
                center_x = x + width / 2
                center_y = y + height / 2
                if (screen.x <= center_x < screen.x + screen.width
                        and screen.y <= center_y < screen.y + screen.height):
                    visible_labels.append((item, x, y, width, height))

            if visible_labels:
                # Anchor the help directly above the numbered labels, rather
                # than at the top of the monitor, so both can be read together.
                left = min(entry[1] for entry in visible_labels)
                right = max(entry[1] + entry[3] for entry in visible_labels)
                top = min(entry[2] for entry in visible_labels)
                help_width = 440
                help_height = 38
                help_x = max(screen.x + 4, min(
                    (left + right - help_width) / 2,
                    screen.x + screen.width - help_width - 4,
                ))
                help_y = max(screen.y + 2, top - help_height - 4)

                draw_canvas.paint.textsize = 13
                draw_canvas.paint.color = "101820"
                draw_canvas.draw_rect(Rect(help_x, help_y, help_width, help_height))
                draw_canvas.paint.color = "FFFFFF"
                draw_canvas.draw_text(
                    "tray <number>  = left click",
                    help_x + 9,
                    help_y + 15,
                )
                draw_canvas.draw_text(
                    "tray right click <number>  = right click",
                    help_x + 9,
                    help_y + 32,
                )

            draw_canvas.paint.textsize = 22
            for item, x, y, width, height in visible_labels:
                draw_canvas.paint.color = "101820"
                draw_canvas.draw_rect(Rect(x, y, width, height))
                draw_canvas.paint.color = "FFFFFF"
                draw_canvas.draw_text(str(item["number"]), x + 8, y + 24)

        canvas.register("draw", draw)
        canvas.freeze()
        _canvases.append((canvas, draw))


def _show(force_refresh=False):
    """Show cached tray labels immediately, refreshing discovery when needed."""
    global _current_items, _current_items_discovered_at
    if not _operation_lock.acquire(False):
        print("System tray navigator: another UI Automation operation is still running.")
        return

    started_at = time.perf_counter()
    _hide_overlay()

    cache_age = time.monotonic() - _current_items_discovered_at
    if (_current_items and not force_refresh and
            cache_age < _DISCOVERY_CACHE_SECONDS):
        _draw_labels(_current_items)
        print("System tray navigator: displayed {} cached tray labels in {}ms (cache age={}s).".format(
            len(_current_items),
            round((time.perf_counter() - started_at) * 1000),
            round(cache_age, 1),
        ))
        _operation_lock.release()
        return

    def completed(result, error):
        global _current_items, _current_items_discovered_at
        _operation_lock.release()
        if error:
            print("System tray navigator UIA operation failed: {}".format(error))
            items = []
        else:
            items = _discover_items(result)
            print("System tray navigator: UIA discovery={}ms, total={}ms.".format(
                result.get("DiscoveryMilliseconds", "unknown"),
                round((time.perf_counter() - started_at) * 1000),
            ))
        _current_items = items
        if not error and items:
            _current_items_discovered_at = time.monotonic()
        draw_started_at = time.perf_counter()
        _draw_labels(_current_items)
        print("System tray navigator: label drawing={}ms.".format(
            round((time.perf_counter() - draw_started_at) * 1000)
        ))
        if not _current_items:
            print("System tray navigator: no visible notification-area icons were found.")

    _send_uia_request("Discover", 0, completed)


def _activate(number, right_click=False):
    # Left-click uses UIA InvokePattern. Right-click sends a real Windows
    # right-button click at the icon bounds, then restores the pointer position.
    if isinstance(number, bool):
        print("System tray navigator: invalid tray icon number.")
        return
    try:
        number = int(number)
    except (TypeError, ValueError):
        print("System tray navigator: invalid tray icon number.")
        return
    if number < 1:
        print("System tray navigator: invalid tray icon number.")
        return
    if not _operation_lock.acquire(False):
        print("System tray navigator: another UI Automation operation is still running.")
        return

    def completed(result, error):
        _operation_lock.release()
        if error:
            print("System tray navigator {} failed for icon {}: {}".format(
                "right-click" if right_click else "activation", number, error
            ))
            return
        if right_click:
            if not result.get("RightClickSent"):
                print("System tray navigator: right-click failed for icon {}: {}".format(
                    number, result.get("ContextMenuError") or "unknown Windows error"
                ))
                return
            print("System tray navigator: right-click sent to icon {}.".format(number))
        elif not result.get("Invoked"):
            print("System tray navigator: could not activate tray item {}: {}".format(
                number, result.get("InvokeError") or "unknown UI Automation error"
            ))
            return
        else:
            _hide_overlay()
            print("System tray navigator: activated icon {}.".format(number))

    if right_click:
        _hide_overlay()
        print("System tray navigator: sending right-click to tray icon {}.".format(number))

    _send_uia_request("ContextMenu" if right_click else "Invoke", number, completed)


@mod.action_class
class Actions:
    def system_tray_navigator_diagnose():
        """Log the Windows UI Automation tree for the system tray."""
        _diagnose_uia()

    def system_tray_navigator_show():
        """Show numbered labels over visible Windows notification-area icons."""
        _show()

    def system_tray_navigator_refresh():
        """Refresh the cached Windows notification-area icon list and show labels."""
        _show(force_refresh=True)

    def system_tray_navigator_hide():
        """Hide the system tray numbered labels."""
        _hide_overlay()

    def system_tray_navigator_click(number: int):
        """Activate a visible system tray icon by its displayed number."""
        _activate(number, False)

    def system_tray_navigator_right_click(number: int):
        """Right-click a visible system tray icon by its displayed number."""
        _activate(number, True)


def number_tray_items(items):
    """Return stable, one-based numbered copies of items in discovery order."""
    return [dict(item, number=index + 1) for index, item in enumerate(items)]


def find_numbered_item(items, number):
    """Find a numbered item, returning None for invalid or stale selections."""
    if isinstance(number, bool):
        return None
    try:
        requested = int(number)
    except (TypeError, ValueError):
        return None
    if requested < 1:
        return None
    for item in items:
        if item.get("number") == requested:
            return item
    return None


def label_position(rect, label_width=34, label_height=30, gap=3):
    """Place a label just above the icon, keeping its left edge aligned."""
    left, top, right, bottom = rect
    return (left, top - label_height - gap, label_width, label_height)
