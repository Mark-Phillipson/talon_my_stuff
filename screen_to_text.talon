# Screen-to-text commands for Windows.
#
# Technology used:
# - Talon Voice: recognises the spoken command and invokes the Python action.
# - Python: captures the foreground window handle (HWND) using the Win32
#   GetForegroundWindow API, then launches PowerShell hidden in the background.
# - PowerShell 7: orchestrates the capture, OCR, clipboard update and feedback.
# - Win32 User32 and DWM APIs: obtain the active window bounds and flash its
#   title bar/taskbar button after a successful copy, without changing focus.
# - .NET System.Drawing: captures the window pixels to a temporary PNG.
# - Tesseract OCR: recognises text in the captured image (English, page
#   segmentation mode 11).
# - Windows Forms Clipboard: copies the recognised text to the Windows clipboard.
#
# External dependency: Tesseract OCR (UB-Mannheim build).
# Install with: winget install UB-Mannheim.TesseractOCR
#
# The implementation is in screen_to_text.py and screen_to_text/ScreenToText.ps1.

os: windows
-

grab window text: user.screen_to_text()
grab region text:
    key(super-shift-t)

