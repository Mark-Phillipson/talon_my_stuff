"""Database-backed Talon lists for VoiceLauncher IntelliSense snippets.

The VoiceLauncher database is queried read-only. Lists are refreshed when a
language/category is selected so edits made in VoiceLauncher are picked up
without maintaining duplicate lists in this repository.
"""
from pathlib import Path
import re
import sqlite3
import unicodedata
from contextlib import closing

from talon import Context, Module, actions, clip

mod = Module()
mod.list("snippet_display_value", desc="Snippets available for the selected language and category")
mod.list("snippet_language_category", desc="Categories available for the selected language")
mod.list("snippet_display_name", desc="All snippet display names for direct snip commands")

ctx = Context()
DATABASE_PATH = (
    Path.home() / "AppData" / "Roaming" / "VoiceLauncher" / "voicelauncher.db"
)
CATEGORY_TYPE = "IntelliSense Command"

# Additional spoken forms for language names that speech recognition may
# transcribe incorrectly. Each alias resolves to the canonical database value.
SNIPPET_LANGUAGE_ALIASES = {
    "Blazor": ("Blazer",),
}


def _connect():
    """Open the user's VoiceLauncher database without allowing writes."""
    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(f"VoiceLauncher database not found: {DATABASE_PATH}")
    uri = DATABASE_PATH.resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True, timeout=5)


def _query(sql, parameters=()):
    # sqlite3's connection context manager handles transactions, not closing.
    # Explicitly close each short-lived read-only connection.
    with closing(_connect()) as connection:
        return connection.execute(sql, parameters).fetchall()


def _spoken_form(value):
    """Convert a database label into a Talon-safe spoken alias."""
    text = str(value)
    for symbol, word in (
        ("#", " sharp "),
        ("+", " plus "),
        ("&", " and "),
        ("@", " at "),
        (".", " dot "),
    ):
        text = text.replace(symbol, word)
    digit_words = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
    text = "".join(f" {digit_words[int(char)]} " if char.isdigit() else char for char in text)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return " ".join(re.findall(r"[A-Za-z]+", text)).lower()


def _set_list(name, values):
    # Talon list keys are spoken aliases; values retain the exact DB value.
    mapping = {}
    for label, value in values:
        spoken = _spoken_form(label)
        aliases = [spoken] if spoken else []
        # C# is commonly transcribed inconsistently by speech engines.
        # Keep the natural "c sharp" form and also accept "see sharp".
        if str(value).strip().casefold() == "c#":
            aliases.append("see sharp")
        if name == "snippet_language":
            for canonical_value, spoken_aliases in SNIPPET_LANGUAGE_ALIASES.items():
                if str(value).casefold() == canonical_value.casefold():
                    aliases.extend(_spoken_form(alias) for alias in spoken_aliases)
        for alias in aliases:
            if not alias:
                continue
            if alias in mapping and mapping[alias] != value:
                print(f"Skipping ambiguous Talon alias {alias!r} in {name!r}")
                continue
            mapping[alias] = value
    ctx.lists[f"user.{name}"] = mapping


def _notify_error(error):
    message = f"Could not load VoiceLauncher snippets: {error}"
    print(message)
    try:
        actions.app.notify(message)
    except Exception:
        pass


def _load_languages():
    rows = _query(
        """
        SELECT DISTINCT l.Language
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1
          AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL
          AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL
          AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY l.Language COLLATE NOCASE
        """,
        (CATEGORY_TYPE,),
    )
    languages = [(row[0], row[0]) for row in rows if row[0]]
    # Keep the database value "Not Applicable", but expose it as "snip".
    if any(value == "Not Applicable" for _, value in languages):
        languages.append(("snip", "Not Applicable"))
    _set_list("snippet_language", languages)
    _load_all_categories()
    _load_all_display_names()

    # The two-part grammar rule
    # {user.snippet_language} {user.snippet_language_category}
    # needs this language-specific list ready before the first utterance.
    # Preload Not Applicable categories at Talon startup; do not open the
    # snippet browser as a side effect of loading the vocabulary.
    if any(value == "Not Applicable" for _, value in languages):
        _load_categories("Not Applicable")


def _load_all_categories():
    rows = _query(
        """
        SELECT DISTINCT c.Category
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1
          AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL
          AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL
          AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY c.Category COLLATE NOCASE
        """,
        (CATEGORY_TYPE,),
    )
    _set_list("snippet_category", [(row[0], row[0]) for row in rows if row[0]])


def _load_all_display_names():
    rows = _query(
        """
        SELECT DISTINCT ci.Display_Value
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1
          AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL
          AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL
          AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY ci.Display_Value COLLATE NOCASE
        """,
        (CATEGORY_TYPE,),
    )
    _set_list("snippet_display_name", [(row[0], row[0]) for row in rows if row[0]])


def _load_categories(language):
    rows = _query(
        """
        SELECT DISTINCT c.Category
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1
          AND l.Language COLLATE NOCASE = ?
          AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL
          AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL
          AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY c.Category COLLATE NOCASE
        """,
        (language, CATEGORY_TYPE),
    )
    _set_list("snippet_language_category", [(row[0], row[0]) for row in rows if row[0]])


