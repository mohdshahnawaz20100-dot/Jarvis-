import os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")
    def log_message(self, *a): pass

def run_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()

threading.Thread(target=run_server, daemon=True).start()

# iske baad apna bot start karo#!/usr/bin/env python3
"""Shahnawaz Public Bot - privacy-separated public Telegram bot.

This build intentionally does NOT collect Telegram phone numbers, OTPs,
2FA passwords, or user-account session strings. Users can use public bot
features without connecting a personal Telegram account.
"""
import os
import re
import json
import time
import sqlite3
import logging
import asyncio
from pathlib import Path
from contextlib import contextmanager

import aiohttp
from telethon import TelegramClient, events
from telethon.tl.types import DocumentAttributeFilename

APP_NAME = "SHΛHNΛWΛZ Public Bot"
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
DATA_DIR = Path(os.getenv("DATA_DIR", "./data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "public_bot.sqlite3"

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("public-bot")

if not API_ID or not API_HASH or not BOT_TOKEN:
    raise RuntimeError("Set API_ID, API_HASH and BOT_TOKEN in environment variables.")

client = TelegramClient(str(DATA_DIR / "bot_session"), API_ID, API_HASH)


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            first_seen INTEGER NOT NULL,
            last_seen INTEGER NOT NULL,
            is_blocked INTEGER NOT NULL DEFAULT 0
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS user_settings(
            user_id INTEGER NOT NULL,
            setting_key TEXT NOT NULL,
            setting_value TEXT NOT NULL,
            PRIMARY KEY(user_id, setting_key),
            FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS usage(
            user_id INTEGER NOT NULL,
            command TEXT NOT NULL,
            used_at INTEGER NOT NULL
        )""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_usage_user ON usage(user_id)")


def touch_user(user_id: int):
    now = int(time.time())
    with db() as c:
        c.execute(
            "INSERT INTO users(user_id, first_seen, last_seen) VALUES(?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET last_seen=excluded.last_seen",
            (user_id, now, now),
        )


def is_blocked(user_id: int) -> bool:
    with db() as c:
        row = c.execute("SELECT is_blocked FROM users WHERE user_id=?", (user_id,)).fetchone()
    return bool(row and row[0])


def track(user_id: int, command: str):
    with db() as c:
        c.execute("INSERT INTO usage(user_id,command,used_at) VALUES(?,?,?)",
                  (user_id, command, int(time.time())))


async def allowed(event):
    uid = event.sender_id
    if not uid:
        return False
    touch_user(uid)
    if is_blocked(uid):
        await event.reply("⛔ Aapka bot access disable hai. Owner se contact karein.")
        return False
    return True


async def groq_answer(prompt: str, system: str = "") -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("AI abhi configure nahi hai. Owner ko GROQ_API_KEY set karna hoga.")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": GROQ_MODEL,
        "messages": ([{"role": "system", "content": system}] if system else []) +
                    [{"role": "user", "content": prompt}],
        "temperature": 0.5,
        "max_tokens": 1200,
    }
    timeout = aiohttp.ClientTimeout(total=60)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, headers=headers, json=payload) as resp:
            data = await resp.json(content_type=None)
            if resp.status >= 400:
                detail = data.get("error", {}).get("message", f"HTTP {resp.status}")
                raise RuntimeError(str(detail)[:500])
            return data["choices"][0]["message"]["content"].strip()


@client.on(events.NewMessage(pattern=r"(?i)^/start(?:@\w+)?$"))
async def start_handler(event):
    if not await allowed(event):
        return
    track(event.sender_id, "start")
    await event.reply(
        f"👋 **Welcome to {APP_NAME}!**\n\n"
        "Yahan har user ka profile aur settings alag store hote hain.\n"
        "Available features:\n"
        "🧠 `/ask question` — Jarvis AI\n"
        "📚 `/quiz` — quick science quiz\n"
        "📄 PDF par reply karke `/pdf` — text extract\n"
        "🌙 `/islamic` — Islamic content\n"
        "⚙️ `/profile` — apna profile\n"
        "❓ `/help` — all commands\n\n"
        "🔐 Privacy: ye bot phone number, OTP, 2-step password ya personal Telegram session nahi maangta."
    )


@client.on(events.NewMessage(pattern=r"(?i)^/help(?:@\w+)?$"))
async def help_handler(event):
    if not await allowed(event):
        return
    await event.reply(
        "**Commands**\n"
        "`/ask <question>` — AI assistant\n"
        "`/jarvis <question>` — AI assistant alias\n"
        "`/quiz` — random Biology/Science question\n"
        "`/pdf` — reply to a PDF document\n"
        "`/islamic` — Islamic menu\n"
        "`/dua` — short dua\n"
        "`/quran` — selected ayah meaning\n"
        "`/hadith` — selected hadith reminder\n"
        "`/profile` — your own bot profile\n"
        "`/privacy` — privacy details"
    )


@client.on(events.NewMessage(pattern=r"(?i)^/(?:ask|jarvis)(?:@\w+)?(?:\s+([\s\S]+))?$"))
async def ask_handler(event):
    if not await allowed(event):
        return
    prompt = (event.pattern_match.group(1) or "").strip()
    if not prompt and event.is_reply:
        reply = await event.get_reply_message()
        prompt = (reply.raw_text or "").strip() if reply else ""
    if not prompt:
        return await event.reply("Usage: `/ask apna sawal likho`")
    track(event.sender_id, "ask")
    status = await event.reply("🧠 Jarvis soch raha hai...")
    try:
        answer = await groq_answer(
            prompt,
            "You are a helpful assistant. Reply in the language used by the user. "
            "Be clear, accurate, and concise."
        )
        await status.edit("🧠 **JARVIS**\n\n" + answer[:3900])
    except Exception as exc:
        await status.edit("❌ AI error: " + str(exc)[:700])


QUIZ = [
    ("Cell ka powerhouse kise kaha jata hai?", ["Nucleus", "Mitochondria", "Ribosome", "Golgi body"], 1),
    ("Photosynthesis mein plants kaun si gas absorb karte hain?", ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], 2),
    ("Human blood ka red colour kis wajah se hota hai?", ["Melanin", "Haemoglobin", "Insulin", "Keratin"], 1),
    ("DNA ka full form kya hai?", ["Deoxyribonucleic acid", "Ribonucleic acid", "Amino acid", "Nitric acid"], 0),
]


