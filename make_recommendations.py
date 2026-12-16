import csv
import random

files = {"Книги": "books.csv", "Сериалы": "serials.csv", "Музыка": "music.csv"}
def reading_data(chosen_category: str) -> list[dict[str, str]]:
    with open(files[chosen_category], encoding="utf-8", newline="") as chosen_file:
        return list(csv.DictReader(chosen_file))
    

def random_recommendation(read_data: list[dict[str, str]]) -> list[dict[str, str]]:
    return random.sample(read_data, min(3, len(read_data)))


weights = {"mood": 3, "genre": 2, "feature": 1}
def calculate_score(item: dict[str, str], answers: dict[str, str]) -> int:
    score = 0
    for parameter, answer in answers.items():
        if answer == "Неважно":
            continue
        if item[parameter] == answer:
            score += weights[parameter]
    return score


def individual_recommendation(read_data: list[dict[str, str]], answers: dict[str, str]) -> list[dict[str, str]]:

    if all(answer == "Неважно" for answer in answers.values()):
        return random_recommendation(read_data)

    scored_items = []
    for item in read_data:
        score = calculate_score(item, answers)
        if score > 0:
            scored_items.append((score, item))
        scored_items.sort(key=lambda x: -x[0])

    return [item for score, item in scored_items[:3]]
    
