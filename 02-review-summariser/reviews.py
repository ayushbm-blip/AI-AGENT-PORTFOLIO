"""Loading reviews and the fixed dev/test split used for honest evaluation."""
import csv
import random
from pathlib import Path

DATA = Path(__file__).parent / "data" / "train.csv"
SAMPLE = Path(__file__).parent / "sample_reviews.csv"


def load_all(path=DATA):
    with open(path, newline="", encoding="utf-8") as f:
        return [{"id": i, "text": r["total_review"].strip(), "label": int(r["sentiment"])}
                for i, r in enumerate(csv.DictReader(f))]


def split(rows):
    """300 development reviews (used to build and tune the rules) and the rest as an untouched test set."""
    rng = random.Random(42)
    first = list(range(6))  # rows I had already seen while inspecting the file belong to dev
    rest = [i for i in range(len(rows)) if i not in first]
    rng.shuffle(rest)
    dev_ids = set(first + rest[:294])
    dev = [r for r in rows if r["id"] in dev_ids]
    test = [r for r in rows if r["id"] not in dev_ids]
    return dev, test


def demo_sample(test, n=100):
    """100 test reviews, balanced across the three labels (34 / 33 / 33), for the demo app."""
    rng = random.Random(7)
    by = {0: [], 1: [], 2: []}
    for r in test:
        by[r["label"]].append(r)
    picks = []
    for label, k in ((0, 34), (1, 33), (2, 33)):
        picks += rng.sample(by[label], k)
    rng.shuffle(picks)
    return picks[:n]


def split_title(text):
    title, _, body = text.partition(" - ")
    return (title, body) if body else ("", text)


def load_sample():
    with open(SAMPLE, newline="", encoding="utf-8") as f:
        return [{"id": int(r["id"]), "text": r["text"], "label": int(r["label"])} for r in csv.DictReader(f)]
