os: windows
app: remote_desktop_connection
app: mstsc.exe
app: visual_studio
app: devenv.exe

-

# Cursorless commands such as "take blue air" come from cursorless-talon itself.

toggle hats:
    key(alt-t)
    sleep(20ms)
    key(h)
    sleep(20ms)
    key(enter)
