from datetime import date

import telebot
from telebot import types
import sqlite3
from apscheduler.schedulers.background import BackgroundScheduler

from src.config import  ADMIN_IDS
from src.estimator import PasswordStrengthEstimator
from src.generator import Generator
from src.identity import BOT_TOKEN
from functools import wraps

from src.menu import create_main_menu, create_password_menu, create_quiz_menu, create_subscription_menu, create_main_keyboard
from src.notifications import send_notifications, NOTIFICATIONS


def configure_commands():


    general_commands = [
        types.BotCommand("start", "Start the bot"),
        types.BotCommand("help", "Show available commands"),
        types.BotCommand("password", "Generate a password"),
        types.BotCommand("check", "Check password strength"),
        types.BotCommand("quiz", "Start cybersecurity quiz"),
        types.BotCommand("results", "Show quiz results"),
        types.BotCommand("advice", "Get cybersecurity advice"),
        types.BotCommand("subscribe", "Subscribe to daily advice"),
    ]

    bot.set_my_commands(
        general_commands,
        scope=types.BotCommandScopeDefault()
    )

    admin_commands = general_commands + [
        types.BotCommand("admin", "Open administrator panel"),
    ]

    for admin_id in ADMIN_IDS:
        bot.set_my_commands(
            admin_commands,
            scope=types.BotCommandScopeChat(
                chat_id=admin_id
            )
        )




def is_admin(user_id):
    return user_id in ADMIN_IDS


def admin_only(handler):
    @wraps(handler)
    def wrapper(message, *args, **kwargs):
        if not is_admin(message.from_user.id):
            bot.reply_to(message, "You are not authorized to use this command.")
            return
        return handler(message, *args, **kwargs)
    return wrapper





def create_admin_keyboard():
    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "Add quiz question",
            callback_data="admin:add_question"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "Add advice",
            callback_data="admin:add_advice"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "Cancel",
            callback_data="admin:cancel"
        )
    )

    return markup






def get_connection():
    conn = sqlite3.connect("identifier.sqlite")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
def populate_advice_database():

    with sqlite3.connect("advice.sql") as conn:

        existing = conn.execute(
            "SELECT COUNT(*) FROM advice"
        ).fetchone()[0]

        if existing:
            return

        default_advices = [
            "Don't overshare on social media.",
            "Be savvy with passwords.",
            "Perform system updates regularly.",
            "Perform routine scans for malware.",
            "Use two-factor authentication.",
            "Stay up-to-date on phishing schemes.",
            "Always consider yourself a target.",
            "Backup important work.",
            "Don't fall prey to scammers.",
            "Never use factory-set passwords.",
            "Don't download files from unknown websites.",
            "Look for HTTPS in the URL."
        ]

        conn.executemany(
            "INSERT INTO advice (content) VALUES (?)",
            [(advice,) for advice in default_advices]
        )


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



configure_commands()

bot.set_chat_menu_button(
    menu_button=types.MenuButtonCommands()
)




def initialize_quiz_database():
    with sqlite3.connect("identifier.sqlite") as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                points INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS options (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question_id INTEGER NOT NULL,
                option_text TEXT NOT NULL,
                is_correct INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(question_id) REFERENCES questions(id)
            );

            CREATE TABLE IF NOT EXISTS quiz_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                score INTEGER NOT NULL DEFAULT 0,
                current_position INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'active',
                started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS session_questions (
                session_id INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                position INTEGER NOT NULL,
                PRIMARY KEY(session_id, question_id),
                FOREIGN KEY(session_id) REFERENCES quiz_sessions(id),
                FOREIGN KEY(question_id) REFERENCES questions(id)
            );

            CREATE TABLE IF NOT EXISTS quiz_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                option_id INTEGER NOT NULL,
                is_correct INTEGER NOT NULL,
                points_awarded INTEGER NOT NULL DEFAULT 0,
                UNIQUE(session_id, question_id),
                FOREIGN KEY(session_id) REFERENCES quiz_sessions(id),
                FOREIGN KEY(question_id) REFERENCES questions(id),
                FOREIGN KEY(option_id) REFERENCES options(id)
            );

            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL UNIQUE,
                user_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                max_score INTEGER NOT NULL,
                correct_answers INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)


