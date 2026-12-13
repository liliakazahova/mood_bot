import csv


def save_feedback(chosen_category: str, mode: str, result: list[dict[str, str]], ratings: list[int | str], comment: str) -> None:
  with open("feedback.csv", "a", encoding="utf-8", newline="") as feedback_file:
    
    feedback_writer = csv.writer(feedback_file)
    
    row = [chosen_category, mode]
    
    for item, rating in zip(result, ratings):
      row.extend([item["title"], item["author"],rating])

        for i in range(3 - len(result)):
            row.extend(["", "", ""])

        row.append(comment)

        feedback_writer.writerow(row)
