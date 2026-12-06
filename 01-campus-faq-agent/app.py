"""Chat-style web interface for the Campus FAQ agent."""
from flask import Flask, jsonify, render_template_string, request

from agent import REFUSAL, answer

app = Flask(__name__)
EXAMPLES = ["What is the intake of Computer Engineering?", "What are the fees for the Open category?",
            "How many e-journals does the library have?", "What is the hostel fee?"]

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Campus FAQ Agent</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--ink:#1d2433;--mute:#5b6475;--line:#d6dde8;--acc:#1f4e79;--warn:#a15c00}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif}
header{background:var(--acc);color:#fff;padding:18px 24px}header h1{margin:0;font-size:20px}header p{margin:2px 0 0;opacity:.85;font-size:13px}
main{max-width:760px;margin:20px auto;padding:0 16px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
#chat{min-height:260px;max-height:55vh;overflow:auto;display:flex;flex-direction:column;gap:10px}
.msg{max-width:85%;padding:9px 13px;border-radius:12px;white-space:pre-wrap}.me{align-self:flex-end;background:var(--acc);color:#fff}
.bot{align-self:flex-start;background:#eef3f9}.idk{background:#fff4e0;border:1px solid #f0d9a8}.src{display:block;margin-top:4px;font-size:12px;color:var(--mute)}
.src a{color:var(--acc)}.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.chip{background:#fff;color:var(--acc);border:1px solid var(--acc);border-radius:99px;padding:5px 12px;font-size:13px;cursor:pointer}
form{display:flex;gap:8px}input{flex:1;padding:10px;border:1px solid var(--line);border-radius:8px;font-size:15px}
button.send{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:10px 16px;font-size:15px;cursor:pointer}
.m{font-size:12px;color:var(--mute)}
</style>
<header><h1>Campus FAQ Agent</h1><p>Answers only from the college documents it was given, and says "I don't know" otherwise.</p></header>
<main>
<div class=card><div id=chat><div class="msg bot">Hi! Ask me about KJSIT admissions, fees, programmes or the library.</div></div>
<div class=chips>{% for q in examples %}<button class=chip type=button>{{ q }}</button>{% endfor %}</div></div>
<form class=card id=f><input id=q placeholder="Type your question" autocomplete=off maxlength=200><button class=send>Ask</button></form>
<p class=m>Please do not type personal data. Answers come from public KJSIT web pages collected on 5 December 2026. Check the official site before acting on fees or dates.</p>
</main>
<script>
const chat=document.getElementById('chat'),q=document.getElementById('q');
function add(t,c,src){const d=document.createElement('div');d.className='msg '+c;d.textContent=t;
 if(src){const s=document.createElement('span');s.className='src';s.append('Source: ');const a=document.createElement('a');a.href=src;a.target='_blank';a.rel='noopener';a.textContent=src;s.append(a);d.append(s)}
 chat.append(d);chat.scrollTop=chat.scrollHeight}
async function ask(text){if(!text.trim())return;add(text,'me');q.value='';
 const r=await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:text})});
 const j=await r.json();add(j.answer,j.known?'bot':'bot idk',j.source)}
document.getElementById('f').onsubmit=e=>{e.preventDefault();ask(q.value)};
document.querySelectorAll('.chip').forEach(b=>b.onclick=()=>ask(b.textContent));
</script></html>"""


@app.route("/")
def index():
    return render_template_string(PAGE, examples=EXAMPLES)


@app.route("/ask", methods=["POST"])
def ask():
    text = (request.get_json(silent=True) or {}).get("q", "")[:200]
    reply, source, _ = answer(text)
    return jsonify(answer=reply, source=source, known=reply != REFUSAL)


if __name__ == "__main__":
    app.run(debug=False)
