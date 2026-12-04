import os
import telebot

from telebot import types

from questions import QUESTIONS
from recommendations import (
    load_data,
    random_recommendations,
    personal_recommendations
)


TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Не задан токен Telegram-бота")

bot = telebot.TeleBot(TOKEN)

sessions = {}

MIN_AGE = 16


# Создание клавиатуры

def make_keyboard(options: list[str]) -> types.ReplyKeyboardMarkup:

    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    for option in options:
        keyboard.add(types.KeyboardButton(option))

    return keyboard


# Запуск бота и проверка возраста

@bot.message_handler(commands=["start"])
def start(message: types.Message) -> None:

    chat_id = message.chat.id

    sessions[chat_id] = {
        "stage": "age",
        "category": "",
        "mode": "",
        "question_index": 0,
        "answers": {},
        "shown": []
    }

    bot.send_message(
        chat_id,
        "Привет! Я помогу тебе подобрать книгу, "
        "фильм или музыку под настроение.\n\n"
        f"Бот предназначен для пользователей от {MIN_AGE} лет.\n"
        f"Тебе уже исполнилось {MIN_AGE} лет?",
        reply_markup=make_keyboard(["Да", "Нет"])
    )


# Обработка ответа на вопрос о возрасте

def handle_age(message: types.Message) -> None:

    chat_id = message.chat.id

    if message.text == "Да":
        choose_category(chat_id)

    elif message.text == "Нет":

        sessions[chat_id]["stage"] = "blocked"

        bot.send_message(
            chat_id,
            f"Бот доступен только пользователям от {MIN_AGE} лет.",
            reply_markup=types.ReplyKeyboardRemove()
        )

    else:
        bot.send_message(
            chat_id,
            "Пожалуйста, выбери «Да» или «Нет»."
        )


# Выбор категории

def choose_category(chat_id: int) -> None:

    sessions[chat_id]["stage"] = "category"

    bot.send_message(
        chat_id,
        "Что ты хочешь подобрать?",
        reply_markup=make_keyboard(
            ["Книги", "Фильмы", "Музыка"]
        )
    )


# Обработка выбранной категории

def handle_category(message: types.Message) -> None:

    chat_id = message.chat.id
    category = message.text

    if category not in QUESTIONS:
        bot.send_message(
            chat_id,
            "Пожалуйста, выбери категорию с помощью кнопок."
        )
        return

    sessions[chat_id]["category"] = category
    sessions[chat_id]["stage"] = "mode"
    sessions[chat_id]["shown"] = []

    bot.send_message(
        chat_id,
        "Как будем подбирать рекомендации?",
        reply_markup=make_keyboard([
            "Случайная рекомендация",
            "Персональная рекомендация"
        ])
    )


# Обработка выбранного режима

def handle_mode(message: types.Message) -> None:

    chat_id = message.chat.id
    mode = message.text

    if mode == "Случайная рекомендация":

        sessions[chat_id]["mode"] = mode
        show_recommendations(chat_id)

    elif mode == "Персональная рекомендация":

        sessions[chat_id]["mode"] = mode
        sessions[chat_id]["stage"] = "survey"
        sessions[chat_id]["question_index"] = 0
        sessions[chat_id]["answers"] = {}

        ask_question(chat_id)

    else:
        bot.send_message(
            chat_id,
            "Пожалуйста, выбери один из двух режимов."
        )


# Отправка очередного вопроса

def ask_question(chat_id: int) -> None:

    session = sessions[chat_id]

    category = session["category"]
    index = session["question_index"]

    question = QUESTIONS[category][index]

    bot.send_message(
        chat_id,
        question["text"],
        reply_markup=make_keyboard(question["options"])
    )


# Обработка ответов на вопросы

