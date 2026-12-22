from datetime import date

import telebot
from telebot import types
import sqlite3
from apscheduler.schedulers.background import BackgroundScheduler





from src.estimator import PasswordStrengthEstimator
from src.generator import Generator
from src.identity import BOT_TOKEN

def get_connection():
    conn = sqlite3.connect("identifier.sqlite")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
def populate_advice_database():
    add_advice("Don't overshare on on social media.")
    add_advice("Be savvy with passwords. To get an example, use /password.")
    add_advice("Perform system updates regularly.")
    add_advice("Perform routine scans for malware.")
    add_advice("Use two-factor authentication.")
    add_advice("Stay up-to-date on the latest phishing schemes.")
    add_advice("Always consider yourself a target.")
    add_advice("Backup important work.")
    add_advice("Don't fall prey to scammers.")
    add_advice("Never use factory-Set passwords.")
    add_advice("Don't download files from unknown websites.")
    add_advice("Look for 'HTTPS' in the URL.")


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
    types.BotCommand("results", "Show quiz results"),
    types.BotCommand("check", "Check the password")
]

bot.set_my_commands(commands)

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

        bot.send_message(
            chat_id,
            f"🏁 <b>Quiz completed!</b>\n\n"
            f"Correct answers: {correct_answers}/{total_questions}\n"
            f"Points: {score}/{max_score}\n"
            f"Result: {percentage}%\n\n"
            f"Thank you for participating!",
            parse_mode="HTML"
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

    # The database transaction has now committed.

    bot.answer_callback_query(
        call.id,
        "Correct!" if is_correct else "Incorrect!"
    )

    bot.edit_message_reply_markup(
        chat_id=chat_id,
        message_id=call.message.message_id,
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





def start_quiz(message):
    if message.chat.type != "private":
        bot.reply_to(
            message,
            "Please take the quiz in a private conversation."
        )
        return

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


    bot.send_message(
        chat_id,
        f"🔐 <b>Cybersecurity quiz</b>\n\n"
        f"You have {len(questions)} questions.\n"
        f"Select the correct answer for each question.",
        parse_mode="HTML"
    )

    send_question(session_id)

def add_advice(content):
    with sqlite3.connect("advice.sql") as conn:
        conn.execute(
            "INSERT INTO advice (content) VALUES (?)",
            (content,)
        )



def create_main_keyboard():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=4
    )

    markup.add(
        types.KeyboardButton("Generate password"),
        types.KeyboardButton("Help"),
        types.KeyboardButton("Quiz"),

        types.KeyboardButton("Advice")
    )

    return markup


@bot.message_handler(commands=['start'])
def handle_start(message):
    with sqlite3.connect("advice.sql") as conn:
        conn.execute(
            "INSERT OR IGNORE INTO subscribers (chat_id) VALUES (?)",
            (message.chat.id,)
        )

    welcome_message = f'Hello {message.from_user.first_name}! I am a cybersecurity bot. You may select an action.'
    bot.send_message(message.chat.id, welcome_message, reply_markup=create_main_keyboard())



@bot.message_handler(commands=['help'])
def handle_help(message):
    help_message = f'/start - Start the bot\n /password - Generate a password\n /help - Show help.'
    bot.send_message(message.chat.id, help_message)



@bot.message_handler(commands =['quiz'])
def handle_quiz(message):
    start_quiz(message)



@bot.message_handler(commands=['results'])
def handle_results(message):

    user_id = message.from_user.id

    with get_connection() as conn:

        results = conn.execute(
            """
            SELECT score, max_score,
                   correct_answers, total_questions,
                   completed_at
            FROM quiz_results
            WHERE user_id = ?
            ORDER BY completed_at DESC
            LIMIT 10
            """,
            (user_id,)
        ).fetchall()

    if not results:
        bot.reply_to(
            message,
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
        message.chat.id,
        response,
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


scheduler = BackgroundScheduler(timezone ="Europe/Kyiv")
initialize_subscribers_database()
initialize_advice_database()
initialize_quiz_database()
populate_quiz_database()
scheduler.add_job(send_daily_advice, trigger ="cron", hour = 12, minute = 0, replace_existing=True)
populate_advice_database()
scheduler.start()


bot.infinity_polling()
