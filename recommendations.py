import csv
import random

files = {"Книги": "books.csv", "Сериалы": "serials.csv", "Музыка": "music.csv"}

def reading_data(chosen_category):
    with open(files[chosen_category], encoding="utf-8", newline="") as chosen_file:
        return list(csv.DictReader(chosen_file))
        
read_data = reading_data(chosen_category)



def random_recommendation:
    return random.sample(read_data, 3)


weights = {"mood": 3, "genre": 2, "feature": 1}

def calculate_score(item, preferences):
    score = 0
    for parameter, answer in preferences.items():
        if answer == "Неважно":
            continue
        if item[field] == answer:
            score += weights[field]
    return score


def individual_recommendation(items, preferences):

    if all(answer == "Неважно" for answer in preferences.values()):
        return random_recommendation(items, count)

    scored_items = []
    for item in read_data:
        score = calculate_score(item, preferences)
        scored_items.append((score, item))
        scored_items.sort(key=lambda x: -x[0])

    return [item for score, item in scored_items[:3]]
    
