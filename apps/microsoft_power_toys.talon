#Microsoft Power Toys
^power [command] [palette]$: key(super-alt-space)
^switch windows$:
    key(super-alt-space)
    sleep(0.05)
    key(<)
^window walker$:
    key(super-alt-space)
    sleep(0.05)
    key(<)
^window walker [<user.text>]$:
    key(super-alt-space)
    sleep(0.05)
    key(<)
    sleep(0.05)
    insert(text)
^code walker [<user.text>]$:
    key(super-alt-space)
    sleep(0.05)
    key(backspace:10)
    sleep(0.05)
    key(<)
    sleep(0.09)
    insert("Code.exe ")
    sleep(0.05)
    insert(text)
^clipboard history$:
    key(super-alt-space)
    sleep(0.05)
    insert("clipboard history")
    sleep(0.05)
    key(enter)
^colour picker$: key(super-shift-c)
