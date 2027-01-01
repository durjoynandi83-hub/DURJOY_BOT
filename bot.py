import re
import time
import threading
import os
from collections import deque
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, CopyTextButton

BOT_TOKEN = "8963438785:AAGf-3e10ih6W_lYt2hWR1jrqYwJNzb05S8"

bot = telebot.TeleBot(BOT_TOKEN)

lock = threading.Lock()
users = {}
logs = deque(maxlen=12)

stats = {
    "messages": 0,
    "numbers": 0,
    "removed": 0,
    "buttons": 0,
    "errors": 0
}

started = time.time()


def log(text):
    with lock:
        logs.appendleft(time.strftime("%H:%M:%S") + " | " + text)


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "স্বাগতম! নম্বর পাঠাও।")
    log(f"START | ID: {message.from_user.id}")


@bot.message_handler(func=lambda message: True)
def process(message):
    user = message.from_user
    uid = user.id
    username = user.username or user.first_name or "Unknown"

    numbers = re.findall(r"\d+", message.text or "")

    with lock:
        stats["messages"] += 1

        if uid not in users:
            users[uid] = {
                "name": username,
                "messages": 0,
                "numbers": 0,
                "removed": 0,
                "last": ""
            }

        users[uid]["name"] = username
        users[uid]["messages"] += 1
        users[uid]["last"] = time.strftime("%H:%M:%S")

    log(f"MESSAGE | {username} | ID: {uid}")

    if not numbers:
        bot.reply_to(message, "কোনো নম্বর পাওয়া যায়নি।")
        return

    for number in numbers:
        original = number

        if number.startswith("95"):
            number = number[2:]

            with lock:
                stats["removed"] += 1
                users[uid]["removed"] += 1

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(
                text="📋 Copy",
                copy_text=CopyTextButton(text=number)
            )
        )

        try:
            bot.send_message(
                message.chat.id,
                number,
                reply_markup=markup
            )

            with lock:
                stats["numbers"] += 1
                stats["buttons"] += 1
                users[uid]["numbers"] += 1

            log(f"SUCCESS | {username} | Number processed")

        except Exception as e:
            with lock:
                stats["errors"] += 1
            log(f"ERROR | {username} | {str(e)[:60]}")


def run_bot():
    try:
        bot.infinity_polling()
    except Exception as e:
        log(f"BOT ERROR | {str(e)[:70]}")


thread = threading.Thread(target=run_bot, daemon=True)
thread.start()


def dashboard():
    while True:
        with lock:
            s = stats.copy()
            u = dict(users)
            recent = list(logs)

        elapsed = int(time.time() - started)
        uptime = f"{elapsed // 3600}h {(elapsed % 3600) // 60}m"

        os.system("clear")

        print("=" * 42)
        print("       TELEGRAM BOT CONTROL CENTER")
        print("=" * 42)
        print(" STATUS       :", "ONLINE" if thread.is_alive() else "OFFLINE")
        print(" UPTIME       :", uptime)
        print("-" * 42)
        print(" TOTAL USERS  :", len(u))
        print(" TOTAL MSG    :", s["messages"])
        print(" TOTAL NUMBERS:", s["numbers"])
        print(" 95 REMOVED   :", s["removed"])
        print(" COPY BUTTONS :", s["buttons"])
        print(" ERRORS       :", s["errors"])
        print("-" * 42)
        print(" USER ACTIVITY")

        for uid, info in list(u.items())[-10:]:
            print(f" @{info['name']} | ID: {uid}")
            print(f"   Msg: {info['messages']} | Numbers: {info['numbers']}")

        print("-" * 42)
        print(" RECENT ACTIVITY")

        for item in recent:
            print(item)

        print("=" * 42)
        print(" Refresh: 2 seconds | CTRL+C to stop")
        time.sleep(2)


try:
    dashboard()
except KeyboardInterrupt:
    bot.stop_polling()
    print("\nDashboard stopped.")
