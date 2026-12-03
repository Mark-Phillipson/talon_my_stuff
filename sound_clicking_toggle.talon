-

# Enable pop-sound clicking only when needed (for example, while playing a game).
pop [clicks] on:
    mode.enable("user.sound_clicks_enabled")
    user.tts("Popping on")
pop [clicks] off:
    mode.disable("user.sound_clicks_enabled")
    user.tts("Popping off")
