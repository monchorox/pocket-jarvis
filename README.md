<div align="center">

# PocketJarvis

**The real-time voice J.A.R.V.I.S. that runs on any PC (~80 MB RAM, 0 GPU).**

[![License: MIT](https://img.shields.io/badge/License-MIT-cyan.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/)
[![Gemini Live API](https://img.shields.io/badge/Gemini%20Live-3.8%20%7C%204-8b5cf6.svg)](https://aistudio.google.com/)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows-0ea5e9.svg)](#quick-start)
[![Website](https://img.shields.io/badge/Landing-monchox.dev-22c55e.svg)](https://monchox.dev/pocket-jarvis/)

[Quick Start](#quick-start-under-2-minutes) · [27 Tools](#27-built-in-tools--powers) · [Voice & FX](#configurable-jarvis-voice--presets) · [Gmail & Calendar](#optional-multi-account-gmail--google-calendar) · [Landing Page](https://monchox.dev/pocket-jarvis/)

</div>

---

## Why PocketJarvis?

Most open-source J.A.R.V.I.S. clones require heavy local LLMs (8–32 GB RAM + GPU) or rely on robotic 2020-era STT → LLM → TTS pipelines.

**PocketJarvis** is built for **everyday PCs**:
- **~60–100 MB RAM & near-zero CPU** — runs smoothly alongside VS Code and Chrome on older CPUs with zero GPU.
- **Native real-time audio-to-audio** via the **Gemini Live API** (`gemini-3.8-live` / `gemini-4-live`) with automatic **session resumption** so it never crashes on idle timeouts.
- **No headphones required** — built-in **speaker echo gate** (`--audio-mode speakers`) mutes the mic while Jarvis speaks (+240 ms tail) and lets you interrupt mid-sentence with **`Space`**.
- **Adaptive Hybrid VAD (~90% quota saver)** — dynamically tracks ambient noise/music floor, sends **0 bytes** in silence, preserves a 512 ms pre-roll so first syllables never clip, and cleanly closes turns automatically.
- **Zero-clutter YouTube & YouTube Music** — plays songs or full playlists directly in YouTube or YouTube Music, remembers your active service, and **reuses the open tab in place** instead of spawning duplicate windows.
- **Auditable & safe by design** — read-only diagnostics (`git`, `gh`, `ipconfig`, `Get-NetIPConfiguration`, `ping`, etc.) run automatically with command-chaining protection; destructive commands are hard-blocked; anything modifying your system requires `[s/N]` confirmation in console; `.env` / secrets are blocked from being read aloud.

---

## 27 Built-in Tools & Powers

| Category | Tools | What you can ask |
| :--- | :--- | :--- |
| **Live Screen Vision** | `look_at_screen` | *"Look at my screen and explain this error"* (on-demand single JPEG frame, zero background streaming) |
| **Gmail (Multi-Account)** | `google_list_accounts`, `gmail_inbox`, `gmail_read_message`, `gmail_create_draft` | *"Check unread GitHub emails across all my accounts"* / *"Draft a reply"* (never auto-sends) |
| **Google Calendar** | `calendar_list_events`, `calendar_create_event` | *"What's on my calendar this week?"* / *"Schedule a review tomorrow at 9 AM"* |
| **Music & Media** | `play_youtube`, `control_media`, `open_app`, `set_timer` | *"Play my YouTube Music playlist"*, *"Play Daft Punk"*, *"Next track"*, *"Set a 5-minute timer"* (announces aloud when done!) |
| **Clipboard & System** | `clipboard_read`, `clipboard_write`, `get_system_info` | *"Open the playlist from my clipboard"*, *"Copy that command"*, *"How much disk space is free?"* |
| **Persistent Memory** | `remember_fact`, `add_note`, `list_memory`, `delete_memory` | *"Remember my TikTok Songs playlist URL"* / *"Add a note to publish at 7 AM"* (local JSON, gitignored) |
| **Code, Git & GitHub** | `list_files`, `search_files`, `read_file_snippet`, `git_status_and_log`, `github_summary` | *"Check git status"*, *"Are there any open PRs on GitHub?"*, *"Find `config.py`"* |
| **Live Web & Markets** | `web_search`, `get_weather`, `get_crypto_price` | *"What's the weather in Mendoza?"*, *"Bitcoin price on Binance"*, *"Search latest Python news"* (no extra API keys!) |
| **Safe Shell** | `run_safe_command` | Read-only system/network diagnostics run instantly; mutating commands ask `[s/N]` confirmation in terminal |

---

## Quick Start (Under 2 Minutes)

**Requirements:** Python 3.12+ (or [`uv`](https://docs.astral.sh/uv/)) and a free `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com/).

```powershell
git clone https://github.com/monchorox/pocket-jarvis.git
cd pocket-jarvis
uv sync
copy .env.example .env
# Edit .env and paste your GEMINI_API_KEY
uv run python jarvis.py
```

On Windows, you can also double-click **`start_jarvis.bat`**.

---

## Configurable J.A.R.V.I.S. Voice & Presets

PocketJarvis includes a zero-dependency **holographic vocal DSP** (`VoiceFXProcessor`), synthesized HUD audio chimes, **4 personality presets**, and **7 voices**:

```powershell
# List all presets and voices
uv run python jarvis.py --list-voices

# Interactive setup wizard (saves directly to .env)
uv run python jarvis.py --setup

# Instant CLI overrides
uv run python jarvis.py --preset jarvis --voice Charon --fx jarvis
uv run python jarvis.py --preset jarvis --voice Fenrir --fx jarvis-heavy
uv run python jarvis.py --preset jarvis-en --voice Charon --fx jarvis
uv run python jarvis.py --preset friday --voice Kore --fx subtle
```

**FX modes (`JARVIS_VOICE_FX`):**
- `jarvis` *(default)* — deep velvety cinema baritone warmth + crisp studio clarity + subtle lab-room air
- `jarvis-heavy` — stronger Stark-helmet intercom holographic resonance
- `subtle` — clean studio vocal presence
- `off` — raw Gemini Live audio

**Audio modes (`JARVIS_AUDIO_MODE`):**
- `speakers` *(default)* — works with desktop speakers (no headphones), press **`Space`** to interrupt
- `headphones` — full-duplex voice barge-in

---

## Optional: Multi-Account Gmail & Google Calendar

PocketJarvis works out of the box without Google OAuth. To enable **Gmail** (read + safe drafts) and **Google Calendar** across **one or multiple Google accounts**:

1. Enable **Gmail API** and **Google Calendar API** in Google Cloud Console.
2. Create an **OAuth Desktop App** credential and save the JSON as `data/google_credentials.json` (gitignored).
3. Connect as many accounts as you want:
   ```powershell
   uv run python jarvis.py --setup-google personal
   uv run python jarvis.py --setup-google work
   ```

Tokens are stored locally in `data/google_token_<account>.json` and never committed.

---

## Security & Privacy

- `.env` and `data/` (OAuth credentials, tokens, local memory) are gitignored by default.
- `read_file_snippet` blocks `.env`, private keys, and credential files.
- `gmail_create_draft` only creates drafts—PocketJarvis never auto-sends emails.
- `run_safe_command` blocks catastrophic commands and prompts `[s/N]` before running non-read-only commands.

---

## License

Released under the **MIT License**. See [LICENSE](LICENSE).
