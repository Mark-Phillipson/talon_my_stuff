os: windows
app: remote_desktop_connection
app: mstsc.exe
app: visual_studio
app: devenv.exe

-

# Cursorless commands such as "take blue act" come from cursorless-talon itself.

toggle hats:
    key(alt-t)
    sleep(20ms)
    key(h)
    sleep(20ms)
    key(enter)
block comment <user.cursorless_target>:
    user.cursorless_command("toggleBlockComment", cursorless_target)