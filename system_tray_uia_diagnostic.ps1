# UI Automation discovery and activation for the Windows notification area.
param(
    [ValidateSet("Discover", "Diagnose", "Invoke", "ContextMenu")][string]$Action = "Discover",
    [int]$Index = 0,
    [switch]$Server
)
# Run under Windows PowerShell. Context-menu activation briefly moves the pointer, then restores it.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class TrayNavigatorNativeWindow
{
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern IntPtr FindWindow(string className, string windowName);
}
'@

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Threading;

[StructLayout(LayoutKind.Sequential)]
public struct TrayNavigatorCursorPoint
{
    public int X;
    public int Y;
}

public static class TrayNavigatorContextMenu
{
    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool GetCursorPos(out TrayNavigatorCursorPoint point);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern bool SetCursorPos(int x, int y);

    [DllImport("user32.dll")]
    private static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extraInfo);

    private const uint RIGHTDOWN = 0x0008;
    private const uint RIGHTUP = 0x0010;

    public static void Show(int x, int y)
    {
        TrayNavigatorCursorPoint previous;
        if (!GetCursorPos(out previous))
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "Could not read the current pointer position.");

        try
        {
            if (!SetCursorPos(x, y))
                throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error(), "Could not move the pointer to the tray icon.");

            Thread.Sleep(60);
            mouse_event(RIGHTDOWN, 0, 0, 0, UIntPtr.Zero);
            Thread.Sleep(40);
            mouse_event(RIGHTUP, 0, 0, 0, UIntPtr.Zero);
            Thread.Sleep(150);
        }
        finally
        {
            SetCursorPos(previous.X, previous.Y);
        }
    }
}
'@
function Invoke-TrayRequest([string]$Action, [int]$Index) {
if ($Action -eq "Discover" -or $Action -eq "Diagnose" -or $null -eq $script:trayElements) {
    $discoveryTimer = [System.Diagnostics.Stopwatch]::StartNew()
    # Resolve the known taskbar windows directly through Win32. Searching all
    # desktop descendants with UI Automation is unnecessarily broad and slow.
    $targets = @("Shell_TrayWnd", "NotifyIconOverflowWindow")
    $windows = @()
    foreach ($className in $targets) {
        $handle = [TrayNavigatorNativeWindow]::FindWindow($className, $null)
        if ($handle -ne [IntPtr]::Zero) {
            $element = [System.Windows.Automation.AutomationElement]::FromHandle($handle)
            if ($null -ne $element) {
                $windows += [pscustomobject]@{ ClassName = $className; Element = $element }
            }
        }
    }

    $script:trayItems = [System.Collections.Generic.List[object]]::new()
    $script:trayElements = [System.Collections.Generic.List[object]]::new()
    $script:visited = 0
    $script:records = [System.Collections.Generic.List[object]]::new()
    if ($Action -eq "Discover") {
        # Ask UI Automation for buttons directly instead of walking every raw
        # element and querying several patterns on each one.
        $buttonCondition = [System.Windows.Automation.PropertyCondition]::new(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
            [System.Windows.Automation.ControlType]::Button
        )
        foreach ($window in $windows) {
            $buttons = $window.Element.FindAll(
                [System.Windows.Automation.TreeScope]::Descendants,
                $buttonCondition
            )
            foreach ($element in $buttons) {
                $script:visited++
                try {
                    $current = $element.Current
                    if ($current.ClassName -notlike "SystemTray.*" -or
                        $current.IsOffscreen) { continue }
                    $rect = $current.BoundingRectangle
                    if ($rect.IsEmpty -or $rect.Width -le 0 -or $rect.Height -le 0) {
                        continue
                    }
                    $invokePattern = $null
                    if (-not $element.TryGetCurrentPattern(
                        [System.Windows.Automation.InvokePattern]::Pattern,
                        [ref]$invokePattern
                    )) { continue }
                    $bounds = [pscustomobject]@{
                        X = [math]::Round($rect.X); Y = [math]::Round($rect.Y)
                        Width = [math]::Round($rect.Width); Height = [math]::Round($rect.Height)
                    }
                    $script:trayItems.Add([pscustomobject]@{
                        Name = $current.Name; ClassName = $current.ClassName
                        AutomationId = $current.AutomationId; Bounds = $bounds
                    })
                    $script:trayElements.Add($element)
                } catch {
                    # A tray icon can disappear while Explorer is updating.
                }
            }
        }
    } else {
        $walker = [System.Windows.Automation.TreeWalker]::RawViewWalker
        $targets = @("Shell_TrayWnd", "NotifyIconOverflowWindow")
        $windows = @()
        foreach ($className in $targets) {
            $handle = [TrayNavigatorNativeWindow]::FindWindow($className, $null)
            if ($handle -ne [IntPtr]::Zero) {
                $element = [System.Windows.Automation.AutomationElement]::FromHandle($handle)
                if ($null -ne $element) {
                    $windows += [pscustomobject]@{ ClassName = $className; Element = $element }
                }
            }
        }
        
        $script:records = [System.Collections.Generic.List[object]]::new()
        $script:trayItems = [System.Collections.Generic.List[object]]::new()
        $script:trayElements = [System.Collections.Generic.List[object]]::new()
        $script:visited = 0
        function Visit-Element($element, [string]$windowClass, [int]$depth, [string]$path) {
            if ($null -eq $element -or $script:visited -ge 500 -or $depth -gt 8) { return }
            $script:visited++
            try {
                $name = $element.Current.Name
                $class = $element.Current.ClassName
                $automationId = $element.Current.AutomationId
                $controlType = $element.Current.ControlType.ProgrammaticName
                $offscreen = $element.Current.IsOffscreen
                $rect = $element.Current.BoundingRectangle
                $bounds = if ($rect.IsEmpty) { $null } else {
                    [pscustomobject]@{
                        X = [math]::Round($rect.X); Y = [math]::Round($rect.Y)
                        Width = [math]::Round($rect.Width); Height = [math]::Round($rect.Height)
                    }
                }
                $patterns = @()
                $patternIds = @(
                    [System.Windows.Automation.InvokePattern]::Pattern,
                    [System.Windows.Automation.TogglePattern]::Pattern,
                    [System.Windows.Automation.SelectionItemPattern]::Pattern
                )
                $legacyPattern = [System.Windows.Automation.AutomationPattern]::LookupById(10018)
                if ($null -ne $legacyPattern) { $patternIds += $legacyPattern }
                foreach ($patternId in $patternIds) {
                    $pattern = $null
                    if ($element.TryGetCurrentPattern($patternId, [ref]$pattern)) {
                        $patterns += $patternId.ProgrammaticName
                    }
                }
                $script:records.Add([pscustomobject]@{
                    Window = $windowClass; Depth = $depth; Path = $path
                    Name = $name; ClassName = $class; AutomationId = $automationId
                    ControlType = $controlType; IsOffscreen = $offscreen
                    Bounds = $bounds; Patterns = $patterns
                })
                if ($controlType -eq "ControlType.Button" -and
                    $class -like "SystemTray.*" -and -not $offscreen -and
                    $null -ne $bounds -and $patterns -contains "InvokePatternIdentifiers.Pattern") {
                    $script:trayItems.Add([pscustomobject]@{
                        Name = $name; ClassName = $class; AutomationId = $automationId
                        Bounds = $bounds
                    })
                    $script:trayElements.Add($element)
                }
                $child = $walker.GetFirstChild($element)
                $index = 0
                while ($null -ne $child -and $script:visited -lt 500) {
                    Visit-Element $child $windowClass ($depth + 1) "$path/$index"
                    $child = $walker.GetNextSibling($child)
                    $index++
                }
            } catch {
                $script:records.Add([pscustomobject]@{
                    Window = $windowClass; Depth = $depth; Path = $path
                    Error = $_.Exception.Message
                })
            }
        }
        
        foreach ($window in $windows) {
            Visit-Element $window.Element $window.ClassName 0 $window.ClassName
        }
        $script:windowsFound = $windows.Count
    }
    $script:windowsFound = $windows.Count
    $discoveryTimer.Stop()
    $script:discoveryMilliseconds = $discoveryTimer.ElapsedMilliseconds
    
    
}

$contextMenuShown = $false
$contextMenuError = $null
if ($Action -eq "ContextMenu") {
    if ($Index -lt 1 -or $Index -gt $script:trayItems.Count) {
        $contextMenuError = "Tray item index is out of range."
    } else {
        try {
            $bounds = $script:trayItems[$Index - 1].Bounds
            $x = [int]($bounds.X + ($bounds.Width / 2))
            $y = [int]($bounds.Y + ($bounds.Height / 2))
            [TrayNavigatorContextMenu]::Show($x, $y)
            $contextMenuShown = $true
        } catch {
            $contextMenuError = $_.Exception.Message
        }
    }
}

$invoked = $false
$invokeError = $null
if ($Action -eq "Invoke") {
    if ($Index -lt 1 -or $Index -gt $script:trayElements.Count) {
        $invokeError = "Tray item index is out of range."
    } else {
        try {
            $invokePattern = $null
            $element = $script:trayElements[$Index - 1]
            if ($element.TryGetCurrentPattern(
                [System.Windows.Automation.InvokePattern]::Pattern,
                [ref]$invokePattern
            )) {
                $invokePattern.Invoke()
                $invoked = $true
            } else {
                $invokeError = "Tray item does not support InvokePattern."
            }
        } catch {
            $invokeError = $_.Exception.Message
        }
    }
}
[pscustomobject]@{
    Action = $Action
    WindowsFound = $script:windowsFound
    ElementsVisited = $script:visited
    DiscoveryMilliseconds = $script:discoveryMilliseconds
    Truncated = ($script:visited -ge 500)
    TrayItems = @($script:trayItems)
    Invoked = $invoked
    InvokeError = $invokeError
    RightClickSent = $contextMenuShown
    ContextMenuError = $contextMenuError
    Elements = @($script:records)
} | ConvertTo-Json -Depth 8 -Compress
}

if ($Server) {
    while ($null -ne ($line = [Console]::In.ReadLine())) {
        try {
            $request = $line | ConvertFrom-Json
            if ($request.Action -eq "Stop") { break }
            $json = Invoke-TrayRequest ([string]$request.Action) ([int]$request.Index)
            [Console]::Out.WriteLine($json)
            [Console]::Out.Flush()
        } catch {
            $errorResult = [pscustomobject]@{
                Action = "Error"; TrayItems = @(); Invoked = $false
                InvokeError = $_.Exception.Message; RightClickSent = $false
                ContextMenuError = $_.Exception.Message; Elements = @()
            }
            [Console]::Out.WriteLine(($errorResult | ConvertTo-Json -Depth 5 -Compress))
            [Console]::Out.Flush()
        }
    }
} else {
    Invoke-TrayRequest $Action $Index
}