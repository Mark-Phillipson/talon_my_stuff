os: windows
-
system tray labels:
    key(super-b)
    sleep(150ms)
    user.system_tray_navigator_show()
show tray labels: user.system_tray_navigator_show()
hide tray labels: user.system_tray_navigator_hide()
close tray labels: user.system_tray_navigator_hide()
tray <number_small>:
    user.system_tray_navigator_click(number_small)
tray right click <number_small>:
    user.system_tray_navigator_right_click(number_small)
tray right-click <number_small>:
    user.system_tray_navigator_right_click(number_small)
