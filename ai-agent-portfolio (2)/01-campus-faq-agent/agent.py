"""Campus FAQ agent: answers only from the files in docs/, otherwise says it doesn't know."""
import math
import re
from collections import Counter
from pathlib import Path

from stopwords import STOP_WORDS

REFUSAL = "I don't know. That is not in my documents."
THRESHOLD = 0.25  # below this similarity the agent refuses
IGNORE = STOP_WORDS | {"kjsit", "college", "institute", "tell", "does", "did", "offered", "available", "number", "wa"}
SYNONYMS = {"fees": "fee", "seats": "intake", "books": "library", "located": "address",
            "courses": "programmes", "admissions": "admission", "admitted": "admission", "branches": "programmes", "contact": "phone email"}


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    words = " ".join(SYNONYMS.get(w, w) for w in words).split()
    return [w.rstrip("s") if len(w) > 3 else w for w in words if w not in IGNORE]


def load_chunks(folder=Path(__file__).parent / "docs"):
    chunks = []
    for path in sorted(folder.glob("*.txt")):
        lines = path.read_text(encoding="utf-8").splitlines()
        source = lines[0].removeprefix("Source: ")
        chunks += [(line, source) for line in lines[1:] if line.strip()]
    return chunks


CHUNKS = load_chunks()
TOKENS = [tokenize(text) for text, _ in CHUNKS]
VOCAB = {w for toks in TOKENS for w in toks}
DOC_FREQ = Counter(w for toks in TOKENS for w in set(toks))
# TF-IDF: raw term count times smoothed inverse document frequency, then length-normalised.
IDF = {w: math.log((1 + len(CHUNKS)) / (1 + DOC_FREQ[w])) + 1 for w in VOCAB}


def vectorise(tokens):
    vec = {w: c * IDF[w] for w, c in Counter(tokens).items() if w in IDF}
    norm = math.sqrt(sum(v * v for v in vec.values()))
    return {w: v / norm for w, v in vec.items()} if norm else {}


MATRIX = [vectorise(toks) for toks in TOKENS]


def similarity(a, b):
    return sum(v * b.get(w, 0.0) for w, v in a.items())


def answer(question):
    """Return (answer, source, score). Source is None when the agent refuses."""
    # Refuse if the question asks about something the documents never mention.
    if any(word not in VOCAB for word in tokenize(question)):
        return REFUSAL, None, 0.0
    query = vectorise(tokenize(question))
    scores = [similarity(query, doc) for doc in MATRIX]
    best = max(range(len(scores)), key=scores.__getitem__)
    if scores[best] < THRESHOLD:
        return REFUSAL, None, float(scores[best])
    text, source = CHUNKS[best]
    return text, source, float(scores[best])


if __name__ == "__main__":
    print("Campus FAQ agent. Type 'quit' to exit. Do not enter personal data.")
    while (q := input("\nYou: ").strip()).lower() != "quit":
        text, source, _ = answer(q)
        print("Agent:", text)
        if source:
            print("Source:", source)
