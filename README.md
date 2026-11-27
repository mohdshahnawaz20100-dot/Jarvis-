# Shahnawaz Public Bot — safe starter build

## Important scope
This build is a **public Telegram bot**, not a Telegram userbot login service.
Anyone can use `/start` and the public features. It intentionally does not ask
for phone numbers, Telegram login codes, 2-step passwords, or personal session
strings. It therefore cannot log into or automate users' personal Telegram
accounts.

A central Render server cannot promise that its administrator is technically
unable to access session material stored on that server. This project avoids
collecting that material altogether.

## Included
- Public `/start`, `/help`, `/profile`, `/privacy`
- Per-Telegram-user records in SQLite
- `/ask` and `/jarvis` through Groq
- `/quiz`
- Reply to a PDF with `/pdf` (selectable text; up to 15 MB and 30 pages)
- `/islamic`, `/dua`, `/quran`, `/hadith`
- Owner `/stats`, `/block`, `/unblock`
- Render worker configuration and persistent disk path

## Render setup
Create a **Background Worker** and add:
- `API_ID`
- `API_HASH`
- `BOT_TOKEN`
- `OWNER_ID`
- `GROQ_API_KEY` (optional; required for AI summaries)
- `GROQ_MODEL` (default: `llama-3.3-70b-versatile`)
- `DATA_DIR=/var/data/shahnawaz`

Build command: `pip install -r requirements.txt`
Start command: `python bot.py`

Attach a persistent disk mounted at `/var/data`.

## Commands
`/start`, `/help`, `/ask <question>`, `/jarvis <question>`, `/quiz`,
`/pdf` (reply to PDF), `/islamic`, `/dua`, `/quran`, `/hadith`,
`/profile`, `/privacy`; owner: `/stats`, `/block <user_id>`, `/unblock <user_id>`.

## Legacy source files
Original modules are retained in `legacy_modules/` for reference only.
They are not imported by this safe starter because they were written for the
previous userbot/session architecture and need a separate permissions and
multi-tenant audit before public deployment. `bot (6).py` was the near-duplicate
of the former `bot.py`; it is retained as `legacy_modules/bot_duplicate_old.py`.

## Before public launch
1. Test with a private test bot first.
2. Never publish `.env`, API_HASH, BOT_TOKEN, or API keys.
3. Add rate limits and abuse monitoring before opening the bot to large groups.
4. PDF OCR for scanned PDFs and the advanced Jarvis study-library features are
   not included in this first safe build.
