# Screen to text

The global Talon command **"screen to text"** captures the primary monitor, runs
Tesseract OCR, and copies the recognised text to the Windows clipboard.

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

- Captures only the primary monitor.
- Runs PowerShell with -STA so the Windows clipboard API is available.
- Talon starts the script with Windows' CREATE_NO_WINDOW flag. No terminal
  window is shown and foreground focus is not changed.
- If OCR fails or recognises no text, the existing clipboard contents are
  preserved.
- Writes diagnostic information to
  %LOCALAPPDATA%\ScreenToText\screen-to-text.log.

After pulling the repository update, reload Talon and say **"screen to text"**.
