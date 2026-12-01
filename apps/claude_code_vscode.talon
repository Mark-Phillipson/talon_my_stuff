app: vscode
-

# Focus and navigation
claude chat: user.vscode("claude-vscode.focus")

claude blur: user.vscode("claude-vscode.blur")

# Opening Claude in different places
claude sidebar: user.vscode("claude-vscode.sidebar.open")

claude editor: user.vscode("claude-vscode.editor.open")

claude terminal: user.vscode("claude-vscode.terminal.open")

# Conversations
claude new chat: user.vscode("claude-vscode.newConversation")

# Reference the current file or selection in the chat (@-mention)
claude mention: user.vscode("claude-vscode.insertAtMention")

# Chat input helpers (run these while the chat box has focus)
claude send: key(enter)

claude newline: key(shift-enter)

# Dictate a prompt: focus the chat, then insert text
claude ask <user.text>:
    user.vscode("claude-vscode.focus")
    sleep(200ms)
    user.insert_between("", "")
    insert(text)
