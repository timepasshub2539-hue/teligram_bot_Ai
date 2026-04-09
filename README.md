# 🤖 AI Agent Telegram Bot

A production-ready AI agent system that combines a **Telegram bot**, **local LLM via LM Studio**, **multi-provider web search**, **PDF/document generation**, and an **automated daily email news digest** — all in a single Python project.

---

## ✨ Features

| Feature | Details |
|---|---|
| **LLM** | LM Studio (local, OpenAI-compatible API) with optional OpenAI fallback |
| **Web Search** | DuckDuckGo (free), Tavily, Serper — switchable via `.env` |
| **Document Gen** | PDF (fpdf2) or plain-text reports, sent as Telegram files |
| **Scheduler** | APScheduler daily news digest emailed at a configurable time |
| **Email** | SMTP with styled HTML + plain-text fallback |
| **Telegram** | Full async bot with commands, typing indicators, retry logic |
| **Resilience** | Exponential backoff, rate-limit handling, graceful shutdown |

---

## 🧠 How It Works

```
User Message
     │
     ▼
Intent Detection (keyword matching)
     │
     ├── "latest / news / price / today / trend / stock …"
     │        → Web Search → LLM Synthesis → Reply
     │
     ├── "report / document / pdf / summary / generate …"
     │        → LLM Writes Content → PDF Generated → File Sent
     │
     └── (everything else)
              → Direct LLM Answer → Reply

Scheduler (daily @ configured time):
     └── Search News → LLM Summary → SMTP Email Digest
```

---

## 📦 Installation

### 1. Clone & Set Up Virtual Environment

```bash
git clone <your-repo-url>
cd first

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
copy .env.example .env
# Edit .env with your values
```

