os: windows
and app.name: T3 Code (Beta)
os: windows
and app.exe: t3 code (beta).exe
-
# T3 Code uses a VS Code style editor. These commands call familiar editor
# shortcuts so they remain useful across different T3 Code layouts.

[T three] palette [command]: key(ctrl-k)
[T three] settings: key(ctrl-,)
[T three] quick open: key(ctrl-p)
[T three] save: key(ctrl-s)
[T three] save all: key(ctrl-k), key(s)
[T three] new file: key(ctrl-n)
[T three] close tab: key(ctrl-w)
[T three] reopen tab: key(ctrl-shift-t)
[T three] next tab: key(ctrl-tab)
[T three] previous tab: key(ctrl-shift-tab)

[T three] find: key(ctrl-f)
[T three] replace: key(ctrl-h)
[T three] go to line: key(ctrl-g)
[T three] go to file symbol: key(ctrl-shift-o)
[T three] go to definition: key(f12)
[T three] references: key(shift-f12)

[T three] toggle terminal: key(ctrl-backtick)
[T three] toggle sidebar: key(ctrl-b)
[T three] toggle panel: key(ctrl-j)
[T three] focus editor: key(esc)

work issue [in] (clipboard | clip):
    insert("Work on this issue in a new branch, also name the conversation appropriately for the issue:")
    sleep(100ms)
    key(ctrl-v)

