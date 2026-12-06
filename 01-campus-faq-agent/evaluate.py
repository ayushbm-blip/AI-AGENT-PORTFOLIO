"""Run test_set.csv and record every right and wrong answer in results.csv."""
import csv
from agent import REFUSAL, answer

rows = list(csv.DictReader(open("test_set.csv", encoding="utf-8")))
for row in rows:
    got, _, score = answer(row["question"])
    ok = got == REFUSAL if row["expected"] == "REFUSE" else row["expected"] in got
    row.update(got=got, score=f"{score:.2f}", result="PASS" if ok else "FAIL")

with open("results.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

for row in rows:
    if row["result"] == "FAIL":
        print("FAIL", row["question"], "->", row["got"], row["score"])
print(sum(r["result"] == "PASS" for r in rows), "/", len(rows), "passed")