def add_question(question, answers, correct_index, points=1):
    if not answers or not 0 <= correct_index < len(answers):
        raise ValueError("Invalid answer configuration.")
    if points <1:
        raise ValueError("Invalid points configuration.")
    with get_connection() as conn:
        cursor = conn.execute("INSERT INTO questions (question, points) VALUES (?, ?)", (question, points))
        question_id = cursor.lastrowid
        for index, answer in enumerate(answers):
            conn.execute("""INSERT INTO options (question_id, option_text, is_correct) VALUES (?, ?, ?)""", (question_id, answer, int(index ==correct_index)))
def populate_quiz_database():
    with get_connection() as conn:
        existing = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        if existing:
            return
        add_question(
            "Which of the following is the strongest password?",
            [
                "password123",
                "qwerty12345",
                "A randomly generated 20-character password",
                "Your birthday followed by your name"
            ],
            correct_index=2,
            points=2
        )

        add_question(
            "What does HTTPS primarily provide?",
            [
                "Protection against all malware",
                "Encrypted communication between client and server",
                "Complete anonymity",
                "Automatic virus removal"
            ],
            correct_index=1, points=1
        )

        add_question(
            "What should you do when receiving a suspicious email attachment?",
            [
                "Open it immediately",
                "Forward it to everyone",
                "Verify its legitimacy before opening",
                "Disable your antivirus"
            ],
            correct_index=2,
            points=2
        )

        add_question(
            "Which authentication method adds an additional security layer?",
            [
                "Using the same password everywhere",
                "Multi-factor authentication",
                "Disabling account recovery",
                "Sharing passwords with colleagues"
            ],
            correct_index=1, points=1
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



def finish_quiz(session_id):
    with get_connection() as conn:
        session = conn.execute("""
                               SELECT user_id, chat_id, score
FROM quiz_sessions
WHERE id = ?
  AND status = 'active'
                               """,
                               (session_id,)).fetchone()
        if session is None:
            return

        user_id, chat_id, score = session

        statistics = conn.execute("""SELECT COUNT(*), SUM(CASE WHEN is_correct=1 THEN 1 ELSE 0 END) FROM quiz_answers WHERE session_id =?""", (session_id,)).fetchone()
        correct_answers = statistics[1] or 0
        total_questions = conn.execute("""SELECT COUNT(*) FROM session_questions WHERE session_id = ?""", (session_id,)).fetchone()[0]

        max_score = conn.execute(
            """
            SELECT SUM(q.points)
            FROM session_questions sq
            JOIN questions q ON q.id = sq.question_id
            WHERE sq.session_id = ?
            """,
            (session_id,)
        ).fetchone()[0] or 0
        conn.execute("""INSERT INTO quiz_results (session_id, user_id, score, max_score, correct_answers, total_questions) VALUES(?, ?, ?, ?, ?, ?)""", (session_id, user_id, score, max_score, correct_answers, total_questions))

        conn.execute(
            """
            UPDATE quiz_sessions
            SET status = 'completed'
            WHERE id = ?
            """,
            (session_id,)
        )

        percentage = (
            round(score / max_score * 100)
            if max_score else 0
        )
        if percentage >= 80:
            image = NOTIFICATIONS['quiz_success']
            title = "Excellent performance!"
        elif percentage >= 50:
            image = NOTIFICATIONS['quiz_average']
            title = "Good effort!"
        else:
            image = NOTIFICATIONS['quiz_failure']
            title = "More practice needed!"

    send_notifications(
        bot,
        chat_id,
        image,
        f"🏁 <b>Quiz completed!</b>\n\n"
        f"{title}\n\n"
        f"Correct answers: {correct_answers}/{total_questions}\n"
        f"Points: {score}/{max_score}\n"
        f"Result: {percentage}%\n\n"
        f"Thank you for participating!"
    )




def send_question(session_id):

    with get_connection() as conn:

        session = conn.execute(
            """
            SELECT user_id, chat_id, current_position
            FROM quiz_sessions
            WHERE id = ? AND status = 'active'
            """,
            (session_id,)
        ).fetchone()

        if session is None:
            return

        user_id, chat_id, position = session

        question = conn.execute(
            """
            SELECT q.id, q.question, q.points
            FROM session_questions sq
            JOIN questions q ON q.id = sq.question_id
            WHERE sq.session_id = ? AND sq.position = ?
            """,
            (session_id, position)
        ).fetchone()

        total = conn.execute(
            """
            SELECT COUNT(*)
            FROM session_questions
            WHERE session_id = ?
            """,
            (session_id,)
        ).fetchone()[0]

        if question is None:
            finish_quiz(session_id)
            return

        question_id, question_text, points = question

        options = conn.execute(
            """
            SELECT id, option_text
            FROM options
            WHERE question_id = ?
            ORDER BY id
            """,
            (question_id,)
        ).fetchall()

    markup = types.InlineKeyboardMarkup(row_width=1)

    for option_id, option_text in options:

        markup.add(
            types.InlineKeyboardButton(
                text=option_text,
                callback_data=f"qa:{session_id}:{option_id}"
            )
        )

    bot.send_message(
        chat_id,
        f"<b>Question {position + 1}/{total}</b>\n\n"
        f"{question_text}\n\n"
        f"<i>Points available: {points}</i>",
        reply_markup=markup,
        parse_mode="HTML"
    )





@bot.callback_query_handler(func=lambda call: call.data.startswith("qa:"))
def handle_quiz_answer(call):
    if not isinstance(call, types.CallbackQuery):
        print(f"Unexpected callback argument: {type(call)}")
        return

    if call.message is None:
        bot.answer_callback_query(
            call.id,
            "The original message is unavailable."
        )
        return

    message_id = call.message.message_id
    chat_id = call.message.chat.id
    try:
        _, session_id, option_id = call.data.split(":")
        session_id = int(session_id)
        option_id = int(option_id)
    except (ValueError, TypeError):
        bot.answer_callback_query(call.id, "Invalid answer.")
        return

    try:
        with get_connection() as conn:

            session = conn.execute(
                """
                SELECT user_id, chat_id, current_position
                FROM quiz_sessions
                WHERE id = ? AND status = 'active'
                """,
                (session_id,)
            ).fetchone()

            if session is None:
                bot.answer_callback_query(
                    call.id, "This quiz is no longer active."
                )
                return

            user_id, chat_id, position = session

            if call.from_user.id != user_id:
                bot.answer_callback_query(
                    call.id, "This quiz belongs to another user."
                )
                return

            question = conn.execute(
                """
                SELECT q.id, q.points
                FROM session_questions sq
                JOIN questions q ON q.id = sq.question_id
                WHERE sq.session_id = ? AND sq.position = ?
                """,
                (session_id, position)
            ).fetchone()

            if question is None:
                bot.answer_callback_query(call.id, "Question not found.")
                return

            question_id, points = question

            option = conn.execute(
                """
                SELECT is_correct
                FROM options
                WHERE id = ? AND question_id = ?
                """,
                (option_id, question_id)
            ).fetchone()

            if option is None:
                bot.answer_callback_query(call.id, "Invalid option.")
                return

            is_correct = bool(option[0])
            awarded = points if is_correct else 0

            conn.execute(
                """
                INSERT INTO quiz_answers
                (session_id, question_id, option_id,
                 is_correct, points_awarded)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    question_id,
                    option_id,
                    int(is_correct),
                    awarded
                )
            )

            conn.execute(
                """
                UPDATE quiz_sessions
                SET score = score + ?,
                    current_position = current_position + 1
                WHERE id = ? AND status = 'active'
                """,
                (awarded, session_id)
            )

    except sqlite3.IntegrityError:
        bot.answer_callback_query(
            call.id, "You have already answered this question."
        )
        return

    bot.answer_callback_query(
        call.id,
        "Correct!" if is_correct else "Incorrect!"
    )

    bot.edit_message_reply_markup(
        chat_id=chat_id,
        message_id=message_id,
        reply_markup=None
    )

    if is_correct:
        bot.send_message(
            chat_id,
            f"✅ Correct! +{awarded} points."
        )
    else:
        bot.send_message(
            chat_id,
            "❌ Incorrect. +0 points."
        )

    # Retrieve the next question using the committed position.
    send_question(session_id)





def start_quiz(message, user_id =None):
    if message.chat.type != "private":
        bot.reply_to(
            message,
            "Please take the quiz in a private conversation."
        )
        return

    if user_id is None:
        user_id = message.from_user.id
    chat_id = message.chat.id

    with get_connection() as conn:
        questions = conn.execute(
            "SELECT id FROM questions ORDER BY RANDOM()"
        ).fetchall()

        if not questions:
            bot.reply_to(message, "No quiz questions available.")
            return

        cursor = conn.execute(
            """
            INSERT INTO quiz_sessions (user_id, chat_id)
            VALUES (?, ?)
            """,
            (user_id, chat_id)
        )

        session_id = cursor.lastrowid

        conn.executemany(
            """
            INSERT INTO session_questions
            (session_id, question_id, position)
            VALUES (?, ?, ?)
            """,
            [
                (session_id, question[0], position)
                for position, question in enumerate(questions)
            ]
        )

    send_notifications(
        bot,
        chat_id,
    NOTIFICATIONS['quiz_start'],
        f"🧠 <b>Cybersecurity quiz</b>\n\n"
        f"You have {len(questions)} questions.\n"
        f"Select the correct answer for each question."
    )


    send_question(session_id)

def add_advice(content):
    with sqlite3.connect("advice.sql") as conn:
        conn.execute(
            "INSERT INTO advice (content) VALUES (?)",
            (content,)
        )





@bot.message_handler(commands=['start'])
def handle_start(message):
    with sqlite3.connect("advice.sql") as conn:
        conn.execute(
            "INSERT OR IGNORE INTO subscribers (chat_id) VALUES (?)",
            (message.chat.id,)
        )

    welcome_message = f'Hello {message.from_user.first_name}! I am a cybersecurity bot. You may select an action.'
    send_notifications(bot, message.chat.id, NOTIFICATIONS['welcome'], "Welcome!")
    bot.send_message(message.chat.id, welcome_message, reply_markup=create_main_keyboard())



@bot.message_handler(commands=['unsubscribe'])
def handle_unsubscribe(message):
    if message.chat.type != 'private':
        bot.reply_to(message, "Please use this command in a private conversation.")
        return

    with sqlite3.connect("advice.sql") as conn:
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM subscribers WHERE chat_id = ?",
            (message.chat.id,)
        )

        unsubscribed = cursor.rowcount > 0

    if unsubscribed:
        bot.reply_to(message, "You have unsubscribed from daily advice.")
    else:
        bot.reply_to(message, "You are not currently subscribed.")


@bot.message_handler(commands=['help'])
def handle_help(message):
    help_message = f'/start - Start the bot\n /password - Generate a password\n /help - Show help.'
    bot.send_message(message.chat.id, help_message)



@bot.message_handler(commands =['quiz'])
def handle_quiz(message):
    start_quiz(message)



@bot.message_handler(commands=['results'])
def handle_results(message):
    show_quiz_results(
        message.chat.id,
        message.from_user.id)


@bot.callback_query_handler(
    func=lambda call: call.data == "quiz:results"
)
def handle_quiz_results_callback(call):

    bot.answer_callback_query(call.id)

    show_quiz_results(
        call.message.chat.id,
        call.from_user.id
    )


@bot.callback_query_handler(
    func=lambda call: call.data == "subscription:add"
)
def handle_subscription_add(call):

    chat_id = call.message.chat.id

    with sqlite3.connect("advice.sql") as conn:

        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO subscribers (chat_id)
            VALUES (?)
            """,
            (chat_id,)
        )

        subscribed = cursor.rowcount > 0

    bot.answer_callback_query(
        call.id,
        "Subscription activated!"
        if subscribed
        else "Already subscribed."
    )

    if subscribed:
        send_notifications(
            bot,
            chat_id,
        NOTIFICATIONS['subscribe'],
            "<b>Subscription activated!</b>\n\n"
            "You will now receive daily cybersecurity advice."
        )
    else:
        send_notifications(
            bot,
            chat_id,
            "thumbs_up.jpg",
            "<b>Already subscribed!</b>\n\n"
            "You are already receiving daily cybersecurity advice."
        )


@bot.callback_query_handler(
    func=lambda call: call.data == "subscription:remove"
)
def handle_subscription_remove(call):

    chat_id = call.message.chat.id

    with sqlite3.connect("advice.sql") as conn:

        cursor = conn.execute(
            "DELETE FROM subscribers WHERE chat_id = ?",
            (chat_id,)
        )

        unsubscribed = cursor.rowcount > 0

    bot.answer_callback_query(
        call.id,
        "Unsubscribed!"
        if unsubscribed
        else "You were not subscribed."
    )

    if unsubscribed:
        send_notifications(
            bot,
            chat_id,
            NOTIFICATIONS['unsubscribe'],
            "<b>Subscription cancelled.</b>\n\n"
            "You will no longer receive daily advice."
        )
    else:
        bot.send_message(
            chat_id,
            "You do not currently have an active subscription."
        )


@bot.message_handler(
    func=lambda message: message.text in [
        "🔐 Passwords",
        "🧠 Quiz",
        "🔔 Subscription",
        "ℹ️ Information"
    ]
)
def handle_main_keyboard(message):

    menus = {
        "🔐 Passwords": (
            "🔐 <b>Password management</b>\n\n"
            "Select an operation:",
            create_password_menu
        ),

        "🧠 Quiz": (
            "🧠 <b>Cybersecurity quiz</b>\n\n"
            "Select an operation:",
            create_quiz_menu
        ),

        "🔔 Subscription": (
            "🔔 <b>Subscription management</b>\n\n"
            "Select an operation:",
            create_subscription_menu
        ),

        "ℹ️ Information": (
            "ℹ️ <b>Information</b>\n\n"
            "This bot provides cybersecurity tools, "
            "quizzes, and daily advice.",
            None
        )
    }

    text, menu_function = menus[message.text]

    if menu_function is None:
        markup = types.InlineKeyboardMarkup()

        markup.add(
            types.InlineKeyboardButton(
                "⬅️ Back",
                callback_data="menu:main"
            )
        )
    else:
        markup = menu_function()

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=markup,
        parse_mode="HTML"
    )

