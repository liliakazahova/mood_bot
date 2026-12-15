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

files = ["books.csv", "serials.csv", "music.csv"]

successful = 0
failed = 0
failed_items = []

for filename in files:
    print(f"\nПроверяем {filename}")

    with open(filename, encoding="utf-8", newline="") as chosen_file:
        for item in csv.DictReader(chosen_file):
            cover_url = item["cover_url"].strip()

            if not cover_url:
                print(f"Нет ссылки: {item['title']}")
                failed += 1
                failed_items.append((filename, item["title"], cover_url))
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
                failed_items.append((filename, item["title"], cover_url))

            time.sleep(2)

print("\nПроверка завершена")
print(f"Всего проверено: {successful + failed}")
print(f"Успешно отправлено: {successful}")
print(f"Не удалось отправить: {failed}")

print("\nПроблемные ссылки:")

for filename, title, cover_url in failed_items:
    print(f"{filename}: {title}")
    print(cover_url)

bot.send_message(
    admin_id,
    f"Проверка изображений завершена!\n\n"
    f"Всего проверено: {successful + failed}\n"
    f"Успешно отправлено: {successful}\n"
    f"Не удалось отправить: {failed}"
)