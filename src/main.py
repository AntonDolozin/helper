
import telebot
from telebot import types

from src.estimator import PasswordStrengthEstimator
from src.generator import Generator
from src.identity import BOT_TOKEN


bot = telebot.TeleBot(BOT_TOKEN)

commands = [
    types.BotCommand("start", "Start the bot"),
    types.BotCommand("password", "Generate a password"),
    types.BotCommand("help", "Show help"),
]

bot.set_my_commands(commands)

bot.set_chat_menu_button(
    menu_button=types.MenuButtonCommands()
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
    welcome_message = f'Hello {message.from_user.first_name}! I am a cybersecurity bot. You may select an action'
    bot.send_message(message.chat.id, welcome_message, reply_markup=create_main_keyboard())



@bot.message_handler(commands=['help'])
def handle_help(message):
    help_message = f'/start - Start the bot\n /password - Generate a password\n /help - Show help.'
    bot.send_message(message.chat.id, help_message)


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



bot.polling()