@client.on(events.NewMessage(pattern=r"(?i)^/quiz(?:@\w+)?$"))
async def quiz_handler(event):
    if not await allowed(event):
        return
    import random
    track(event.sender_id, "quiz")
    q, opts, answer = random.choice(QUIZ)
    text = "📚 **Quick Science Quiz**\n\n" + q + "\n\n" + "\n".join(
        f"{'ABCD'[i]}. {v}" for i, v in enumerate(opts)
    )
    text += f"\n\n✅ Answer: **{'ABCD'[answer]}. {opts[answer]}**"
    await event.reply(text)


@client.on(events.NewMessage(pattern=r"(?i)^/pdf(?:@\w+)?$"))
async def pdf_handler(event):
    if not await allowed(event):
        return
    if not event.is_reply:
        return await event.reply("Kisi PDF document par reply karke `/pdf` bhejo.")
    msg = await event.get_reply_message()
    if not msg or not msg.document:
        return await event.reply("Reply mein PDF document nahi mila.")
    mime = getattr(msg.document, "mime_type", "") or ""
    if mime != "application/pdf":
        return await event.reply("Ye PDF file nahi lagti.")
    if msg.document.size and msg.document.size > 15 * 1024 * 1024:
        return await event.reply("PDF 15 MB se chhoti honi chahiye.")
    status = await event.reply("📄 PDF read ho rahi hai...")
    path = DATA_DIR / f"pdf_{event.sender_id}_{int(time.time())}.pdf"
    try:
        await client.download_media(msg, file=str(path))
        try:
            from pypdf import PdfReader
        except ImportError:
            raise RuntimeError("PDF support ke liye pypdf package install nahi hai.")
        reader = PdfReader(str(path))
        parts = []
        for page in reader.pages[:30]:
            parts.append(page.extract_text() or "")
        content = "\n".join(parts).strip()
        if not content:
            return await status.edit("PDF se selectable text nahi mila. Scanned PDF ke liye OCR setup chahiye.")
        content = content[:12000]
        track(event.sender_id, "pdf")
        if GROQ_API_KEY:
            summary = await groq_answer(
                "Is PDF text ka simple Hinglish summary, important points aur 5 revision questions banao:\n\n" + content,
                "You are a careful study assistant. Do not invent details not present in the supplied text."
            )
            await status.edit("📘 **PDF Notes**\n\n" + summary[:3900])
        else:
            await status.edit("📄 **PDF text extracted**\n\n" + content[:3800])
    except Exception as exc:
        await status.edit("❌ PDF error: " + str(exc)[:600])
    finally:
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass


@client.on(events.NewMessage(pattern=r"(?i)^/islamic(?:@\w+)?$"))
async def islamic_handler(event):
    if not await allowed(event):
        return
    await event.reply(
        "🌙 **Islamic Center**\n"
        "`/dua` — short dua\n"
        "`/quran` — selected Quran meaning\n"
        "`/hadith` — reminder"
    )