def handle_survey(message: types.Message) -> None:

    chat_id = message.chat.id
    session = sessions[chat_id]

    category = session["category"]
    index = session["question_index"]

    question = QUESTIONS[category][index]

    if message.text not in question["options"]:
        bot.send_message(
            chat_id,
            "Пожалуйста, выбери один из предложенных вариантов."
        )
        return

    field = question["field"]

    session["answers"][field] = message.text
    session["question_index"] += 1

    if session["question_index"] < len(QUESTIONS[category]):
        ask_question(chat_id)

    else:
        show_recommendations(chat_id)


# Получение и отправка рекомендаций

def show_recommendations(chat_id: int) -> None:

    session = sessions[chat_id]

    category = session["category"]
    mode = session["mode"]
    preferences = session["answers"]

    try:
        items = load_data(category)

    except (OSError, ValueError) as error:

        print("Ошибка загрузки данных:", error)

        session["stage"] = "result"

        bot.send_message(
            chat_id,
            "Не удалось загрузить базу произведений. "
            "Попробуй позже.",
            reply_markup=make_keyboard(["Начать заново"])
        )

        return

    available_items = []

    for item in items:
        if item not in session["shown"]:
            available_items.append(item)

    if mode == "Случайная рекомендация":
        result = random_recommendations(available_items)

    else:
        result = personal_recommendations(
            available_items,
            preferences
        )

    session["stage"] = "result"

    if not result:

        bot.send_message(
            chat_id,
            "Больше подходящих произведений не найдено. "
            "Попробуй изменить предпочтения.",
            reply_markup=make_keyboard(["Начать заново"])
        )

        return

    text = "Вот мои рекомендации:\n\n"

    for number, item in enumerate(result, start=1):

        text += (
            f"{number}. {item['title']}\n"
            f"Автор / исполнитель: {item['author']}\n"
            f"Жанр: {item['genre']}\n"
            f"Настроение: {item['mood']}\n"
            f"Характеристика: {item['feature']}\n\n"
        )

        session["shown"].append(item)

    bot.send_message(
        chat_id,
        text,
        reply_markup=make_keyboard([
            "Ещё рекомендации",
            "Начать заново"
        ])
    )


# Действия после получения рекомендаций

def handle_result(message: types.Message) -> None:

    chat_id = message.chat.id

    if message.text == "Ещё рекомендации":
        show_recommendations(chat_id)

    else:
        bot.send_message(
            chat_id,
            "Пожалуйста, воспользуйся кнопками."
        )


# Основной обработчик сообщений

@bot.message_handler(content_types=["text"])
def handle_message(message: types.Message) -> None:

    chat_id = message.chat.id

    if chat_id not in sessions:
        start(message)
        return

    stage = sessions[chat_id]["stage"]

    if message.text == "Начать заново":
        start(message)
        return

    if stage == "age":
        handle_age(message)

    elif stage == "blocked":
        bot.send_message(
            chat_id,
            f"Бот доступен только пользователям от {MIN_AGE} лет."
        )

    elif stage == "category":
        handle_category(message)

    elif stage == "mode":
        handle_mode(message)

    elif stage == "survey":
        handle_survey(message)

    elif stage == "result":
        handle_result(message)


# Обработка фотографий, стикеров и других сообщений

@bot.message_handler(content_types=[
    "photo", "video", "audio", "voice",
    "sticker", "document", "animation",
    "contact", "location", "video_note"
])
def handle_other(message: types.Message) -> None:

    bot.send_message(
        message.chat.id,
        "Пожалуйста, используй текстовые сообщения или кнопки."
    )


# Запуск бота
TOKEN = os.environ.get("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("Не задан токен бота")

bot = telebot.TeleBot(TOKEN)


@bot.message_handler(commands=["start"])
def start(message: telebot.types.Message) -> None:
    bot.send_message(
        message.chat.id,
        "Привет! Я помогу выбрать книгу, фильм или музыку."
    )


bot.infinity_polling()

if __name__ == "__main__":
    print("Бот запущен")
    bot.infinity_polling()

$env:BOT_TOKEN = "9220032035:AAFKYdqcMW2umCpACwbb2HNq3Lxz70bkXII"
python bot.py
