# 🤖 AgentFlow — AI-Powered Browser Control System

<div align="center">

```
 █████╗  ██████╗ ███████╗███╗   ██╗████████╗
██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝
███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║   
██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║   
██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║   
╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝   
                 F L O W
```

**An intelligent browser automation agent powered by Google Gemini AI**

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![Playwright](https://img.shields.io/badge/Playwright-Latest-green?logo=playwright)](https://playwright.dev)
[![Gemini](https://img.shields.io/badge/Gemini_AI-2.0_Flash-purple)](https://ai.google.dev)

</div>

---

## 📋 Overview

AgentFlow is a mini browser automation system inspired by tools like [Browser Use](https://github.com/browser-use/browser-use). It uses **Google Gemini's vision capabilities** to analyze browser screenshots and make intelligent decisions about how to interact with web page elements.

### What It Does

The agent autonomously:
1. 🌐 Opens a browser and navigates to a target URL
2. 📸 Takes screenshots and sends them to Gemini AI
3. 🧠 AI analyzes the page and decides what action to take
4. 🖱️ Executes browser actions (click, type, scroll, etc.)
5. 🔄 Repeats until the task is complete

### Default Task

Navigate to the [shadcn/ui React Hook Form page](https://ui.shadcn.com/docs/forms/react-hook-form) and automatically fill in the form fields.

---

## 🏗️ Architecture

```
AgentFlow/
├── main.py                 # CLI entry point
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variable template
├── .env                   # Your configuration (create this)
├── agentflow/
│   ├── __init__.py        # Package initialization
│   ├── config.py          # Configuration management
│   ├── tools.py           # Browser automation tools (Playwright)
│   ├── agent.py           # AI reasoning loop (Gemini)
│   └── ui.py              # Rich terminal interface
└── screenshots/           # Auto-generated during runs
```

### Core Components

| Module | Purpose |
|--------|----------|
| `agent.py` | AI reasoning loop — sends screenshots to Gemini, parses actions |
| `tools.py` | 7 browser tools wrapping Playwright (click, type, scroll, etc.) |
| `ui.py` | Beautiful Rich terminal interface with panels and spinners |
| `config.py` | Environment variable loading and validation |

### Agent Reasoning Loop

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Screenshot  │────▶│  Gemini AI   │────▶│ Execute Tool │
│  (Playwright)│     │  (Analyze +  │     │  (Browser    │
│              │     │   Decide)    │     │   Action)    │
└──────────────┘     └──────────────┘     └──────┬───────┘
       ▲                                         │
       └─────────────────────────────────────────┘
                    Loop until done
```

---

## 🚀 Setup & Installation

### Prerequisites

- **Python 3.10+** installed
- **Google Gemini API Key** (free at [Google AI Studio](https://aistudio.google.com/app/api-keys))

### Installation Steps

```bash
# 1. Clone or navigate to the project
cd AgentFlow

# 2. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Install Playwright browsers
playwright install chromium

# 5. Set up your API key
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### Configuration

Edit `.env` with your settings:

```env
# Required
GEMINI_API_KEY=your_actual_api_key_here

# Optional
GEMINI_MODEL=gemini-2.0-flash
HEADLESS=false
VIEWPORT_WIDTH=1280
VIEWPORT_HEIGHT=720
MAX_STEPS=25
```

---

## ▶️ Running the Agent

```bash
# Run with default task (fill shadcn form)
python main.py

# Run with a custom task
python main.py --task "Navigate to google.com and search for AI agents"

# Run in headless mode (no visible browser)
python main.py --headless

# Limit the number of AI reasoning steps
python main.py --max-steps 15
```

---

## 🛠️ Browser Tools

The agent has access to 7 modular browser automation tools:

| Tool | Description | Example Args |
|------|------------|------|
| `open_browser` | Launch a Chromium instance | — |
| `navigate_to_url` | Go to a specific URL | `{"url": "https://..."}` |
| `take_screenshot` | Capture viewport state | `{}` |
| `click_on_screen` | Click at (x, y) coordinates | `{"x": 400, "y": 250}` |
| `send_keys` | Type text into focused element | `{"text": "Hello"}` |
| `scroll` | Scroll the page | `{"direction": "down", "amount": 3}` |
| `double_click` | Double-click at coordinates | `{"x": 400, "y": 250}` |

---

## 🎨 Terminal UI

AgentFlow features a stunning terminal interface powered by [Rich](https://github.com/Textualize/rich):

- 🎭 **Gradient ASCII banner** on startup
- ⚙️ **Configuration panel** with masked API key
- 🧠 **AI thinking spinner** during Gemini analysis
- 📊 **Step-by-step panels** with tool icons, reasoning, and args
- ✅ **Color-coded results** (green/red/yellow)
- 📋 **Summary table** with all actions and timing

---

## 🧠 Design Decisions

1. **Vision-based approach**: Rather than parsing HTML/DOM, the agent uses screenshots for element detection. This is more robust against page structure changes and mirrors how humans interact with web pages.

2. **Modular tool design**: Each browser tool is an independent method returning a standardized `ToolResult`. This makes tools composable and easy to extend.

3. **Structured AI responses**: Gemini is instructed to return JSON actions, which are parsed with multiple fallback strategies (direct JSON → code block extraction → regex matching).

4. **Action history context**: The agent sends its recent action history to Gemini with each request, allowing the AI to avoid repeating failed actions and maintain context.

5. **Rich terminal output**: Every action is visually logged with icons, colors, and panels, making the automation process transparent and debuggable.

---

## 📁 Screenshots

All screenshots taken during a run are saved in the `screenshots/` directory with incrementing filenames (`step_001.png`, `step_002.png`, etc.). These serve as a visual audit trail of the agent's actions.

---

## ⚠️ Error Handling

- **Network failures**: Timeouts and retries for page navigation
- **Element not found**: AI adapts based on screenshot analysis
- **Invalid AI response**: Multi-strategy JSON parsing with fallbacks
- **Browser crashes**: Graceful cleanup with signal handlers
- **API rate limits**: Caught and reported with clear error messages

---

## 📄 License

This project is for educational purposes as part of an AI/ML course assignment.