@bot.message_handler(func=lambda message: message.text == "Quiz")
def handle_quiz_button(message):
    start_quiz(message)


@bot.message_handler(func = lambda message: message.text == "Generate password")
def handle_password_button(message):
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


    except ValueError as error:
        bot.reply_to(message, str(error))
        return

    bot.send_message(
        message.chat.id,
        f"Your generated password:\n\n"
        f"<code>{password}</code>\n",
        parse_mode="HTML"
    )


@bot.message_handler(commands=['check'])
def handle_check(message):
    arguments = message.text.split()
    if len(arguments) != 2 :
        bot.reply_to(
            message,
            "Usage: /check [pass]\n"
            "Example: /check hello_world"
        )
        return
    password = arguments[1]
    result = PasswordStrengthEstimator.estimate(password)

    feedback = "\n".join(f"• {item}" for item in result["feedback"])
    bot.send_message(
        message.chat.id,
        f"<code>{password}</code>\n\n"
        f"<b>Password strength:</b> {result['strength']}\n"
        f"<b>Score:</b> {result['score']}/100\n"
        f"<b>Length:</b> {result['length']}\n\n"
        f"<b>Analysis:</b>\n{feedback}",
        parse_mode="HTML"
    )


@bot.message_handler(func=lambda message: message.text == "Advice")
def handle_advice_button(message):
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
        id = message.chat.id
        cursor.execute("INSERT OR IGNORE INTO subscribers (chat_id) VALUES(?)", (message.chat.id,))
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


    except ValueError as error:
        bot.reply_to(message, str(error))
        return

    bot.send_message(
        message.chat.id,
        f"Your generated password:\n\n"
        f"<code>{password}</code>\n",
        parse_mode="HTML"
    )


