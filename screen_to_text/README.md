# Screen to text

The global Talon command **"screen to text"** captures the window that was active
when the command was invoked, runs Tesseract OCR, and copies the recognised
text to the Windows clipboard.

## Requirements

- Windows
- Talon
- PowerShell 7 (pwsh) or Windows PowerShell (powershell)
- Tesseract OCR

Install Tesseract with:

```powershell
winget install UB-Mannheim.TesseractOCR
```

If Tesseract is installed in a non-standard location, set the
SCREEN_TO_TEXT_TESSERACT environment variable to its full executable path.

## Behaviour

- Captures only the foreground application's window, not the whole monitor.
- Talon records the foreground window handle before launching the hidden OCR
  process, so the helper does not accidentally capture itself.
- Runs PowerShell with -STA for Windows clipboard compatibility.
- Uses Windows' CREATE_NO_WINDOW flag. No terminal window is shown and
  foreground focus is not changed.
- If the target window is closed or minimised, or OCR fails or finds no text,
  the existing clipboard contents are preserved.
- Writes diagnostic information to
  %LOCALAPPDATA%\ScreenToText\screen-to-text.log.

After pulling the repository update, reload Talon and say **"screen to text"**.
