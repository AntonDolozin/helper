from datetime import date

import telebot
from telebot import types
import sqlite3
from apscheduler.schedulers.background import BackgroundScheduler





from src.estimator import PasswordStrengthEstimator
from src.generator import Generator
from src.identity import BOT_TOKEN


def send_daily_advice():
    with sqlite3.connect("advice.sql") as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT content FROM advice ORDER BY RANDOM() LIMIT 1"
        )
        result = cursor.fetchone()

        if result is None:
            return

        advice = result[0]

        cursor.execute("SELECT chat_id FROM subscribers")
        subscribers = cursor.fetchall()

    for (chat_id,) in subscribers:
        try:
            bot.send_message(
                chat_id,
                f"🔐 <b>Daily cybersecurity advice</b>\n\n{advice}",
                parse_mode="HTML"
            )
        except telebot.apihelper.ApiTelegramException as error:
            print(f"Delivery failed for {chat_id}: {error}")


bot = telebot.TeleBot(BOT_TOKEN)



commands = [
    types.BotCommand("start", "Start the bot"),
    types.BotCommand("password", "Generate a password"),
    types.BotCommand("help", "Show help"),
    types.BotCommand("quiz", "Start quiz"),
    types.BotCommand("advice", "Get daily advice"),
    types.BotCommand("subscribe", "Subscribe to get daily advice"),
]

bot.set_my_commands(commands)

bot.set_chat_menu_button(
    menu_button=types.MenuButtonCommands()
)



def initialize_advice_database():
    with sqlite3.connect("advice.sql") as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS advice (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL
            )
        """)
        conn.execute("""
                     CREATE TABLE IF NOT EXISTS daily_advice(
    date TEXT PRIMARY KEY,
    advice_id INTEGER NOT NULL
                     )
                     """)


def initialize_subscribers_database():
    with sqlite3.connect("advice.sql") as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS subscribers (
                chat_id INTEGER PRIMARY KEY
            )
        """)

def add_advice(content):
    with sqlite3.connect("advice.sql") as conn:
        conn.execute(
            "INSERT INTO advice (content) VALUES (?)",
            (content,)
        )

def create_main_keyboard():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    markup.add(
        types.KeyboardButton("Generate password"),
        types.KeyboardButton("Help")
    )

    return markup


@bot.message_handler(commands=['start'])
def handle_start(message):


    welcome_message = f'Hello {message.from_user.first_name}! I am a cybersecurity bot. You may select an action.'
    bot.send_message(message.chat.id, welcome_message, reply_markup=create_main_keyboard())



@bot.message_handler(commands=['help'])
def handle_help(message):
    help_message = f'/start - Start the bot\n /password - Generate a password\n /help - Show help.'
    bot.send_message(message.chat.id, help_message)


@bot.message_handler(commands =['quiz'])
def handle_quiz(message):
    pass


@bot.message_handler(commands = ['advice'])
def handle_advice(message):
    with sqlite3.connect("advice.sql") as conn:
        cursor = conn.cursor()
        cursor.execute("""SELECT content FROM advice ORDER BY RANDOM() LIMIT 1 """)
        result = cursor.fetchone()

        if result is None:
            bot.reply_to(message, "No advice is available.")
            return

        bot.send_message(
            message.chat.id,
            f"🔐 <b>Cybersecurity advice</b>\n\n{result[0]}",
            parse_mode="HTML"
        )


@bot.message_handler(commands =['subscribe'])
def handle_subscribe(message):
    with sqlite3.connect("advice.sql") as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO subscribers (message.chat_id) VALUES(?)")
        subscribed = cursor.rowcount >0

        if subscribed:
            bot.reply_to(message, "Subscribed!")
        else:
            bot.reply_to(message, "You are already subscribed.")



@bot.message_handler(commands=['password'])
def handle_password(message):
    if message.chat.type != 'private':
        bot.reply_to(message, 'Please use this command in a private conversation.')
        return

    arguments  = message.text.split()
    if len(arguments) > 2:
        bot.reply_to(
            message,
            "Usage: /password [length]\n"
            "Example: /password 40"
        )
        return

    try:
        length = int(arguments[1]) if len(arguments) == 2 else 20
        if length < Generator.MIN_LENGTH:
            bot.reply_to(message, f"Minimum length is {Generator.MIN_LENGTH}.")
            return
        elif length > Generator.MAX_LENGTH:
            bot.reply_to(message, f'Maximum length is {Generator.MAX_LENGTH}.')
            return
        password = Generator.generate(length=length)
        result = PasswordStrengthEstimator.estimate(password)

        feedback = "\n".join(f"• {item}" for item in result["feedback"])


    except ValueError as error:
        bot.reply_to(message, str(error))
        return

    bot.send_message(
        message.chat.id,
        f"Your generated password:\n"
        f"<code>{password}</code>\n\n"
        f"<b>Password strength:</b> {result['strength']}\n"
        f"<b>Score:</b> {result['score']}/100\n"
        f"<b>Length:</b> {result['length']}\n\n"
        f"<b>Analysis:</b>\n{feedback}",
        parse_mode="HTML"
    )


scheduler = BackgroundScheduler(timezone ="Europe/Kyiv")
initialize_subscribers_database()
initialize_advice_database()
scheduler.add_job(send_daily_advice, trigger ="cron", hour = 8, minute = 0, replace_existing=True)

scheduler.start()


bot.infinity_polling()
