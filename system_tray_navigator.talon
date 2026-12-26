os: windows
-
diagnose tray: user.system_tray_navigator_diagnose()
system tray labels:
    key(super-b)
    sleep(150ms)
    user.system_tray_navigator_show()
show tray labels: user.system_tray_navigator_show()
refresh tray labels: user.system_tray_navigator_refresh()
hide tray labels: user.system_tray_navigator_hide()
close tray labels: user.system_tray_navigator_hide()
tray <number>:
    user.system_tray_navigator_click(number)
tray right click <number>:
    user.system_tray_navigator_right_click(number)
tray right-click <number>:
    user.system_tray_navigator_right_click(number)
