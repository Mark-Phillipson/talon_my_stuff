# Short, distinctive commands for copying Talon log output.
copy log <number_small> lines: 
    user.copy_talon_log_tail(number_small)
    app.notify("Copied Talon log tail")
copy log matches <user.text>: 
    user.copy_talon_log_matches(text)
    app.notify("Copied Talon log matches")