> **Minimum required:** `TELEGRAM_TOKEN` from [@BotFather](https://t.me/botfather)

### 3. Start LM Studio (for local LLM)

1. Open **LM Studio** → go to the **Server** tab
2. Load a model and click **Start Server**
3. Default URL: `http://localhost:1234/v1` — matches `LLM_BASE_URL` in `.env`

### 4. Run the Bot

```bash
python main.py
```

**Windows quick-start scripts are also included:**
```powershell
.\start.ps1   # PowerShell
start.bat     # Command Prompt
```

---

## ⚙️ Configuration Reference

All settings are loaded from `.env`. Copy `.env.example` to get started.

### 🔑 Telegram
| Variable | Required | Default | Description |
|---|---|---|---|
| `TELEGRAM_TOKEN` | ✅ | — | Bot token from [@BotFather](https://t.me/botfather) |

### 🧠 LLM (LM Studio)
| Variable | Required | Default | Description |
|---|---|---|---|
| `LLM_BASE_URL` | — | `http://localhost:1234/v1` | LM Studio server endpoint |
| `LLM_MODEL` | — | `local-model` | Model name shown in LM Studio |
| `LLM_TEMPERATURE` | — | `0.7` | Response creativity (0.0 – 1.0) |
| `LLM_MAX_TOKENS` | — | `1024` | Max tokens per response |
| `LLM_TIMEOUT` | — | `60` | Seconds before LLM request times out |
| `LLM_RETRY_ATTEMPTS` | — | `3` | Retry attempts on LLM failure |

### 🔁 OpenAI Fallback (optional)
| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | — | *(blank)* | Activates OpenAI if LM Studio is offline |
| `OPENAI_MODEL` | — | `gpt-4o-mini` | OpenAI model to use as fallback |

### 🔍 Web Search
| Variable | Required | Default | Description |
|---|---|---|---|
| `SEARCH_PROVIDER` | — | `duckduckgo` | `duckduckgo` \| `tavily` \| `serper` |
| `SEARCH_MAX_RESULTS` | — | `5` | Number of results to fetch |
| `TAVILY_API_KEY` | Tavily only | — | [tavily.com](https://tavily.com) free tier available |
| `SERPER_API_KEY` | Serper only | — | [serper.dev](https://serper.dev) Google proxy |

### 📧 Email (SMTP)
| Variable | Required | Default | Description |
|---|---|---|---|
| `EMAIL_HOST` | — | `smtp.gmail.com` | SMTP server host |
| `EMAIL_PORT` | — | `587` | SMTP port (TLS) |
| `EMAIL_USER` | Email only | — | Sender email address |
| `EMAIL_PASSWORD` | Email only | — | App password (not your account password) |
| `EMAIL_TO` | Email only | — | Recipient email address |

> **Gmail tip:** Use an [App Password](https://myaccount.google.com/apppasswords), not your regular password.

### 🗓️ Scheduler
| Variable | Required | Default | Description |
|---|---|---|---|
| `NEWS_JOB_HOUR` | — | `9` | Hour for daily digest (24-hour clock) |
| `NEWS_JOB_MINUTE` | — | `0` | Minute for daily digest |
| `NEWS_QUERY` | — | `top world news today AI technology` | Search query for the digest |

### 📄 Documents & Logging
| Variable | Required | Default | Description |
|---|---|---|---|
| `DOC_OUTPUT_DIR` | — | `agent_docs` | Directory where PDFs are saved |
| `LOG_LEVEL` | — | `INFO` | `DEBUG` \| `INFO` \| `WARNING` \| `ERROR` |
| `LOG_FILE` | — | `agent_bot.log` | Log file name |
| `LOG_MAX_BYTES` | — | `5242880` | Log rotation size (5 MB) |
| `LOG_BACKUP_COUNT` | — | `3` | Number of rotated log files to keep |

---

## 🤖 Bot Commands

| Command | Description |
|---|---|
| `/start` | Welcome message with feature overview |
| `/help` | Full usage guide and active search provider |
| `/status` | Check LLM connectivity, email config, and settings |
| `/news` | Manually trigger the news digest and send email now |
| `/provider` | Show current and available search providers |

---

## 🔍 Switching Search Providers

Edit `.env` and restart the bot:

```bash
SEARCH_PROVIDER=duckduckgo   # Free — no API key needed
SEARCH_PROVIDER=tavily       # Best for AI tasks — needs TAVILY_API_KEY
SEARCH_PROVIDER=serper       # Google proxy — needs SERPER_API_KEY
```

---

## 📄 Example Interactions

**Web Search:**
```
You:  What's the latest news on AI?
Bot:  [searches web, synthesizes with LLM]
      Here are the latest AI developments...
```

**Document Generation:**
```
You:  Give me a report on quantum computing
Bot:  📄 I've generated a PDF report on Quantum Computing.
      [sends PDF file]
```

**Direct Answer:**
```
You:  Explain machine learning in simple terms
Bot:  Machine learning is... [direct LLM response]
```

**Manual News Digest:**
```
You:  /news
Bot:  Fetching today's top news...
      ✅ News digest sent to your@email.com!
```

---

## 🏗️ Project Structure

```
first/
├── main.py           # Entry point — startup, polling, graceful shutdown
├── bot.py            # Telegram handlers, retry logic, error handler
├── agent.py          # Intent detection & routing engine
├── llm.py            # LM Studio / OpenAI LLM integration
├── search.py         # Multi-provider web search (DDG / Tavily / Serper)
├── document_gen.py   # PDF and plain-text report generation (fpdf2)
├── scheduler.py      # APScheduler — daily news digest job
├── email_sender.py   # SMTP email with HTML + plain-text fallback
├── config.py         # All config loaded from .env via python-dotenv
├── logger.py         # Rotating file + console log setup
├── start.ps1         # PowerShell quick-start script (Windows)
├── start.bat         # Batch quick-start script (Windows)
├── .env.example      # Environment template — copy to .env
├── requirements.txt  # Python dependencies
└── agent_docs/       # Generated PDFs and reports (auto-created, git-ignored)
```

---

## 📦 Dependencies

| Package | Version | Purpose |
|---|---|---|
| `python-telegram-bot` | 21.6 | Async Telegram Bot API client |
| `requests` | 2.32.3 | HTTP requests to LLM / search APIs |
| `python-dotenv` | 1.0.1 | Load `.env` configuration |
| `duckduckgo-search` | 6.2.13 | Free web search (no key required) |
| `fpdf2` | 2.7.9 | PDF document generation |
| `APScheduler` | 3.10.4 | Background scheduler for daily digest |
| `typing-extensions` | 4.12.2 | Type hint compatibility (Python 3.10+) |

---

## 🔧 Troubleshooting

**LM Studio not connecting:**
- Open LM Studio → **Server** tab → load a model → click **Start Server**
- Verify `LLM_BASE_URL=http://localhost:1234/v1` in `.env`
- Run `/status` in Telegram to see live connectivity

**Telegram bot not responding:**
- Verify `TELEGRAM_TOKEN` is correct in `.env`
- Check `agent_bot.log` for connection errors
- If in a restricted region, use a VPN

**Email not sending:**
- Gmail: use an **App Password** (Settings → Security → App Passwords), not your regular password
- Verify `EMAIL_USER`, `EMAIL_PASSWORD`, and `EMAIL_TO` are all set
- Run `/status` to confirm email is reported as ✅ Configured

**DuckDuckGo rate limited:**
- Switch provider: `SEARCH_PROVIDER=tavily` in `.env`
- Get a free API key at [tavily.com](https://tavily.com) and set `TAVILY_API_KEY`

**Bot not polling on Windows:**
- `main.py` automatically sets `WindowsProactorEventLoopPolicy` — no manual fix needed
- Alternatively, use the included `start.ps1` or `start.bat`

---

## 📜 License

MIT — Use freely, contribute back.
