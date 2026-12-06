"""Run this yourself with a real key to measure the AI drafts (it makes about 40 calls to Groq).

Windows:   set GROQ_API_KEY=your_key_here      then      python evaluate_llm.py
It writes llm_samples.csv (every reply, so a person can read them) and llm_evaluation_results.txt.
"""
import csv
import sys

import llm
import pipeline
from replies import check_reply
from reviews import load_sample

if not llm.enabled():
    sys.exit("Set the GROQ_API_KEY environment variable first (see the README).")
items = [i for i in pipeline.run(load_sample())["reviews"] if not i["risks"]][:40]
rows, used, rejected, failed = [], 0, 0, 0
for item in items:
    r = llm.draft(item)
    used += r["source"] == "ai"
    rejected += "rejected" in r["note"]
    failed += "failed" in r["note"] or "error" in r["note"]
    rows.append([item["id"], item["sentiment"], item["text"][:200], r["source"], r["reply"], r["note"]])
with open("llm_samples.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["review_id", "sentiment", "review_start", "source", "reply", "note"])
    w.writerows(rows)
ai = [r for r in rows if r[3] == "ai"]
words = [len(r[4].split()) for r in ai]
text = (f"{len(items)} unflagged sample reviews sent to the AI\n"
        f"AI drafts that passed the safety checks and were used: {used}\n"
        f"AI drafts rejected by the safety checks (template used instead): {rejected}\n"
        f"Calls that failed (network or service error): {failed}\n"
        f"Average length of used AI drafts: {sum(words) / max(1, len(words)):.0f} words\n"
        f"Safety re-check of used drafts: {sum(not check_reply(r[4]) for r in ai)} of {len(ai)} clean\n"
        "Now read llm_samples.csv yourself and note any reply that sounds wrong or invents something.\n")
open("llm_evaluation_results.txt", "w", encoding="utf-8").write(text)
print(text)
