# ADVENT 2.0

AI-powered personal assistant for Windows with voice control, a floating arc-reactor widget, system automation, and intelligent task management.

## Features

- Voice-controlled system operations (`Ctrl+Space`)
- Floating Electron widget with chat panel and visual states
- WhatsApp messaging and scheduling
- LeetCode integration and stats tracking
- AI-powered conversations (Gemini / ChatGPT)
- Screenshot analysis and vision AI
- Productivity tracking and reports
- File organization and search
- Custom command learning

## Prerequisites

- **Windows 10/11**
- **Python 3.8+**
- **Node.js 18+** (required for the widget — [nodejs.org](https://nodejs.org/))
- **Gemini API key** (free from [Google AI Studio](https://aistudio.google.com/apikey))
- Microphone (for voice commands)
- Google Chrome (recommended for WhatsApp Web automation)

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ADVENT-2.0.git
cd ADVENT-2.0
```

### 2. Run setup (recommended)

```powershell
.\setup.ps1
```

Or install manually:

```powershell
python -m pip install -r requirements.txt
python generate_intents.py
cd widget
npm install
cd ..
copy .env.example .env
```

### 3. Configure environment

Edit `.env` and set at minimum:

```env
GEMINI_API_KEY_1=your_gemini_api_key_here
```

See `.env.example` for all optional keys.

### 4. Run ADVENT

```powershell
python main.py
```

The floating widget should appear in the bottom-right corner. A green dot means it is connected to the Python bridge.

## Usage

| Action | How |
|--------|-----|
| Voice command | Press `Ctrl+Space`, then speak |
| Widget voice | Click the reactor → **Voice** |
| Text command | Click the reactor → **Chat**, or use the chat toggle (▣) |
| Sleep | Widget menu → **Sleep**, or say "go to sleep" |
| Quit | Widget menu → **Quit**, or say "shutdown advent" |
| Windows startup | Say "start with windows" (opt-in; not enabled by default) |

### Example commands

```
"Open Chrome"
"Send message to Alice"
"My LeetCode stats"
"Take a screenshot"
"Set timer for 10 minutes"
"Ask Gemini what is Python"
"Daily report"
```

See [FUNCTIONS.md](FUNCTIONS.md) for the full command reference.

## Configuration

### API keys (`.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY_1` | Yes (for AI) | Primary Gemini key |
| `GEMINI_API_KEY_2-4` | No | Failover keys for rate limits |
| `YOUTUBE_API_KEY` | No | YouTube search |
| `OPENAI_API_KEY` | No | ChatGPT integration |
| `LEETCODE_USERNAME` | No | Your LeetCode username |
| `WHATSAPP_API_TOKEN` | No | WhatsApp Business API |
| `DEFAULT_COUNTRY_CODE` | No | Dial prefix for unsaved numbers (default: `+1`) |

### Training your writing style

1. Export WhatsApp chats (Settings → Chats → Export chat → Without Media)
2. Edit `train_style.py` with your chat file paths
3. Run `python train_style.py`

## Troubleshooting

| Problem | Fix |
|---------|-----|
| **Widget not showing** | Run `cd widget && npm install`. Ensure Node.js 18+ is installed. Check `widget/advent_widget.log`. |
| **Widget red dot (disconnected)** | Bridge uses port 8765. Restart `python main.py`. Ensure `websockets` is installed (`pip install -r requirements.txt`). |
| **Voice not working** | Run `python utils/mic_test.py`. Try running as Administrator if `Ctrl+Space` does not register. |
| **API errors** | Verify `GEMINI_API_KEY_1` in `.env`. |
| **Command not recognized** | Run `python generate_intents.py` to retrain the classifier. |

## Architecture

```
automation/  - System control, WhatsApp, LeetCode, AI integrations
brain/       - Intent classification and command parsing
voice/       - Speech recognition and text-to-speech
memory/      - Database and conversation context
widget/      - Electron-based visual interface
bridge/      - WebSocket communication (localhost:8765)
```

## Publishing to GitHub

This repo is prepared for open source. Before your first push:

1. Replace `YOUR_USERNAME` in this README with your GitHub username
2. Do **not** commit `.env`, `data/*.db`, or `data/*.pkl`
3. Initialize and push:

```powershell
git init
git add .
git commit -m "Initial open-source release of ADVENT 2.0"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/ADVENT-2.0.git
git push -u origin main
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

MIT License — see [LICENSE](LICENSE).

## Acknowledgments

- Google Gemini AI
- OpenAI ChatGPT
- Open source community
