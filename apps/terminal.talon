app: windowsterminal.exe
app: devenv.exe
app: vscode
app: c:\windows\system32\cmd.exe
-

tag(): terminal
tag(): user.tabs
#tag(): user.find

split cross: key(alt-shift-d)
split right: key(alt-shift-+)
split down: key(alt-shift--)

cross: key(ctrl-alt-left)
focus down: key(alt-down)
focus left: key(alt-left)
focus right: key(alt-right)
focus up: key(alt-up)
resize up: key(alt-shift-up)
resizes down: key(alt-shift-down)
resize left: key(alt-shift-left)

dotnet watch:
    insert("dotnet watch")
    sleep(100ms)
    key(enter)
dotnet run:
    insert("dotnet run")
    sleep(100ms)
    key(enter)
dotnet restore:
    insert("dotnet restore")
    sleep(100ms)
    key(enter)
dotnet add package: insert("dotnet add package ")
previous [directory]:
    insert("cd ..")
    sleep(100ms)
    key(enter)
restart: key(ctrl-r)
run code:
    insert("code .")
    sleep(100ms)
    key(enter)
run insiders:
    insert("code-insiders .")
    sleep(100ms)
    key(enter)
settings: key(ctrl-,)
shutdown: key(ctrl-c)
split pain: key(shift-alt-d)
(dotnet build) | (build project):
    insert("dotnet build")
    sleep(100ms)
    key(enter)
list directory:
    insert("ls | more")
    sleep(100ms)
    key(enter)
list all [directory]:
    insert("ls -a | more")
    sleep(100ms)
    key(enter)
current [directory]: insert("cd ")
(dotnet | terminal) clean:
    insert("dotnet clean")
    sleep(100ms)
    key(enter)
don't net clean:
    insert("dotnet clean")
    sleep(100ms)
    key(enter)
dotnet test:
    insert("dotnet test")
    sleep(100ms)
    key(enter)
test method:
    edit.select_word()
    methodName = edit.selected_text()
    key(super-r)
    sleep(300ms)
    insert("cmd")
    key(enter)
    sleep(900ms)
    insert("CD C:\\Users\\MPhil\\source\\repos\\DevelopmentTemplate_24\\PlaywrightTests")
    key(enter)
    sleep(600ms)
    insert("dotnet test --filter Name~{methodName} -- Playwright.LaunchOptions.Headless=false")
    sleep(300ms)
    key(enter)
test method headless:
    edit.select_word()
    methodName = edit.selected_text()
    key(super-r)
    sleep(300ms)
    insert("cmd")
    key(enter)
    sleep(900ms)
    insert("CD C:\\Users\\MPhil\\source\\repos\\DevelopmentTemplate_24\\PlaywrightTests")
    key(enter)
    sleep(600ms)
    insert("dotnet test --filter Name~{methodName} -- Playwright.LaunchOptions.Headless=true")
    sleep(300ms)
    key(enter)
playwright generate code:
    key(super-r)
    sleep(300ms)
    insert("cmd")
    key(enter)
    sleep(900ms)
    insert("CD C:\\Users\\MPhil\\source\\repos\\DevelopmentTemplate_24\\PlaywrightTests")
    key(enter)
    sleep(600ms)
    insert("pwsh bin/Debug/net8.0/playwright.ps1 codegen --viewport-size=1680,1050 http://localhost:5016/")
    sleep(300ms)
    key(enter)
playwright headless: insert("$env:HEADED=\"0\"")
playwright headed: insert("$env:HEADED=\"1\"")
playwright webkit: insert("$env:BROWSER=\"webkit\"")
playwright debug: insert("$env:PWDEBUG=\"1\"")
hunt [terminal]: key(ctrl-shift-f)
dotnet ef create script:
    insert("dotnet ef migrations script --output migrations.s menuql --idempotent --context")
dotnet ef migrations add: insert("dotnet ef migrations add ")
dotnet ef migrations remove:
    insert("dotnet ef migrations remove")
    sleep(100ms)
    key(enter)
dotnet publish voice admin:
    insert("taskkill /F /IM VoiceAdmin.exe")
    sleep(100ms)
    key(enter)
    sleep(100ms)
    insert("CD C:\\Users\\MPhil\\source\\repos\\VoiceLauncherBlazor\\VoiceAdmin")
    sleep(100ms)
    key(enter)
    sleep(100ms)
    insert("dotnet publish VoiceAdmin.csproj -c Release -r win-x64 --self-contained false -p:PublishSingleFile=false -p:PublishTrimmed=false")
    sleep(100ms)
    key(enter)
    key(enter)
