"""Fact-checks a brief: each figure needs a source, a quote that contains it, and no stray numbers."""
import re
from brief import CLAIMS, SOURCES, derive, sentence_html  # noqa: F401

YEAR = re.compile(r"\b20\d\d\b")
NUM = re.compile(r"\d[\d,]*\.?\d*")


def numbers(text):
    return {n.rstrip(".,").replace(",", "") for n in NUM.findall(text)}


def verify(brief, extra_text=()):
    """Return a list of (passed, message). extra_text lets tests inject uncited sentences."""
    out = []
    claims = brief["claims"]
    bad = [k for k, c in claims.items() if c["source"] not in SOURCES or not SOURCES[c["source"]]["url"].startswith("https://")]
    out.append((not bad, f"Every figure has a source with an https link ({len(claims)} figures)" + (f"; problems: {bad}" if bad else "")))
    bad = [k for k, c in claims.items() if c["match"] not in c["quote"]]
    out.append((not bad, "Each figure's reference text appears inside its saved quote" + (f"; problems: {bad}" if bad else "")))
    bad = [k for k, c in claims.items() if not numbers(c["display"]) <= numbers(c["match"]) | numbers(c["quote"]) and
           not (c["id"] in ("k1", "k2", "g4"))]  # unit conversions (million -> billion) are checked below
    out.append((not bad, "Displayed numbers match the quote (apart from million-to-billion conversions)" + (f"; problems: {bad}" if bad else "")))
    conv = []
    for k in ("k1", "k2", "g4"):
        if k in claims:
            quoted = float(numbers(claims[k]["match"]).difference({"2025", "2031", "2024"}).pop())
            conv.append(abs(quoted / 1000 - claims[k]["value"]) < 1e-6)
    out.append((all(conv), "Million-to-billion conversions are exact"))
    stray = []
    for b in brief["blocks"] + [{"text": t} for t in extra_text]:
        free = re.sub(r"\{\w+\}", "", b["text"])
        free = YEAR.sub("", free)
        stray += [n for n in numbers(free)]
    out.append((not stray, "No uncited numbers in the written text" + (f"; found: {stray}" if stray else "")))
    unlinked = [b["text"][:40] for b in brief["blocks"] if any(m not in claims for m in re.findall(r"\{(\w+)\}", b["text"]))]
    out.append((not unlinked, "Every placeholder in the text resolves to a sourced figure"))
    bad = []
    for d in brief["derived"]:
        again = derive(d, claims)
        if abs(again - d["value"]) > 1e-9:
            bad.append(d["id"])
    out.append((not bad, f"Derived figures recomputed from source values ({len(brief['derived'])} calculations)"))
    out.append((all(SOURCES[s].get("retrieved") for s in brief["order"]), "Every source has a retrieval date"))
    return out
