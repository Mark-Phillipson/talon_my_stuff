from talon import Module, actions
import json
import os
from pathlib import Path
import threading
import urllib.error
import urllib.request

mod = Module()

BOB_TALON_API_URL = os.environ.get("BOB_TALON_API_URL", "http://localhost:5111/api/command")
BOB_DEVICE_TOKEN = os.environ.get("ANDROID_DEVICE_TOKEN") or os.environ.get("BOB_DEVICE_TOKEN") or ""
ASSISTANT_ENV_PATH = Path(r"C:\Users\MPhil\source\repos\personal-assistant\.env")


def _read_env_value(path: Path, key: str) -> str:
    try:
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() != key:
                continue
            return value.strip().strip('"').strip("'")
    except Exception:
        pass
    return ""


def _resolve_device_token() -> str:
    if BOB_DEVICE_TOKEN:
        return BOB_DEVICE_TOKEN

    env_token = _read_env_value(ASSISTANT_ENV_PATH, "ANDROID_DEVICE_TOKEN")
    if env_token:
        return env_token

    return ""


def _send_bob_command_async(prompt: str):
    payload = json.dumps({
        "command": prompt,
        "deviceToken": _resolve_device_token(),
        "deviceName": "Talon",
    }).encode("utf-8")

    last_error = None

    for url in (BOB_TALON_API_URL, "http://localhost:5111/api/talon/command"):
        try:
            request = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(request, timeout=135) as response:
                result = json.loads(response.read().decode("utf-8"))

            if result.get("success"):
                output = (result.get("textResponse") or "").strip() or "Done."
                actions.app.notify("Bob", output)
            else:
                actions.app.notify(
                    "Bob Error",
                    result.get("textResponse") or "The assistant request failed.",
                )
            return
        except urllib.error.HTTPError as ex:
            if ex.code == 404 and url != "http://localhost:5111/api/talon/command":
                continue
            try:
                detail = ex.read().decode("utf-8", errors="replace")
            except Exception:
                detail = str(ex)
            actions.app.notify("Bob API Error", detail or str(ex))
            return
        except urllib.error.URLError as ex:
            last_error = ex
            continue

    reason = str(getattr(last_error, "reason", last_error)) if last_error is not None else "No response from Bob API."
    actions.app.notify(
        "Bob API Unavailable",
        "Make sure Bob is running and exposes /api/command. " + reason,
    )


@mod.action_class
class Actions:
    def bob_cli_send(command: str):
        """Send free-form dictation to the running Bob conversation."""
        prompt = (command or "").strip()
        if not prompt:
            actions.app.notify("Bob", "No command text captured.")
            return

        threading.Thread(
            target=_send_bob_command_async,
            args=(prompt,),
            daemon=True,
        ).start()