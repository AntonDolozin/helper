from pathlib import Path

IMAGE_DIR = Path(__file__).resolve().parent.parent / "images"

NOTIFICATIONS = {
    "welcome": "welcome.jpg",
    "quiz_start": "quiz.jpg",
    "quiz_success": "success.png",
    "quiz_failure": "failure.png",
    "subscription": "thumbs_up.jpg",
    "unsubscribe": "bye.jpg",
    "quiz_average": "average.jpg"
}
def send_notifications(bot, chat_id, image_name, caption, reply_markup=None):

    image_path = IMAGE_DIR / image_name

    with image_path.open("rb") as photo:
        return bot.send_photo(chat_id, photo, reply_markup=reply_markup)