@bot.message_handler(commands = ['admin'])
def handle_admin(message):
    if message.chat.type != "private":
        bot.reply_to(
            message,
            "Administrative operations are only available in private chats."
        )
        return
    if not is_admin(message.from_user.id):
        bot.reply_to(message, "Access denied")
        return

    bot.send_message(message.chat.id,
        "<b>Administrator panel</b>\n\n"
        "Select an operation:",
        reply_markup=create_admin_keyboard(),
        parse_mode="HTML")



@bot.callback_query_handler(
    func=lambda call: call.data == "admin:cancel"
)
def admin_cancel_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "Access denied."
        )
        return

    bot.answer_callback_query(
        call.id,
        "Administrator menu cancelled."
    )

    bot.send_message(
        call.message.chat.id,
        "Administrative operation cancelled."
    )

@bot.callback_query_handler(
    func=lambda call: call.data == "admin:add_advice"
)
def admin_add_advice(call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "Access denied.")
        return

    bot.answer_callback_query(call.id)

    msg = bot.send_message(
        call.message.chat.id,
        "Enter the cybersecurity advice you want to add:"
    )

    bot.register_next_step_handler(msg, admin_receive_advice)

def admin_receive_advice(message):

    if not is_admin(message.from_user.id):
        return
    if message.text.strip() == "/cancel":
        admin_cancel(message)
        return

    if message.chat.type != "private":
        return

    content = message.text.strip()

    if not content or len(content) > 2000:
        msg = bot.reply_to(
            message,
            "Advice must contain between 1 and 2000 characters."
        )

        bot.register_next_step_handler(msg, admin_receive_advice)
        return

    try:
        add_advice(content)

    except sqlite3.Error as error:
        print(f"Database error: {error}")

        bot.reply_to(
            message,
            "Failed to save the advice."
        )
        return

    bot.reply_to(
        message,
        "✅ Advice successfully added to the database!"
    )


