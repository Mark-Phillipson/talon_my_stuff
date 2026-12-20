# Frontline Command tactical orders.
# The word "game" is optional. A team can be selected first, then a
# destination or action can be spoken as a separate utterance.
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

# Second stage: after saying "team two", append a location or direction.
# Ctrl+Alt+C focuses the command field; the game keeps the caret at the end
# after the team shortcut has inserted its selector.
[game] {user.game_location_command}:
    key(ctrl-alt-c)
    insert(" {user.game_location_command}")
    key(enter)

[game] {user.game_action_command}:
    key(ctrl-alt-c)
    insert(" {user.game_action_command}")
    key(enter)

[game] {user.game_action_command} {user.game_location_command}:
    key(ctrl-alt-c)
    insert(" {user.game_action_command} {user.game_location_command}")
    key(enter)

# Second stage: after saying "team two", append a location or direction.
# Ctrl+Alt+C focuses the command field; the game keeps the caret at the end
# after the team shortcut has inserted its selector.
[game] {user.game_location_command}:
    key(ctrl-alt-c)
    insert(" {user.game_location_command}")
    key(enter)

[game] {user.game_action_command}:
    key(ctrl-alt-c)
    insert(" {user.game_action_command}")
    key(enter)

[game] {user.game_action_command} {user.game_location_command}:
    key(ctrl-alt-c)
    insert(" {user.game_action_command} {user.game_location_command}")
    key(enter)

[game] {user.game_location_command}:
    key(ctrl-alt-c)
    insert("{user.game_location_command}")
    key(enter)