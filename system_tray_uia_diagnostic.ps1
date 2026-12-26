# UI Automation discovery and activation for the Windows notification area.
param(
    [ValidateSet("Discover", "Invoke")][string]$Action = "Discover",
    [int]$Index = 0,
    [switch]$Server
)
# Run under Windows PowerShell; it does not move the pointer or change focus.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

function Invoke-TrayRequest([string]$Action, [int]$Index) {
if ($Action -eq "Discover" -or $null -eq $script:trayElements) {
    $root = [System.Windows.Automation.AutomationElement]::RootElement
    $walker = [System.Windows.Automation.TreeWalker]::RawViewWalker
    $targets = @("Shell_TrayWnd", "NotifyIconOverflowWindow")
    $windows = @()
    foreach ($className in $targets) {
        $condition = [System.Windows.Automation.PropertyCondition]::new(
            [System.Windows.Automation.AutomationElement]::ClassNameProperty,
            $className
        )
        $matches = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $condition)
        foreach ($element in $matches) {
            $windows += [pscustomobject]@{ ClassName = $className; Element = $element }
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
    Truncated = ($script:visited -ge 500)
    TrayItems = @($script:trayItems)
    Invoked = $invoked
    InvokeError = $invokeError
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
                InvokeError = $_.Exception.Message; Elements = @()
            }
            [Console]::Out.WriteLine(($errorResult | ConvertTo-Json -Depth 5 -Compress))
            [Console]::Out.Flush()
        }
    }
} else {
    Invoke-TrayRequest $Action $Index
}