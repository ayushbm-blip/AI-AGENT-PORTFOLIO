"""Tests, including cases that must FAIL, to show the checker really catches problems."""
import copy
import brief as B
from verify import verify

results = []

def check(name, cond):
    results.append((cond, name))

b = B.build()
check("full brief passes every check", all(ok for ok, _ in verify(b)))
check("each single-source brief passes", all(all(ok for ok, _ in verify(B.build([s]))) for s in B.SOURCES))
check("uncited number in text is caught", not all(ok for ok, _ in verify(b, extra_text=["India has 5 million AI engineers."])))
check("year-only text is allowed", all(ok for ok, _ in verify(b, extra_text=["This was true in 2024."])))
broken = copy.deepcopy(b)
broken["claims"]["f1"]["match"] = "USD 9.99 billion in 2024"
check("a figure not in its quote is caught", not all(ok for ok, _ in verify(broken)))
broken = copy.deepcopy(b)
broken["claims"]["f3"]["source"] = "nope"
check("a figure with unknown source is caught", not all(ok for ok, _ in verify(broken)))
broken = copy.deepcopy(b)
broken["claims"]["k1"]["value"] = 10.3
check("a wrong unit conversion is caught", not all(ok for ok, _ in verify(broken)))
html = B.render_html(b)
check("every figure in the page is a link to a source", html.count('class="fig"') == html.count("</a><sup>"))
check("excluding a source removes its figures", "10.2 billion" not in B.render_html(B.build(["fbi", "imarc"])))
check("disagreement section needs both sources", not B.build(["fbi"])["derived"] or all("g4" not in d["needs"] for d in B.build(["fbi"])["derived"]))
d = {x["id"]: x for x in b["derived"]}
check("2024 gap is about 7.6x", abs(d["d1"]["value"] - 7.6) < 0.05)
check("Fortune's stated CAGR reconciles within 0.5 points", d["d3"]["gap"] < 0.5)
check("Ken's stated CAGR reconciles within 0.5 points", d["d4"]["gap"] < 0.5)
check("IMARC's stated CAGR does NOT reconcile (known, documented)", d["d5"]["gap"] > 2)

with open("test_results.txt", "w", encoding="utf-8") as f:
    for ok, name in results:
        f.write(("PASS  " if ok else "FAIL  ") + name + "\n")
    f.write(f"\n{sum(ok for ok, _ in results)} / {len(results)} passed\n")
print(open("test_results.txt", encoding="utf-8").read())
