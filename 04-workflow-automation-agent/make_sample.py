"""Creates SYNTHETIC sample data (not real people or projects) with faults seeded at known rows."""
import json
import random
from datetime import date, timedelta

from openpyxl import Workbook

AS_OF = date(2026, 12, 1)
random.seed(7)
owners = ["Asha", "Rohan", "Meera", "Kabir", "Isha"]
verbs = ["Draft", "Review", "Test", "Deploy", "Document", "Design", "Plan", "Audit"]
nouns = ["login page", "database schema", "API docs", "report export", "email alerts", "search filter", "backup job", "user guide"]
rows, truth = [], {}
for i in range(1, 61):
    est = random.choice([4, 6, 8, 10, 12, 16])
    status = random.choice(["Not Started", "In Progress", "In Progress", "Blocked", "Done", "Done"])
    due = AS_OF + timedelta(days=random.randint(5, 40))
    spent = 0 if status == "Not Started" else round(est * random.uniform(0.2, 1.2), 1)
    rows.append({"task_id": f"T{i:03d}", "task": f"{random.choice(verbs)} {random.choice(nouns)}", "owner": random.choice(owners),
                 "due_date": due, "status": status, "hours_estimated": est, "hours_spent": spent,
                 "priority": random.choice(["Low", "Medium", "High"])})

def mark(i, rule):
    truth.setdefault(i + 2, set()).add(rule)

idx = random.sample(range(60), 40)
for i in idx[0:6]:                       # overdue
    rows[i].update(due_date=AS_OF - timedelta(days=random.randint(2, 20)), status=random.choice(["In Progress", "Blocked"]))
    mark(i, "R1")
for i in idx[6:10]:                      # missing owner
    rows[i]["owner"] = None; mark(i, "R2")
for i in idx[10:14]:                     # hours overrun
    rows[i].update(status="In Progress", hours_spent=round(rows[i]["hours_estimated"] * 1.9, 1)); mark(i, "R3")
for i in idx[14:17]:                     # invalid status
    rows[i]["status"] = random.choice(["Pending", "WIP", "Complete"]); mark(i, "R4")
for i in idx[17:20]:                     # bad due date
    rows[i]["due_date"] = random.choice(["31/02/2026", "next week", None]); mark(i, "R6")
for i in idx[20:23]:                     # bad hours
    rows[i]["hours_spent"] = random.choice([-3, "abc", -0.5]); mark(i, "R7")
for i in idx[23:27]:                     # at risk
    rows[i].update(priority="High", status="Not Started", hours_spent=0, due_date=AS_OF + timedelta(days=random.randint(1, 3))); mark(i, "R8")
# duplicate IDs: both rows are flagged
for a, b in [(idx[27], idx[30]), (idx[28], idx[31]), (idx[29], idx[32])]:
    rows[b]["task_id"] = rows[a]["task_id"]; mark(a, "R5"); mark(b, "R5")
rows[idx[0]]["owner"] = None; mark(idx[0], "R2")   # one row with two faults

# Clean rows must not trigger rules by accident: hours and dates above are safe by construction.
HEADER = ["task_id", "task", "owner", "due_date", "status", "hours_estimated", "hours_spent", "priority"]
wb = Workbook()
ws = wb.active
ws.append(HEADER)
for r in rows:
    ws.append([r[c] for c in HEADER])
wb.save("sample_tasks.xlsx")
json.dump({str(k): sorted(v) for k, v in sorted(truth.items())}, open("ground_truth.json", "w"), indent=1)
print(len(rows), "rows;", len(truth), "rows with seeded faults")
