# Windows system tray navigator

This Talon feature displays large numbered labels immediately above the visible
Windows notification-area icons. It does not move the mouse or take keyboard
focus merely to display the labels.

## Voice commands

- `system tray` — focus the Windows notification area with Win+B (existing command).
- `diagnose tray UI` — inspect the Windows UI Automation tree for tray controls and log the results in Talon.
- `system tray labels` — show the numbered labels (the current legacy discovery implementation is not compatible with some Windows 11 taskbars).
- `show tray labels` — refresh and show labels without changing focus.
- `tray 3` — left-click the icon currently numbered 3.
- `tray right click 3` — right-click the icon currently numbered 3.
- `hide tray labels` or `close tray labels` — dismiss the labels.

Open the Windows hidden-icons popup before showing labels if you want to target
icons in that popup. The navigator scans visible notification-area toolbars,
including the overflow toolbar when its popup is open. Numbering follows the
toolbar discovery order and button order reported by Windows; refresh the
labels after opening or closing the overflow popup.

## Current Windows 11 diagnostic

Some Windows 11 taskbars no longer expose the legacy `ToolbarWindow32` controls. The `diagnose tray UI` command runs a read-only PowerShell UI Automation probe and logs the accessible descendants of `Shell_TrayWnd` and `NotifyIconOverflowWindow`. It does not move the pointer or change keyboard focus. The output will guide the replacement discovery and activation implementation. The diagnostic is intentionally separate from the existing navigator so that we can verify the actual accessibility tree before changing activation behaviour.

## Implementation notes and limitations

The current navigator still reads native Windows toolbar button records from Explorer's
process and draws labels with Talon's non-interactive canvas. This legacy discovery path is known not to work on the Windows 11 taskbar layout reported by some systems; the UI Automation diagnostic above is the next migration step. Icon activation
uses the callback message supplied by the tray icon; it does not move the
pointer. Some tray applications use custom callback behaviour and may ignore
synthetic activation messages. The accessible name of a notification icon is
not consistently exposed by the legacy toolbar API, so name-based voice
selection is not currently supported. The owner window title is collected
only as diagnostic metadata and is not guaranteed to be the icon tooltip.

The Windows notification area is owned by Explorer. Restarting Explorer,
changing taskbar layout, or opening/closing the overflow popup can invalidate
the displayed numbers. Selection re-queries the toolbar before activation to
avoid acting on a stale stored window handle.

## Validation

Run the platform-independent tests from the repository root:

```powershell
pytest -q tests/test_system_tray_logic.py
```

Then reload Talon on Windows 11 and validate:

1. Say `system tray`; confirm labels appear over the visible tray icons.
2. Say `tray 1`; confirm the first icon activates.
3. Say `tray right click 1`; confirm its context menu opens.
4. Open the hidden-icons popup, say `show tray labels`, and repeat the click
   checks against an icon in the popup.
5. Close the popup and say `show tray labels`; confirm numbering refreshes.
6. Say `hide tray labels`; confirm labels disappear without activating icons.

If a particular icon ignores activation, use Win+B and the arrow keys as a
fallback. Third-party icon callback implementations vary, so test the apps you
use before relying on numbered activation.
