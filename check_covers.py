import csv
import requests

files = ["books.csv", "serials.csv", "music.csv"]

for filename in files:
    print(f"\nПроверяем {filename}")

    with open(filename, encoding="utf-8", newline="") as chosen_file:
        for item in csv.DictReader(chosen_file):
            cover_url = item["cover_url"].strip()

            if not cover_url:
                print(f"Нет ссылки: {item['title']}")
                continue

            try:
                response = requests.get(
                    cover_url,
                    timeout=10,
                    stream=True
                )

                with response:
                    if response.status_code != 200:
                        print(f"Ошибка {response.status_code}: {item['title']}")

                    elif not response.headers.get("Content-Type", "").startswith("image/"):
                        print(f"Не изображение: {item['title']}")

                    else:
                        print(f"OK: {item['title']}")

            except requests.exceptions.RequestException:
                print(f"Недоступная ссылка: {item['title']}")