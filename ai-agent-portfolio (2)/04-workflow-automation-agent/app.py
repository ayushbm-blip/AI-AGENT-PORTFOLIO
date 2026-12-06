"""Web interface: upload a task sheet (or use the sample), see exceptions and the draft status note."""
import tempfile
from datetime import date
from pathlib import Path

from flask import Flask, render_template_string, request

import agent

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB
SAMPLE = Path(__file__).with_name("sample_tasks.xlsx")
SAMPLE_DATE = date(2026, 12, 1)

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Workflow Automation Agent</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--ink:#1d2433;--mute:#5b6475;--line:#d6dde8;--acc:#1f4e79;--hi:#b3261e;--med:#a15c00;--ok:#14733f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif}
header{background:var(--acc);color:#fff;padding:18px 24px}header h1{margin:0;font-size:20px}header p{margin:2px 0 0;opacity:.85;font-size:13px}
main{max-width:1100px;margin:20px auto;padding:0 16px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
.card h2{margin:0 0 10px;font-size:14px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
button,.btn{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:9px 14px;font-size:14px;cursor:pointer}
button.alt{background:#fff;color:var(--acc);border:1px solid var(--acc)}button.on{background:var(--acc);color:#fff}
.row{display:flex;gap:12px;flex-wrap:wrap;align-items:end}label{font-size:13px;color:var(--mute);display:block}
input[type=file],input[type=date]{padding:7px;border:1px solid var(--line);border-radius:8px;background:#fff}
.err{border-color:var(--hi);background:#fdf1f0;color:var(--hi)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}.stat{border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.stat b{display:block;font-size:26px}.stat span{font-size:12px;color:var(--mute)}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}th{background:#eef3f9}
.tag{font-size:11px;padding:1px 7px;border-radius:99px;color:#fff}.high{background:var(--hi)}.medium{background:var(--med)}
textarea{width:100%;min-height:260px;font:13px/1.45 ui-monospace,Consolas,monospace;padding:10px;border:1px solid var(--line);border-radius:8px}
.log{font:12px ui-monospace,Consolas,monospace;color:var(--mute)}.log div{padding:2px 0}.m{font-size:12px;color:var(--mute)}.scroll{overflow-x:auto}
</style>
<header><h1>Workflow Automation Agent</h1><p>Reads a task spreadsheet, flags exceptions, drafts a status note for a person to approve.</p></header>
<main>
<form class=card method=post enctype=multipart/form-data>
<h2>1. Choose a file</h2>
<div class=row>
<div><label>Excel or CSV file</label><input type=file name=file accept=".xlsx,.csv"></div>
<div><label>Check as of</label><input type=date name=as_of value="{{ as_of }}"></div>
<button name=mode value=upload>Analyse file</button>
<button class=alt name=mode value=sample>Use synthetic sample</button>
</div>
<p class=m>Required columns: {{ cols }}. Do not upload files with personal data. The file is processed once and deleted.</p>
</form>
{% if r %}
{% if r.status == 'error' %}
<div class="card err"><h2>Could not process the file</h2><p>{{ r.error }}</p></div>
{% else %}
<div class=card><h2>2. Result as of {{ r.as_of }}</h2><div class=stats>
<div class=stat><b>{{ r.summary.tasks_reviewed }}</b><span>tasks reviewed</span></div>
<div class=stat><b>{{ r.summary.tasks_flagged }}</b><span>tasks flagged</span></div>
<div class=stat><b>{{ high }}</b><span>high severity issues</span></div>
<div class=stat><b>{{ r.summary.total_findings }}</b><span>issues in total</span></div></div></div>
<div class=card><h2>3. Exceptions</h2>
<p><button class="alt on" data-f=all>All</button> <button class=alt data-f=high>High</button> <button class=alt data-f=medium>Medium</button></p>
<div class=scroll><table id=ex><tr><th>Row</th><th>Task</th><th>Owner</th><th>Issue</th><th>Severity</th><th>Detail</th></tr>
{% for f in r.exceptions %}<tr data-s="{{ f.severity }}"><td>{{ f.row }}</td><td>{{ f.task_id }} {{ f.task }}</td><td>{{ f.owner or '(none)' }}</td><td>{{ f.issue }}</td>
<td><span class="tag {{ f.severity }}">{{ f.severity }}</span></td><td>{{ f.detail }}</td></tr>
{% else %}<tr><td colspan=6>No exceptions found.</td></tr>{% endfor %}</table></div></div>
<div class=card><h2>4. Draft status note (review before sending)</h2>
<textarea id=note>{{ r.note }}</textarea>
<p><button id=copy>Copy note</button> <button class=alt id=dl>Download note</button> <button class=alt id=dj>Download JSON</button></p></div>
<div class=card><h2>Tool log</h2><div class=log>{% for t in r.tool_log %}<div>{{ loop.index }}. {{ t.tool }}({{ t.input }}) &rarr; {{ t.result }}</div>{% endfor %}</div></div>
<script>
const json={{ raw|tojson }};
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-f]').forEach(x=>x.classList.remove('on'));b.classList.add('on');
document.querySelectorAll('#ex tr[data-s]').forEach(tr=>tr.style.display=(b.dataset.f==='all'||tr.dataset.s===b.dataset.f)?'':'none')});
function save(name,text,type){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click()}
document.getElementById('copy').onclick=()=>{const t=document.getElementById('note');t.select();navigator.clipboard&&navigator.clipboard.writeText(t.value)};
document.getElementById('dl').onclick=()=>save('status-note.txt',document.getElementById('note').value,'text/plain');
document.getElementById('dj').onclick=()=>save('exceptions.json',JSON.stringify(json,null,2),'application/json');
</script>
{% endif %}{% endif %}
</main></html>"""


@app.route("/", methods=["GET", "POST"])
def index():
    result, as_of = None, date.today()
    if request.method == "POST":
        try:
            as_of = date.fromisoformat(request.form.get("as_of") or date.today().isoformat())
        except ValueError:
            as_of = date.today()
        if request.form.get("mode") == "sample":
            as_of, result = SAMPLE_DATE, agent.run(SAMPLE, SAMPLE_DATE)
        else:
            f = request.files.get("file")
            if not f or not f.filename:
                result = {"status": "error", "error": "Choose a file first.", "tool_log": []}
            else:
                suffix = Path(f.filename).suffix.lower()
                with tempfile.TemporaryDirectory() as d:
                    p = Path(d) / ("upload" + suffix)
                    f.save(p)
                    result = agent.run(p, as_of)
    high = sum(x["severity"] == "high" for x in result.get("exceptions", [])) if result else 0
    return render_template_string(PAGE, r=result, as_of=as_of.isoformat(), cols=", ".join(agent.REQUIRED), high=high, raw=result)


@app.errorhandler(413)
def too_big(_):
    return render_template_string(PAGE, r={"status": "error", "error": "File is larger than 2 MB.", "tool_log": []},
                                  as_of=date.today().isoformat(), cols=", ".join(agent.REQUIRED), high=0, raw=None), 413


if __name__ == "__main__":
    app.run(debug=False)
