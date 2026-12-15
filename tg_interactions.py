import os
import telebot
from telebot import types
from questions import questions
from make_recommendations import (reading_data, random_recommendation, individual_recommendation)
from feedback import save_feedback, count_negative_feedback


token = os.getenv("BOT_TOKEN")
if not token:
    raise ValueError("Не задан токен")
bot = telebot.TeleBot(token, threaded=False)

admin_id = os.getenv("ADMIN_ID")
if not admin_id:
    raise ValueError("Не задан ID администратора")

admin_id = int(admin_id)


def make_keyboard(options: list[str]) -> types.ReplyKeyboardMarkup:
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for option in options:
        button = types.KeyboardButton(option)
        keyboard.add(button)
    return keyboard


sessions = {}
result_options = ["Ещё рекомендации", "Оценить рекомендации", "Начать заново"]


@bot.message_handler(commands=["start"])
def start(message: types.Message) -> None:
    chat_id = message.chat.id
    if chat_id in sessions:
        if sessions[chat_id]["stage"] == "blocked":
            bot.send_message( chat_id,
                "Бот доступен только пользователям старше 16 лет ⛔️.")
            return
    sessions[chat_id] = {"stage": "age", "category": "", "mode": "", "question_index": 0, "answers": {}, "shown": [], "last_result": [],
"ratings": [], "rating_index": 0, "feedback_completed": False}
    bot.send_message(chat_id, 
        "Привет! 🤗 Я помогу вам подобрать книгу, фильм или музыку под настроение ✨.\n\n"
        "Бот предназначен для пользователей старше 16 лет.\nВам уже исполнилось 16 лет?",
        reply_markup=make_keyboard(["Да", "Нет"]))


def age(message: types.Message) -> Nonе:
    chat_id = message.chat.id
    if message.text == "Да":
        choose_category(chat_id)
    elif message.text == "Нет":
        sessions[chat_id]["stage"] = "blocked"
        bot.send_message(chat_id,
            "Бот доступен только пользователям старше 16 лет ⛔️.",
            reply_markup=types.ReplyKeyboardRemove())
    else:
        bot.send_message(chat_id,
            "Выберите, пожалуйста, «Да» или «Нет» ⬇️.")


def choose_category(chat_id: int) -> None:
    sessions[chat_id]["stage"] = "category"
    bot.send_message(chat_id, "Выберите категорию ⬇️", reply_markup=make_keyboard(["Книги", "Сериалы", "Музыка"]))


def category(message: types.Message) -> None:
    chat_id = message.chat.id
    chosen_category = message.text
    if chosen_category not in questions:
        bot.send_message(chat_id, "Выберете, пожалуйста, категорию только с помощью кнопок ⬇️ ")
        return
    sessions[chat_id]["category"] = chosen_category
    
    sessions[chat_id]["stage"] = "mode"
    bot.send_message(chat_id,
        "Как хотите провести подбор рекомендаций? 🪄",
        reply_markup=make_keyboard(["Случайная рекомендация","Персональная рекомендация\n(на основе короткого теста)"]))


def mode(message: types.Message) -> None:
    chat_id = message.chat.id
    mode = message.text
    if mode == "Случайная рекомендация":
        sessions[chat_id]["mode"] = mode
        show_recommendations(chat_id)
    elif mode == "Персональная рекомендация\n(на основе короткого теста)":
        sessions[chat_id]["mode"] = mode
        sessions[chat_id]["stage"] = "survey and making result"
        sessions[chat_id]["question_index"] = 0
        sessions[chat_id]["answers"] = {}
        ask_question(chat_id)
    else:
        bot.send_message(chat_id,"Выберите, пожалуйста, один из двух режимов ⬇️")


def ask_question(chat_id: int) -> None:
    session = sessions[chat_id]
    category = session["category"]
    index = session["question_index"]
    question = questions[category][index]
    bot.send_message(chat_id, question["text"], reply_markup=make_keyboard(question["options"]))


def answers(message: types.Message) -> None:
    chat_id = message.chat.id
    session = sessions[chat_id]
    category = session["category"]
    index = session["question_index"]
    question = questions[category][index]
    if message.text not in question["options"]:
        bot.send_message(chat_id, "Выберите, пожалуйста, один из предложенных вариантов ⬇️")
        return
    parameter = question["parameter"]
    session["answers"][parameter] = message.text
    
    session["question_index"] += 1
    if session["question_index"] < 3:
        ask_question(chat_id)
    else:
        show_recommendations(chat_id)


def show_recommendations(chat_id: int) -> None:
    session = sessions[chat_id]
    category = session["category"]
    mode = session["mode"]
    answers = session["answers"]
    
    try:
        read_data = reading_data(category)
    except (OSError, ValueError) as error:
        print("Ошибка загрузки данных:", error)
        session["stage"] = "result"
        bot.send_message(chat_id, "Не удалось загрузить базу произведений 🫣. Попробуйте позже 💕.", reply_markup=make_keyboard(["Начать заново"]))
        return

    available_items = []
    for item in read_data:
        if item not in session["shown"]:
            available_items.append(item)

    if mode == "Случайная рекомендация":
        result = random_recommendation(available_items)
    else:
        result = individual_recommendation(available_items, answers)
    session["stage"] = "sending result"

    if not result:
        bot.send_message(chat_id, "Подходящие произведения закончились.\nПройдите, пожалуйста, опрос заново, чтобы получить новые рекомендации.",
            reply_markup=make_keyboard(["Начать заново"]))
        return

    bot.send_message(chat_id, "Рекомендованные произведения ✨:")
    for number, item in enumerate(result, start=1):
        text_result = (
            f"{number}. {item['title']}\n"
            f"Автор / исполнитель: {item['author']}\n"
            f"Жанр: {item['genre']}\n"
            f"Настроение: {item['mood']}\n"
            f"Характеристика: {item['feature']}\n"
            f"Краткое описание: {item['description']}")

        cover_url = item.get("cover_url", "").strip()

        if cover_url:
            try:
                bot.send_photo(chat_id, cover_url, caption=text_result)
            except telebot.apihelper.ApiException as error:
                print("Ошибка отправки изображения:", error)
                bot.send_message(chat_id, text_result)
        else:
            bot.send_message(chat_id, text_result)

        session["shown"].append(item)

    session["last_result"] = result
    session["feedback_completed"] = False

    bot.send_message(chat_id, "Что хотите сделать дальше?", reply_markup=make_keyboard(result_options))


