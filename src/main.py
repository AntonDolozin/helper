
import telebot

from src.generator import Generator
from src.identity import BOT_TOKEN


bot = telebot.TeleBot(BOT_TOKEN)


@bot.message_handler(commands=['start'])
def handle_start(message):
    welcome_message = f'Hello {message.from_user.first_name}! I am a cybersecurity bot. Send \help to know more about me.'
    bot.send_message(message.chat.id, welcome_message)


@bot.message_handler(commands=['help'])
def handle_help(message):
    help_message = f'\password with a digit - create a random password of that length.'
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
            "Example: /password 32"
        )
        return

    try:
        length = int(arguments[1]) if len(arguments) == 2 else 20
        password = Generator.generate(length=length)

    except ValueError as error:
        bot.reply_to(message, str(error))
        return

    bot.send_message(
        message.chat.id,
        f"Your generated password:\n"
        f"<code>{password}</code>",
        parse_mode="HTML"
    )



bot.polling()
