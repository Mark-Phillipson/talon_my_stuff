from talon import Module, actions, ctrl
import random, os, time, re
from datetime import datetime
import subprocess
import ctypes


MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_ulong),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("mouse", MOUSEINPUT)]


def _send_raw_mouse_event(flags: int, dx: int = 0, dy: int = 0):
    event = INPUT()
    event.type = 0
    event.mouse.dx = dx
    event.mouse.dy = dy
    event.mouse.dwFlags = flags
    sent = ctypes.windll.user32.SendInput(
        1, ctypes.byref(event), ctypes.sizeof(event)
    )
    if sent != 1:
        raise RuntimeError(f"SendInput failed: {ctypes.WinError().strerror}")


def _sync_raw_mouse_position():
    point = POINT()
    if not ctypes.windll.user32.GetCursorPos(ctypes.byref(point)):
        raise RuntimeError(f"GetCursorPos failed: {ctypes.WinError().strerror}")

    left = ctypes.windll.user32.GetSystemMetrics(76)
    top = ctypes.windll.user32.GetSystemMetrics(77)
    width = ctypes.windll.user32.GetSystemMetrics(78)
    height = ctypes.windll.user32.GetSystemMetrics(79)
    x = round((point.x - left) * 65535 / max(width - 1, 1))
    y = round((point.y - top) * 65535 / max(height - 1, 1))
    _send_raw_mouse_event(
        MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
        x,
        y,
    )


mod = Module()

