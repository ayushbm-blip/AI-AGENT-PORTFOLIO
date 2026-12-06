"""Turns a list of reviews into analysis: sentiment, themes, risk flags, draft reply, plus a summary across all reviews."""
from collections import Counter

import sentiment
import themes as T
from replies import draft_reply

LABEL_NAMES = {0: "negative", 1: "mixed", 2: "positive"}


def analyse_one(review):
    label = sentiment.classify(review["text"])
    found = T.find_themes(review["text"])
    polarity = {name: T.theme_polarity(t) for name, t in found.items()}
    flags = T.risk_flags(review["text"])
    return {"id": review["id"], "text": review["text"], "sentiment": LABEL_NAMES[label], "sentiment_code": label,
            "themes": polarity, "risks": flags, "draft": draft_reply(label, polarity, flags)}


def good_quote(sent):
    return 30 <= len(sent) <= 200


def summarise(reviews):
    """Group all reviews into themes: how many mention each, split by positive and negative, with verbatim quotes."""
    counts = {}
    quotes = {}
    for r in reviews:
        for name, t in T.find_themes(r["text"]).items():
            pol = T.theme_polarity(t)
            counts.setdefault(name, Counter())[pol] += 1
            for p, sent in t["quotes"]:
                if p in ("positive", "negative") and good_quote(sent):
                    quotes.setdefault((name, p), []).append((r["id"], sent))
    rows = []
    for name, c in counts.items():
        total = sum(c.values())
        row = {"theme": name, "reviews": total, "positive": c["positive"], "negative": c["negative"],
               "mixed": c["mixed"] + c["neutral"]}
        for p in ("positive", "negative"):
            qs = sorted(quotes.get((name, p), []), key=lambda x: len(x[1]))
            row[p + "_quotes"] = [{"id": i, "text": s} for i, s in qs[:2]]
        rows.append(row)
    return sorted(rows, key=lambda r: -r["reviews"])


def run(reviews):
    items = [analyse_one(r) for r in reviews]
    return {"reviews": items, "summary": summarise(reviews),
            "counts": dict(Counter(i["sentiment"] for i in items)),
            "flagged": sum(bool(i["risks"]) for i in items)}
