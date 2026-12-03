tag: user.sound_clicks
mode: user.sound_clicks_enabled
-

# Too many false positives to use these everywhere.
# Apps must opt in with user.sound_clicks, and the global mode must be enabled.
noise(pop): mouse_click()
# noise(dental_click): mouse_click(1)
