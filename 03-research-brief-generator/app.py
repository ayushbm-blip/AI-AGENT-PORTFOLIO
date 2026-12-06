"""Web interface: choose sources, see the brief, see the fact-check, download."""
from flask import Flask, Response, request, render_template_string

import brief as B
from verify import verify

app = Flask(__name__)

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Research Brief Generator</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--ink:#1d2433;--mute:#5b6475;--line:#d6dde8;--acc:#1f4e79;--ok:#14733f;--bad:#b3261e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif}
header{background:var(--acc);color:#fff;padding:18px 24px}header h1{margin:0;font-size:20px}header p{margin:2px 0 0;opacity:.85;font-size:13px}
main{display:grid;grid-template-columns:300px 1fr;gap:20px;max-width:1180px;margin:20px auto;padding:0 16px}
@media(max-width:860px){main{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
.card h2{margin:0 0 8px;font-size:14px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
label{display:block;margin:6px 0;font-size:14px}.m{font-size:12px;color:var(--mute)}
button,.btn{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:9px 14px;font-size:14px;cursor:pointer;text-decoration:none;display:inline-block}
.btn.alt{background:#fff;color:var(--acc);border:1px solid var(--acc)}
.chk{list-style:none;padding:0;margin:0;font-size:13px}.chk li{padding:3px 0 3px 22px;position:relative}
.chk li:before{position:absolute;left:0;font-weight:700}.chk .p:before{content:"\\2713";color:var(--ok)}.chk .f:before{content:"\\2717";color:var(--bad)}
.sheet{background:#fff}.sheet .inner{padding:4px 8px}
%CSS%
.sheet body{}
</style>
<header><h1>Research Brief Generator</h1><p>Every figure links to a source. Every brief is fact-checked before you see it.</p></header>
<main>
<aside>
<form class=card method=get><h2>Sources to include</h2>
{% for s in sources %}<label><input type=checkbox name=src value="{{s.id}}" {{'checked' if s.id in brief.include}}> {{s.name}}<div class=m>{{s.method}}</div></label>{% endfor %}
<p><button>Update brief</button></p></form>
<div class=card><h2>Fact-check ({{passed}} / {{checks|length}} passed)</h2>
<ul class=chk>{% for ok,msg in checks %}<li class="{{'p' if ok else 'f'}}">{{msg}}</li>{% endfor %}</ul></div>
<div class=card><h2>Export</h2><a class=btn href="/download?{{qs}}">Download HTML</a> <a class="btn alt" href="javascript:window.print()">Print / Save PDF</a></div>
</aside>
<section class="card sheet"><div class=inner>{{ body|safe }}</div></section>
</main></html>"""


@app.route("/")
def index():
    chosen = request.args.getlist("src") or None
    b = B.build(chosen)
    checks = verify(b)
    qs = "&".join(f"src={s}" for s in b["include"])
    return render_template_string(PAGE.replace("%CSS%", B.CSS.replace("body{", ".sheet{", 1).split("@page")[0]),
                                  sources=B.DATA["sources"], brief=b, body=B.render_html(b), checks=checks,
                                  passed=sum(ok for ok, _ in checks), qs=qs)


@app.route("/download")
def download():
    b = B.build(request.args.getlist("src") or None)
    return Response(B.full_page(b), mimetype="text/html",
                    headers={"Content-Disposition": "attachment; filename=india-ai-market-brief.html"})


if __name__ == "__main__":
    app.run(debug=False)