@bot.callback_query_handler(
    func=lambda call: call.data == "admin:cancel"
)
def admin_cancel_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "Access denied.")
        return

    bot.clear_step_handler_by_chat_id(
        call.message.chat.id
    )

    bot.answer_callback_query(
        call.id,
        "Operation cancelled."
    )

    bot.send_message(
        call.message.chat.id,
        "Administrative operation cancelled."
    )
@bot.message_handler(commands=['cancel'])
def admin_cancel(message):

    if not is_admin(message.from_user.id):
        return

    bot.send_message(
        message.chat.id,
        "Administrative operation cancelled."
    )


@bot.callback_query_handler(
    func=lambda call: call.data == "admin:add_question"
)
def admin_add_question(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "Access denied."
        )
        return

    if call.message.chat.type != "private":
        bot.answer_callback_query(
            call.id,
            "Use the administrator menu in a private chat."
        )
        return

    bot.answer_callback_query(call.id)

    msg = bot.send_message(
        call.message.chat.id,
        "Enter the quiz question:"
    )

    bot.register_next_step_handler(
        msg,
        admin_receive_question
    )


def admin_receive_question(message):

    if not is_admin(message.from_user.id):
        return

    if message.chat.type != "private":
        return

    question = message.text.strip()

    if not question or len(question) > 1000:
        msg = bot.reply_to(
            message,
            "Invalid question. Enter a question of 1–1000 characters."
        )
        bot.register_next_step_handler(msg, admin_receive_question)
        return

    msg = bot.send_message(
        message.chat.id,
        "Enter the answer options, one per line (2–10 options):"
    )

    bot.register_next_step_handler(
        msg,
        admin_receive_answers,
        question
    )


