import os
from pathlib import Path

BOT_TOKEN    = "8903648951:AAF6msIivcuL6LaxIqNY5CX2Uz6ZUQET7L0"          # ← ضع توكن البوت هنا
ADMIN_IDS    = [
    8778920687,            # ← ضع رقم Telegram ID الخاص بك
]
BOT_USERNAME = "investtt87bot"
WEBAPP_URL = "https://investbot.serveousercontent.com"

DEPOSIT_WALLET = "0x8046904effa6c76c37df2bf92a0637386539ab5b"

DB_PATH = Path(__file__).parent / "data.db"
HOST = "0.0.0.0"
PORT = int(os.getenv("PORT", "8080"))
SYRIA_TZ_OFFSET_HOURS = 3

START_MESSAGE = (
    "🤖 <b>مرحباً بك في INVEST BOT</b>\n\n"
    "💰 منصة استثمار ذكية بأرباح يومية\n"
    "🎁 نظام إحالات مربح\n\n"
    "اضغط الزر أدناه لبدء رحلتك 👇"
)
