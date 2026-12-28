os: windows
and hostname: J40L4V3
-
tag(): user.are_you_sure
redo:                       key(ctrl-y)
undo:                       key(ctrl-z)
undo <user.number_signed_small>:
    key(ctrl-z)
    repeat(number_signed_small-1)
backspace:                  key(backspace)
backspace <user.number_signed_small>:
    key(backspace)
    repeat(number_signed_small-1)
delete:                     key(delete)
delete <user.number_signed_small>:
    key(delete)
    repeat(number_signed_small-1)
maximise [window]:
    key(alt-space)
    sleep(700ms)
    key(x)
restore [window]:
    key(alt-space)
    sleep(400ms)
    key(r)
minimise [window]:
    key(alt-space)
    sleep(400ms)
    key(n)
switch [window]:
    key(alt-tab)
window [monitor] switch:      key(super-shift-left)
move [to] top:                key(ctrl-home)
move [to] bottom:             key(ctrl-end)
^[focus] system tray$:          key(super-b)
focus desktop:              key(super-d)
focus taskbar:              key(super-t)
desktop next:               key(ctrl-super-right)
desktop previous:           key(ctrl-super-left)
desktop new:                key(ctrl-super-d)
desktop close:              key(ctrl-super-f4)
# window desktop next:        key(ctrl-super-shift-right)
# window desktop previous:    key(ctrl-super-shift-left)
find again:                 key(f3)
#context menu: key(shift-f10)
#for the upwork tracking application
begin Upwork tracking: key(ctrl-alt-])
(end tracking) | (stop tracking): key(ctrl-alt-[)
open clipboard:             key(super-v)
windows start <user.text>:
    key(super)
    sleep(300ms)
    insert(text)
launch file manager:          key(super-e)
launch [Visual Studio] (insiders | insides):
    key(super)
    sleep(900ms)
    insert("Visual Studio Insiders")
    sleep(100ms)
    key(enter)
launch code:
    key(super)
    sleep(900ms)
    insert("visual studio code")
    sleep(100ms)
    key(enter)
[launch] snagit editor:
    apps.launch("C:\\Program Files\\TechSmith\\Snagit 2020\\SnagitEditor.exe")
launch snagit: key(ctrl-alt-=)
control abbreviation: insert("ctrl")
^computer restart$:
    user.tts("Are you sure you want to restart the computer?")
    user.confirm_computer_restart()

^computer shutdown$:
    user.tts("Are you sure you want to shut down the computer?")
    user.confirm_computer_shutdown()
^computer device sleep$:
    user.tts("Are you sure you want to put the computer to sleep?")
    user.confirm_computer_sleep()
(tabby | push): key(tab)
base | home: key(home)
double (base | home):
    key(home)
    sleep(100ms)
    key(home)
remove last space:
    key(ctrl-left)
    sleep(100ms)
    key(backspace)
    sleep(100ms)
    key(end)
tab backwards:              key(shift-tab)
#switch to <user.running_applications>: user.switcher_focus(running_applications)
#This one not working:
focus data:                 user.switcher_focus("Azure Data Studio")
focus terminal:             user.switcher_focus("windowsterminal.exe")
focus code:                 user.switcher_focus("code.exe")
focus [visual] studio:               user.switcher_focus("devenv.exe")
focus management studio:        user.switcher_focus("ssms.exe")
launch management studio:
    key(super)
    sleep(900ms)
    insert("sql server management studio")
    sleep(900ms)
    key(enter)
focus edge:                 user.switcher_focus("msedge.exe")
focus chrome:               user.switcher_focus("chrome.exe")
dictation <user.text>:      insert(text)
click | dutch:                      
    user.tts("clicked!")
    mouse_click(0)
move up <number_small>:
    key(up)
    repeat(number_small-1)
go up:
    key(up)
go down:
    key(down)
go left:
    key(left)
go right:
    key(right)
[enter] email address:      insert("MPhillipson0@Gmail.com")
test email:                 insert("firstlastname@domain.co.uk")
[enter] office username:      insert("Phillipson@MSPSystems.onmicrosoft.com")
[enter] extra email address:      insert("Mark.S.Phillipson@outlook.com")
[enter] password: insert("Blackberry1!") 
[enter] username:
    insert("MPhil")
    sleep(100ms)
    key(tab)
[enter] community email [address]:      insert("community@makeitfable.com")
alternate:                  key(alt)
fake email:
    emailAddress = user.fake_email()
    insert(emailAddress)
fake phone number:
    phoneNumber1 = user.generate_random_number()
    phoneNumber2 =  user.generate_random_number()
    insert(phoneNumber1 + phoneNumber2)
(enter | insert) timestamp:            
    insert(user.time_format("%Y-%m-%d %H:%M:%S"))
timestamp:           
    insert(user.time_format("%Y-%m-%d %H:%M:%S"))
select and copy:
    key(ctrl-a)
    sleep(100ms)
    key(ctrl-c)
    sleep(100ms)
    speech.disable()
    key(super-h)
(voice typing in code) | (draft in code):
    user.switcher_focus("code")
    speech.disable()
    sleep(500ms)
    key(ctrl-n)
    sleep(500ms)
    key(enter)
    sleep(50ms)
    key(super-h)
voice typing:
    key(super-h)
    speech.disable()
[enter] first name:              insert("Mark ")
[enter] my name:              insert("Mark Phillipson ")
[enter] last name:         insert("Phillipson ")
[enter] army number:          insert("24593308")
[enter] my Github:       insert("https://github.com/Mark-Phillipson/")
key(keypad_plus:down):           speech.enable()
key(keypad_plus:up):           speech.disable()
key(keypad_minus):          speech.toggle()

#do nothing calling amazon Echo device
ziggy <user.text>: 
#do nothing calling amazon PC app
stop listening:   speech.disable()
drowse:
    #app.notify('I feel drowsy.', 'Talon Now Sleeping', 'DROWSE', true)
    speech.disable()
press alt: key(alt)    
click drowse:
    speech.disable()
    mouse_click(0)
(clipboard search) | (search clipboard):           
    key(ctrl-shift-f12)
(clip search) | (search clip):           
    key(ctrl-shift-f12)
start recording: 
    user.switcher_focus("obs64.exe")
    key(ctrl-super-shift-r)
    sleep(50ms)
    app.notify('Running OBS record command', 'Message From Talon Voice', 'TALON', true)
stop recording: 
    user.switcher_focus("obs64.exe")
    key(ctrl-super-shift-s)
    sleep(50ms)
    app.notify('Running OBS stop record command', 'Message From Talon Voice', 'TALON', true)
{user.naughty_words}:
    user.custom_message_notify("warning", "That's quite enough of that", 1)
test message:
    # app.notify should already be redirected globally in custom_message.py
    app.notify("This is a test message please ignore it", "TALON", "Test message", false)


take line: 
    key(end)
    sleep(50ms)
    key(shift-home)
[focus] development template: key(ctrl-alt-shift-t)
focus [talon] my stuff: key(ctrl-alt-shift-m)
focus [talon] community: key(ctrl-alt-shift-y)
focus voice admin: key(ctrl-alt-shift-v)
click and sleep: 
    mouse_click(0)
    speech.disable()
talon relaunch: talon_relaunch()
# will only work when Talon menu is the first item in the notification tray!
talon menu:
    key(super-b)
    sleep(50ms)
    key(right)
    sleep(50ms)
    key(menu)
    sleep(50ms)
    key(down:4)
    sleep(50ms)
    key(right)
music to code by:
    user.play_music_to_code_by()
# open microphone settings (For when the microphone is playing up on Windows)
key(ctrl-f12) :
    sleep(500ms)
    key(super-r)
    sleep(500ms)
    insert("ms-settings:sound")
    sleep(500ms)
    key(enter)
    sleep(500ms)
    key(tab:8)
[open] microphone settings:
    key(super-r)
    sleep(500ms)
    insert("ms-settings:sound")
    sleep(500ms)
    key(enter)
    sleep(800ms)
    key(tab:8)
middle click: mouse_click(2)
penta: key(enter)
clippy windows: 
    key(super-v)
# enable push to talk in sleep mode    
key(f9:up):
    speech.disable()
    print("Talon sleeping")
# deck(pedal_right): 
#     sleep(50ms)
#     speech.disable()
#     sleep(50ms)
#     print("Talon sleeping")
#The community version covers the Taskbar on occasions hence these commands here
snap left: 
    key(super-left)
snap right: 
    key(super-right)
reset keys:
    key(ctrl-up)
    key(shift-up)
    key(alt-up)
    key(ctrl-down) 
    key(ctrl-up)
    key(shift-down) 
    key(shift-up)
    key(alt-down) 
    key(super-down) 
    key(super-up)
    key(alt-up)
take all: key(ctrl-a)    
gamepad(south:up):          
    speech.disable()
    print("Talon sleeping")
gamepad(south:down):        
    speech.enable()
    print("Talon awake")
steam library:
    key(super-r)
    app.notify("Steam deep-link appears blocked by Windows security. If steam://open/library is not selected, choose it from the left list.", "Steam Library", "TALON", true)
local host <user.number_string>:
    port = user.normalize_number_string(number_string)
    user.open_url("http://localhost:" + port)
transfer to android [phone]:
    mouse_click(0)
    speech.disable()
    tracking.control_toggle()
(message | notification) (close | clothes | dismiss):
    user.mouse_helper_position_save()
    mouse_move(100,100)
    sleep(0.05)
    mouse_click(0)
    sleep(0.05)
    user.mouse_helper_move_image_relative("2026-05-07_08.42.35.117292.png", 0, 27, 1)
    sleep(0.05)
    mouse_click(0)
    sleep(0.05)
    user.mouse_helper_position_restore()    
#Click the system tray icon, for the Blazor hybrid windows forms app Voice Admin
^[focus] hybrid$:
    user.mouse_helper_position_save()
    user.mouse_helper_move_image_relative("2026-05-07_09.01.20.990073.png", 0)
    sleep(0.05)
    mouse_click(0)
    sleep(0.05)
    user.mouse_helper_position_restore()

view [window] notifications:
    mouse_move(1652, 1028)
    sleep(0.05)
    mouse_click(0)
^digit <number_small>$:    
    key(number_small)
launch music app: 
    key(super)
    user.tts("Launching Spotify")
    sleep(900ms)
    insert("Spotify")
    sleep(900ms)
    key(enter)
church: mouse_click(0)
open sound settings:
    user.open_windows_11_sound_settings()
toggle sound output:
    user.toggle_windows_sound_output()
add spaces:
    user.add_spaces_to_current_selection()
remove double spaces:
    user.remove_double_spaces_from_current_selection()
semantic start: key(super-alt-.)
computer sleep: 
    speech.disable()
    user.tts("sleeping...")
clippy: user.run_application_clippy()
calculator: user.run_application_calculator()
global search:
    user.run_application_voice_admin_windows_forms("Global")
[open] folder walker:
    user.run_application_voice_admin_windows_forms("Folder Walker")

[open] [speech] file search:
    user.run_application_voice_admin_windows_forms("Speech File Search")
task view: key(super-tab)
slash command <user.text>:
    insert("/")
    sleep(20ms)
    insert(text)
multi launch <user.text>:
    user.run_application_voice_admin_windows_forms_multi_launch(text)
cola: insert(":")
colon: 
    insert(":talon")
    key(shift-ctrl-left)
press control w:
    key(ctrl-w)

grab screen text:
    key(super-r)
    sleep(300ms)
    insert("pwsh -NoProfile -ExecutionPolicy Bypass -Command \"& (Join-Path $env:APPDATA 'Talon\\user\\ScreenToText.ps1')\"")
    sleep(300ms)
    key(enter)

# Commit and push the temporary COH3 screenshot with a dictated commit message.
commit latest changes <user.text>: user.git_commit_push_latest_changes(text)
