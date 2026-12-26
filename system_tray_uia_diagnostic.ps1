# Diagnostic-only UI Automation probe for the Windows notification area.
# Run under Windows PowerShell; it does not move the pointer or change focus.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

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

$records = [System.Collections.Generic.List[object]]::new()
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
        foreach ($patternId in @(
            [System.Windows.Automation.InvokePattern]::Pattern,
            [System.Windows.Automation.TogglePattern]::Pattern,
            [System.Windows.Automation.SelectionItemPattern]::Pattern,
            [System.Windows.Automation.AutomationPattern]::LookupById(10018)
        ) | Where-Object { $null -ne $_ }) {
            $pattern = $null
            if ($element.TryGetCurrentPattern($patternId, [ref]$pattern)) {
                $patterns += $patternId.ProgrammaticName
            }
        }
        $records.Add([pscustomobject]@{
            Window = $windowClass; Depth = $depth; Path = $path
            Name = $name; ClassName = $class; AutomationId = $automationId
            ControlType = $controlType; IsOffscreen = $offscreen
            Bounds = $bounds; Patterns = $patterns
        })
        $child = $walker.GetFirstChild($element)
        $index = 0
        while ($null -ne $child -and $script:visited -lt 500) {
            Visit-Element $child $windowClass ($depth + 1) "$path/$index"
            $child = $walker.GetNextSibling($child)
            $index++
        }
    } catch {
        $records.Add([pscustomobject]@{
            Window = $windowClass; Depth = $depth; Path = $path
            Error = $_.Exception.Message
        })
    }
}

foreach ($window in $windows) {
    Visit-Element $window.Element $window.ClassName 0 $window.ClassName
}
[pscustomobject]@{
    WindowsFound = $windows.Count
    ElementsVisited = $script:visited
    Truncated = ($script:visited -ge 500)
    Elements = @($records)
} | ConvertTo-Json -Depth 8 -Compress