@client.on(events.NewMessage(pattern=r"(?i)^/dua(?:@\w+)?$"))
async def dua_handler(event):
    if not await allowed(event):
        return
    await event.reply(
        "🤲 **Dua**\n"
        "رَبِّ زِدْنِي عِلْمًا\n"
        "Rabbi zidni ilma.\n"
        "Meaning: Aye mere Rabb, mere ilm mein izafa farma. (Quran 20:114)"
    )


@client.on(events.NewMessage(pattern=r"(?i)^/quran(?:@\w+)?$"))
async def quran_handler(event):
    if not await allowed(event):
        return
    await event.reply(
        "📖 **Quran — Surah Al-Inshirah 94:5**\n"
        "“Beshak mushkil ke saath aasani hai.”\n"
        "_Mafhoom ka tarjuma; tafseeli mutala ke liye trusted Quran translation dekhein._"
    )


@client.on(events.NewMessage(pattern=r"(?i)^/hadith(?:@\w+)?$"))
async def hadith_handler(event):
    if not await allowed(event):
        return
    await event.reply(
        "📚 **Hadith reminder**\n"
        "“Amaal ka daromadar niyyat par hai.”\n"
        "Reference: Sahih al-Bukhari 1; Sahih Muslim 1907."
    )


@client.on(events.NewMessage(pattern=r"(?i)^/profile(?:@\w+)?$"))
async def profile_handler(event):
    if not await allowed(event):
        return
    with db() as c:
        row = c.execute("SELECT first_seen,last_seen FROM users WHERE user_id=?",
                        (event.sender_id,)).fetchone()
        count = c.execute("SELECT COUNT(*) FROM usage WHERE user_id=?",
                          (event.sender_id,)).fetchone()[0]
    await event.reply(
        f"👤 **Your Profile**\nUser ID: `{event.sender_id}`\n"
        f"First seen: `{time.strftime('%Y-%m-%d %H:%M', time.localtime(row[0]))}`\n"
        f"Commands used: `{count}`\n\n"
        "Aapka profile sirf aapke Telegram ID se linked hai."
    )


@client.on(events.NewMessage(pattern=r"(?i)^/privacy(?:@\w+)?$"))
async def privacy_handler(event):
    if not await allowed(event):
        return
    await event.reply(
        "🔐 **Privacy**\n"
        "• Har user ka record Telegram user ID se separate hai.\n"
        "• Bot phone number, OTP, 2FA password ya personal session nahi leta.\n"
        "• PDF processing ke baad temporary file delete hoti hai.\n"
        "• AI requests external Groq API ko bheji jaati hain jab AI feature use hota hai.\n"
        "• Server owner ko hosting/database access hota hai; ise end-to-end secret storage na samjhein."
    )


@client.on(events.NewMessage(pattern=r"(?i)^/stats(?:@\w+)?$"))
async def stats_handler(event):
    if event.sender_id != OWNER_ID or not OWNER_ID:
        return
    with db() as c:
        total = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active = c.execute("SELECT COUNT(*) FROM users WHERE last_seen > ?",
                           (int(time.time()) - 86400,)).fetchone()[0]
    await event.reply(f"📊 **Owner Stats**\nTotal users: `{total}`\nActive 24h: `{active}`")


@client.on(events.NewMessage(pattern=r"(?i)^/block\s+(\d+)$"))
async def block_handler(event):
    if event.sender_id != OWNER_ID or not OWNER_ID:
        return
    target = int(event.pattern_match.group(1))
    with db() as c:
        c.execute("UPDATE users SET is_blocked=1 WHERE user_id=?", (target,))
    await event.reply(f"⛔ User `{target}` blocked.")


@client.on(events.NewMessage(pattern=r"(?i)^/unblock\s+(\d+)$"))
async def unblock_handler(event):
    if event.sender_id != OWNER_ID or not OWNER_ID:
        return
    target = int(event.pattern_match.group(1))
    with db() as c:
        c.execute("UPDATE users SET is_blocked=0 WHERE user_id=?", (target,))
    await event.reply(f"✅ User `{target}` unblocked.")


async def main():
    init_db()
    await client.start(bot_token=BOT_TOKEN)
    me = await client.get_me()
    log.info("Started @%s", me.username)
    if OWNER_ID:
        try:
            await client.send_message(OWNER_ID, f"✅ {APP_NAME} online: @{me.username}")
        except Exception:
            log.exception("Owner notification failed")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