def after_result(message: types.Message) -> None:
    chat_id = message.chat.id
    if message.text == "Ещё рекомендации":
        show_recommendations(chat_id)
    elif message.text == "Оценить рекомендации":
        start_feedback(chat_id)
    else:
        bot.send_message(chat_id, "Выберите, пожалуйста, один из предложенных ответов ⬇️")


def start_feedback(chat_id: int) -> None:
    session = sessions[chat_id]
    if not session["last_result"]:
        bot.send_message(chat_id, "Сначала получите рекомендации.")
        return
    if session["feedback_completed"]:
        bot.send_message(chat_id, "Вы уже оценили эту подборку.")
        return
    session["ratings"] = []
    session["rating_index"] = 0
    session["stage"] = "feedback rating"
    ask_rating(chat_id)


def ask_rating(chat_id: int) -> None:
    session = sessions[chat_id]
    index = session["rating_index"]
    item = session["last_result"][index]
    bot.send_message(chat_id,
        f"Оцените рекомендацию {index + 1} из {len(session['last_result'])}:\n\n"
        f"{item['title']} — {item['author']}\n\n"
        "1 — совсем не понравилась\n5 — очень понравилась",
        reply_markup=make_keyboard(["1", "2", "3", "4", "5", "Пропустить"]))


def handle_rating(message: types.Message) -> None:
    chat_id = message.chat.id
    session = sessions[chat_id]
    if message.text == "Пропустить":
        rating = ""
    elif message.text in ["1", "2", "3", "4", "5"]:
        rating = int(message.text)
    else:
        bot.send_message(chat_id, "Выберите оценку от 1 до 5 или пропустите это произведение ⬇️")
        return
    session["ratings"].append(rating)
    session["rating_index"] += 1
    if session["rating_index"] < len(session["last_result"]):
        ask_rating(chat_id)
    else:
        session["stage"] = "feedback comment"
        bot.send_message(chat_id, "Можете оставить комменатрий по желанию ⬇️. Не указывайте личные данные❗️", reply_markup=make_keyboard(["Пропустить"]))


def handle_comment(message: types.Message) -> None:
    chat_id = message.chat.id
    session = sessions[chat_id]
    if message.text == "Пропустить":
        comment = ""
    else:
        comment = message.text.strip()
        if not comment or len(comment) > 500:
            bot.send_message(chat_id, "Комментарий должен содержать от 1 до 500 символов.")
            return
    if not any(session["ratings"]) and not comment:
        session["stage"] = "sending result"
        bot.send_message(chat_id, "Вы пропустили все оценки и комментарий. Отзыв не сохранён ✅.",
            reply_markup=make_keyboard(result_options))
        return
    try:
        save_feedback(session["category"], session["mode"], session["last_result"], session["ratings"], comment)
    except OSError as error:
        print("Ошибка сохранения отзыва:", error)
        bot.send_message(chat_id, "Не удалось сохранить отзыв 😢. Попробуйте ещё раз.")
        return
    session["feedback_completed"] = True
    session["stage"] = "sending result"
    for item, rating in zip(session["last_result"], session["ratings"]):
        if rating in [1, 2]:
            try:
                count = count_negative_feedback(session["category"], item["title"], item["author"])
                if count == 4:
                    bot.send_message(admin_id,
        f"⚠️ Получено 4 негативные оценки!\n\n"
        f"Категория: {session['category']}\n"
        f"Название: {item['title']}\n"
        f"Автор / исполнитель: {item['author']}\n"
        f"Количество негативных оценок: {count}\n\n"
        "Рекомендуем пересмотреть наличие произведения в базе.")
            except (OSError, ValueError, KeyError) as error:
                print("Ошибка подсчёта негативных оценок:", error)
    bot.send_message(chat_id, "Спасибо! 💕 Ваш отзыв отправлен на проверку ✅.",
        reply_markup=make_keyboard(result_options))




@bot.message_handler(content_types=["text"])
def handle_message(message: types.Message) -> None:
    chat_id = message.chat.id
    
    if chat_id not in sessions:
        start(message)
        return

    if message.text == "Начать заново":
        start(message)
        return
        
    stage = sessions[chat_id]["stage"]
    if stage == "age":
        age(message)
    elif stage == "category":
        category(message)
    elif stage == "mode":
        mode(message)
    elif stage == "survey and making result":
        answers(message)
    elif stage == "sending result":
        after_result(message)
    elif stage == "feedback rating":
        handle_rating(message)
    elif stage == "feedback comment":
        handle_comment(message)
    elif stage == "blocked":
        bot.send_message(chat_id, "Бот доступен только пользователям старше 16 лет ⛔️")


@bot.message_handler(content_types=["photo", "video", "audio", "voice", "sticker", "document", "animation","contact", "location", "video_note"])
def handle_wrong_types(message: types.Message) -> None:
    chat_id = message.chat.id
    bot.send_message(chat_id, "Используйте, пожалуйста, кнопки ⬇️")



if __name__ == "__main__":
    print("Бот запущен")
    bot.infinity_polling()
