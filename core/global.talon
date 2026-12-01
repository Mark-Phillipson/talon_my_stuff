os: windows
-

pick <number_small>: user.pick_item(number_small)
pick to: user.pick_item(2)
pick <user.word>:
    insert("{word}")
    key(enter)
pick <user.letters>:
    insert("{letters}")
    key(enter)
[save to] (disk | disky): key(ctrl-s)
the disk: key(ctrl-s)
context menu: key(menu)
help search selection:
    key(ctrl-c)
    sleep(500ms)
    text = clip.text()
    user.help_search(text)
taskbar toggle: user.toggle_taskbar()
snipping tool: key(super-shift-s)
[touch] screen one:
    mouse_move(-680, 480)
    mouse_click(0)
[touch] screen two:
    mouse_move(986, 470)
    mouse_click(0)
mouse last position:
    mouse_coordinates = clip.text()
    user.move_mouse_from_string(mouse_coordinates)
talon lists show [<user.text>]: user.show_talon_lists(user.text or "")
snip folder local documents: insert("C:\\Users\\MPhil\\Documents")
snip folder downloads: insert("C:\\Users\\MPhil\\Downloads")
snip folder pictures: insert("C:\\Users\\MPhil\\OneDrive\\Pictures")
snip folder one drive documents: insert("C:\\Users\\MPhil\\OneDrive\\Documents")
snip folder desktop: insert("C:\\Users\\MPhil\\Desktop")
snip folder desktop pictures: insert("C:\\DesktopPictures")
snip folder repose: insert("C:\\Users\\MPhil\\source\\repos")
start twitch bot:
    user.system_command("c:/Users/MPhil/source/repos/TwitchBot01/launch-bot.bat")
position: user.move_cursor_to_gaze_point()
tab clothes: user.tab_close_wrapper()
(ask it) | (basket):
    insert("?")
    sleep(200ms)
    key(enter)
# Keep getting misrecognitions using title <user.prose>$, so including total
total <user.prose>$: user.insert_formatted(prose, "CAPITALIZE_ALL_WORDS")
con mouse:
    user.tts("Toggle ing")
    tracking.control_toggle()
control:
    user.tts("Toggle ing")
    tracking.control_toggle()
copy that:
    key(ctrl-c)
    sleep(200ms)
    user.tts("Copy Ing")

# currently used in Company of Heroes games
number labels hide: user.hud_set_virtual_keyboard()

[focus] (telegram | telegraph): user.switcher_focus("Telegram")
punk <user.text>: user.remove_punctuation_and_insert(text)

# Remove punctuation from current selection+ using Talon's selection API when available.
remove punctuation: user.remove_punctuation_from_selection()
labels show: labels.show(query_all("[is_content_element][rect]"))
labels hide: labels.hide()
labels <user.number_string>: labels.select(number_string)
on do: key(ctrl-z)
hinter: key(enter)
key(ctrl-shift-space): user.toggle_speech_engine()
improve text:
    text = user.improve()
    insert(text)
[left] drag:
    user.mouse_drag(0)
    user.tts("Drag ing")
#Hold and Release
hold <user.key>: key("{key}:down")
release <user.key>: key("{key}:up")

drop down list: key(alt-down)
wireless monitors: key(super-k)
