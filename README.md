# talon_my_stuff

A personal collection of Talon customizations, helpers, and example scripts.

Overview
--------
This repository contains Talon voice command definitions, helper Python actions, and supporting scripts that the owner uses to customize Talon for development and productivity workflows.

Quick features
--------------
- Core Talon command sets and helpers in `core/` (global commands, editor helpers, date helpers).
- App-specific command sets under `apps/` (VS Code, Edge, Explorer, PowerShell, Telegram, Excel, and more).
- Custom voice-coding lists and snippets in `custom_voice_coding/`.
- Phone / device helpers in `phone_link/` including `phone_link_helper.py` with clipboard typing and ADB helpers.
- Utilities and scripts (e.g. `scripts/generate_cheatsheets.py`) for automating repo tasks.
- Tests and examples at the repo root and `tests/` for validating lists and behaviors.

Virtual desktop voice commands (Windows)
----------------------------------------
Defined in `global_customisations.talon`:

- `desktop next` → switch to the next virtual desktop (`Win+Ctrl+Right`)
- `desktop previous` → switch to the previous virtual desktop (`Win+Ctrl+Left`)
- `desktop new` → create and switch to a new virtual desktop (`Win+Ctrl+D`)
- `desktop close` → close the current virtual desktop (`Win+Ctrl+F4`)

Currently disabled (kept commented in `global_customisations.talon`):
- `window desktop next` (`Win+Ctrl+Shift+Right`)
- `window desktop previous` (`Win+Ctrl+Shift+Left`)

Notable additions
-----------------
- `core/text_helpers.py`: new text utilities including `remove_punctuation()` and `remove_punctuation_from_selection()` which provide a voice-commandable way to remove punctuation and fix sentence-case. These are exposed to Talon and wired into `core/global.talon`.
- `core/global.talon`: central global commands and the new mappings:
	- `punkPretty well. <user.text>` — cleans dictated text and inserts cleaned text.
	- `remove punctuation` — cleans the current selection in-place using Talon's selection API when available.

Repository layout (high-level)
-----------------------------
- `core/` — core helpers, global Talon commands, and Python action modules (e.g. `core/text_helpers.py`, `core/global.talon`).
- `apps/` — per-application Talon `.talon` files (many app-specific command sets live here).
- `custom_voice_coding/` — lists, snippets and language-specific helpers used by the voice-coding features.
- `phone_link/` — phone and ADB helper actions.
- `scripts/` — small maintenance or generation scripts (cheatsheets, tests helpers).
- `tests/` and test files at the repo root — pytest-compatible tests for lists and helpers.
- `plugins/`, `docs/`, `games/`, `mouse/` — optional plugins and extra artifacts used by the Talon setup.

How to use / develop
---------------------
- Talon reload: after editing `.talon` or Python action files, save and reload Talon (or restart Talon) to pick up changes.
- Adding lists: prefer the `.talon-list` format for static lists; keep legacy Python list modules available until verified.
- Running tests: from the repository root run `pytest -q` to run the test suite.

Safety and secrets
------------------
- Do not commit secrets or API keys. Files such as `open_ai_key.py` may contain local keys — exclude or replace them before sharing.

Author
------
Mark Phillipson — personal Talon customisations and helpers.




Database-backed IntelliSense snippets
-------------------------------------
The snippet language, category, and display-name vocabularies are loaded from the
local VoiceLauncher SQLite database by `custom_voice_coding/database_snippets.py`.
The database is opened read-only at
`%APPDATA%\\VoiceLauncher\\voicelauncher.db`.

Voice workflows:
- Direct: say `snip folder desktop` to resolve language, category, and display name in one phrase.
- Staged: say `C sharp category` to load categories for C sharp; then say `C sharp Functions` to load display names for that language/category; finally say the display name to insert its configured `SendKeys_Value`.

The language is repeated with the category intentionally, so the staged
selection is unambiguous. Direct commands use global category/display-name
vocabularies and resolve the complete triple against the database. Lists are
loaded on Talon startup and the staged lists are refreshed at each selection;
restart or reload Talon after pulling changes. The existing `Snip` spoken
shortcut is retained for the database language `Not Applicable`.

Basic validation after pulling:
1. Confirm the database exists at the path above and contains active language,
   IntelliSense Command category, display-name, and send-keys records.
2. Reload Talon and confirm a known direct phrase such as `snip folder desktop`
   inserts the matching database `SendKeys_Value`.
3. Say `C sharp category`, then a category such as `C sharp Functions`, and
   confirm only matching display names are recognized and insert the expected
   `SendKeys_Value`.
4. Add or rename a test item in VoiceLauncher, reload Talon, and confirm the
   updated vocabulary is available.


The legacy hard-coded `snip folder ...` commands have been removed from
`core/global.talon`; those phrases now resolve through the database-backed
language/category/display-name grammar. Database labels are converted into
Talon-safe spoken aliases (for example, punctuation and digits are spoken as
words) while the original database value remains the value inserted.


### Talon snippet browser

Say `browse snippets` to open the native Talon egui browser. It starts with
all active languages, including the `Not Applicable` database language (also
available as `snip`). Select a language to see its categories, then select a
category to see its snippet display names. Each entry can be selected by voice
using `snippet <entry name>` or by clicking its on-screen button.

Navigation commands:
- `snippets back` — return to the previous level.
- `snippets languages` — return directly to the language list.
- `snippets close` — hide the browser without resetting its position.

Selecting a command inserts its configured `SendKeys_Value` and hides the
browser after successful insertion. Reopening with `browse snippets` starts
again at the language list. The browser uses the same read-only database and
active-language/category filtering as the direct snippet commands.

### Voice feedback for database-backed snippets

The database language `Not Applicable` is also exposed to Talon as the spoken alias `snip`, so direct commands can use forms such as `snip folder desktop`. Selecting a language with `<language> category` loads its categories and displays a Talon notification listing them. Selecting `<language> <category>` loads the snippet display names and displays a notification listing them. Speaking a listed display name inserts its configured `SendKeys_Value`.
