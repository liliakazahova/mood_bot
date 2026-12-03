import csv
import random

files = {"Книги": "books.csv", "Сериалы": "serials.csv", "Музыка": "music.csv"}

def reading_data:
    with open(files[chosen_category], encoding="utf-8", newline="") as chosen_file:
        return list(csv.DictReader(chosen_file))
        
read_data = read_data(category)



def random_recommendation:
    return random.sample(read_data, 3)


weights = {"mood": 3, "genre": 2, "feature": 1}

def calculate_score:
    score = 0
    for field, answer in preferences.items():

        if answer == "Неважно":
            continue

        if item.get(field) == answer:
            score += WEIGHTS.get(field, 0)

    return score
