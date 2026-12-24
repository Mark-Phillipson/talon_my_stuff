"""Voice actions for copying useful sections of Talon's log."""

from collections import deque
from pathlib import Path
import os

from talon import Module, actions

mod = Module()

DEFAULT_LOG_PATH = Path(os.environ.get("APPDATA", "")) / "talon" / "talon.log"
MAX_LINES = 10000
MAX_MATCHES = 30
CONTEXT_LINES = 2


def _read_log():
    if not DEFAULT_LOG_PATH.is_file():
        raise FileNotFoundError(f"Talon log not found: {DEFAULT_LOG_PATH}")
    return DEFAULT_LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()


def _last_lines(lines, count):
    count = max(1, min(int(count), MAX_LINES))
    return "\n".join(deque(lines, maxlen=count))


def _matching_lines(lines, search_text, context=CONTEXT_LINES):
    """Return the last matching lines with surrounding context, without duplicates."""
    needle = (search_text or "").strip()
    if not needle:
        raise ValueError("Enter text to search for.")

    matches = [
        index for index, line in enumerate(lines)
        if needle.casefold() in line.casefold()
    ][-MAX_MATCHES:]
    if not matches:
        return ""

    selected = set()
    for index in matches:
        selected.update(range(max(0, index - context), min(len(lines), index + context + 1)))

    # Preserve log order and make gaps between separate matches easy to see.
    result = []
    previous = -2
    for index in sorted(selected):
        if index > previous + 1:
            if result:
                result.append("...")
        result.append(lines[index])
        previous = index
    return "\n".join(result)


def _copy_log_text(text, empty_message):
    if not text:
        print(empty_message)
        return
    actions.clip.set_text(text)
    print(f"Copied {len(text.splitlines())} log lines to the clipboard.")


@mod.action_class
class Actions:
    def copy_talon_log_tail(count: int = 10):
        """Copy the last N lines of the Talon log."""
        try:
            _copy_log_text(_last_lines(_read_log(), count), "The Talon log is empty.")
        except Exception as error:
            print(f"Could not copy the Talon log: {error}")

    def copy_talon_log_matches(search_text: str):
        """Copy the last 30 matching Talon log entries with two lines of context."""
        try:
            text = _matching_lines(_read_log(), search_text)
            _copy_log_text(text, f"No Talon log entries found containing '{search_text}'.")
        except Exception as error:
            print(f"Could not search the Talon log: {error}")
