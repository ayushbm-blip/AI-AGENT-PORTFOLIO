"""Tests the AI drafting path against a FAKE local server (no real API key or internet needed)."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import llm
import pipeline
from reviews import load_sample

MODE = {"reply": "", "status": 200, "seen": []}


class Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        MODE["seen"].append({"auth": self.headers.get("Authorization"), "ua": self.headers.get("User-Agent"), "body": body})
        self.send_response(MODE["status"])
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        if MODE["status"] == 200:
            payload = {"choices": [{"message": {"content": MODE["reply"]}}]} if MODE["reply"] != "MALFORMED" else {"oops": 1}
            self.wfile.write(json.dumps(payload).encode())
        else:
            self.wfile.write(b'{"error": "x"}')

    def log_message(self, *a):
        pass


server = HTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=server.serve_forever, daemon=True).start()
os.environ["GROQ_BASE_URL"] = f"http://127.0.0.1:{server.server_port}/openai/v1"
os.environ["GROQ_API_KEY"] = "test-key"

items = pipeline.run(load_sample())["reviews"]
plain = next(i for i in items if not i["risks"] and i["sentiment"] == "negative")
risky = next(i for i in items if i["risks"])
results = []


def check(name, cond):
    results.append((bool(cond), name))


MODE.update(reply="Thank you for sharing this. We are sorry the stay fell short. Please contact the hotel's guest relations team.", status=200, seen=[])
r = llm.draft(plain)
check("good AI draft is used", r["source"] == "ai" and r["reply"].startswith("Thank you"))
call = MODE["seen"][0]
check("key is sent as a Bearer header", call["auth"] == "Bearer test-key")
check("a custom User-Agent is sent", call["ua"] == "review-summariser/1.0")
msgs = call["body"]["messages"]
check("system prompt rules are sent", msgs[0]["role"] == "system" and "Never promise anything" in msgs[0]["content"])
check("review text is wrapped in <review> tags", "<review>" in msgs[-1]["content"] and plain["text"][:30] in msgs[-1]["content"])
check("two worked examples are included", sum(m["role"] == "assistant" for m in msgs) == 2)

for name, bad in [("promise (free night)", "Thank you. Enjoy a free night on us."), ("refund", "Thank you. We will issue a refund."),
                  ("digits", "Thank you. Your room 214 was noted."), ("link", "Thank you. Visit www.example.com."),
                  ("no thanks", "Sorry about that."), ("too long", "Thank you " + "very " * 70)]:
    MODE.update(reply=bad, status=200)
    r = llm.draft(plain)
    check(f"unsafe AI draft rejected and template kept: {name}", r["source"] == "template" and r["reply"] == plain["draft"] and "rejected" in r["note"])

MODE.update(reply="x", status=500)
r = llm.draft(plain); check("API error 500 falls back to template", r["source"] == "template" and "500" in r["note"])
MODE.update(reply="x", status=401)
r = llm.draft(plain); check("API error 401 (bad key) falls back with a clear note", r["source"] == "template" and "401" in r["note"])
MODE.update(reply="MALFORMED", status=200)
r = llm.draft(plain); check("malformed API response falls back", r["source"] == "template")
MODE["seen"].clear(); MODE.update(reply="Thank you.", status=200)
r = llm.draft(risky)
check("flagged review never reaches the AI", r["source"] == "template" and not MODE["seen"])
del os.environ["GROQ_API_KEY"]
MODE["seen"].clear()
r = llm.draft(plain); check("no key set means template and no network call", r["source"] == "template" and not MODE["seen"] and not llm.enabled())
os.environ["GROQ_API_KEY"] = "test-key"
os.environ["GROQ_BASE_URL"] = "http://127.0.0.1:9/openai/v1"  # nothing listens here
r = llm.draft(plain); check("unreachable server falls back", r["source"] == "template" and "failed" in r["note"])

import app
os.environ["GROQ_BASE_URL"] = f"http://127.0.0.1:{server.server_port}/openai/v1"
MODE.update(reply="Thank you for your feedback. We are sorry things fell short. Please contact the hotel's guest relations team.", status=200)
c = app.app.test_client()
j = c.post(f"/draft/{plain['id']}").get_json()
check("web route /draft returns an AI reply", j["source"] == "ai")
check("web route rejects an unknown review", c.post("/draft/999999").status_code == 404)
check("page shows the AI button only when a key exists", b'"llm": true' in c.get("/").data)

text = "\n".join(("PASS  " if ok else "FAIL  ") + n for ok, n in results) + f"\n\n{sum(ok for ok, _ in results)} / {len(results)} passed (fake server; the real Groq service was NOT tested)\n"
open("test_llm_results.txt", "w", encoding="utf-8").write(text)
print(text)
