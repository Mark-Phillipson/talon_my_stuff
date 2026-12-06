"""Snippet categories are populated dynamically by database_snippets.py.

This module remains as a compatibility shim for the existing Talon list name.
"""
from talon import Module

mod = Module()
mod.list("snippet_category", desc="Categories available for the selected language")
