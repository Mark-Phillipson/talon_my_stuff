# Frontline Command tactical orders.
# Each command focuses the game's command field, inserts the order and submits it.
os: windows
app.exe: msedge.exe
title: /Frontline Command — Tactical Operations/i
-

# - game team two north east
# - game team three grid bravo four
# - game team two attack grid bravo four
# - game tanks west
# - game all dig in

[game] {user.game_selector} {user.game_location_command}:
    key(ctrl-alt-c)
    insert("{user.game_selector} {user.game_location_command}")
    key(enter)

[game] {user.game_selector} {user.game_action_command}:
    key(ctrl-alt-c)
    insert("{user.game_selector} {user.game_action_command}")
    key(enter)

[game] {user.game_selector} {user.game_action_command} {user.game_location_command}:
    key(ctrl-alt-c)
    insert("{user.game_selector} {user.game_action_command} {user.game_location_command}")
    key(enter)

[game] {user.game_general_command}:
    key(ctrl-alt-c)
    insert("{user.game_general_command}")
    key(enter)

[game] {user.game_location_command}:
    key(ctrl-alt-c)
    insert("{user.game_location_command}")
    key(enter)