def admin_receive_answers(message, question):

    if not is_admin(message.from_user.id):
        return

    answers = [
        answer.strip()
        for answer in message.text.splitlines()
        if answer.strip()
    ]

    if len(answers) < 2 or len(answers) > 10:
        msg = bot.reply_to(
            message,
            "You must provide between 2 and 10 answers."
        )

        bot.register_next_step_handler(
            msg,
            admin_receive_answers,
            question
        )
        return

    if len(set(answers)) != len(answers):
        msg = bot.reply_to(
            message,
            "Duplicate answers are not allowed. Try again."
        )

        bot.register_next_step_handler(
            msg,
            admin_receive_answers,
            question
        )
        return

    msg = bot.send_message(
        message.chat.id,
        f"Enter the correct answer number (1–{len(answers)}):"
    )

    bot.register_next_step_handler(
        msg,
        admin_receive_correct_index,
        question,
        answers
    )

def admin_receive_correct_index(message, question, answers):

    if not is_admin(message.from_user.id):
        return

    try:
        correct_index = int(message.text.strip()) - 1

        if not 0 <= correct_index < len(answers):
            raise ValueError

    except ValueError:
        msg = bot.reply_to(
            message,
            "Invalid answer number. Try again."
        )

        bot.register_next_step_handler(
            msg,
            admin_receive_correct_index,
            question,
            answers
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "Enter the number of points (1–100):"
    )

    bot.register_next_step_handler(
        msg,
        admin_receive_points,
        question,
        answers,
        correct_index
    )

