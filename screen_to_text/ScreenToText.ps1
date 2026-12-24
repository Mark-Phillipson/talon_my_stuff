param(
    [Parameter(Mandatory = $true)]
    [long]$WindowHandle
)

# Capture the window that was foreground when Talon invoked the command,
# OCR it with Tesseract, and copy the result to the Windows clipboard.
#
# Dependency:
#   winget install UB-Mannheim.TesseractOCR
#
# Optional override:
#   Set SCREEN_TO_TEXT_TESSERACT to the full path of tesseract.exe.

$ErrorActionPreference = 'Stop'

$logDirectory = Join-Path $env:LOCALAPPDATA 'ScreenToText'
$logPath = Join-Path $logDirectory 'screen-to-text.log'
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null

function Write-Log([string]$Message) {
    Add-Content -LiteralPath $logPath -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $Message"
}

$tempImage = Join-Path $env:TEMP ("screen-to-text-{0}.png" -f [guid]::NewGuid())

try {
    Add-Type -AssemblyName System.Drawing
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class WindowCaptureNative
{
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT
    {
        public int Left;
        public int Top;
        public int Right;
        public int Bottom;
    }

    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);

    [DllImport("user32.dll")]
    public static extern bool IsWindow(IntPtr hWnd);

    [DllImport("user32.dll")]
    public static extern bool IsIconic(IntPtr hWnd);

    [StructLayout(LayoutKind.Sequential)]
    public struct FLASHWINFO
    {
        public uint cbSize;
        public IntPtr hwnd;
        public uint dwFlags;
        public uint uCount;
        public uint dwTimeout;
    }

    [DllImport("user32.dll")]
    public static extern bool FlashWindowEx(ref FLASHWINFO info);

    [DllImport("dwmapi.dll")]
    public static extern int DwmGetWindowAttribute(
        IntPtr hwnd, int dwAttribute, out RECT pvAttribute, int cbAttribute);
}
'@

    $handle = [IntPtr]::new($WindowHandle)
    if (-not [WindowCaptureNative]::IsWindow($handle)) {
        throw "The window that was active when the command ran no longer exists."
    }
    if ([WindowCaptureNative]::IsIconic($handle)) {
        throw "The active window is minimised and cannot be captured."
    }

    $rect = New-Object WindowCaptureNative+RECT
    if (-not [WindowCaptureNative]::GetWindowRect($handle, [ref]$rect)) {
        throw "Windows could not determine the active window bounds."
    }

    # Prefer DWM's visible frame bounds so the capture excludes invisible resize borders.
    $visibleRect = New-Object WindowCaptureNative+RECT
    $dwmResult = [WindowCaptureNative]::DwmGetWindowAttribute(
        $handle, 9, [ref]$visibleRect, [Runtime.InteropServices.Marshal]::SizeOf([type][WindowCaptureNative+RECT])
    )
    if ($dwmResult -eq 0) {
        $rect = $visibleRect
    }

    $width = $rect.Right - $rect.Left
    $height = $rect.Bottom - $rect.Top
    if ($width -le 0 -or $height -le 0) {
        throw "The active window has invalid capture dimensions."
    }

    $tesseract = $env:SCREEN_TO_TEXT_TESSERACT
    if (-not $tesseract -or -not (Test-Path -LiteralPath $tesseract)) {
        $command = Get-Command 'tesseract.exe' -ErrorAction SilentlyContinue
        if ($command) {
            $tesseract = $command.Source
        }
        else {
            $candidates = @(
                "$env:ProgramFiles\Tesseract-OCR\tesseract.exe",
                "${env:ProgramFiles(x86)}\Tesseract-OCR\tesseract.exe"
            )
            $tesseract = $candidates |
                Where-Object { Test-Path -LiteralPath $_ } |
                Select-Object -First 1
        }
    }

    if (-not $tesseract) {
        throw "Tesseract was not found. Install it with: winget install UB-Mannheim.TesseractOCR"
    }

    $bitmap = [System.Drawing.Bitmap]::new($width, $height)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)

    try {
        $graphics.CopyFromScreen(
            $rect.Left,
            $rect.Top,
            0,
            0,
            $bitmap.Size,
            [System.Drawing.CopyPixelOperation]::SourceCopy
        )
        $bitmap.Save($tempImage, [System.Drawing.Imaging.ImageFormat]::Png)
    }
    finally {
        $graphics.Dispose()
        $bitmap.Dispose()
    }

    $ocrOutput = & $tesseract $tempImage stdout -l eng --psm 11 2>> $logPath
    if ($LASTEXITCODE -ne 0) {
        throw "Tesseract failed with exit code $LASTEXITCODE."
    }

    $recognisedText = ($ocrOutput -join [Environment]::NewLine).Trim()
    if ([string]::IsNullOrWhiteSpace($recognisedText)) {
        throw "OCR completed but no text was recognised; the clipboard was left unchanged."
    }

    [System.Windows.Forms.Clipboard]::SetText($recognisedText)

    # Briefly flash the window caption and its taskbar button as confirmation.
    # FLASHW_ALL (0x3), three flashes. Do not use TIMERNOFG here: the captured
    # window is normally foreground, so that flag suppresses the very feedback we want.
    $flashInfo = New-Object WindowCaptureNative+FLASHWINFO
    $flashInfo.cbSize = [uint32][Runtime.InteropServices.Marshal]::SizeOf([type][WindowCaptureNative+FLASHWINFO])
    $flashInfo.hwnd = $handle
    $flashInfo.dwFlags = 0x03
    $flashInfo.uCount = 3
    $flashInfo.dwTimeout = 0
    [void][WindowCaptureNative]::FlashWindowEx([ref]$flashInfo)

    Write-Log "Copied $($recognisedText.Length) characters from window handle $WindowHandle."
}
catch {
    Write-Log "ERROR: $($_.Exception.Message)"
}
finally {
    Remove-Item -LiteralPath $tempImage -Force -ErrorAction SilentlyContinue
}
