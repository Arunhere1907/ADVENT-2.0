# ADVENT 2.0 — Command Reference

Commands work via **voice** (`Ctrl+Space`) or the **widget chat panel**. ADVENT uses fuzzy intent matching — exact wording is not required.

## System & apps

| Intent | Example phrases |
|--------|-----------------|
| Open app | "open chrome", "launch spotify", "start calculator" |
| Close app | "close chrome", "quit spotify", "exit whatsapp" |
| Type text | "type hello world", "write good morning" |
| Screenshot | "take a screenshot", "capture my screen" |
| Record screen | "record screen", "start recording" |
| Stop recording | "stop recording", "end recording" |
| Volume | "volume up", "mute", "set volume to 50" |
| Brightness | "brightness up", "dim screen", "set brightness to 70" |
| Shutdown PC | "shutdown my computer", "turn off my laptop" |
| Restart PC | "restart my computer", "reboot my pc" |
| Sleep PC | "sleep my pc", "put my laptop to sleep" |
| Shutdown ADVENT | "shutdown advent", "quit advent", "exit advent" |

## Media & search

| Intent | Example phrases |
|--------|-----------------|
| Search & play | "play lofi on youtube", "search ncs on spotify", "play music" |

## WhatsApp & contacts

| Intent | Example phrases |
|--------|-----------------|
| Send message | "text alice hello", "message bob good morning", "whatsapp mom hi" |
| Save contact | "save alice number 9876543210", "add contact charlie" |
| Schedule message | "schedule message to mom at 8 am", "send message at 5 pm" |
| Check reply | "did alice reply", "check replies", "has charlie replied" |

## Productivity

| Intent | Example phrases |
|--------|-----------------|
| Daily report | "daily report", "what did i do today" |
| Weekly report | "weekly report", "this weeks activity" |
| Search file | "search for file resume", "find file called project" |
| Organize files | "organize my downloads", "clean up my files", "organize desktop" |
| Focus mode | "focus mode on", "disable focus mode" |
| Timer | "set timer for 10 minutes", "countdown 5 minutes" |
| Alarm | "set alarm for 7 am", "wake me up at 8" |
| Clipboard | "paste what i copied", "paste from clipboard", "paste last" |
| Motivation | "motivate me", "give me motivation" |
| Notifications | "check notifications", "any messages" |

## AI — Gemini

Natural language works for most requests when Gemini is configured. Explicit triggers:

| Intent | Example phrases |
|--------|-----------------|
| Gemini query | "ask gemini what is Python", "hey gemini explain recursion" |
| Code generation | "write code to reverse a linked list in python" |
| Screen analysis | "analyze my screen", "look at my screen and help" |
| Chat (with memory) | "chat with gemini about ...", "talk to gemini ..." |

Unknown commands fall back to Gemini when an API key is set.

## AI — ChatGPT

| Intent | Example phrases |
|--------|-----------------|
| ChatGPT query | "ask chatgpt ...", "send to chatgpt ..." |

Uses browser automation (opens ChatGPT in the browser).

## LeetCode

| Intent | Example phrases |
|--------|-----------------|
| Stats | "my leetcode stats", "leetcode stats of bob" |
| Compare | "compare bob and george", "compare me with bob" |
| Submissions | "recent submissions", "submission history" |
| Daily challenge | "daily challenge", "todays leetcode" |
| Recommend | "recommend problems", "suggest leetcode problems" |
| Set username | "set leetcode username", "my leetcode is ..." |

## Vision & screen

| Intent | Example phrases |
|--------|-----------------|
| Analyze screen | "what is on my screen", "analyze my screen" |
| Explain error | "explain this error", "debug this error" |
| Summarize page | "summarize this article", "tldr this" |
| UI guidance | "what should i click", "how do i do this" |

## Conversation modes

| Intent | Example phrases |
|--------|-----------------|
| Chat mode | General conversation (handled via Gemini) |
| Debate mode | "debate about ..." |
| Vent mode | Empathetic listening mode |
| Exit mode | Leave special conversation mode |

## Smart writing

| Intent | Example phrases |
|--------|-----------------|
| Draft WhatsApp reply | "draft reply for ...", "reply to ..." |
| Draft email | "email to ... saying ..." |
| Rewrite text | "rewrite this in formal tone" |
| Structure notes | "structure these notes ..." |
| Cover letter | "cover letter for ..." |
| Cold email | "cold email for ..." |
| LinkedIn message | "linkedin message for ..." |

## Learning & settings

| Intent | Example phrases |
|--------|-----------------|
| Help | "help", "what can you do", "list your features" |
| Correct ADVENT | "that was wrong", "you misunderstood" |
| Teach ADVENT | "learn this", "teach you something" |
| Greeting | "hello", "good morning", "thanks" |
| Change skin | "change widget skin", "switch theme" |
| Sarcasm mode | "sarcasm mode on", "be sarcastic" |
| Set name | "call me Alex", "my name is ..." |
| Windows startup | "start with windows", "run on startup" |
| Stop listening | "go to sleep", "bye advent" |

## Widget

- **Click reactor** (when idle) → radial menu: Voice, Chat, Sleep, Quit
- **Green dot** → connected to Python bridge (`ws://localhost:8765`)
- **Red dot** → bridge disconnected; restart `python main.py`