def admin_receive_points(
    message,
    question,
    answers,
    correct_index
):

    if not is_admin(message.from_user.id):
        return

    try:
        points = int(message.text.strip())

        if not 1 <= points <= 100:
            raise ValueError

        add_question(
            question=question,
            answers=answers,
            correct_index=correct_index,
            points=points
        )

    except ValueError:
        msg = bot.reply_to(
            message,
            "Invalid point value. Enter an integer between 1 and 100."
        )

        bot.register_next_step_handler(
            msg,
            admin_receive_points,
            question,
            answers,
            correct_index
        )
        return

    except sqlite3.Error as error:
        print(f"Database error: {error}")
        bot.reply_to(
            message,
            "Failed to save the question."
        )
        return

    bot.send_message(
        message.chat.id,
        "✅ Question successfully added!"
    )



@bot.callback_query_handler(
    func=lambda call: call.data.startswith("menu:")
)
def handle_menu_navigation(call):

    if call.data in ("menu:main", "menu:"):
        text = (
            "🔐 <b>Cybersecurity assistant</b>\n\n"
            "Select a category:"
        )
        markup = create_main_menu()

    elif call.data == "menu:passwords":
        text = (
            "<b>🔐 Password management</b>\n\n"
            "Select an operation:"
        )
        markup = create_password_menu()

    elif call.data == "menu:quiz":
        text = (
            "<b>🧠 Cybersecurity quiz</b>\n\n"
            "Select an operation:"
        )
        markup = create_quiz_menu()

    elif call.data == "menu:subscription":
        text = (
            "<b>🔔 Subscription management</b>\n\n"
            "Select an operation:"
        )
        markup = create_subscription_menu()

    elif call.data == "menu:information":
        text = (
            "<b>ℹ️ Information</b>\n\n"
            "This bot provides cybersecurity tools, "
            "quizzes, and security advice.\n\n"
            "Use the menu to access its functionality."
        )

        markup = types.InlineKeyboardMarkup()

        markup.add(
            types.InlineKeyboardButton(
                "⬅️ Back",
                callback_data="menu:main"
            )
        )

    else:
        bot.answer_callback_query(
            call.id,
            "Unknown menu."
        )
        return

    bot.answer_callback_query(call.id)

    bot.edit_message_text(
        text,
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=markup,
        parse_mode="HTML"
    )


