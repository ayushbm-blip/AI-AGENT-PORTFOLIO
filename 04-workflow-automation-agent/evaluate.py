"""Three tests: seeded sample vs ground truth, hand-written edge cases, and bad-input robustness."""
import csv
import json
import tempfile
import time
from datetime import date
from pathlib import Path

import agent

AS_OF = date(2026, 12, 1)
tmp = Path(tempfile.mkdtemp())
out = []


def log(line=""):
    out.append(line)


# 1. Seeded sample ---------------------------------------------------------
res = agent.run("sample_tasks.xlsx", AS_OF)
truth = {int(k): set(v) for k, v in json.load(open("ground_truth.json")).items()}
found = {}
for f in res["exceptions"]:
    found.setdefault(f["row"], set()).add(f["rule"])
pairs_t = {(r, x) for r, s in truth.items() for x in s}
pairs_f = {(r, x) for r, s in found.items() for x in s}
tp, fp, fn = len(pairs_t & pairs_f), len(pairs_f - pairs_t), len(pairs_t - pairs_f)
log("1. SEEDED SAMPLE (60 synthetic tasks, faults placed by make_sample.py)")
log(f"   true positives {tp}, false positives {fp}, missed {fn}; precision {tp/(tp+fp):.0%}, recall {tp/(tp+fn):.0%}")
log("   Note: the sample was written to match these rules, so this mainly proves the pipeline runs end to end.")
log()


# 2. Hand-written edge cases -----------------------------------------------
def row(**kw):
    base = dict(task_id="T1", task="x", owner="Asha", due_date="2026-12-20", status="In Progress",
                hours_estimated=10, hours_spent=5, priority="Low")
    base.update(kw)
    return base


def write_csv(path, rows, header=None):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header or list(rows[0]))
        w.writerows([list(r.values()) for r in rows])


def rules_for(rows, columns=None):
    p = tmp / "case.csv"
    write_csv(p, rows, columns)
    r = agent.run(p, AS_OF)
    return sorted({(f["row"], f["rule"]) for f in r["exceptions"]}) if r["status"] == "ok" else r["error"]


cases = [
    ("due today is not overdue", [row(due_date="2026-12-01")], []),
    ("due yesterday is overdue", [row(due_date="2026-11-30")], [(2, "R1")]),
    ("past due but Done is fine", [row(due_date="2026-11-01", status="Done")], []),
    ("status 'DONE ' with caps and space is accepted", [row(due_date="2026-11-01", status="DONE ")], []),
    ("past due but Cancelled is fine", [row(due_date="2026-11-01", status="Cancelled")], []),
    ("hours exactly 1.5x is not flagged", [row(hours_estimated=10, hours_spent=15)], []),
    ("hours 1.6x is flagged", [row(hours_estimated=10, hours_spent=16)], [(2, "R3")]),
    ("estimate 0 cannot be compared, not flagged", [row(hours_estimated=0, hours_spent=5)], []),
    ("high priority not started due in 3 days is at risk", [row(priority="High", status="Not Started", due_date="2026-12-04")], [(2, "R8")]),
    ("high priority not started due in 4 days is not", [row(priority="High", status="Not Started", due_date="2026-12-05")], []),
    ("owner of spaces counts as missing", [row(owner="   ")], [(2, "R2")]),
    ("date 05/12/2026 is read as 5 December", [row(due_date="05/12/2026")], []),
    ("date 15/11/2026 is read as past", [row(due_date="15/11/2026")], [(2, "R1")]),
    ("blank hours are not an error", [row(hours_estimated="", hours_spent="")], []),
    ("blank status is invalid", [row(status="")], [(2, "R4")]),
    ("blank due date is a bad date", [row(due_date="")], [(2, "R6")]),
    ("IDs differing by a space are duplicates", [row(task_id="T1 "), row(task_id="T1")], [(2, "R5"), (3, "R5")]),
    ("negative hours flagged", [row(hours_spent=-2)], [(2, "R7")]),
    ("text in hours flagged", [row(hours_spent="abc")], [(2, "R7")]),
]
passed = 0
log("2. HAND-WRITTEN EDGE CASES (expected result decided before running)")
for name, rows, expected in cases:
    got = rules_for(rows)
    ok = got == expected
    passed += ok
    log(f"   {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   expected {expected}, got {got}"))
hdr = rules_for([row()], columns=["Task ID", "Task", "OWNER", "Due Date", "Status", "Hours Estimated", "Hours Spent", "Priority"])
ok = hdr == []
passed += ok
log(f"   {'PASS' if ok else 'FAIL'}  headers in different case and with spaces are accepted")
log(f"   {passed} / {len(cases) + 1} passed")
log()

# 3. Robustness ------------------------------------------------------------
log("3. BAD INPUT (must give a clear message, never crash)")
rob = []
rob.append(("file does not exist", tmp / "nope.xlsx", "File not found"))
(tmp / "a.txt").write_text("hello"); rob.append(("wrong file type (.txt)", tmp / "a.txt", "Unsupported"))
(tmp / "empty.csv").write_text(""); rob.append(("empty file", tmp / "empty.csv", "empty"))
(tmp / "hdr.csv").write_text(",".join(agent.REQUIRED) + "\n"); rob.append(("headers only", tmp / "hdr.csv", "no task rows"))
(tmp / "miss.csv").write_text("task_id,task\nT1,x\n"); rob.append(("missing columns", tmp / "miss.csv", "Missing required column"))
(tmp / "bad.xlsx").write_bytes(b"not really an excel file"); rob.append(("corrupt .xlsx", tmp / "bad.xlsx", "Could not read"))
good = tmp / "good.csv"
write_csv(good, [row(task_id=f"T{i}") for i in range(1000)])
rpass = 0
for name, p, want in rob:
    r = agent.run(p, AS_OF)
    ok = r["status"] == "error" and want in r["error"] and agent.validate_output(r)
    rpass += ok
    log(f"   {'PASS' if ok else 'FAIL'}  {name}: {r.get('error', r['status'])}")
start = time.time(); r = agent.run(good, AS_OF); secs = time.time() - start
ok = r["status"] == "ok" and r["exceptions"] == [] and agent.validate_output(r) and "No exceptions found" in r["note"]
rpass += ok
log(f"   {'PASS' if ok else 'FAIL'}  1000 clean rows give no exceptions ({secs:.2f} s)")
log(f"   {rpass} / {len(rob) + 1} passed")
log()
log(f"OVERALL: {passed + rpass} / {len(cases) + 1 + len(rob) + 1} hand-written checks passed (seeded sample reported separately)")
Path("evaluation_results.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
