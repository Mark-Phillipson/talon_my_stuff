# UI Automation discovery and activation for the Windows notification area.
param(
    [ValidateSet("Discover", "Invoke", "ContextMenu")][string]$Action = "Discover",
    [int]$Index = 0,
    [switch]$Server
)
# Run under Windows PowerShell; it does not move the pointer or change focus.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

[StructLayout(LayoutKind.Sequential)]
public struct TrayNavigatorPoint
{
    public int X;
    public int Y;
    public TrayNavigatorPoint(int x, int y) { X = x; Y = y; }
}

[ComImport]
[Guid("FF48DBA4-60EF-4201-AA87-54103EEF594E")]
[ClassInterface(ClassInterfaceType.None)]
public class TrayNavigatorCUIAutomation { }

[ComImport]
[Guid("30CBE57D-D9D0-452A-AB13-7AC5AC4825EE")]
[InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface TrayNavigatorIUIAutomation
{
    [PreserveSig] int CompareElements(IntPtr first, IntPtr second, [MarshalAs(UnmanagedType.Bool)] out bool same);
    [PreserveSig] int CompareRuntimeIds(IntPtr first, IntPtr second, [MarshalAs(UnmanagedType.Bool)] out bool same);
    [PreserveSig] int GetRootElement(out IntPtr root);
    [PreserveSig] int ElementFromHandle(IntPtr hwnd, out IntPtr element);
    [PreserveSig] int ElementFromPoint(TrayNavigatorPoint point, out IntPtr element);
}

public static class TrayNavigatorContextMenu
{
    [UnmanagedFunctionPointer(CallingConvention.StdCall)]
    private delegate int ShowContextMenuDelegate(IntPtr element);

    public static void Show(int x, int y)
    {
        object automationObject = null;
        IntPtr element = IntPtr.Zero;
        IntPtr element3 = IntPtr.Zero;
        try
        {
            automationObject = Activator.CreateInstance(typeof(TrayNavigatorCUIAutomation));
            var automation = (TrayNavigatorIUIAutomation)automationObject;
            int hr = automation.ElementFromPoint(new TrayNavigatorPoint(x, y), out element);
            if (hr < 0) Marshal.ThrowExceptionForHR(hr);
            if (element == IntPtr.Zero)
                throw new InvalidOperationException("UI Automation did not find an element at the tray icon position.");

            Guid iid = new Guid("8471DF34-AEE0-4A01-A7DE-7DB9AF12C296");
            hr = Marshal.QueryInterface(element, ref iid, out element3);
            if (hr < 0) Marshal.ThrowExceptionForHR(hr);
            if (element3 == IntPtr.Zero)
                throw new InvalidOperationException("The tray icon does not expose IUIAutomationElement3.");

            // IUIAutomationElement3.ShowContextMenu follows IUIAutomationElement (82 methods)
            // and IUIAutomationElement2 (6 methods), after the 3 IUnknown slots.
            IntPtr vtable = Marshal.ReadIntPtr(element3);
            IntPtr method = Marshal.ReadIntPtr(vtable, 91 * IntPtr.Size);
            var showContextMenu = (ShowContextMenuDelegate)Marshal.GetDelegateForFunctionPointer(
                method, typeof(ShowContextMenuDelegate));
            hr = showContextMenu(element3);
            if (hr < 0) Marshal.ThrowExceptionForHR(hr);
        }
        finally
        {
            if (element3 != IntPtr.Zero) Marshal.Release(element3);
            if (element != IntPtr.Zero) Marshal.Release(element);
            if (automationObject != null && Marshal.IsComObject(automationObject))
                Marshal.FinalReleaseComObject(automationObject);
        }
    }
}
'@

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
    Truncated = ($script:visited -ge 500)
    TrayItems = @($script:trayItems)
    Invoked = $invoked
    InvokeError = $invokeError
    ContextMenuShown = $contextMenuShown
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
                InvokeError = $_.Exception.Message; ContextMenuShown = $false
                ContextMenuError = $_.Exception.Message; Elements = @()
            }
            [Console]::Out.WriteLine(($errorResult | ConvertTo-Json -Depth 5 -Compress))
            [Console]::Out.Flush()
        }
    }
} else {
    Invoke-TrayRequest $Action $Index
}