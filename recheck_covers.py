import csv
import os
import time
import telebot

token = os.getenv("BOT_TOKEN")
if not token:
    raise ValueError("Не задан токен")

admin_id = os.getenv("ADMIN_ID")
if not admin_id:
    raise ValueError("Не задан ID администратора")

admin_id = int(admin_id)

bot = telebot.TeleBot(token)

items_to_check = {
    "books.csv": [
        "Мост в Терабитию",
        "P.S. Я люблю тебя",
        "Ромео и Джульетта",
        "Гордость и предубеждение",
        "Путешествие к центру Земли",
        "Три мушкетёра",
        "Принцесса-невеста",
        "Поклонник"
    ],
    "serials.csv": [
        "Побег"
    ]
}

successful = 0
failed = 0
failed_items = []

for filename, titles in items_to_check.items():
    print(f"\nПроверяем {filename}")

    found_titles = []

    with open(filename, encoding="utf-8", newline="") as chosen_file:
        for item in csv.DictReader(chosen_file):

            if item["title"] not in titles:
                continue

            found_titles.append(item["title"])

            cover_url = item["cover_url"].strip()

            if not cover_url:
                print(f"Нет ссылки: {item['title']}")
                failed += 1
                failed_items.append(
                    (filename, item["title"], cover_url)
                )
                continue

            try:
                bot.send_photo(
                    admin_id,
                    cover_url,
                    caption=f"{item['title']} — {item['author']}"
                )

                print(f"OK: {item['title']}")
                successful += 1

            except telebot.apihelper.ApiException as error:
                print(f"Ошибка: {item['title']}")
                print(error)

                failed += 1
                failed_items.append(
                    (filename, item["title"], cover_url)
                )

            time.sleep(2)

    for title in titles:
        if title not in found_titles:
            print(f"Произведение не найдено: {title}")
            failed += 1
            failed_items.append((filename, title, ""))

print("\nПовторная проверка завершена")
print(f"Всего: {successful + failed}")
print(f"Успешно отправлено: {successful}")
print(f"Не прошли проверку: {failed}")

print("\nПроблемные ссылки:")

for filename, title, cover_url in failed_items:
    print(f"{filename}: {title}")
    print(cover_url)

bot.send_message(
    admin_id,
    f"Повторная проверка завершена!\n\n"
    f"Всего: {successful + failed}\n"
    f"Успешно отправлено: {successful}\n"
    f"Не прошли проверку: {failed}"
)