@bot.callback_query_handler(func=lambda call: call.data == "password:generate")
def handle_generate_password_callback(call):
    if call.message.chat.type != "private":
        bot.answer_callback_query(
            call.id,
            "Please use this feature in a private conversation."
        )
        return

    password = Generator.generate(length=20)

    bot.answer_callback_query(
        call.id,
        "Password generated!"
    )

    bot.send_message(
        call.message.chat.id,
        f"Your generated password:\n\n"
        f"<code>{password}</code>",
        parse_mode="HTML"
    )


@bot.callback_query_handler(
    func=lambda call: call.data == "password:check"
)
def handle_check_password_callback(call):

    bot.answer_callback_query(call.id)

    msg = bot.send_message(
        call.message.chat.id,
        "Enter the password you want to evaluate:"
    )

    bot.register_next_step_handler(
        msg,
        process_password_check
    )


@bot.callback_query_handler(
    func=lambda call: call.data == "quiz:start"
)
def handle_quiz_start_callback(call):

    bot.answer_callback_query(call.id)

    start_quiz(
        call.message,
        user_id=call.from_user.id
    )




def process_password_check(message):

    password = message.text.strip()

    if not password:
        bot.reply_to(
            message,
            "Please provide a non-empty password."
        )
        return

    result = PasswordStrengthEstimator.estimate(password)

    feedback = "\n".join(
        f"• {item}"
        for item in result["feedback"]
    )

    import html

    bot.send_message(
        message.chat.id,
        f"<code>{html.escape(password)}</code>\n\n"
        f"<b>Password strength:</b> {result['strength']}\n"
        f"<b>Score:</b> {result['score']}/100\n"
        f"<b>Length:</b> {result['length']}\n\n"
        f"<b>Analysis:</b>\n{feedback}",
        parse_mode="HTML"
    )


def show_quiz_results(chat_id, user_id):

    with get_connection() as conn:

        results = conn.execute(
            """
            SELECT score, max_score,
                   correct_answers, total_questions,
                   completed_at
            FROM quiz_results
            WHERE user_id = ?
            ORDER BY completed_at ASC
            LIMIT 10
            """,
            (user_id,)
        ).fetchall()

    if not results:
        bot.send_message(
            chat_id,
            "You haven't completed any quizzes yet."
        )
        return

    response = "<b>Your quiz history</b>\n\n"

    for index, result in enumerate(results, start=1):

        score, maximum, correct, total, completed = result

        response += (
            f"<b>Attempt {index}</b>\n"
            f"Score: {score}/{maximum}\n"
            f"Correct answers: {correct}/{total}\n"
            f"Date: {completed}\n\n"
        )

    bot.send_message(
        chat_id,
        response,
        parse_mode="HTML"
    )





@bot.message_handler(commands=['menu'])
def handle_menu(message):
    bot.send_message(
        message.chat.id,
        "<b>Cybersecurity assistant</b>\n\n"
        "Select a category:",
        reply_markup=create_main_menu(),
        parse_mode="HTML"
    )






scheduler = BackgroundScheduler(timezone ="Europe/Kyiv")
initialize_subscribers_database()
initialize_advice_database()
initialize_quiz_database()
populate_quiz_database()
scheduler.add_job(send_daily_advice, trigger ="cron", hour = 12, minute = 0, replace_existing=True)
populate_advice_database()
scheduler.start()


bot.infinity_polling()
