app.exe: winformsapp.exe

-

focus filter: key(alt-3)
reset filter: key(alt-r)

clipboard [history]: key(alt-£)
[ai] chat: key(alt-$)
snippets [view]: key(alt-%)
launcher [view]: key(alt-&)
[talon] search: key(alt-*)

# Folder Walker numbered navigation.
# First use Tab to focus the folder or file list. The list keeps one tab stop;
# arrow keys change the selected item, Enter opens it, and A opens file actions.
# Move up enough times to reset the selected index to the first item, then
# move down to the requested 1-based item. Folder/file lists contain at most 22 items.

select folder <user.number_small>:
    key(up:22)
    repeat(number_small-1)
        key(down)

open folder <user.number_small>:
    key(up:22)
    repeat(number_small-1)
        key(down)
    key(enter)

select file <user.number_small>:
    key(up:22)
    repeat(number_small-1)
        key(down)

open file <user.number_small>:
    key(up:22)
    repeat(number_small-1)
        key(down)
    key(enter)

file actions <user.number_small>:
    key(up:22)
    repeat(number_small-1)
        key(down)
    key(a)
