# Contributing to PocketJarvis

Thank you for your interest in contributing to **PocketJarvis**!

## Claiming an Issue

1. Browse open issues labeled `good first issue` or `help wanted`.
2. Comment `/assign` on an unassigned issue — our GitHub Action will automatically assign it to you.
3. Open a pull request referencing `Fixes #<issue-number>` when ready.

## Local Development Setup

**Requirements:** Python 3.12+ and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/monchorox/pocket-jarvis.git
cd pocket-jarvis
uv sync
```

To verify syntax cleanly without needing live API credentials:

```bash
uv run python -m py_compile jarvis.py config.py presets.py tools.py memory.py gmail_tool.py
```

If you want to test full live voice sessions, copy `.env.example` to `.env` and add a free `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com/).

## Design & Security Guidelines

- **Stay lightweight:** PocketJarvis is designed to run on everyday PCs (~80 MB RAM, 0 GPU). Avoid heavy ML/framework dependencies unless strictly opt-in.
- **Keep secrets local:** Never commit `.env`, `data/`, OAuth tokens, or API keys.
- **Preserve tool safety:** Keep `BLOCKED_FILE_PATTERNS`, `DANGEROUS_SUBSTRINGS`, and `[s/N]` terminal confirmation intact for any non-read-only shell action.
- **Focused PRs:** One issue per pull request, with clear verification notes.
