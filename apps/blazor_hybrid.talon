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
# The list contains at most 22 items.

select folder <user.number_string>:
    item_number = user.normalize_number_string_to_int(number_string)
    key(up:22)
    for _ in range(item_number - 1):
        key(down)

open folder <user.number_string>:
    item_number = user.normalize_number_string_to_int(number_string)
    key(up:22)
    for _ in range(item_number - 1):
        key(down)
    key(enter)

select file <user.number_string>:
    item_number = user.normalize_number_string_to_int(number_string)
    key(up:22)
    for _ in range(item_number - 1):
        key(down)

open file <user.number_string>:
    item_number = user.normalize_number_string_to_int(number_string)
    key(up:22)
    for _ in range(item_number - 1):
        key(down)
    key(enter)

file actions <user.number_string>:
    item_number = user.normalize_number_string_to_int(number_string)
    key(up:22)
    for _ in range(item_number - 1):
        key(down)
    key(a)