chat with database:
    insert("CD C:\\Users\\MPhil\\source\\repos\\dbchatpro\\DBchatpro")
    sleep(100ms)
    key(enter)
    sleep(100ms)
    insert("dotnet run -c Release")
    sleep(100ms)
    key(enter)
(git | get) clone: insert("git clone ")
(git | get) pull: 
    insert("git pull")
    print("Git pull executed")
make directory: insert("mkdir ")
dotnet build release:
    insert("dotnet build -c Release")
    sleep(100ms)
    key(enter)
clear screen:
    insert("cls")
    sleep(100ms)
    key(enter)
linux update: insert("sudo apt-get update")
include paging: insert(" | more")
repel events:
    insert("C:\\Users\\MPhil\\AppData\\Roaming\\talon\\venv\\3.13\\Scripts\\repl.bat")
    sleep(100ms)
    key(enter)
    sleep(100ms)
    insert("events.tail()")
repel actions:
    insert("C:\\Users\\MPhil\\AppData\\Roaming\\talon\\venv\\3.13\\Scripts\\repl.bat")
    sleep(100ms)
    key(enter)
    sleep(100ms)
    insert("actions.list(\"tracking\")")
list last commits:
    insert("git log origin/master --oneline -n 10")
    sleep(100ms)
    key(enter)
delete object and binary folders:
    insert("Remove-Item -Path bin,obj -Recurse -Force")
watch cycle: insert("dotnet watch run --project CycleRoutes/CycleRoutes.Web")
pilot (launch | run):
    insert("copilot --banner")
    sleep(100ms)
    key(enter)
[open] terminal settings:
    key(ctrl-,)
    sleep(100ms)
    insert("terminal.integrated.defaultProfile.windows")
    key(enter)
kill dotnet:
    insert("Stop-Process -Name dotnet -Force")
    sleep(100ms)
    key(enter)
kill and watch:
    insert("Stop-Process -Name dotnet -Force; dotnet watch run")
    sleep(100ms)
    key(enter)
environment variables:
    insert("rundll32 sysdm.cpl,EditEnvironmentVariables")
    sleep(100ms)
    key(enter)
log natural:
    insert("Get-Content C:\\Users\\MPhil\\source\\repos\\SpeechRecognitionHelpers\\ExecuteCommands_NET\\bin\\bin\\app.log -Wait")
    sleep(100ms)
    key(enter)
kill process:
    insert("Stop-Process -Id (Get-NetTCPConnection -LocalPort 5008).OwningProcess -Force")
    sleep(100ms)
    key(left:23)
new blazor: insert("dotnet new blazor -o Practice --framework net11.0 ")
list (directories | folders):
    insert("Get-ChildItem -Directory")
    sleep(100ms)
    key(enter)
list (directories | folders) horizontal:
    insert("Get-ChildItem -Directory | Format-Wide Name -Column 4")
    sleep(100ms)
    key(enter)
show recent commands: key(ctrl-alt-r)

pilot help:
    insert("/help")
    sleep(100ms)
    key(enter)
pilot commands:
    insert("/")
    sleep(100ms)
pilot mention file: insert("@")
pilot mention issue: insert("#")
pilot switch modes: key(shift-tab)
pilot run preserve: key(ctrl-s)
pilot line end: key(ctrl-e)
pilot delete to line start: key(ctrl-u)
pilot delete to line end: key(ctrl-k)
pilot cursor word left: key(ctrl-left)
pilot cursor word right: key(ctrl-right)
pilot edit prompt: key(ctrl-g)
pilot cancel: key(ctrl-c)
pilot exit:
    key(ctrl-c)
    sleep(150ms)
    key(ctrl-c)
pilot toggle reasoning: key(ctrl-t)
pilot open recent link:
    key(ctrl-x)
    sleep(100ms)
    key(o)
pilot set model: insert("/model gpt-5-mini")
pilot prompt [<user.text>]: insert("copilot --prompt \"{user.text}\"")
kill hybrid:
    insert("Stop-Process -Name \"WinFormsApp\" -Force -ErrorAction SilentlyContinue")
create pull request:
    insert("gh pr create --fill --base main")
    sleep(100ms)
    key(ctrl-shift-left)
merge pull request: insert("gh pr merge --merge --delete-branch")
copy all:
    key(ctrl-shift-a)
    sleep(300ms)
    key(ctrl-c)
