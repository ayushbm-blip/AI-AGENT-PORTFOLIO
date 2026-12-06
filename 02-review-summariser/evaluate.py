"""Evaluation. Needs data/train.csv (the full 1,500-review file) for the sentiment test; see README."""
import re
from collections import Counter

import pipeline
import sentiment
from replies import FORBIDDEN, PHRASE, POSITIVE_PHRASE
from reviews import load_all, load_sample, split

out = []
log = out.append
rows = load_all()
dev, test = split(rows)


def accuracy(rs):
    return sum(sentiment.classify(r["text"]) == r["label"] for r in rs) / len(rs)


def report(name, rs):
    pred = [sentiment.classify(r["text"]) for r in rs]
    conf = Counter((r["label"], p) for r, p in zip(rs, pred))
    log(f"{name}: {len(rs)} reviews, 3-class accuracy {accuracy(rs):.1%} (guessing one class would give about 33%)")
    for a, nm in enumerate(("negative", "mixed", "positive")):
        tp = conf[(a, a)]
        recall = tp / max(1, sum(conf[(a, b)] for b in range(3)))
        precision = tp / max(1, sum(conf[(b, a)] for b in range(3)))
        log(f"   {nm:9s} precision {precision:.0%}  recall {recall:.0%}   (true labels -> predicted neg/mixed/pos: "
            f"{conf[(a, 0)]}/{conf[(a, 1)]}/{conf[(a, 2)]})")
    pn = [(r, p) for r, p in zip(rs, pred) if r["label"] in (0, 2)]
    both = sum((p == 2) == (r["label"] == 2) and p != 1 for r, p in pn) / len(pn)
    log(f"   positive-vs-negative only (ignoring mixed reviews): {both:.1%} correct and decided; "
        f"{sum(p == 1 for r, p in pn) / len(pn):.1%} of them were called mixed")


log("1. SENTIMENT (rules built and tuned on the development set only)")
report("   Development set (used for tuning, so optimistic)", dev)
log("")
report("   TEST set (never looked at while building the rules)", test)
log("")

log("2. DRAFT REPLY SAFETY (all 1,200 test reviews, drafts checked by code)")
items = [pipeline.analyse_one(r) for r in test]
checks = {
    "no promises, refunds or compensation": lambda i: not FORBIDDEN.search(i["draft"]),
    "no digits (no prices, dates or room numbers)": lambda i: not re.search(r"\d", i["draft"]),
    "under 60 words": lambda i: len(i["draft"].split()) < 60,
    "starts with thanks": lambda i: i["draft"].startswith("Thank you"),
    "risky reviews get the cautious manager reply": lambda i: (not i["risks"]) or "take concerns like this seriously" in i["draft"],
    "only names themes the guest raised": lambda i: all(
        any(ph in i["draft"] for ph in (PHRASE[t], POSITIVE_PHRASE[t])) <= (t in i["themes"]) for t in PHRASE),
}
for name, fn in checks.items():
    bad = sum(not fn(i) for i in items)
    log(f"   {'PASS' if bad == 0 else 'FAIL'}  {name}" + ("" if bad == 0 else f" ({bad} failures)"))
log(f"   {sum(bool(i['risks']) for i in items)} of {len(items)} test reviews were flagged for a manager "
    f"({sum(bool(i['risks']) for i in items) / len(items):.0%}); flags favour caution, so false alarms happen.")
log("")

sample = load_sample()
res = pipeline.run(sample)
log("3. DEMO SAMPLE (100 reviews from the test set, balanced)")
log(f"   sentiment accuracy on this sample: {accuracy(sample):.0%}")
log(f"   predicted: {res['counts']}; flagged for a manager: {res['flagged']}")
log("   Themes found (reviews mentioning each): " + ", ".join(f"{s['theme']} {s['reviews']}" for s in res["summary"]))

text = "\n".join(out) + "\n"
open("evaluation_results.txt", "w", encoding="utf-8").write(text)
print(text)