@mod.action_class
class Actions:
    def fake_email() -> str:
        """make fake email"""
        random_number = random.randint(97, 122)
        word = ''.join([chr(random.randint(97, 122)) for _ in range(10)]) + '@gmail.com'
        return word

    def generate_random_number() -> str:
        """make random number"""
        random_number = ""
        for _ in range(4):
            l_random_number = random.randint(1, 9)
            random_number += str(l_random_number)
        return random_number

    def capital_strip(text: str) -> str:
        """Remove all spaces and convert to uppercase"""
        return text.replace(" ", "").upper()

    def capital_letters(word1: str, word2: str, word3: str) -> str:
        """Convert to uppercase single letters Example: alpha bravo = ABC"""
        return word1[0].upper() + word2[0].upper() + word3[0].upper()
    def replaced_text(text: str, old: str, new: str) -> str:
        """Replace text"""
        return text.replace(old, new)

    def add_spaces_to_selection(text: str = "") -> str:
        """Insert spaces between camel case / Pascal case words.

        Example: `InvoiceNumber` -> `Invoice Number`
                 `URLValue` -> `URL Value`
        """
        value = (text or "").strip()
        if not value:
            return ""

        value = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", value)
        value = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", value)
        value = re.sub(r"\s+", " ", value).strip()
        return value

    def remove_double_spaces(text: str = "") -> str:
        """Collapse runs of two or more spaces to a single space.

        If `text` is empty, the current selection is used when available.
        """
        value = text or ""
        if not value:
            try:
                value = actions.edit.selected_text()
            except Exception:
                value = None

            if value is None:
                try:
                    actions.key("ctrl-c")
                    actions.sleep("50ms")
                    value = actions.clip.get_text()
                except Exception:
                    return ""

        if not value:
            return ""

        return re.sub(r" {2,}", " ", value)

    def add_spaces_to_current_selection() -> str:
        """Take the current selection, insert spaces between camel-case words, and replace it in place."""
        try:
            selected = actions.edit.selected_text()
        except Exception:
            selected = None

        if selected is None:
            try:
                actions.key("ctrl-c")
                actions.sleep("50ms")
                selected = actions.clip.get_text()
            except Exception:
                return ""

        if not selected:
            return ""

        formatted = actions.user.add_spaces_to_selection(selected)
        try:
            actions.insert(formatted)
        except Exception:
            try:
                actions.clip.set_text(formatted)
                actions.key("ctrl-v")
            except Exception:
                return formatted
        return formatted

    def remove_double_spaces_from_current_selection() -> str:
        """Take the current selection, collapse double spaces, and replace it in place."""
        try:
            selected = actions.edit.selected_text()
        except Exception:
            selected = None

        if selected is None:
            try:
                actions.key("ctrl-c")
                actions.sleep("50ms")
                selected = actions.clip.get_text()
            except Exception:
                return ""

        if not selected:
            return ""

        formatted = actions.user.remove_double_spaces(selected)
        try:
            actions.insert(formatted)
        except Exception:
            try:
                actions.clip.set_text(formatted)
                actions.key("ctrl-v")
            except Exception:
                return formatted
        return formatted

    def cancel_current_speech():
        """Cancel current speech Note this does not work!"""
        # Not all tts engines support canceling
        # Easier to just catch the exception
        try:
            actions.user.cancel_current_speaker()
            print("Cancelled current speech")
        except Exception as e:
            print("Failed to cancel current speech")
            print(e)
            pass

    def calculate_minus(value: str, take_off: str) -> str:
        """Calculate Result"""
        # Convert to integer
        newValue = int(value) - int(take_off)
        return str(newValue)

    def calculate_plus(value: str, add: str) -> str:
        """Calculate Result"""
        # Convert to integer
        newValue = int(value) + int(add)
        return str(newValue)

    def calculate_multiply(value: str, multiply: str) -> str:
        """Calculate Result"""
        # Convert to integer
        newValue = int(value) * int(multiply)
        return str(newValue)    
        
    def calculate_divide(value: str, divide: str) -> str:
        """Calculate Result"""
        # Convert to integer
        newValue = int(value) / int(divide)
        return str(newValue)

    def normalize_number_string(value: str) -> str:
        """Normalize number words or digits into digit string"""
        value = value.strip().lower().replace('-', ' ')
        if value.isdigit():
            return value

        units = {
            'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
            'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
            'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
            'nineteen': 19
        }
        tens = {
            'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50,
            'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90
        }
        scales = {'hundred': 100, 'thousand': 1000, 'million': 1000000, 'billion': 1000000000}

        total = 0
        current = 0

        for token in value.split():
            if token in units:
                current += units[token]
            elif token in tens:
                current += tens[token]
            elif token in scales:
                if current == 0:
                    current = 1
                current *= scales[token]
                if scales[token] >= 1000:
                    total += current
                    current = 0
            elif token == 'and':
                continue
            else:
                # If token is numeric or an unknown token, try forced conversion
                try:
                    current += int(token)
                except ValueError:
                    pass

        total += current
        return str(total)

    def normalize_number_string_to_int(value: str) -> int:
        """Normalize a spoken number and return it as an integer."""
        return int(actions.user.normalize_number_string(value))


    def folder_walker_select_item(item_number: int):
        """Reset the Folder Walker list selection and move to the requested 1-based item."""
        if not 1 <= item_number <= 22:
            raise ValueError("Folder Walker item number must be between 1 and 22")

        actions.key("up:22")
        for _ in range(item_number - 1):
            actions.key("down")

    def folder_navigate(address: str):
        """Navigate to folder"""
        # Open the windows file explorer and navigate to the folder
        if os.path.isdir(address):
            os.startfile(address)
        else:
            print("The specified path does not exist.")
            
    def open_file(file_path: str) -> None:
        """Open a file with the default application"""
        if os.path.isfile(file_path):
            os.startfile(file_path)
        else:
            print("The specified file does not exist.")
            
    def move_mouse_from_string(mouse_coordinates: str):
        """Move mouse to coordinates given as a string like 100, 100."""
        try:
            x_str, y_str = mouse_coordinates.split(",")
            x = int(x_str.strip())            
            y = int(y_str.strip())
            ctrl.mouse_move(x, y)
        except Exception as e:
            print(f"Invalid coordinates: {e}")
    
    def show_talon_lists(search: str = ""):
        """Show all Talon lists, optionally filtered by a search string. Always write to file and open in VS Code. If searching, include the search term at the top of the file."""
        import os
        from datetime import datetime
        talon_dir = os.path.expandvars(r"%APPDATA%")
        directory_path = os.path.join(talon_dir, "talon", "user")
        output_file_path = os.path.join(talon_dir, "talon", "user", "mystuff", "talon_my_stuff", "TalonLists.txt")
        results = []
        search = search.lower().strip() if search else ""
        
        # Debug: track files found
        debug_info = []
        
        for root, _, files in os.walk(directory_path):
            for file in files:
                if file.endswith('.talon-list'):
                    file_path = os.path.join(root, file)
                    debug_info.append(f"Found: {file_path}")
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                        if lines and len(lines) > 0:
                            # Handle case where first line might not have the expected format
                            first_line = lines[0].strip()
                            if ": " in first_line:
                                list_name = first_line.split(": ", 1)[1].strip()
                            else:
                                # Fallback: use filename without extension
                                list_name = os.path.splitext(file)[0]
                            list_name_lc = list_name.lower()
                            if search:
                                # If search matches list name, include all items
                                if search in list_name_lc:
                                    results.append(f"List: {list_name}")
                                    for line in lines[2:]:
                                        item = line.strip()
                                        if item:
                                            results.append(f"  - {item}")
                                    results.append("")
                                else:
                                    # Otherwise, include only matching items
                                    matching_items = [line.strip() for line in lines[2:] if line.strip() and search in line.strip().lower()]
                                    if matching_items:
                                        results.append(f"List: {list_name}")
                                        for item in matching_items:
                                            results.append(f"  - {item}")
                                        results.append("")
                            else:
                                # No search: collect all for file output
                                results.append(f"List: {list_name}")
                                for line in lines[2:]:
                                    item = line.strip()
                                    if item:
                                        results.append(f"  - {item}")
                                results.append("")
                    except Exception as e:
                        print(f"Error reading {file_path}: {e}")
        if not results:
            if search:
                results = [f"No results found for '{search}'"]
            else:
                results = ["No Talon list items found."]
        with open(output_file_path, 'w', encoding='utf-8') as writer:
            writer.write(f"All Talon Lists In all directories below {directory_path} created: {datetime.now()}\n")
            if search:
                writer.write(f"Search term: {search}\n\n")
            else:
                writer.write("\n")
            writer.write("\n".join(results))
            writer.write("\nEnd of Talon Lists")
        try:
            os.system(f'code "{output_file_path}"')
            print(f"Created and opened {output_file_path}")
        except Exception as e:
            print(f"Error opening VS Code: {e}")
    
    def open_path_in_code(path: str) -> None:
        """Open a path in VS Code"""
        try:
            os.system(f'code "{path}"')
        except Exception as e:
            print(f"Error opening path in VS Code: {e}")

    def open_windows_11_sound_settings():
        """Open the Windows 11 Sound settings page to switch output devices."""
        try:
            subprocess.Popen(["explorer.exe", "ms-settings:sound"])
            print("Opened Windows 11 Sound settings.")
        except Exception as e:
            print(f"Error opening Windows 11 Sound settings: {e}")

    def toggle_windows_sound_output():
        """Toggle the Windows master audio mute state using the standard volume shortcut."""
        try:
            subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "$obj = New-Object -ComObject WScript.Shell; $obj.SendKeys([char]173)",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            print("Toggled Windows sound output.")
        except Exception as e:
            print(f"Error toggling Windows sound output: {e}")

    def game_click(button: int = 0):
        """Click after synchronizing the cursor for Raw Input games."""
        button_events = {
            0: (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
            1: (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
            2: (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
        }
        if button not in button_events:
            raise ValueError(f"Unsupported game mouse button: {button}")

        down, up = button_events[button]
        _sync_raw_mouse_position()
        time.sleep(0.01)
        _send_raw_mouse_event(down)
        time.sleep(0.016)
        _send_raw_mouse_event(up)

    def game_double_click(button: int = 0):
        """Double-click after synchronizing each click for a Raw Input game."""
        actions.user.game_click(button)
        time.sleep(0.1)
        actions.user.game_click(button)
    def mouse_hold_seconds(button: int = 0, seconds: float = 1.0):
        """Hold the mouse button down for a specified number of seconds."""
        print("Holding mouse button", button, "for", seconds, "seconds")
        hold_ms = int(seconds * 1000)
        ctrl.mouse_click(button, hold=hold_ms)
    def open_tree_item_in_explorer(letters: str):
        """Get the path for the given letters and open File Explorer at that location."""
        # Get the path using the RPC command
        path = actions.user.run_rpc_command("talon-filetree.getPath", letters)
        if path:
            if os.path.isfile(path):
                folder = os.path.dirname(path)
            else:
                folder = path
            subprocess.Popen(["explorer", folder])
        else:
            print(f"Could not resolve path for letters: {letters}")
    def ensure_vscode_running():
        """Ensure VS Code is running, launch if not, then focus window. No psutil required."""
        def is_vscode_running():
            result = subprocess.run(['tasklist'], capture_output=True, text=True)
            return 'Code.exe' in result.stdout
        if is_vscode_running():
            actions.user.switcher_focus("code.exe")
            return
        vscode_path = r"C:\\Users\\MPhil\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"
        subprocess.Popen([vscode_path])
        print("VS Code launched.")
        for _ in range(20):
            time.sleep(0.9)
            if is_vscode_running():
                actions.user.switcher_focus("code.exe")
                return
        print("VS Code did not start in time.")
    def test_are_you_sure():
        """Ensure VS Code is running, launch if not, then focus window. No psutil required."""
        print("Testing...")