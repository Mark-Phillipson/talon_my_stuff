from talon import Module

mod = Module()
# App contexts opt in with the tag; the mode provides a separate global enable switch.
mod.tag("sound_clicks", desc="Enable pop-sound mouse clicking in this context")
mod.mode("sound_clicks_enabled", "Temporarily enable pop-sound mouse clicking")