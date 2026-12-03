import csv

FILES = {
    "Книги": "books.csv",
    "Сериалы": "serials.csv",
    "Музыка": "music.csv"
}

def load_data(category: str) -> list[dict[str, str]]:
    with open(FILES[category], encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))
