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
def count_negative_feedback(
    chosen_category: str,
    title: str,
    author: str
) -> int:

    count = 0

    with open("feedback.csv", encoding="utf-8",
              newline="") as chosen_file:

        for row in csv.DictReader(chosen_file):

            if row["category"] != chosen_category:
                continue

            for i in range(1, 4):

                if (
                    row[f"title_{i}"] == title
                    and row[f"author_{i}"] == author
                    and row[f"rating_{i}"] in ["1", "2"]
                ):
                    count += 1

    return count
