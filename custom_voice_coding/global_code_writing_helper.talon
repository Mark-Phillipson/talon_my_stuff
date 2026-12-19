settings():
    # Stop continuous scroll/gaze scroll with a pop
    user.mouse_enable_pop_stops_scroll = false
    # Stop pop click with 'control mouse' mode
    user.mouse_enable_pop_click = 0
    # Stop mouse scroll down using hiss noise
    user.mouse_enable_hiss_scroll = false

^sharp <user.text>$: user.run_application_csharp_database_command(text)
capital smash <user.text>:
    result = user.capital_strip(text)
    insert(result)
#search old list <user.text>: user.run_application_search_intellisense(text)
search list <user.text>: user.run_application_voice_admin_windows_forms(text)

# Database-backed IntelliSense snippets:
# Reload the database-backed vocabularies used by direct snippet commands.
refresh snippet lists: user.refresh_snippet_lists()
# Staged voice workflow: language -> category -> display value.
{user.snippet_language} (category | categories):
    user.load_snippet_categories(snippet_language)
{user.snippet_language} {user.snippet_language_category}:
    user.load_snippet_values(snippet_language, snippet_language_category)
entity snippet:
    user.load_snippet_values("entity", "snippet")
# Explicit pronunciation variants for Blazor, bypassing dynamic-list recognition.
(blazor | blazer) snippet:
    user.load_snippet_values("Blazor", "snippet")
{user.snippet_display_value}:
    user.insert_snippet_value(snippet_display_value)

# "snip" is already an alias in snippet_language for Not Applicable,
# so the generic three-part rule handles both direct command forms.
{user.snippet_language} {user.snippet_category} {user.snippet_display_name}:
    user.insert_snippet_for(snippet_language, snippet_category, snippet_display_name)

# Browse languages, categories and commands in the Talon egui window.
browse snippets: user.show_snippet_browser()
snippets back: user.snippet_browser_back()
snippets languages: user.snippet_browser_languages()
snippets close: user.hide_snippet_browser()
snippet {user.snippet_browser_item}: user.snippet_browser_select(snippet_browser_item)
snippet copy {user.snippet_browser_item}: user.snippet_browser_copy(snippet_browser_item)
copy snippet {user.snippet_browser_item}: user.snippet_browser_copy(snippet_browser_item)

launch {user.launcher_category}:
    user.run_application_voice_admin_windows_forms_launcher(launcher_category)
launch {user.launcher_category} <user.text>:
    user.run_application_voice_admin_windows_forms_launcher_with_parameter(launcher_category, text)
what can I say [<user.text>]:
    user.run_application_voice_admin_windows_forms_talon_search(text or "")
# Favourite Folders
go [to] documents: user.folder_navigate("C:\\Users\\MPhil\\OneDrive\\Documents")
go [to] downloads: user.folder_navigate("C:\\Users\\MPhil\\Downloads")
go [to] desktop: user.folder_navigate("C:\\Users\\MPhil\\Desktop")
go [to] pictures: user.folder_navigate("C:\\Users\\MPhil\\OneDrive\\Pictures")
go [to] desktop pictures: user.folder_navigate("C:\\DesktopPictures")
go [to] videos: user.folder_navigate("C:\\Ucsers\\MPhil\\Videos")
launch voice admin: user.launch_voice_admin()
launch realtime:
    key(super-r)
    sleep(300ms)
    insert("cmd")
    sleep(600ms)
    key(enter)
    sleep(600ms)
    insert("cd c:\\Users\\MPhil\\source\\repos\\RealtimeAIApp\\RealtimeFormApp")
    sleep(600ms)
    key(enter)
    sleep(600ms)
    insert("dotnet run --configuration Release --urls http://localhost:5006")
    sleep(300ms)
    key(enter)
    user.open_url("http://localhost:5006")
launch dictation chat: user.open_url("http://localhost:5000/chat")
left select: key(ctrl-shift-left)
right select: key(ctrl-shift-right)
<number_small> items:
    key(shift-down)
    repeat(number_small-1)
left <number_small> items:
    key(shift-left)
    repeat(number_small-1)
right <number_small> items:
    key(shift-right)
    repeat(number_small-1)
move down <number_small>:
    key(down)
    repeat(number_small-1)
move up <number_small>:
    key(up)
    repeat(number_small-1)
move left <number_small>:
    key(left)
    repeat(number_small-1)
move right <number_small>:
    key(right)
    repeat(number_small-1)
(double quotes in) | (quotes in):
    insert("\"\"")
    sleep(300ms)
    key(left)
(double quotes out) | (quotes out): insert("\"\"")
brackets in:
    insert("()")
    sleep(300ms)
    key(left)
brackets out: insert("()")
[curly] braces in:
    insert("{}")
    sleep(300ms)
    key(left)
[curly] braces out: insert("{}")
angle brackets in:
    insert("<>")
    sleep(300ms)
    key(left)
pipes out: insert(" || ")
ampersands out: insert(" && ")
equals out: insert(" == ")
if statement razor:
    insert("@if (true) { }")
    sleep(100ms)
    key(escape)
    sleep(100ms)
    key(left left left left left)
    key(shift-ctrl-left)
build like <user.text>:
    clause = " LIKE '%{text}%'"
    insert(clause)
new block brackets:
    key(end)
    key(enter)
    insert("{}")
    key(left)
    sleep(100ms)
    key(enter)
    key(up)
move line into braces:
    key(end)
    key(down down)
    key(home)
    key(shift-end)
    key(delete)
    key(delete)
    sleep(50ms)
    key(ctrl-f1)
    key(ctrl-f4)
custom languages:
    user.open_url("https://github.com/Mark-Phillipson/talon_my_stuff/blob/bd0e11dac2957e8cfe1061d0097e832fc10514cd/custom_voice_coding/custom_snippet_languages.py#L7-L8")
custom categories:
    user.open_url("https://github.com/Mark-Phillipson/talon_my_stuff/blob/5d910569f482265b8f1ee53b52459b7596fb4a05/custom_voice_coding/custom_snippet_category.py#L12")
custom launcher categories:
    user.open_url("https://github.com/Mark-Phillipson/talon_my_stuff/blob/a3ca27e064553a88fdb597584b89622b5630533c/custom_voice_coding/custom_launcher_category.py#L7-L8")
custom attributes:
    user.open_url("https://github.com/Mark-Phillipson/talon_my_stuff/blob/4492ceb5a75c6d4978d43106bc6a9e351596ef0e/custom_voice_coding/html_attributes.py#L7")
#face mode: mode.enable("user.face_mode")
sequel | sql | SQL {user.sql_keywords}: insert(user.sql_keywords)
