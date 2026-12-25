from telebot import types


def create_main_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(
            "🔐 Passwords",
            callback_data="menu:passwords"
        ),
        types.InlineKeyboardButton(
            "🧠 Quiz",
            callback_data="menu:quiz"
        )
    )

    markup.add(types.InlineKeyboardButton("🔔 Subscription",
            callback_data="menu:subscription"), types.InlineKeyboardButton("ℹ️Information", callback_data="menu:information"))

    return markup


def create_password_menu():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Generate password", callback_data="password:generate"))
    markup.add(types.InlineKeyboardButton("Check password", callback_data="password:check"))
    markup.add(types.InlineKeyboardButton( "⬅️ Back", callback_data="menu:main"))
    return markup


def create_quiz_menu():
    markup = types.InlineKeyboardMarkup()

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "🟢 Casual quiz",
            callback_data="quiz:start:casual"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "🔴 Professional quiz",
            callback_data="quiz:start:professional"
        )
    )
    markup.add(
        types.InlineKeyboardButton(
            "📊 Quiz results",
            callback_data="quiz:results"
        )
    )


    markup.add(
        types.InlineKeyboardButton(
            "⬅️ Back",
            callback_data="menu:main"
        )
    )
    return markup

def create_subscription_menu():

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "Subscribe",
            callback_data="subscription:add"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "Unsubscribe",
            callback_data="subscription:remove"
        )
    )

    markup.add(
        types.InlineKeyboardButton(
            "⬅️ Back",
            callback_data="menu:main"
        )
    )

    return markup


def create_main_keyboard():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    markup.add(
        types.KeyboardButton("🔐 Passwords"),
        types.KeyboardButton("🧠 Quiz"),
        types.KeyboardButton("🔔 Subscription"),
        types.KeyboardButton("ℹ️ Information")
    )

    return markup