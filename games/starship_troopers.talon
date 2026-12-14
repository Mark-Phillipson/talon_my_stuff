os: windows
and app.name: Starship Troopers.exe
os: windows
and app.exe: starship troopers.exe
-
settings():
    user.mode_indicator_show = 0
    user.mouse_enable_pop_click = 0
    key_hold = 32
    tracking.zoom_live = true
    tracking.zoom_height = 300
    tracking.zoom_width = 300
    tracking.zoom_scale = 4

# Camera
[camera] forward: key(up:down)
[camera] left: key(left:down)
[camera] right: key(right:down)
[camera] back: key(down:down)
[camera] north: key(up:down)
[camera] south: key(down:down)
[camera] west: key(left:down)
[camera] east: key(right:down)
[camera] northwest:
    key(up:down)
    key(left:down)
[camera] northeast:
    key(up:down)
    key(right:down)
[camera] southwest:
    key(down:down)
    key(left:down)
[camera] southeast:
    key(down:down)
    key(right:down)
stop [camera]:
    key(up:up)
    key(left:up)
    key(right:up)
    key(down:up)

game <user.arrow_key>:
    key(arrow_key)
    repeat(4)
(south | camera south step):
    key(down)
    repeat(4)
(north | camera north step):
    key(up)
    repeat(4)
(east | camera east step):
    key(right)
    repeat(4)
(west | camera west step):
    key(left)
    repeat(4)
northwest | camera northwest step:
    key(up:down)
    key(left:down)
    sleep(100ms)
    key(up:up)
    key(left:up)
northeast | camera northeast step:
    key(up:down)
    key(right:down)
    sleep(100ms)
    key(up:up)
    key(right:up)
southwest | camera southwest step:
    key(down:down)
    key(left:down)
    sleep(100ms)
    key(down:up)
    key(left:up)
southeast | camera southeast step:
    key(down:down)
    key(right:down)
    sleep(100ms)
    key(down:up)
    key(right:up)
fly <user.arrow_key>:
    key(arrow_key)
    repeat(14)
[focus] selection: key(')

# Pointer commands. These use an absolute SendInput move before clicking so
# Raw Input games see the same cursor position as the eye tracker.
(touch | left click | click | select unit): user.game_click(0)
(context | right click | righty | move here): user.game_click(1)
middle [click]: user.game_click(2)
double click: user.game_double_click(0)
select all [of] type: user.game_double_click(0)
take [all]:
    mouse_move(60, 10)
    sleep(30ms)
    user.mouse_drag(0)
    sleep(30ms)
    mouse_move(1600, 120)
    sleep(30ms)
    mouse_move(1600, 670)
    sleep(30ms)
    user.game_click(0)

attack [move] [here]:
    key(a)
    sleep(30ms)
    user.game_click(0)
force move [here]:
    key(ctrl:down)
    sleep(30ms)
    user.game_click(1)
    sleep(30ms)
    key(ctrl:up)

# Selection, groups, and unit focus
select next [unit]: key(pagedown)
select previous [unit]: key(pageup)
next focused [unit]: key(tab)
jump [to] notification: key(space)
squad <user.number_string>: key(number_string)
group <user.number_string>:
    key(ctrl:down)
    key(number_string)
    key(ctrl:up)

# The Control Grid is Q-U across the top row and A-J across the bottom row.
[unit] slot one: key(q)
[unit] slot two: key(w)
[unit] slot three: key(e)
[unit] slot four: key(r)
[unit] slot five: key(t)
[unit] slot six: key(y)
[unit] slot seven: key(u)
[unit] slot eight: key(a)
[unit] slot nine: key(s)
[unit] slot ten: key(d)
[unit] slot eleven: key(f)
[unit] slot twelve: key(g)
[unit] slot thirteen: key(h)
[unit] slot fourteen: key(j)

# Common unit toggle exposed in the Control Grid.
fire at will: key(d)
clear selection: user.game_click(0)

# Camera and display
zoom in: key(keypad_plus)
zoom out: key(keypad_minus)
reset camera: key(keypad_decimal)
reset view: key(keypad_0)

# Menus and save controls
options: key(f10)
[game] menu: key(f10)
quick save: key(f5)
quick load: key(f8)
screenshot: key(printscreen)
