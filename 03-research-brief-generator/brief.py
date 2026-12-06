"""Research brief generator: every figure comes from a claim that has a source URL and a quote."""
import html
import json
import re
from datetime import date
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "sources.json").read_text(encoding="utf-8"))
SOURCES = {s["id"]: s for s in DATA["sources"]}
CLAIMS = {c["id"]: c for c in DATA["claims"]}
esc = html.escape


def derive(d, claims):
    """Compute a derived figure from claim values; the formula only sees claim ids."""
    env = {k: claims[k]["value"] for k in d["needs"]}
    return eval(d["formula"], {"__builtins__": {}}, env)  # formulas come from our own JSON file


def build(include=None):
    """Return a brief as data: sentences, table rows, derived checks, numbered sources."""
    include = list(SOURCES) if include is None else [s for s in SOURCES if s in include]
    claims = {k: c for k, c in CLAIMS.items() if c["source"] in include}
    blocks = [b for b in DATA["blocks"] if b["source"] in include]
    order = []
    for b in blocks:
        if b["source"] not in order:
            order.append(b["source"])
    number = {s: i + 1 for i, s in enumerate(order)}
    derived = []
    for d in DATA["derived"]:
        if all(n in claims for n in d["needs"]):
            value = derive(d, claims)
            row = {**d, "value": value, "text": d["fmt"].format(value)}
            if "stated" in d:
                row["stated_text"] = claims[d["stated"]]["display"]
                row["gap"] = abs(value - claims[d["stated"]]["value"])
            derived.append(row)
    return {"claims": claims, "blocks": blocks, "number": number, "order": order,
            "derived": derived, "include": include}


def figure_link(c, n):
    url = SOURCES[c["source"]]["url"]
    return (f'<a class="fig" href="{esc(url)}" target="_blank" rel="noopener" '
            f'title="{esc(c["quote"])}">{esc(c["display"])}</a><sup>[{n}]</sup>')


def sentence_html(block, brief):
    def sub(m):
        c = brief["claims"][m.group(1)]
        return figure_link(c, brief["number"][c["source"]])
    parts = re.split(r"(\{\w+\})", block["text"])
    return "".join(sub(re.match(r"\{(\w+)\}", p)) if re.fullmatch(r"\{\w+\}", p) else esc(p) for p in parts)


def render_html(brief, standalone=True):
    if not brief["blocks"]:
        return "<p>Select at least one source.</p>"
    rows = "".join(
        f'<tr><td>{esc(c["label"])}</td><td>{figure_link(c, brief["number"][c["source"]])}</td>'
        f'<td>{esc(SOURCES[c["source"]]["name"])}</td></tr>'
        for c in sorted(brief["claims"].values(), key=lambda c: (brief["number"][c["source"]], c["kind"] != "size", c.get("year", 0))))
    der = ""
    if brief["derived"]:
        items = "".join(
            f'<li>{esc(d["label"])}: <b title="Derived: {esc(d["formula"])}">{esc(d["text"])}</b>'
            + (f' (stated: {esc(d["stated_text"])})' if "stated_text" in d else "")
            + (" <b>Does not reconcile:</b> the source may measure growth over a different period, so treat its CAGR with caution."
               if d.get("gap", 0) > 0.5 else "") + "</li>"
            for d in brief["derived"])
        der = f"<h2>Where the numbers disagree</h2><ul>{items}</ul>"
    notes = ("<h2>How to read these figures</h2><ul>"
             "<li>Estimates differ because each firm defines the market differently (all AI, generative AI only, "
             "domestic only). Do not mix figures from different sources in one calculation.</li>"
             "<li>These are forecasts from commercial research firms. Two of the four sources were read only as "
             "search excerpts, as marked below.</li></ul>")
    srcs = "".join(
        f'<li id="s{brief["number"][s]}">[{brief["number"][s]}] {esc(SOURCES[s]["name"])}, '
        f'<i>{esc(SOURCES[s]["title"])}</i>. <a href="{esc(SOURCES[s]["url"])}">{esc(SOURCES[s]["url"])}</a>. '
        f'Retrieved {esc(SOURCES[s]["retrieved"])}. <span class="m">{esc(SOURCES[s]["method"])}.</span></li>'
        for s in brief["order"])
    body = (f'<h1>India\'s AI market: one-page brief</h1><p class="meta">Prepared {date.today():%d %B %Y}. '
            f'Hover over any figure to see the quoted source text.</p>'
            f'<h2>What the sources say</h2>' + "".join(f"<p>{sentence_html(b, brief)}</p>" for b in brief["blocks"]) +
            f'<h2>Key figures</h2><table><tr><th>Measure</th><th>Figure</th><th>Source</th></tr>{rows}</table>'
            f'{der}{notes}<h2>Sources</h2><ol class="src">{srcs}</ol>')
    return body


CSS = """
body{font:11pt/1.4 system-ui,Segoe UI,Arial,sans-serif;color:#1d2433;max-width:820px;margin:24px auto;padding:0 16px}
h1{font-size:19pt;margin:0 0 2px}h2{font-size:12.5pt;margin:14px 0 4px;color:#1f4e79;border-bottom:1px solid #d6dde8}
.meta{color:#5b6475;margin:0 0 6px;font-size:9.5pt}p{margin:4px 0}table{border-collapse:collapse;width:100%;font-size:9.5pt}
td,th{border:1px solid #d6dde8;padding:2px 6px;text-align:left}th{background:#eef3f9}
a.fig{color:#0b5cad;font-weight:600;text-decoration:none;border-bottom:1px dotted #0b5cad}sup{font-size:7pt}
ul,ol{margin:4px 0;padding-left:20px;font-size:9.5pt}.src{font-size:8pt;list-style:none;padding-left:0}.m{color:#6b7383}
@page{size:A4;margin:9mm}@media print{body{margin:0;max-width:none;font-size:8.5pt;line-height:1.28}h1{font-size:15pt}h2{font-size:10.5pt;margin:8px 0 2px}td,th{padding:0 5px}ul,ol{font-size:8.5pt;margin:2px 0}.src{font-size:7pt}.meta{font-size:8pt}}
"""


def full_page(brief):
    return f"<!doctype html><meta charset=utf-8><title>India AI market brief</title><style>{CSS}</style>{render_html(brief)}"


if __name__ == "__main__":
    from verify import verify
    brief = build()
    results = verify(brief)
    Path("brief.html").write_text(full_page(brief), encoding="utf-8")
    print("Wrote brief.html")
    for ok, msg in results:
        print("PASS" if ok else "FAIL", msg)
