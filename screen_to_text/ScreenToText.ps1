# Capture the primary monitor, OCR it with Tesseract, and copy the result
# to the Windows clipboard. This script is launched hidden by screen_to_text.py.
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

    $screen = [System.Windows.Forms.Screen]::PrimaryScreen
    if ($null -eq $screen) {
        throw "Windows did not report a primary screen."
    }

    $bounds = $screen.Bounds
    $bitmap = [System.Drawing.Bitmap]::new($bounds.Width, $bounds.Height)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)

    try {
        $graphics.CopyFromScreen(
            $bounds.Left,
            $bounds.Top,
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
    Write-Log "Copied $($recognisedText.Length) characters from the primary monitor."
}
catch {
    Write-Log "ERROR: $($_.Exception.Message)"
}
finally {
    Remove-Item -LiteralPath $tempImage -Force -ErrorAction SilentlyContinue
}
