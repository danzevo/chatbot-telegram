# 🤖 Telegram Chatbot with Local LLM (Llama 3 8B)

A Telegram chatbot powered by a **locally hosted Llama 3 8B Instruct** model via [LM Studio](https://lmstudio.ai/), built with **Python** and **FastAPI**.

> **Privacy First:** All AI inference runs on your local machine. No data is sent to cloud AI providers.

---

## 📐 Architecture & Design Patterns

### High-Level Architecture

```
┌──────────┐       ┌──────────────────┐       ┌────────────┐
│ Telegram │◄─────►│  Python App      │──────►│ LM Studio  │
│ Server   │ HTTPS │  (FastAPI/Polling)│ HTTP  │ (Local LLM)│
└──────────┘       └──────────────────┘       └────────────┘
                          │
                   ┌──────┴──────┐
                   │  Two Modes  │
                   ├─────────────┤
                   │ 1. Webhook  │ ← Telegram pushes to you (needs public URL)
                   │ 2. Polling  │ ← You pull from Telegram  (no public URL)
                   └─────────────┘
```

### Design Patterns Used

#### 1. Controller-Service Pattern (Separation of Concerns)

The codebase is split into distinct layers, each with a single responsibility:

| Layer | File | Responsibility |
|-------|------|---------------|
| **Controller** | `routers/webhook.py` | Receives HTTP requests from Telegram, delegates to services |
| **Service** | `services/llm_service.py` | Orchestrates business logic (call LLM → send reply) |
| **Service** | `services/telegram_api.py` | Handles all outbound communication with Telegram API |
| **Config** | `core/config.py` | Centralizes all configuration constants |

**Why?** Each file has one job. If you want to change how the LLM is called, you only touch `llm_service.py`. If you want to change how messages are sent to Telegram, you only touch `telegram_api.py`. Nothing else breaks.

#### 2. Adapter Pattern (LLM Integration)

LM Studio exposes an API that is **identical to OpenAI's API**. By using the official `openai` Python package and simply changing the `base_url` to point to `localhost:1234`, we create an adapter:

```python
# This same code works for both local Llama 3 AND cloud GPT-4.
# Only the base_url and api_key change.
client = AsyncOpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
```

**Why?** If you ever want to switch from local Llama 3 to OpenAI GPT-4, you only change the URL and API key in `config.py`. Zero code changes needed.

#### 3. Fire-and-Forget Pattern (Background Processing)

In **Webhook mode**, Telegram expects your server to respond within a few seconds. Since LLM inference can take 10-30+ seconds, we use FastAPI's `BackgroundTasks` to:
1. Immediately return `{"status": "ok"}` to Telegram (so it doesn't retry).
2. Process the LLM response in the background.
3. Send the reply asynchronously when it's ready.

```python
# Controller immediately returns, LLM processing happens in background
background_tasks.add_task(process_and_reply, chat_id, user_text)
return {"status": "ok"}
```

In **Polling mode**, we achieve the same with `asyncio.create_task()`:
```python
asyncio.create_task(process_and_reply(chat_id, user_text))
```

**Why?** Without this, Telegram would timeout and resend the same message repeatedly, causing duplicate responses.

#### 4. Observer Pattern (Webhook vs Polling)

The project supports two fundamentally different communication strategies:

| | Webhook (Push) | Polling (Pull) |
|---|---|---|
| **How it works** | Telegram sends updates TO your server | Your app asks Telegram FOR updates |
| **Requires** | Public URL (tunnel) | Nothing (outbound HTTPS only) |
| **Latency** | Instant | Up to `timeout` seconds |
| **Best for** | Production servers | Development / corporate firewalls |

---

## 📁 Project Structure

```
chatbot-telegram/
│
├── core/
│   ├── __init__.py
│   └── config.py              # All configuration (tokens, URLs, model name)
│
├── services/
│   ├── __init__.py
│   ├── llm_service.py         # LLM orchestration (call Llama 3 → format response)
│   └── telegram_api.py        # Telegram API wrapper (send messages, typing indicator)
│
├── routers/
│   ├── __init__.py
│   └── webhook.py             # FastAPI route that receives Telegram webhook updates
│
├── main.py                    # FastAPI entry point (Webhook mode)
├── polling.py                 # Standalone entry point (Polling mode)
└── README.md
```

---

## ⚙️ Prerequisites

1. **Python 3.9+** installed
2. **LM Studio** installed and running with **Llama 3 8B Instruct** loaded
   - Start the Local Server in LM Studio (default: `http://localhost:1234`)
3. **Telegram Bot Token** from [@BotFather](https://t.me/BotFather)

---

## 🚀 Setup

### 1. Install Dependencies

```bash
pip install fastapi uvicorn httpx openai pydantic
```

### 2. Configure the Bot

Edit `core/config.py` and set your Telegram Bot Token:

```python
TELEGRAM_BOT_TOKEN = "your-bot-token-here"
LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
LLM_MODEL_NAME = "llama-3-8b-instruct"  # or whatever name LM Studio shows
```

### 3. Get a Bot Token from Telegram

1. Open Telegram and search for **@BotFather**
2. Send `/newbot`
3. Choose a display name (e.g., `My Llama Bot`)
4. Choose a username (must end in `bot`, e.g., `my_llama_test_bot`)
5. Copy the **HTTP API Token** into `core/config.py`

---

## 🔌 Running the Bot

You have **two options** for running the bot. Choose the one that fits your network environment.

---

### Option A: Polling Mode (Recommended for Development)

> ✅ **No tunnel needed. No public URL needed. Works behind corporate firewalls.**

Polling mode makes your app actively ask Telegram for new messages using outbound HTTPS requests. Since it's just outgoing web traffic, firewalls typically allow it.

#### Step 1: Delete any existing webhook

Visit this URL in your browser (replace `<TOKEN>` with your bot token):
```
https://api.telegram.org/bot<TOKEN>/deleteWebhook
```
You should see: `{"ok":true,"result":true,"description":"Webhook was deleted"}`

#### Step 2: Run the polling script

```bash
python polling.py
```

Output:
```
Starting bot in Polling mode... (No tunnels needed!)
Received message from chat 123456: Hello!
```

#### Step 3: Test it

Open Telegram → find your bot → send a message. Done!

---

### Option B: Webhook Mode (Recommended for Production)

> ⚠️ **Requires a public URL.** Telegram sends updates directly to your server via HTTP POST.

Webhook mode is more efficient for production because your server only wakes up when there's a new message. But it requires Telegram to be able to reach your server, which means you need a **publicly accessible URL**.

#### Step 1: Start FastAPI

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Step 2: Expose your local server

Since `localhost:8000` is not accessible from the internet, you need a tunnel. Here are three options:

---

##### Tunnel Option 1: Ngrok (Most Popular)

1. Download and install [Ngrok](https://ngrok.com/)
2. Sign up for a free account and authenticate: `ngrok config add-authtoken <your-token>`
3. Start the tunnel:
   ```bash
   ngrok http 8000
   ```
4. Copy the `https://xxxx.ngrok-free.app` URL from the output.

##### Tunnel Option 2: Pinggy (No Install Required)

Uses SSH, so it sometimes bypasses firewalls that block Ngrok:
```bash
ssh -p 443 -R0:localhost:8000 a.pinggy.io
```
Copy the `https://xxxx.a.free.pinggy.link` URL from the output.

##### Tunnel Option 3: LocalTunnel (Via Node.js)

If you have Node.js installed:
```bash
npx localtunnel --port 8000
```
Copy the `https://xxxx.loca.lt` URL from the output.

---

#### Step 3: Register the Webhook with Telegram

After getting your public URL from any tunnel above, visit this in your browser:

```
https://api.telegram.org/bot<TOKEN>/setWebhook?url=<YOUR_TUNNEL_URL>/webhook
```

> ⚠️ Don't forget the `/webhook` at the end — it must match the FastAPI route.

You should see: `{"ok":true,"result":true,"description":"Webhook was set"}`

#### Step 4: Test it

Open Telegram → find your bot → send a message. The message flows:

```
Telegram → Tunnel → FastAPI (/webhook) → LM Studio → FastAPI → Telegram
```

---

## 🔧 Corporate Firewall / SSL Issues

If you encounter `SSL: CERTIFICATE_VERIFY_FAILED` errors, your corporate network is likely performing **SSL inspection** (intercepting HTTPS traffic with a self-signed certificate).

**Fix:** Add `verify=False` to all `httpx.AsyncClient()` calls:

```python
# In polling.py and services/telegram_api.py
async with httpx.AsyncClient(verify=False) as client:
    ...
```

> ⚠️ This is safe for development behind a corporate proxy. Remove `verify=False` when deploying to production outside a corporate network.

---

## 📊 Request Flow Diagrams

### Webhook Flow
```
User sends message on Telegram
        │
        ▼
Telegram Server ──POST /webhook──► FastAPI (routers/webhook.py)
                                        │
                                        ├─► return {"status": "ok"}  (immediate)
                                        │
                                        └─► BackgroundTask:
                                                │
                                                ▼
                                        llm_service.process_and_reply()
                                                │
                                        ┌───────┴────────┐
                                        ▼                ▼
                                telegram_api         LM Studio
                                .send_typing()      (Llama 3)
                                                        │
                                                        ▼
                                                telegram_api
                                                .send_message()
                                                        │
                                                        ▼
                                                Telegram Server
                                                        │
                                                        ▼
                                                User sees reply
```

### Polling Flow
```
polling.py ──GET /getUpdates──► Telegram Server
     │                               │
     │◄──────── JSON updates ────────┘
     │
     ├─► asyncio.create_task(process_and_reply())
     │           │
     │   ┌───────┴────────┐
     │   ▼                ▼
     │ telegram_api     LM Studio
     │ .send_typing()   (Llama 3)
     │                      │
     │                      ▼
     │               telegram_api
     │               .send_message()
     │                      │
     │                      ▼
     │               User sees reply
     │
     └─► Loop back to GET /getUpdates
```

---

## 📚 Tech Stack

| Technology | Purpose |
|---|---|
| **Python 3.9+** | Core language |
| **FastAPI** | Async web framework (Webhook mode) |
| **httpx** | Async HTTP client for Telegram API |
| **openai** | Python SDK used as an adapter for LM Studio |
| **LM Studio** | Local LLM server hosting Llama 3 8B Instruct |
| **asyncio** | Async event loop for concurrent message handling (Polling mode) |

---

## 📝 License

This project is for learning purposes.