def _load_snippets(language, category):
    rows = _query(
        """
        SELECT ci.Display_Value, ci.SendKeys_Value
        FROM CustomIntelliSense AS ci
        INNER JOIN Languages AS l ON l.ID = ci.LanguageID
        INNER JOIN Categories AS c ON c.ID = ci.CategoryID
        WHERE l.Active = 1
          AND l.Language COLLATE NOCASE = ?
          AND c.Category COLLATE NOCASE = ?
          AND c.Category_Type = ?
          AND ci.Display_Value IS NOT NULL
          AND TRIM(ci.Display_Value) <> ''
          AND ci.SendKeys_Value IS NOT NULL
          AND TRIM(ci.SendKeys_Value) <> ''
        ORDER BY ci.Display_Value COLLATE NOCASE
        """,
        (language, category, CATEGORY_TYPE),
    )
    # Duplicate display names cannot be distinguished by a Talon list. Keep
    # the first value deterministically rather than silently changing it.
    snippets = {}
    for display_value, send_keys_value in rows:
        snippets.setdefault(display_value, send_keys_value)
    _set_list("snippet_display_value", list(snippets.items()))



def _restore_snippet_target():
    """Return focus to the application that was active before the browser opened."""
    try:
        actions.user.restore_snippet_target()
    except Exception:
        # Direct snippet commands also work when the browser has never been opened.
        pass


@mod.action_class
class Actions:
    def refresh_snippet_lists():
        """Reload all direct-command snippet vocabularies from VoiceLauncher."""
        try:
            _load_languages()
            language_count = len(ctx.lists.get("user.snippet_language", {}))
            category_count = len(ctx.lists.get("user.snippet_category", {}))
            display_name_count = len(ctx.lists.get("user.snippet_display_name", {}))
            actions.app.notify(
                f"Snippet commands refreshed: {language_count} languages, "
                f"{category_count} categories, {display_name_count} display names."
            )
        except Exception as error:
            _notify_error(error)

    def load_snippet_categories(language: str):
        """Load the selected language's categories and open the browser."""
        try:
            # Populate the dynamic Talon list before the next spoken command
            # needs to recognise a category such as "snippet".
            _load_categories(language)
            actions.user.show_snippet_categories(language)
        except Exception as error:
            _notify_error(error)

    def load_snippet_values(language: str, category: str):
        """Load snippet names and open the browser at the selected category."""
        try:
            _load_snippets(language, category)
            actions.user.show_snippet_values(language, category)
        except Exception as error:
            _notify_error(error)

    def insert_snippet_value(send_keys_value: str):
        """Insert the configured SendKeys_Value for the staged snippet selection."""
        if send_keys_value:
            _restore_snippet_target()
            actions.insert(send_keys_value)

    def insert_snippet_for(language: str, category: str, display_name: str) -> bool:
        """Resolve a complete language/category/display-name phrase in the database."""
        try:
            rows = _query(
                """
                SELECT ci.SendKeys_Value
                FROM CustomIntelliSense AS ci
                INNER JOIN Languages AS l ON l.ID = ci.LanguageID
                INNER JOIN Categories AS c ON c.ID = ci.CategoryID
                WHERE l.Active = 1
                  AND l.Language COLLATE NOCASE = ?
                  AND c.Category COLLATE NOCASE = ?
                  AND c.Category_Type = ?
                  AND ci.Display_Value = ?
                  AND ci.SendKeys_Value IS NOT NULL
                  AND TRIM(ci.SendKeys_Value) <> ''
                ORDER BY ci.ID
                LIMIT 1
                """,
                (language, category, CATEGORY_TYPE, display_name),
            )
            if rows:
                _restore_snippet_target()
                actions.insert(rows[0][0])
                # Dismiss the browser after insertion, if it is open.
                try:
                    actions.user.hide_snippet_browser()
                except Exception:
                    pass
                return True
            actions.app.notify(
                f"No snippet found for {language}, {category}, {display_name}."
            )
            return False
        except Exception as error:
            _notify_error(error)
            return False


    def copy_snippet_for(language: str, category: str, display_name: str):
        """Copy a snippet's configured SendKeys_Value without typing it."""
        try:
            rows = _query(
                """
                SELECT ci.SendKeys_Value
                FROM CustomIntelliSense AS ci
                INNER JOIN Languages AS l ON l.ID = ci.LanguageID
                INNER JOIN Categories AS c ON c.ID = ci.CategoryID
                WHERE l.Active = 1
                  AND l.Language COLLATE NOCASE = ?
                  AND c.Category COLLATE NOCASE = ?
                  AND c.Category_Type = ?
                  AND ci.Display_Value = ?
                  AND ci.SendKeys_Value IS NOT NULL
                  AND TRIM(ci.SendKeys_Value) <> ''
                ORDER BY ci.ID
                LIMIT 1
                """,
                (language, category, CATEGORY_TYPE, display_name),
            )
            if not rows:
                actions.app.notify(
                    f"No snippet found for {language}, {category}, {display_name}."
                )
                return
            clip.set_text(rows[0][0])
            try:
                actions.user.hide_snippet_browser()
            except Exception:
                pass
            actions.app.notify(f"Copied snippet: {display_name}")
        except Exception as error:
            _notify_error(error)


# Populate the language vocabulary when this module loads.
try:
    _load_languages()
except Exception as error:
    _set_list("snippet_language", [("Snip", "Not Applicable")])
    _notify_error(error)
