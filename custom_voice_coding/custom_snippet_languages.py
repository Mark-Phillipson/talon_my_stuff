"""Snippet languages are populated dynamically by database_snippets.py."""
from talon import Module

mod = Module()
mod.list("snippet_language", desc="Languages with active IntelliSense snippets")

