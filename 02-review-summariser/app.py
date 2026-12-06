"""Review summariser web app: themes across 100 reviews, plus a queue of draft replies a person must approve."""
from flask import Flask, jsonify, render_template_string

import llm
import pipeline
from replies import FORBIDDEN
from reviews import load_sample

app = Flask(__name__)
RESULT = pipeline.run(load_sample())
for item in RESULT["reviews"]:
    item["draft_warning"] = bool(FORBIDDEN.search(item["draft"]))

PAGE = r"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Review Summariser</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--ink:#1d2433;--mute:#5b6475;--line:#d6dde8;--acc:#1f4e79;--pos:#14733f;--neg:#b3261e;--mix:#a15c00;--posbg:#e6f4ec;--negbg:#fbe9e7;--mixbg:#fff4e0}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,Arial,sans-serif}
header{background:var(--acc);color:#fff;padding:18px 24px}header h1{margin:0;font-size:20px}header p{margin:2px 0 0;opacity:.85;font-size:13px}
main{max-width:1100px;margin:20px auto;padding:0 16px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px}
h2{margin:0 0 10px;font-size:14px;text-transform:uppercase;letter-spacing:.04em;color:var(--mute)}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}th{background:#eef3f9}
.bar{display:flex;height:12px;border-radius:6px;overflow:hidden;background:#eef0f4;min-width:120px}.bar i{display:block}.p{background:#4caf7a}.n{background:#e0675d}.x{background:#c9ced8}
details summary{cursor:pointer;color:var(--acc);font-size:12px}blockquote{margin:4px 0;padding-left:10px;border-left:3px solid var(--line);font-size:12px;color:var(--mute)}
.chips{display:flex;gap:8px;flex-wrap:wrap}.chip{border-radius:99px;padding:3px 11px;font-size:13px;border:1px solid var(--line);background:#fff}
button{font:inherit;cursor:pointer;border-radius:8px;border:1px solid var(--acc);background:#fff;color:var(--acc);padding:6px 12px}
button.on,button.main{background:var(--acc);color:#fff}button.ok{background:var(--pos);border-color:var(--pos);color:#fff}button.no{border-color:var(--neg);color:var(--neg)}
.bar2{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px}.m{font-size:12px;color:var(--mute)}
.rev{border:1px solid var(--line);border-radius:10px;padding:12px;margin-bottom:12px;background:#fff}.rev.approved{border-color:var(--pos);background:#f6fbf8}.rev.rejected{opacity:.6}
.badge{font-size:11px;padding:1px 8px;border-radius:99px;margin-right:4px;display:inline-block}
.positive{background:var(--posbg);color:var(--pos)}.negative{background:var(--negbg);color:var(--neg)}.mixed,.neutral{background:var(--mixbg);color:var(--mix)}.risk{background:var(--neg);color:#fff}
textarea{width:100%;min-height:74px;padding:8px;border:1px solid var(--line);border-radius:8px;font:inherit;margin:6px 0}
.warn{color:var(--neg);font-size:12px;display:none}.text{white-space:pre-wrap;margin:6px 0;font-size:14px}
</style>
<header><h1>Review Summariser</h1><p>Groups 100 public hotel reviews into themes and drafts polite replies. Nothing is sent: a person approves every reply.</p></header>
<main>
<div class=card><h2>1. What guests talk about</h2><div class=chips id=counts></div>
<table id=themes style="margin-top:12px"><tr><th>Theme</th><th>Reviews</th><th>Positive / negative / neutral</th><th>Guest words (verbatim)</th></tr></table>
<p class=m>Themes are found by keyword rules and sentiment by word lists, so results can be wrong. See the README for measured accuracy.</p></div>
<div class=card><h2>2. Draft replies to approve</h2>
<div class=bar2><span id=progress class=m></span><span style="flex:1"></span>
<button data-f=all class=on>All</button><button data-f=pending>To review</button><button data-f=approved>Approved</button><button data-f=rejected>Rejected</button><button data-f=risk>Manager attention</button>
<button class=main id=export>Export approved replies (CSV)</button></div>
<div id=queue></div></div>
</main>
<script>
const DATA={{ data|tojson }};
let state={};try{state=JSON.parse(localStorage.getItem('rs_state')||'{}')}catch(e){}
function save(){try{localStorage.setItem('rs_state',JSON.stringify(state))}catch(e){}}
const FORBID=/\b(refund|compensat\w*|discount|free|voucher|guarantee\w*|promise\w*|we will fix|upgrade|reimburs\w*|at fault|our fault|admit)\b/i;
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
// summary
const cn=document.getElementById('counts');
for(const [k,v] of Object.entries(DATA.counts)){const c=el('span','chip '+k,k+': '+v);cn.append(c)}
cn.append(el('span','chip risk','manager attention: '+DATA.flagged));
const tb=document.getElementById('themes');
for(const s of DATA.summary){const tr=el('tr');tr.append(el('td','',s.theme),el('td','',String(s.reviews)));
 const td=el('td');const bar=el('div','bar');for(const [k,c] of [['p',s.positive],['n',s.negative],['x',s.mixed]]){const i=el('i',k);i.style.width=(100*c/s.reviews)+'%';bar.append(i)}
 td.append(bar,el('span','m',s.positive+' / '+s.negative+' / '+s.mixed));tr.append(td);
 const q=el('td');for(const kind of ['negative','positive']){const arr=s[kind+'_quotes'];if(!arr.length)continue;const d=document.createElement('details');d.append(el('summary','',kind+' examples'));for(const x of arr)d.append(el('blockquote','','"'+x.text+'"'));q.append(d)}
 tr.append(q);tb.append(tr)}
// queue
let filter='all';
function status(id){return (state[id]||{}).status||'pending'}
function render(){
 const q=document.getElementById('queue');q.replaceChildren();
 let done=0;
 for(const r of DATA.reviews){
  const st=status(r.id);if(st!=='pending')done++;
  if(filter==='pending'&&st!=='pending')continue;if(filter==='approved'&&st!=='approved')continue;if(filter==='rejected'&&st!=='rejected')continue;if(filter==='risk'&&!r.risks.length)continue;
  const card=el('div','rev '+st);const head=el('div');
  head.append(el('span','badge '+r.sentiment,r.sentiment));
  for(const [t,p] of Object.entries(r.themes))head.append(el('span','badge '+p,t));
  for(const k of r.risks)head.append(el('span','badge risk','needs manager: '+k));
  card.append(head);
  const txt=el('div','text',r.text.length>320?r.text.slice(0,320)+'...':r.text);card.append(txt);
  if(r.text.length>320){const b=el('button','','Show full review');b.onclick=()=>{txt.textContent=r.text;b.remove()};card.append(b)}
  const ta=el('textarea');const note=el('div','m','');ta.value=(state[r.id]&&state[r.id].text)||r.draft;ta.disabled=st!=='pending';
  const w=el('div','warn','This reply mentions something that sounds like a promise. Check it before approving.');
  const chk=()=>{w.style.display=FORBID.test(ta.value)?'block':'none'};ta.oninput=chk;chk();
  card.append(el('div','m','Draft reply (you can edit it):'),ta,w,note);
  const row=el('div');
  if(st==='pending'){
   const base=state[r.id]||{};
   const a=el('button','ok','Approve');a.onclick=()=>{const source=base.ai?(ta.value===base.aiText?'ai_draft':'ai_draft_edited'):(ta.value!==r.draft?'template_edited':'template');state[r.id]={status:'approved',text:ta.value,source};save();render()};
   const n=el('button','no','Reject');n.onclick=()=>{state[r.id]={status:'rejected',text:ta.value};save();render()};
   row.append(a,' ',n);
   if(DATA.llm&&!r.risks.length){const g=el('button','','Draft with AI');g.onclick=async()=>{g.disabled=true;g.textContent='Drafting...';
     try{const res=await fetch('/draft/'+r.id,{method:'POST'});const j=await res.json();ta.value=j.reply;chk();note.textContent=j.note;
      state[r.id]={status:'pending',text:j.reply,ai:j.source==='ai',aiText:j.reply};save()}catch(e){note.textContent='Could not reach the server.'}
     g.disabled=false;g.textContent='Draft with AI'};row.append(' ',g)}
  }else{const u=el('button','','Undo');u.onclick=()=>{delete state[r.id];save();render()};row.append(el('span','m',st+'  '),u)}
  card.append(row);q.append(card)}
 document.getElementById('progress').textContent=done+' of '+DATA.reviews.length+' reviewed';
}
document.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>{filter=b.dataset.f;document.querySelectorAll('[data-f]').forEach(x=>x.classList.remove('on'));b.classList.add('on');render()});
document.getElementById('export').onclick=()=>{
 const rows=[['review_id','approved_reply','reply_source']];
 for(const r of DATA.reviews){const s=state[r.id];if(s&&s.status==='approved')rows.push([r.id,s.text,s.source||'template'])}
 if(rows.length===1){alert('Nothing approved yet.');return}
 const csv=rows.map(r=>r.map(c=>'"'+String(c).replace(/"/g,'""')+'"').join(',')).join('\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='approved_replies.csv';a.click()};
render();
</script></html>"""


BY_ID = {i["id"]: i for i in RESULT["reviews"]}


@app.route("/")
def index():
    return render_template_string(PAGE, data={**RESULT, "llm": llm.enabled()})


@app.route("/draft/<int:review_id>", methods=["POST"])
def draft(review_id):
    item = BY_ID.get(review_id)
    if not item:
        return jsonify(reply="", source="none", note="Unknown review."), 404
    return jsonify(llm.draft(item))


if __name__ == "__main__":
    app.run(debug=False)
